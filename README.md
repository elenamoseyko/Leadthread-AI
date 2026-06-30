# LeadThread AI

A local, security-first multi-agent system built on the Google Agent Development Kit (ADK) 2.0 workflow concepts to process synthetic client interactions, audit action items, reconcile commitments, and draft personalized follow-ups.

---

## 1. Short Description
LeadThread AI orchestrates a pipeline of five specialized agents to ingest synthetic sales interaction data, map identities across platforms, detect verbal buyer/seller commitments, audit missed commitments, and draft human-reviewed follow-up communications.

## 2. Problem Statement
In enterprise sales, deals frequently stall due to missed commitments made during live alignment calls (e.g., promising to send security compliance documents, whitepapers, or custom pricing tiers). Checking follow-up logs manually is error-prone, and resolving speaker identities across Zoom meetings and CRM records is difficult. Automatic workflows risk writing bad data to CRMs or sending emails directly to customers without human overview, presenting a clear compliance and reputation threat.

## 3. Demo Scenario
Our core demo scenario simulates the following journey:
1. **Inbound inquiry**: Aria Sterling from Aether Dynamics inquires about LeadThread enterprise solutions (`msg_001`).
2. **Scheduling**: The seller, James Mercer, schedules a call (`msg_002`).
3. **Zoom Alignment Meeting**: Aria Sterling and a colleague named David join a technical alignment call (`zoom_101`). During the meeting:
   - The seller (James) commits to send a pricing sheet and a security compliance documentation pack (`stmt_004`).
   - The buyer (Aria) commits to review these items next week (`stmt_005`).
4. **Fulfillment check**: 
   - The seller sends the pricing sheet (`msg_005`).
   - The seller sends a later check-in follow-up (`msg_006`) but forgets to include the security pack.
5. **Detection**: LeadThread AI detects that the security documentation commitment is `MISSED`, halts due to David's ambiguous identity (two David Chen profiles exist at Aether Dynamics), prompts human verification, stages CRM task updates, and drafts a recovery email.

---

## 4. Architecture Overview

```mermaid
flowchart TD
    Start([Start]) --> Ingest[Step: Ingest Data]
    Ingest --> LeadDisc[Step: Lead Discovery]
    LeadDisc --> IdRes[Step: Identity Resolution]
    IdRes --> CheckConflict{Transition: Conflicts?}
    
    CheckConflict -- Yes --> HITL_Id[Step: HITL Identity Match]
    HITL_Id --> |Resume / Resolved| IdRes
    
    CheckConflict -- No --> MeetIntel[Step: Meeting Intelligence]
    MeetIntel --> CRMReconcile[Step: CRM Reconciliation]
    CRMReconcile --> StrategyDraft[Step: Strategy & Email Draft]
    StrategyDraft --> ValidateCit[Step: Validate Citations]
    
    ValidateCit --> CheckValidation{Transition: Valid?}
    CheckValidation -- Yes --> HITL_Final[Step: HITL Final Approval]
    CheckValidation -- No --> StrategyDraft
    
    HITL_Final --> CheckApproval{Transition: Approved?}
    CheckApproval -- Yes --> CommitState[Step: Commit & Persist]
    CheckApproval -- No/Revise --> StrategyDraft
    
    CommitState --> End([End])
```

The system uses a graph-like workflow composition in which specialized agent nodes perform tasks over a shared state. Human-in-the-Loop (HITL) checkpoints are embedded natively to pause and resume workflow executions.

## 5. Agent Roles
1. **Lead Discovery Agent**: Extracts lead records and contexts from raw inbound communication histories.
2. **Identity Resolution Agent**: Reconciles speaker names and profiles across Zoom displays and professional profile databases, identifying ambiguities.
3. **Meeting Intelligence Agent**: Extracts challenges, objections, and commitments from Zoom meeting transcripts.
4. **CRM and Action Item Agent**: Cross-checks commitment fulfillments against email histories and stages CRM task modifications.
5. **Strategy Agent**: Formulates follow-up next steps and drafts the recovery email body.

## 6. Data Sources
*   **Emails Inbox**: Synthetic JSON file (`data/emails_inbox.json`) simulating incoming and outgoing messages.
*   **Zoom Transcripts**: Synthetic JSON file (`data/zoom_meetings.json`) containing call timestamps and dialog entries.
*   **Professional Profiles**: Synthetic JSON file (`data/professional_profiles.json`) representing local records.
*   **CRM Database**: Local SQLite database (`data/leadthread.db`) containing accounts, contacts, opportunities, interactions, and tasks.

## 7. MCP/Local Tool Layer
Separation of concerns is maintained via local Model Context Protocol (MCP) helper functions in `mcp_server/server.py`:
*   `read_emails()`, `read_zoom_meetings()`, `read_professional_profiles()`: Read-only access to synthetic JSON files.
*   `get_crm_records(table_name, filters)`: Read-only SQL queries to the local SQLite database.
*   `stage_crm_updates(updates)`: Safely writes proposed changes *only* to the `staged_updates` table (acting as a write buffer).
*   `commit_crm_updates(ids, approved=True)`: Actually updates CRM tables *only* after human authorization is verified (`approved=True`).
*   `save_email_draft(payload)`: Saves output follow-up messages locally to `/output/email_draft_human.txt`.

## 8. Human-in-the-Loop Safety Design
*   **Ambiguity Isolation**: If name matching returns multiple candidates (e.g. multiple "David Chen" profiles at the target account in security roles), the workflow halts and prompts for a human resolution.
*   **Write Buffering**: Agents cannot directly modify the CRM tables. All database writes are staged in `staged_updates` and require explicit programmatic validation.
*   **No Auto-Send**: The system does not connect to external SMTP servers. Draft follow-up emails are saved to local files for human editing and sending.

## 9. Evidence/Audit Design
Decisions and outputs are verifiable. A deterministic post-validation node verifies that all proposed staged updates or strategies are explicitly linked to direct sources (citing either a specific message ID like `msg_001` or a transcript statement ID like `stmt_004`). The final report outputs a complete sequence of cited evidence.

---

## 10. How to Run

### Prerequisite: Python Environment
The project runs strictly on the **Python standard library** with no external package requirements (no `pip install` required).

### 10.1. Initialize the SQLite CRM Database
Create tables and seed the database with initial records:
```powershell
python data/init_db.py
```

### 10.2. Run the Workflow Integration Demo
Run the CLI demo showing the initial run, the HITL pause, the simulated human resolution, and the execution to completion:
```powershell
python run.py
```

### 10.3. Run Automated Unit & Integration Tests
Execute all validation suites:
```powershell
python -m unittest discover tests
```

---

## 11. Expected Demo Output Summary
When you run `python run.py`, the CLI will output:
1. **Phase 1 (Initial run)**:
   - Identifies lead `Aria Sterling` from `msg_001`.
   - Resolves Aria to profile `prof_ariasterling`.
   - Prints a warning and halts because participant `David` matches both `prof_davidchen_aether` and `prof_davidchen_aether_spec`.
2. **Phase 2 (Simulated HITL resume)**:
   - Resolves `David` to `prof_davidchen_aether`.
   - Reconciles pricing details as `COMPLETED` (via `msg_005`).
   - Reconciles security compliance pack as `MISSED` (omitted in `msg_005` and `msg_006`).
   - Recommends the follow-up strategy.
   - Shows staged CRM writes to `staged_updates`.
   - Saves the draft follow-up to `output/email_draft_human.txt`.
   - Outputs cited evidence: `msg_001`, `msg_005`, `msg_006`, `stmt_004`, `stmt_005`.

---

## 12. Security Limitations
*   **Synthetic Data Only**: All databases, profiles, and inboxes are strictly local mock structures.
*   **No live integrations**: No connection to real Gmail, Zoom, or LinkedIn services.
*   **No Auto-Send API**: Zero code paths exist to automatically send emails.
*   **Local Only**: No web-facing interfaces or cloud dependencies.

## 13. Future Improvements
*   Implement real-time terminal input prompt loops in `run.py` to allow live CLI selection of ambiguous identities.
*   Extend the citation validator to programmatically parse PDF security documentation attachments to check if the file format matches requirements.
*   Integrate a local web interface using Python's built-in `http.server` to allow visual review of the staged CRM database updates.
