import os
import sqlite3

def init_database(db_path):
    # Ensure directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        
    # Remove existing db if any to clean start
    if os.path.exists(db_path):
        os.remove(db_path)
        
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Create tables
    cursor.execute("""
    CREATE TABLE accounts (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        domain TEXT NOT NULL UNIQUE
    );
    """)
    
    cursor.execute("""
    CREATE TABLE contacts (
        id TEXT PRIMARY KEY,
        account_id TEXT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        professional_profile_id TEXT UNIQUE,
        zoom_alias TEXT,
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE opportunities (
        id TEXT PRIMARY KEY,
        account_id TEXT,
        name TEXT NOT NULL,
        stage TEXT NOT NULL,
        amount REAL,
        last_activity_date TEXT,
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE interactions (
        id TEXT PRIMARY KEY,
        contact_id TEXT,
        type TEXT NOT NULL CHECK(type IN ('email', 'zoom')),
        timestamp TEXT NOT NULL,
        raw_data_ref TEXT NOT NULL,
        content_summary TEXT,
        FOREIGN KEY (contact_id) REFERENCES contacts(id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE action_items (
        id TEXT PRIMARY KEY,
        description TEXT NOT NULL,
        assigned_to TEXT NOT NULL CHECK(assigned_to IN ('seller', 'buyer')),
        due_date TEXT,
        source TEXT NOT NULL CHECK(source IN ('zoom', 'email')),
        evidence TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('PENDING', 'COMPLETED', 'MISSED')),
        contact_id TEXT,
        FOREIGN KEY (contact_id) REFERENCES contacts(id)
    );
    """)
    
    cursor.execute("""
    CREATE TABLE staged_updates (
        id TEXT PRIMARY KEY,
        table_name TEXT NOT NULL,
        record_id TEXT,
        update_payload TEXT NOT NULL,
        approval_status TEXT NOT NULL DEFAULT 'PENDING' CHECK(approval_status IN ('PENDING', 'APPROVED', 'REJECTED')),
        created_at TEXT NOT NULL,
        approved_at TEXT
    );
    """)
    
    # Seed Accounts
    cursor.execute("INSERT INTO accounts VALUES ('acc_001', 'Aether Dynamics', 'aetherdynamics.com')")
    
    # Seed Contacts
    cursor.execute("INSERT INTO contacts VALUES ('con_001', 'acc_001', 'Aria Sterling', 'aria.sterling@aetherdynamics.com', 'prof_ariasterling', 'Aria Sterling')")
    
    # Seed Opportunities
    cursor.execute("INSERT INTO opportunities VALUES ('opp_001', 'acc_001', 'Aether Dynamics enterprise evaluation', 'Discovery', 50000.0, '2026-06-29')")
    
    # Seed Interactions
    interactions = [
        ('int_001', 'con_001', 'email', '2026-06-25T10:00:00Z', 'msg_001', 'Inquiry: Enterprise Solutions for Aether Dynamics'),
        ('int_002', 'con_001', 'email', '2026-06-25T11:30:00Z', 'msg_002', 'Re: Inquiry: Enterprise Solutions for Aether Dynamics'),
        ('int_003', 'con_001', 'zoom', '2026-06-26T15:00:00Z', 'zoom_101', 'Initial technical and commercial alignment meeting with Aether Dynamics.'),
        ('int_004', 'con_001', 'email', '2026-06-26T18:00:00Z', 'msg_005', 'LeadThread Enterprise Pricing Sheet - Aether Dynamics'),
        ('int_005', 'con_001', 'email', '2026-06-29T18:00:00Z', 'msg_006', 'Following up: LeadThread Enterprise Pricing - Aether Dynamics')
    ]
    cursor.executemany("INSERT INTO interactions VALUES (?, ?, ?, ?, ?, ?)", interactions)
    
    # Seed Action Items
    action_items = [
        ('act_001', 'Send enterprise pricing details', 'seller', '2026-06-26', 'zoom', 'stmt_004', 'COMPLETED', 'con_001'),
        ('act_002', 'Send full security documentation pack', 'seller', '2026-06-26', 'zoom', 'stmt_004', 'MISSED', 'con_001'),
        ('act_003', 'Review pricing sheet and security documentation', 'buyer', '2026-07-03', 'zoom', 'stmt_005', 'PENDING', 'con_001')
    ]
    cursor.executemany("INSERT INTO action_items VALUES (?, ?, ?, ?, ?, ?, ?, ?)", action_items)
    
    # staged_updates starts empty, so no inserts
    
    conn.commit()
    conn.close()
    print(f"Database initialized and seeded successfully at: {db_path}")

if __name__ == '__main__':
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, 'leadthread.db')
    init_database(db_path)
