# Submission Notes: LeadThread AI

## 1. Track
**Agents for Business**

## 2. What the System Demonstrates
LeadThread AI demonstrates a safety-first sales intelligence pipeline. It parses unstructured records (synthetic email threads and Zoom meeting transcripts), references them against synthetic professional profile records, identifies potential lead accounts, resolves identities across systems, detects verbal promises, and cross-checks them against email histories to highlight forgotten actions.

Specifically, it handles:
*   Extracting seller/buyer commitments and needs.
*   Identifying name ambiguity (multiple matching security engineers named "David Chen") and pausing execution.
*   Staging updates in a write buffer inside a SQLite database rather than directly overwriting opportunity records.
*   Generating local follow-up drafts for human approval instead of sending emails automatically.

## 3. Course Concepts Used
*   **Multi-Agent Workflow**: Divides responsibilities among five distinct agent roles (Discovery, Identity, Meeting, CRM/Action, Strategy) coordinating over a shared state.
*   **ADK-style Workflow Orchestration**: Implements step-based graph execution in `agents/workflow.py`, modeling conditional transitions and paused HITL states.
*   **MCP-style Local Tool Boundary**: The server module (`mcp_server/server.py`) acts as the gatekeeper, blocking direct database access and isolating file reading/writing operations.
*   **Human-in-the-Loop (HITL) Approval**: Native pause checkpoint when match confidence drops below 0.90, allowing human choice inputs to resolve ambiguities before proceeding.
*   **Evidence-Grounded Outputs**: Programmatic validation of citations, ensuring every strategic decision is linked to specific email IDs (`msg_*`) or transcript statement IDs (`stmt_*`).
*   **Safety Constraints**: Strict synthetic-only sandboxing with zero network or external API imports.
*   **Local Evaluation Tests**: Offline unit and integration regression tests verifying skill sets, database seeds, and workflow completions.

## 4. Why This Matters for Business Teams
Account executives (AEs) and sales representatives are constantly overloaded, resulting in missed deal commitments that hurt buyer trust. However, deploying agents with direct write access to CRMs or automatic email sending keys is a major liability. LeadThread AI solves this by introducing a **staged workflow with double verification checkpoints**—staged database updates and draft-only outbound messages—giving human users final governance while automating the audit work.

## 5. What Reviewers Should Run First
First, initialize the SQLite seed database:
```powershell
python data/init_db.py
```

Then, run the workflow CLI demo:
```powershell
python run.py
```

Finally, execute the test suites to verify that all safety and logical requirements are passing:
```powershell
python -m unittest discover tests
```

## 6. Known Limitations
*   **Non-interactive Resume**: In `run.py`, the HITL step is simulated programmatically by providing the approved mapping in code rather than prompting for command-line console input.
*   **Simplified Matching**: The matching skill uses string matching heuristics instead of vector embedding searches to remain standard-library-only.
*   **No Live Integrations**: Designed exclusively for synthetic inputs to comply with course security guardrails.

## 7. Next Planned Steps
1.  **Dynamic CLI Prompts**: Replace the simulated approval in `run.py` with an interactive menu listing conflicting profile descriptions for live console selection.
2.  **Vector Embeddings**: Incorporate a local sqlite vector extension or a simple standard library TF-IDF vector match to improve name similarity resolution.
3.  **Local Dashboard**: Add a small, read-only Python HTTP server to render a dashboard displaying active opportunity stages, action item check-off tables, and follow-up copy.
