"""Regression tests for changed content, evidence and human review."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agents.state import Email, ProfessionalProfile, SharedState, ZoomMeeting
from agents.workflow import WorkflowRunner, source_state
from data.init_db import init_database
from mcp_server import database, server
from skills.meeting_action_extraction import extract_meeting_actions
from tools.build_cases import build_cases

ROOT = Path(__file__).resolve().parents[1]


def case_state(case):
    return SharedState(
        emails=[Email(**item) for item in case["messages"]],
        zoom_meetings=[ZoomMeeting(**case["meeting"])],
        professional_profiles=[ProfessionalProfile(**p) for p in case["profiles"]],
        as_of=case["asOf"],
    )


def analyze(state, *, preview=True):
    runner = WorkflowRunner()
    state = runner.run(state, preview=preview)
    if state.phase == "IDENTITY":
        for issue in state.uncertain_mappings:
            state.hitl_approved_identities[issue["zoom_display_name"]] = issue["candidate_profile_ids"][
                -1
            ]
        state = runner.run(state, preview=preview)
    return state


class TestCommitments(unittest.TestCase):
    def test_documented_scenarios(self):
        expected = json.loads((ROOT / "tests/eval_dataset.json").read_text(encoding="utf-8"))["cases"]
        cases = build_cases()
        self.assertEqual(json.loads((ROOT / "docs/cases.json").read_text(encoding="utf-8")), cases)
        self.assertEqual(set(expected), {c["company"] for c in cases})
        for c in cases:
            with self.subTest(account=c["company"]):
                s = analyze(case_state(c))
                self.assertEqual(s.phase, "PREVIEW")
                self.assertEqual(s.leads[0].company, c["company"])
                self.assertEqual(
                    [
                        [a.topic, a.assigned_to, a.due_date, a.status, a.evidence, a.fulfillment]
                        for a in s.action_items
                    ],
                    expected[c["company"]],
                )
                self.assertEqual(
                    len(s.crm_draft.task_creations),
                    sum(a.status == "MISSED" and a.assigned_to == "seller" for a in s.action_items),
                )
                self.assertEqual(bool(s.strategy.draft_email), bool(s.crm_draft.task_creations))
                self.assertNotIn("attached", s.strategy.draft_email.get("body", "").lower())

    def test_replace_all_reference_ids(self):
        s = source_state()
        for i, line in enumerate(s.zoom_meetings[0].transcript):
            line["id"] = f"source-{i}"
        for i, msg in enumerate(s.emails):
            msg.id = f"email-{i}"
        result = analyze(s)
        self.assertEqual(
            [(a.evidence, a.fulfillment) for a in result.action_items],
            [("source-3", None), ("source-3", "email-4"), ("source-4", None)],
        )

    def test_same_ids_empty_text(self):
        s = source_state()
        for line in s.zoom_meetings[0].transcript:
            line["text"] = ""
        s = analyze(s)
        self.assertFalse(s.action_items or s.strategy.draft_email or s.crm_draft.task_creations)

    def test_changed_nouns_and_dates(self):
        c = build_cases()[2]
        c["meeting"]["transcript"][1]["text"] = (
            "I’ll send a migration checklist today and a contract by next Friday."
        )
        s = analyze(case_state(c))
        self.assertEqual(
            [(a.object_text, a.due_date, a.status) for a in s.action_items],
            [("migration checklist", "2026-08-03", "MISSED"), ("contract", "2026-08-14", "PENDING")],
        )

    def test_questions_and_negation(self):
        s = source_state()
        for line in s.zoom_meetings[0].transcript:
            line["text"] = (
                "Will you send the proposal? We might send pricing. I'll never sign the agreement. I will not provide the NDA."
            )
        self.assertEqual(extract_meeting_actions(s.zoom_meetings), [])

    def test_incomplete_delivery_evidence(self):
        for body in [
            "I haven't sent the NDA.",
            "I’ll be sending the NDA tomorrow.",
            "Can you confirm the NDA was sent?",
            "Hi\n> I sent the NDA yesterday.",
        ]:
            with self.subTest(body=body):
                s = case_state(build_cases()[3])
                s.emails[1].body = body
                self.assertEqual(analyze(s).action_items[0].status, "MISSED")
        s = case_state(build_cases()[3])
        s.emails[1].body = "I sent the NDA yesterday."
        self.assertEqual(analyze(s).action_items[0].status, "COMPLETED")

    def test_file_metadata_changes_outcome(self):
        s = case_state(build_cases()[1])
        s.emails[-1].attachments = ["pilot_proposal.pdf"]
        self.assertEqual(analyze(s).action_items[1].status, "COMPLETED")

    def test_account_direction_and_time(self):
        for key, val in (
            ("recipient", "elsewhere@example.org"),
            ("sender", "other@example.org"),
            ("timestamp", "2026-08-03T11:59:00Z"),
            ("timestamp", "2026-09-02T01:00:00Z"),
        ):
            with self.subTest(field=key, value=val):
                s = case_state(build_cases()[2])
                setattr(s.emails[1], key, val)
                self.assertEqual([a.status for a in analyze(s).action_items], ["MISSED", "MISSED"])

    def test_due_day_is_inclusive(self):
        s = case_state(build_cases()[2])
        s.as_of = "2026-08-04T10:12:00Z"
        self.assertEqual([a.status for a in analyze(s).action_items], ["PENDING", "PENDING"])

    def test_buyer_only_delay_does_not_generate_seller_task(self):
        s = case_state(build_cases()[1])
        s.as_of = "2026-08-01T12:00:00Z"
        s = analyze(s)
        self.assertEqual(s.action_items[-1].status, "MISSED")
        self.assertFalse(s.strategy.draft_email or s.crm_draft.task_creations)

    def test_account_choice_required_and_isolated(self):
        s = source_state()
        other = case_state(build_cases()[2])
        s.emails += other.emails
        s.zoom_meetings += other.zoom_meetings
        s = WorkflowRunner().run(s, preview=True)
        self.assertEqual(s.phase, "CHOOSE_LEAD")
        s.selected_email = other.emails[0].sender
        selected = analyze(s)
        self.assertEqual(selected.emails, other.emails)
        self.assertEqual(selected.zoom_meetings, other.zoom_meetings)

    def test_duplicate_citations_are_blocked(self):
        s = source_state()
        s.emails[0].id = s.zoom_meetings[0].transcript[0]["id"]
        with self.assertRaises(ValueError):
            analyze(s)


class TestReview(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        env = patch.dict(os.environ, {"LEADTHREAD_HOME": directory.name})
        env.start()
        self.addCleanup(env.stop)
        self.runner = WorkflowRunner()

    def stage(self):
        init_database(database.get_db_path())
        return analyze(source_state(), preview=False)

    def test_preview_leaves_directory_empty(self):
        analyze(source_state())
        self.assertFalse(list(self.directory.iterdir()))

    def test_identity_does_not_accept_unlisted_contact(self):
        s = self.runner.run(source_state())
        self.assertEqual(s.phase, "IDENTITY")
        s.hitl_approved_identities["David"] = "unrelated"
        with self.assertRaises(ValueError):
            self.runner.run(s)
        self.assertFalse(list(self.directory.iterdir()))

    def test_reject_with_no_business_writes(self):
        s = self.stage()
        self.assertEqual(s.identity_mappings[-1].professional_profile_id, "prof_davidchen_aether_spec")
        self.runner.decide(s, False)
        self.assertEqual(server.get_crm_records("opportunities")[0]["stage"], "Discovery")
        self.assertFalse(server.get_crm_records("action_items"))
        self.assertEqual(
            [r["approval_status"] for r in server.get_crm_records("staged_updates")],
            ["REJECTED", "REJECTED"],
        )

    def test_explicit_once_only_approval(self):
        s = self.stage()
        with self.assertRaises(ValueError):
            self.runner.decide(s, 1)
        self.runner.decide(s, True)
        self.assertFalse(s.hitl_approved_email)
        with self.assertRaises(ValueError):
            self.runner.decide(s, True)
        again = self.stage()
        self.assertFalse(again.staged_ids)
        self.assertEqual(len(server.get_crm_records("action_items")), 1)

    def test_changed_source_blocks_approval(self):
        s = self.stage()
        s.emails[-1].body = "Correction. Here are the security documents."
        with self.assertRaises(ValueError):
            self.runner.decide(s, True)
        self.assertFalse(server.get_crm_records("action_items"))

    def test_atomic_rollback_when_last_proposal_changes(self):
        s = self.stage()
        conn = database.connect()
        try:
            with conn:
                conn.execute(
                    "UPDATE staged_updates SET update_payload=? WHERE id=?",
                    (json.dumps({"description": "different task"}), s.staged_ids[-1]),
                )
        finally:
            conn.close()
        with self.assertRaises(ValueError):
            self.runner.decide(s, True)
        self.assertEqual(server.get_crm_records("opportunities")[0]["stage"], "Discovery")
        self.assertTrue(
            all(r["approval_status"] == "PENDING" for r in server.get_crm_records("staged_updates"))
        )

    def test_cli_defer_does_not_select_a_profile(self):
        result = subprocess.run(
            [sys.executable, "run.py", "--preview"],
            cwd=ROOT,
            text=True,
            input="\n",
            capture_output=True,
            check=True,
        )
        self.assertIn("Deferred", result.stdout)
        self.assertFalse(list(self.directory.iterdir()))

    def test_cli_crm_approval_cannot_save_reviewed_email(self):
        subprocess.run(
            [sys.executable, "run.py"],
            cwd=ROOT,
            text=True,
            input="2\nAPPROVE\n\n",
            capture_output=True,
            check=True,
        )
        self.assertEqual(len(server.get_crm_records("action_items")), 1)
        self.assertFalse((self.directory / "reviewed_email.txt").exists())
        self.assertTrue((self.directory / "email_draft_human.txt").exists())
