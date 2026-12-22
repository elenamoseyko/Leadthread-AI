import json
import os
import tempfile
import unittest
from unittest.mock import patch

from agents.state import SharedState
from agents.workflow import WorkflowRunner
from data.init_db import init_database
from mcp_server import server


class TestWorkflowIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sandbox = tempfile.TemporaryDirectory()
        cls.addClassCleanup(sandbox.cleanup)
        environment = patch.dict(os.environ, {"LEADTHREAD_HOME": sandbox.name})
        environment.start()
        cls.addClassCleanup(environment.stop)
        cls.db_path = os.path.join(sandbox.name, "leadthread.db")
        cls.workflow_path = os.path.join(base_dir, "agents", "workflow.py")

    def setUp(self):
        # Reset SQLite CRM database to seed state
        init_database(self.db_path, reset=True)

    def test_workflow_execution(self):
        """Test full workflow lifecycle including HITL pause, approval, reconciliation, staging updates, and email draft creation."""
        runner = WorkflowRunner()
        state = SharedState()

        # 1. First run: should execute lead discover and identity matching, then pause due to David Chen ambiguity
        state = runner.run(state)

        self.assertEqual(len(state.leads), 1)
        self.assertEqual(state.leads[0].name, "Aria Sterling")

        # Aria resolved, David is ambiguous
        self.assertEqual(len(state.identity_mappings), 1)
        self.assertEqual(state.identity_mappings[0].name, "Aria Sterling")
        self.assertEqual(len(state.uncertain_mappings), 1)
        self.assertEqual(state.uncertain_mappings[0]["zoom_display_name"], "David")

        # Verify PAUSED_HITL event in audit trail
        paused_events = [e for e in state.audit_trail if e.get("status") == "PAUSED_HITL"]
        self.assertEqual(len(paused_events), 1)
        self.assertIn("ambiguous", paused_events[0]["message"])

        # Verify database opportunities table is untouched
        opps = server.get_crm_records("opportunities", {"id": "opp_001"})
        self.assertEqual(opps[0]["stage"], "Discovery")

        # Verify staged_updates table is still empty
        staged_count = len(server.get_crm_records("staged_updates"))
        self.assertEqual(staged_count, 0)

        # 2. Simulate human approval input
        state.hitl_approved_identities["David"] = "prof_davidchen_aether"

        # 3. Second run: continue execution to completion
        state = runner.run(state)

        # Verify David is resolved and removed from ambiguous buffer
        self.assertEqual(len(state.uncertain_mappings), 0)
        david_mapping = next(
            (m for m in state.identity_mappings if m.zoom_display_names == ["David"]), None
        )
        self.assertIsNotNone(david_mapping)
        self.assertEqual(david_mapping.professional_profile_id, "prof_davidchen_aether")

        # Verify action item status: pricing is completed, security is missed
        pricing_item = next((a for a in state.action_items if "pricing" in a.description.lower()), None)
        self.assertIsNotNone(pricing_item)
        self.assertEqual(pricing_item.status, "COMPLETED")

        security_item = next(
            (
                a
                for a in state.action_items
                if "security" in a.description.lower() and a.assigned_to == "seller"
            ),
            None,
        )
        self.assertIsNotNone(security_item)
        self.assertEqual(security_item.status, "MISSED")

        # Verify opportunities table in database is STILL 'Discovery' (direct writes are blocked)
        opps_after = server.get_crm_records("opportunities", {"id": "opp_001"})
        self.assertEqual(opps_after[0]["stage"], "Discovery")

        # Verify updates have been staged in staged_updates table
        staged_updates = server.get_crm_records("staged_updates")
        self.assertEqual(len(staged_updates), 2)
        opp_staged = next((u for u in staged_updates if u["table_name"] == "opportunities"), None)
        self.assertIsNotNone(opp_staged)
        payload = json.loads(opp_staged["update_payload"])
        self.assertEqual(payload["stage"], "Objection Handling")

        # Verify draft email path exists and content matches
        final_event = state.audit_trail[-1]
        self.assertEqual(final_event["status"], "COMPLETED")
        self.assertTrue(os.path.exists(final_event["draft_email_path"]))

        # Verify expected evidence source IDs are present in the final audit trail
        expected_evidence = {"msg_001", "msg_005", "msg_006", "stmt_004", "stmt_005"}
        actual_evidence = set(final_event["evidence_source_ids"])
        self.assertEqual(actual_evidence, expected_evidence)

    def test_no_email_sending(self):
        """Confirm that no standard networking or mailing libraries are imported or called in workflow.py."""
        with open(self.workflow_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertNotIn("smtplib", content)
        self.assertNotIn("requests", content)
        self.assertNotIn("urllib", content)
        self.assertNotIn("sendmail", content)


if __name__ == "__main__":
    unittest.main()
