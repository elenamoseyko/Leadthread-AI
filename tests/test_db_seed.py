import unittest
import sqlite3
import os
from data.init_db import init_database

class TestDatabaseSeed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Locate database path
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.db_path = os.path.join(base_dir, 'data', 'leadthread.db')
        
        # Initialize/reset database to seed state
        init_database(cls.db_path)
            
        cls.conn = sqlite3.connect(cls.db_path)
        cls.cursor = cls.conn.cursor()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_tables_exist(self):
        """1. Verify that all required tables exist in the database."""
        required_tables = {
            'accounts', 'contacts', 'opportunities', 
            'interactions', 'action_items', 'staged_updates'
        }
        self.cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        existing_tables = {row[0] for row in self.cursor.fetchall()}
        for table in required_tables:
            self.assertIn(table, existing_tables, f"Table '{table}' is missing!")

    def test_aether_dynamics_account_exists(self):
        """2. Confirm Aether Dynamics account exists."""
        self.cursor.execute("SELECT id, name, domain FROM accounts WHERE id='acc_001';")
        row = self.cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[1], 'Aether Dynamics')
        self.assertEqual(row[2], 'aetherdynamics.com')

    def test_aria_sterling_contact_exists(self):
        """3. Confirm Aria Sterling contact exists."""
        self.cursor.execute("SELECT name, email, account_id FROM contacts WHERE id='con_001';")
        row = self.cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 'Aria Sterling')
        self.assertEqual(row[1], 'aria.sterling@aetherdynamics.com')
        self.assertEqual(row[2], 'acc_001')

    def test_opportunity_in_discovery(self):
        """4. Confirm opportunity exists and starts in Discovery stage."""
        self.cursor.execute("SELECT name, stage FROM opportunities WHERE account_id='acc_001';")
        row = self.cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertIn('Aether Dynamics', row[0])
        self.assertEqual(row[1], 'Discovery')

    def test_interactions_reference_valid_source_ids(self):
        """5. Confirm interactions reference valid source IDs."""
        self.cursor.execute("SELECT raw_data_ref FROM interactions;")
        refs = {row[0] for row in self.cursor.fetchall()}
        expected_refs = {'msg_001', 'msg_002', 'msg_005', 'msg_006', 'zoom_101'}
        self.assertEqual(refs, expected_refs, f"Interactions do not match expected raw_data_ref: {refs}")

    def test_staged_updates_empty(self):
        """6. Confirm staged_updates is empty at initialization."""
        self.cursor.execute("SELECT COUNT(*) FROM staged_updates;")
        count = self.cursor.fetchone()[0]
        self.assertEqual(count, 0, "staged_updates table should start empty!")

    def test_no_completed_security_doc_task(self):
        """7. Confirm no security documentation task is pre-marked completed."""
        self.cursor.execute("""
            SELECT status FROM action_items 
            WHERE description LIKE '%security%' AND assigned_to='seller';
        """)
        statuses = [row[0] for row in self.cursor.fetchall()]
        self.assertTrue(len(statuses) > 0, "Security documentation task for seller was not found.")
        for status in statuses:
            self.assertNotEqual(status, 'COMPLETED', "Security documentation task must not be pre-marked completed.")

if __name__ == '__main__':
    unittest.main()
