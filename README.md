# LeadThread AI

A safety-first multi-agent workflow prototype demonstrating how to safely audit post-call sales commitments, stage database updates, and draft follow-up communications without risk of automated action.

---

## 1. Short Description
LeadThread AI is a local multi-agent system prototype built on **ADK-style workflow concepts** that ingests sales interactions, maps professional profiles, resolves names, checks commitments, stages CRM modifications, and drafts follow-up messages for human verification.

---

## 2. Track
*   **Track:** Agents for Business
*   **Business Impact:** In modern sales environments, account executives (AEs) and sales representatives handle high volumes of customer meetings. Busy schedules lead to forgotten follow-up commitments (e.g., sending security documentation, custom references, or pricing sheets). These missed commitments result in stalled deals, pipeline risk, and lost revenue. LeadThread AI automates the tedious audit work of tracking these commitments while employing strict sandboxing and approval checks to eliminate the operational and compliance risks of autonomous AI agents.

---

## 3. Problem Statement
*   **Missed Commitments:** Sales teams regularly miss promised follow-up actions after customer calls.
*   **Error-Prone Auditing:** Manually checking communication history across emails, meeting notes, and CRM records to verify compliance is slow and inaccurate.
*   **Autonomous Liability:** Directly deploying autonomous AI agents with write access to live CRMs or external messaging APIs introduces significant risks, including incorrect database mutations and unauthorized customer email communications.

---

## 4. Solution
*   **Workflow Prototype:** LeadThread AI implements a safety-first multi-agent workflow to scan interactions and identify missed sales commitments.
*   **Local Sandboxing:** The system relies on **synthetic emails**, **Zoom-style meeting notes**, **mock professional profiles**, and a **local SQLite CRM**.
*   **Human Governance:** The workflow restricts all operations. Instead of mutating live tables directly, it stages CRM updates in a buffer table and drafts evidence-backed recovery messages to local text files for manual human review and sending.

---

## 5. Demo Scenario
The system demonstrates this solution through a pre-configured workflow journey:
1.  **Inbound Inquiry:** Aria Sterling sends an email inquiring about an enterprise sales solution (`msg_001`).
2.  **Zoom-style Meeting:** Aria and a colleague named "David" join a technical alignment call (`zoom_101`). During this meeting:
    *   The seller (James Mercer) verbally promises to send a pricing sheet and a security compliance documentation pack (`stmt_004`).
    *   The buyer (Aria) commits to review these documents next week (`stmt_005`).
3.  **Fulfillment Check:** The seller sends the pricing sheet (`msg_005`) and a follow-up email (`msg_006`) but forgets to include the security compliance pack.
4.  **Ambiguity Identification:** When processing the Zoom transcript, the workflow identifies "David" but finds two matching David Chen profiles at Aether Dynamics.
5.  **Human-in-the-Loop (HITL) Checkpoint:** Rather than guessing, the system halts execution. Once the user resolves the identity of David, the workflow resumes.
6.  **Reconciliation & Staging:** The system marks the pricing commitment as `COMPLETED` and the security pack commitment as `MISSED`. It stages CRM task updates and generates a local recovery draft.

---

## 6. Architecture Overview

### Workflow Flowchart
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

### The Five-Agent Team
*   **Lead Discovery Agent:** Scans raw inbox histories to extract lead accounts, contacts, and context.
*   **Identity Resolution Agent:** Cross-references meeting participant names with profile databases to identify and resolve ambiguities.
*   **Meeting Intelligence Agent:** Parses meeting dialogue to identify specific buyer and seller commitments.
*   **CRM and Action Item Agent:** Compares extracted commitments against email histories to audit fulfillment status.
*   **Strategy Agent:** Computes the next best action and writes a localized follow-up draft.

---

## 7. Course Concepts Demonstrated
*   **Multi-Agent Workflow:** Decomposes complex auditing responsibilities across five distinct agent roles sharing a common execution state.
*   **ADK-Style Workflow Orchestration:** Uses step-based graph execution with conditional transitions, pauses, and HITL resume triggers.
*   **MCP-Style Local Tool Boundary:** Uses a strict Model Context Protocol helper module to abstract and gate file reads/writes and CRM queries.
*   **Agent Skills:** Encapsulates modular decision patterns (e.g., name similarity checks, commitment extraction, email matching) in clean, testable files.
*   **Human-in-the-Loop Approval:** Pauses workflow execution natively when identity confidence falls below 90%, prompting for manual resolution.
*   **Security Features:** Zero external network dependency, synthetic data-only sandboxing, and no external email client connections.
*   **Evidence Grounding:** Programmatic validation ensures that every staged CRM task or strategy recommendation is grounded in and cited back to a specific synthetic message ID (`msg_XXX`) or transcript statement ID (`stmt_XXX`).
*   **Local Evaluation Tests:** Complete offline regression testing verifying system performance without cloud costs.
*   **Antigravity-Assisted Development:** I built and iterated on this project in Antigravity, using its agent workflow to scaffold files, validate tests, and review changes step by step.

---

## 8. Data Sources
The prototype uses strictly local, synthetic data files located in the `data/` directory:
- **Synthetic Emails:** [`data/emails_inbox.json`](data/emails_inbox.json) - Mock email exchanges.
- **Zoom-style Meeting Notes:** [`data/zoom_meetings.json`](data/zoom_meetings.json) - Mock dialogue transcripts.
- **Mock Professional Profiles:** [`data/professional_profiles.json`](data/professional_profiles.json) - Mock company personnel directories.
- **Local SQLite CRM:** [`data/leadthread.db`](data/leadthread.db) - Local database tracking accounts, contacts, and opportunities.

---

## 9. MCP-Style Local Tool Layer
The Model Context Protocol gatekeeper module [`mcp_server/server.py`](mcp_server/server.py) isolates application data access:
*   `read_emails()`: Reads raw synthetic email JSON datasets.
*   `read_zoom_meetings()`: Reads raw Zoom-style meeting note JSON datasets.
*   `read_professional_profiles()`: Reads mock professional profile JSON datasets.
*   `get_crm_records(table_name, filters)`: Submits read-only SQL queries to the local SQLite database.
*   `stage_crm_updates(updates)`: Writes proposed CRM changes *only* to a staging write-buffer table (`staged_updates`).
*   `commit_crm_updates(ids, approved)`: Commits staged rows to main tables *only* after human verification is confirmed.
*   `save_email_draft(payload)`: Writes the follow-up text file safely to the local filesystem.

---

## 10. Security and Safety Design
*   **Synthetic Data Only:** The system runs completely offline. It does not use real-world user credentials, API keys, or cloud endpoints.
*   **No Live Integrations:** The prototype contains no connection capability to live Gmail, Zoom, LinkedIn, Salesforce, HubSpot, or real external CRMs.
*   **No Auto-Send:** Zero capability to send emails. Drafts are written strictly to local files.
*   **Staged CRM Writes:** Agents are physically barred from mutating the CRM. They write to the `staged_updates` table, which acts as a read-only buffer table for live application processes.
*   **HITL Verification:** Critical decision-points (like name ambiguities) and outbound actions require human review.
*   **Auditable Citations:** Outputs are validated programmatically to ensure every recommendation links directly to verified source IDs.

---

## 11. Setup and Run Instructions

### Prerequisites
*   Python 3.8+ (standard library only; no external package installations or `pip install` required).

### Steps
1.  **Initialize the local SQLite CRM:**
    ```powershell
    python data/init_db.py
    ```
2.  **Run the Workflow Integration Demo:**
    ```powershell
    python run.py
    ```
3.  **Run Automated Verification Tests:**
    ```powershell
    python -m unittest discover tests
    ```

---

## 12. Expected Demo Output
When running `python run.py`, the console should output:
*   **Detected Lead:** Aria Sterling (Company: Aether Dynamics, Source: `msg_001`).
*   **Ambiguous David Identity:** A warning that name "David" matches two candidate profile IDs.
*   **HITL Pause:** Notice that workflow execution is paused awaiting human resolution.
*   **Simulated Approval:** Resolving David to `prof_davidchen_aether` and resuming.
*   **Reconciled Actions:**
    *   Pricing details marked `COMPLETED` (evidence: `msg_005`).
    *   Security compliance documentation marked `MISSED` (evidence: omitted in `msg_005` and `msg_006`).
*   **Staged CRM Updates:** Details of task updates staged to `staged_updates` table.
*   **Draft Email Path:** Generated text saved to `output/email_draft_human.txt`.
*   **Evidence Grounding:** Citation of verified source IDs: `msg_001`, `msg_005`, `msg_006`, `stmt_004`, `stmt_005`.

---

## 13. Screenshots / Media

### System Architecture
![System Architecture](ARCHITECTURE.png)

### Antigravity Build Workspace
![Antigravity Build Workspace](Antigravity%20Requirements.png)

### MCP-Style Local Tool Boundary
![MCP-Style Local Tool Boundary](MCP%20Server.png)

### Agent Skills Logic
![Agent Skills Logic](Skills.png)

### CLI Demo Output
![CLI Demo Output](output_identities.png)

### Test Suite Verification
![Test Suite Verification](output_idiscovertests.png)

---

## 14. Future Improvements
*   **Interactive CLI Resume:** Replacing simulated resumes with real-time terminal prompt dropdowns for selecting profiles.
*   **Staged Review Dashboard:** A simple local python dashboard using `http.server` to visually review and approve staged database changes.
*   **Attachment Verification:** Extending the citation validator to check for file attachments in emails to verify document size and headers.
*   **Optional CRM Connector Deployment:** Adding optional plugins to securely deploy changes directly to staging sandboxes of live CRMs when explicitly authorized.
