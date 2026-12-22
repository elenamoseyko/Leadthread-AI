import json
import os
import tempfile
import unittest
from unittest.mock import patch

from data.init_db import init_database
from mcp_server import server


class TestMcpServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sandbox = tempfile.TemporaryDirectory()
        cls.addClassCleanup(sandbox.cleanup)
        environment = patch.dict(os.environ, {"LEADTHREAD_HOME": sandbox.name})
        environment.start()
        cls.addClassCleanup(environment.stop)
        cls.db_path = os.path.join(sandbox.name, "leadthread.db")
        cls.output_dir = sandbox.name
        cls.server_path = os.path.join(base_dir, "mcp_server", "server.py")
        cls.database_path = os.path.join(base_dir, "mcp_server", "database.py")

    def setUp(self):
        # Reset database to seed state before every test
        init_database(self.db_path, reset=True)

    def test_1_read_emails_returns_all(self):
        """Confirm read_emails returns msg_001 through msg_006."""
        emails = server.read_emails()
        self.assertEqual(len(emails), 6)
        email_ids = {e["id"] for e in emails}
        expected_ids = {f"msg_00{i}" for i in range(1, 7)}
        self.assertEqual(email_ids, expected_ids)

    def test_2_read_zoom_meetings_returns_details(self):
        """Confirm read_zoom_meetings returns zoom_101 and stmt_001 through stmt_005."""
        meetings = server.read_zoom_meetings()
        self.assertEqual(len(meetings), 1)
        meeting = meetings[0]
        self.assertEqual(meeting["id"], "zoom_101")
        stmt_ids = {s["id"] for s in meeting["transcript"]}
        expected_stmt_ids = {f"stmt_00{i}" for i in range(1, 6)}
        self.assertEqual(stmt_ids, expected_stmt_ids)

    def test_3_read_professional_profiles_returns_three(self):
        """Confirm read_professional_profiles returns the three profile IDs."""
        profiles = server.read_professional_profiles()
        self.assertEqual(len(profiles), 3)
        profile_ids = {p["id"] for p in profiles}
        expected_ids = {"prof_ariasterling", "prof_davidchen_aether", "prof_davidchen_aether_spec"}
        self.assertEqual(profile_ids, expected_ids)

    def test_4_get_crm_records_reads_tables(self):
        """Confirm get_crm_records can read accounts, contacts, opportunities, and interactions."""
        # Accounts
        accounts = server.get_crm_records("accounts")
        self.assertTrue(len(accounts) > 0)
        self.assertEqual(accounts[0]["id"], "acc_001")
        self.assertEqual(accounts[0]["name"], "Aether Dynamics")

        # Contacts
        contacts = server.get_crm_records("contacts")
        self.assertTrue(len(contacts) > 0)
        self.assertEqual(contacts[0]["name"], "Aria Sterling")

        # Opportunities
        opps = server.get_crm_records("opportunities")
        self.assertTrue(len(opps) > 0)
        self.assertEqual(opps[0]["stage"], "Discovery")

        # Interactions
        interactions = server.get_crm_records("interactions")
        self.assertEqual(len(interactions), 5)
        raw_refs = {i["raw_data_ref"] for i in interactions}
        expected_refs = {"msg_001", "msg_002", "msg_005", "msg_006", "zoom_101"}
        self.assertEqual(raw_refs, expected_refs)

    def test_5_stage_crm_updates_writes_only_to_staged_updates(self):
        """Confirm stage_crm_updates writes only to staged_updates and leaves main table untouched."""
        # Current opportunity
        opp_before = server.get_crm_records("opportunities", {"id": "opp_001"})[0]
        self.assertEqual(opp_before["stage"], "Discovery")

        updates = [
            {
                "table_name": "opportunities",
                "record_id": "opp_001",
                "update_payload": {"stage": "Objection Handling"},
            }
        ]

        staged_ids = server.stage_crm_updates(updates)
        self.assertEqual(len(staged_ids), 1)
        self.assertTrue(staged_ids[0].startswith("stg_"))

        # Verify opportunity table is untouched
        opp_after = server.get_crm_records("opportunities", {"id": "opp_001"})[0]
        self.assertEqual(opp_after["stage"], "Discovery")

        # Verify staged_updates contains the record
        staged_records = server.get_crm_records("staged_updates", {"id": staged_ids[0]})
        self.assertEqual(len(staged_records), 1)
        self.assertEqual(staged_records[0]["table_name"], "opportunities")
        self.assertEqual(staged_records[0]["approval_status"], "PENDING")
        payload = json.loads(staged_records[0]["update_payload"])
        self.assertEqual(payload["stage"], "Objection Handling")

    def test_6_commit_crm_updates_refuses_when_not_approved(self):
        """Confirm commit_crm_updates refuses when approved=False."""
        updates = [
            {
                "table_name": "opportunities",
                "record_id": "opp_001",
                "update_payload": {"stage": "Objection Handling"},
            }
        ]
        staged_ids = server.stage_crm_updates(updates)

        with self.assertRaises(PermissionError):
            server.commit_crm_updates(staged_ids, approved=False)

        # Verify opportunity stage is still Discovery
        opp = server.get_crm_records("opportunities", {"id": "opp_001"})[0]
        self.assertEqual(opp["stage"], "Discovery")

    def test_7_commit_crm_updates_succeeds_when_approved(self):
        """Confirm commit_crm_updates succeeds only when approved=True."""
        updates = [
            {
                "table_name": "opportunities",
                "record_id": "opp_001",
                "update_payload": {"stage": "Objection Handling"},
            }
        ]
        staged_ids = server.stage_crm_updates(updates)

        success = server.commit_crm_updates(staged_ids, approved=True)
        self.assertTrue(success)

        # Verify opportunity stage is updated to Objection Handling
        opp = server.get_crm_records("opportunities", {"id": "opp_001"})[0]
        self.assertEqual(opp["stage"], "Objection Handling")

        # Verify staged_update status is updated to APPROVED
        staged_records = server.get_crm_records("staged_updates", {"id": staged_ids[0]})
        self.assertEqual(staged_records[0]["approval_status"], "APPROVED")
        self.assertIsNotNone(staged_records[0]["approved_at"])

    def test_8_save_email_draft_creates_file(self):
        """Confirm save_email_draft creates a local draft file."""
        draft_file = os.path.join(self.output_dir, "email_draft_human.txt")
        if os.path.exists(draft_file):
            os.remove(draft_file)

        payload = {
            "recipient": "aria.sterling@aetherdynamics.com",
            "subject": "Follow up regarding security",
            "body": "Hello Aria, here is the information.",
        }
        filepath = server.save_email_draft(payload)
        self.assertTrue(os.path.exists(filepath))
        self.assertEqual(filepath, draft_file)

        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertIn("To: aria.sterling@aetherdynamics.com", content)
        self.assertIn("Subject: Follow up regarding security", content)
        self.assertIn("Hello Aria, here is the information.", content)

    def test_9_no_email_sending_functions(self):
        """Confirm there is no function that sends email in server.py."""
        # Check that there are no functions defined containing typical mail sending names
        # (e.g. def send_email, def mail, etc.)
        for name in dir(server):
            func = getattr(server, name)
            if callable(func):
                func_name = func.__name__.lower()
                self.assertFalse(
                    "send" in func_name and "email" in func_name,
                    f"Found forbidden function name: {func.__name__}",
                )
                self.assertFalse(
                    "mail" in func_name and "send" in func_name,
                    f"Found forbidden function name: {func.__name__}",
                )

    def test_10_no_external_libraries_imported(self):
        """Confirm no tool imports external API or network libraries."""
        # Whitelist of allowed imports
        allowed_modules = {"os", "json", "uuid", "sqlite3", "datetime", "sys", "database"}

        for path in [self.server_path, self.database_path]:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            # Scan lines starting with import or from
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("import "):
                    parts = line.split()
                    module = parts[1].split(".")[0]
                    self.assertIn(
                        module, allowed_modules, f"Forbidden import found: '{line}' in {path}"
                    )
                elif line.startswith("from "):
                    parts = line.split()
                    module = parts[1].split(".")[0]
                    # allow importing database and datetime
                    if module == "":
                        # relative import (e.g. from . import database)
                        self.assertIn(
                            parts[3], allowed_modules, f"Forbidden import found: '{line}' in {path}"
                        )
                    else:
                        self.assertIn(
                            module, allowed_modules, f"Forbidden import found: '{line}' in {path}"
                        )


if __name__ == "__main__":
    unittest.main()
