# Architecture Proposal: LeadThread AI

This document outlines the technical design, agent orchestration, safety boundaries, database schemas, and evaluation framework for **LeadThread AI**—a local multi-agent system built on the Google Agent Development Kit (ADK) 2.0 graph workflow runtime.

---

## 1. Agent Responsibilities

The system divides responsibilities among five specialized, autonomous agents cooperating via a shared state.

```mermaid
graph TD
    Discovery[Lead Discovery Agent] --> |Identify potential leads| State((Shared State))
    Identity[Identity Resolution Agent] --> |Resolve identities & flag conflicts| State
    Meeting[Meeting Intelligence Agent] --> |Extract needs, objections, commitments| State
    CRM[CRM & Action Item Agent] --> |Identify missed commitments & draft tasks| State
    Strategy[Strategy Agent] --> |Recommend next best action & draft email| State
```

### 1.1. Lead Discovery Agent
*   **Role**: Scans unstructured inbound communications (emails) to find new commercial prospects.
*   **Responsibilities**:
    *   Parse the mock inbox data to extract names, companies, roles, and intents.
    *   Filter out irrelevant emails (e.g., spam, internal chat logs).
    *   Assess initial lead qualification based on company fit and intent indicators.
*   **Input**: Raw synthetic emails (JSON).
*   **Output**: Structured lists of potential new leads added to the shared state.

### 1.2. Identity Resolution Agent
*   **Role**: Maps human identities across disparate source platforms (Email, Zoom, synthetic professional profile records).
*   **Responsibilities**:
    *   Analyze contact attributes (name, email address, company name, job title, Zoom display name, synthetic professional profile ID).
    *   Reconcile differences in spelling, abbreviations, or nicknames (e.g., "Dave" vs. "David", `d.smith@company.com` vs. `david.smith@company.com`).
    *   Assess match confidence using similarity scoring and domain heuristics.
    *   **Security Constraint**: Must flag any matches with high ambiguity (e.g., multiple David Smiths, or mismatching company affiliations) for Human-in-the-Loop (HITL) confirmation.
*   **Input**: Extracted leads, raw Zoom meeting notes (JSON), synthetic professional profile records (JSON).
*   **Output**: Unified contact profile map (UUID $\rightarrow$ [Email, Zoom Name, Professional Profile ID]) and list of unresolved identity conflicts added to the shared state.

### 1.3. Meeting Intelligence Agent
*   **Role**: Extracts structured sales insights from synchronous communications.
*   **Responsibilities**:
    *   Scan Zoom meeting notes/transcripts to extract buyer needs, challenges, and objections.
    *   Detect explicit and implicit verbal commitments made by either the buyer (e.g., "I'll review the contract by Monday") or the seller (e.g., "I will send over our security compliance doc by end of day").
    *   Capture timelines and context associated with each commitment.
*   **Input**: Synthetic Zoom transcripts and meeting notes (JSON).
*   **Output**: Structured lists of needs, objections, and buyer/seller commitments added to the shared state.

### 1.4. CRM and Action Item Agent
*   **Role**: Reconciles verbal commitments against actual transaction logs to monitor sales execution and draft CRM updates.
*   **Responsibilities**:
    *   Cross-reference seller commitments made in meetings against sent email history to detect omissions (e.g., identifying a missed promise to send a security document).
    *   Formulate a list of pending, completed, or missed action items with audit trails.
    *   Prepare CRM draft updates including updated contact details, task creations, and opportunity stage movement (e.g., moving opportunity to 'Objection Handling' if an objection was raised in Zoom).
*   **Input**: Extracted meeting commitments, email history, current CRM SQLite records.
*   **Output**: Reconciled action items, draft CRM updates (staging payload) added to the shared state.

### 1.5. Strategy Agent
*   **Role**: Recommends engagement tactics and drafts outbound communications.
*   **Responsibilities**:
    *   Formulate the "Next Best Action" (NBA) for the account executive based on lead status and outstanding action items (e.g., prioritize sending the forgotten security document).
    *   Draft a highly personalized, context-aware follow-up email that handles active objections, answers needs, and attaches/includes the missing commitments.
*   **Input**: Unified contact profiles, active CRM status, reconciled action items.
*   **Output**: Strategic next step recommendation and personalized email draft added to the shared state.

---

## 2. ADK 2.0 Graph Workflow

LeadThread AI is designed as a modular **ADK 2.0 Workflow** consisting of sequential and conditional **Steps** coordinating over a shared **State** dictionary. ADK 2.0 provides native support for halting execution when a human review is triggered and resuming cleanly from that saved session state.

### 2.1. Workflow Topology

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

### 2.2. Workflow Step Descriptions

1.  **`Ingest Data` (Step)**: Invokes MCP tools to read the raw synthetic email files, Zoom transcripts, synthetic professional profile JSON files, and active records from the SQLite CRM. Populates the initial `SharedState`.
2.  **`Lead Discovery` (Step)**: Runs the Lead Discovery Agent using the `lead-identification` skill to find qualifying prospects from the inbox.
3.  **`Identity Resolution` (Step)**: Runs the Identity Resolution Agent using the `identity-resolution` skill. Looks for name variations and assigns match confidence.
4.  **`Conflicts` (Conditional Transition)**:
    *   If `uncertain_mappings` contains items, routes the workflow to `HITL Identity Match`.
    *   Otherwise, routes directly to `Meeting Intelligence`.
5.  **`HITL Identity Match` (Step - Pause/Resume)**: Triggers a native ADK 2.0 execution yield. The workflow pauses, exposing the conflicting profiles to the user via a local CLI prompt. When the user selects the resolution, the workflow session state updates and resumes, feeding the resolved mappings back into the `Identity Resolution` node for cleanup.
6.  **`Meeting Intelligence` (Step)**: Runs the Meeting Intelligence Agent using the `meeting-action-extraction` skill to parse transcripts for verbal agreements and objection details.
7.  **`CRM Reconciliation` (Step)**: Runs the CRM and Action Item Agent to compare transcript commitments against sent emails. Records completed/missed statuses.
8.  **`Strategy & Email Draft` (Step)**: Runs the Strategy Agent using the `sales-strategy` skill to draft next actions and the personalized follow-up email.
9.  **`Validate Citations` (Step - Deterministic Node)**: A programmatic, deterministic validation function. It scans the drafted CRM updates and strategy text to verify that every claim or update is mapped to a valid synthetic email ID or a Zoom transcript timestamp.
10. **`Valid` (Conditional Transition)**:
    *   If any citation is missing or invalid, routes back to `Strategy & Email Draft` with context details to prompt re-drafting.
    *   If all citations are programmatically verified, routes to `HITL Final Approval`.
11. **`HITL Final Approval` (Step - Pause/Resume)**: Yields workflow execution. Pauses to allow the user to inspect the staged CRM database updates and the draft follow-up email.
12. **`Check Approval` (Conditional Transition)**:
    *   If approved, transitions to `Commit & Persist`.
    *   If rejected or edits are requested, loops back to `Strategy & Email Draft` to integrate user feedback.
13. **`Commit & Persist` (Step)**: Invokes MCP writing tools to execute staged database updates in the SQLite CRM and saves the approved email body as a local text draft.

---

## 3. Shared State Schema

The shared state is maintained as a single structured schema throughout the execution of the workflow.

```python
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class Email(BaseModel):
    id: str
    sender: str
    recipient: str
    subject: str
    body: str
    timestamp: str

class ZoomMeeting(BaseModel):
    id: str
    meeting_date: str
    transcript: List[Dict[str, str]]  # list of {"speaker": str, "timestamp": str, "text": str}
    summary: str

class ProfessionalProfile(BaseModel):
    id: str
    name: str
    company: str
    title: str
    experience: List[str]

class Lead(BaseModel):
    name: str
    email: str
    company: str
    source_message_id: str
    confidence: float

class IdentityMapping(BaseModel):
    contact_id: str
    name: str
    emails: List[str]
    zoom_display_names: List[str]
    professional_profile_id: Optional[str]
    is_verified: bool
    confidence: float

class ActionItem(BaseModel):
    id: str
    description: str
    assigned_to: str  # "seller" | "buyer"
    due_date: Optional[str]
    source: str       # "zoom" | "email"
    evidence: str     # exact quote or message excerpt
    status: str       # "PENDING" | "COMPLETED" | "MISSED"

class CRMDraft(BaseModel):
    contact_updates: List[Dict[str, Any]]
    opportunity_updates: List[Dict[str, Any]]
    task_creations: List[Dict[str, Any]]

class StrategyRecommendation(BaseModel):
    next_best_action: str
    rationale: str
    draft_email: Dict[str, str]  # {"recipient": str, "subject": str, "body": str}

class SharedState(BaseModel):
    # Raw Inputs
    emails: List[Email] = Field(default_factory=list)
    zoom_meetings: List[ZoomMeeting] = Field(default_factory=list)
    professional_profiles: List[ProfessionalProfile] = Field(default_factory=list)
    
    # Analysis & Mid-processing state
    leads: List[Lead] = Field(default_factory=list)
    identity_mappings: List[IdentityMapping] = Field(default_factory=list)
    uncertain_mappings: List[Dict[str, Any]] = Field(default_factory=list) # HITL staging
    action_items: List[ActionItem] = Field(default_factory=list)
    
    # Final Outputs
    crm_draft: Optional[CRMDraft] = None
    strategy: Optional[StrategyRecommendation] = None
    
    # Security/HITL status flags
    hitl_approved_identities: Dict[str, str] = Field(default_factory=dict) # contact_id -> action ("merge", "reject")
    hitl_approved_crm: bool = False
    hitl_approved_email: bool = False
    
    # Safety Check Audit Trail
    audit_trail: List[Dict[str, Any]] = Field(default_factory=list)
```

---

## 4. SQLite CRM Schema

Instead of a raw JSON structure, the CRM is hosted inside a local SQLite database at [leadthread.db](file:///c:/Users/mosey/OneDrive/Documents/Kaggle%20AI%20Agent%20Course/LeadThread-AI/data/leadthread.db).

```mermaid
erDiagram
    accounts ||--o{ contacts : contains
    accounts ||--o{ opportunities : has
    contacts ||--o{ interactions : registers
    contacts ||--o{ action_items : assigns
    staged_updates }o--|| contacts : updates
```

### 4.1. Table Definitions

```sql
-- Accounts Table
CREATE TABLE accounts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT NOT NULL UNIQUE
);

-- Contacts Table
CREATE TABLE contacts (
    id TEXT PRIMARY KEY,
    account_id TEXT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    professional_profile_id TEXT UNIQUE,
    zoom_alias TEXT,
    FOREIGN KEY (account_id) REFERENCES accounts(id)
);

-- Opportunities Table
CREATE TABLE opportunities (
    id TEXT PRIMARY KEY,
    account_id TEXT,
    name TEXT NOT NULL,
    stage TEXT NOT NULL,
    amount REAL,
    last_activity_date TEXT,
    FOREIGN KEY (account_id) REFERENCES accounts(id)
);

-- Interactions Table
CREATE TABLE interactions (
    id TEXT PRIMARY KEY,
    contact_id TEXT,
    type TEXT NOT NULL CHECK(type IN ('email', 'zoom')),
    timestamp TEXT NOT NULL,
    raw_data_ref TEXT NOT NULL, -- Reference file ID (e.g. msg_001 or zoom_101)
    content_summary TEXT,
    FOREIGN KEY (contact_id) REFERENCES contacts(id)
);

-- Action Items Table
CREATE TABLE action_items (
    id TEXT PRIMARY KEY,
    description TEXT NOT NULL,
    assigned_to TEXT NOT NULL CHECK(assigned_to IN ('seller', 'buyer')),
    due_date TEXT,
    source TEXT NOT NULL CHECK(source IN ('zoom', 'email')),
    evidence TEXT NOT NULL, -- Text excerpt or Zoom quote
    status TEXT NOT NULL CHECK(status IN ('PENDING', 'COMPLETED', 'MISSED')),
    contact_id TEXT,
    FOREIGN KEY (contact_id) REFERENCES contacts(id)
);

-- Staged Updates Table (HITL Buffer)
CREATE TABLE staged_updates (
    id TEXT PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id TEXT,
    update_payload TEXT NOT NULL, -- JSON formatted updates to write
    approval_status TEXT NOT NULL DEFAULT 'PENDING' CHECK(approval_status IN ('PENDING', 'APPROVED', 'REJECTED')),
    created_at TEXT NOT NULL,
    approved_at TEXT
);
```

---

## 5. MCP Tools

A local Model Context Protocol (MCP) server manages the boundary separating agent execution from file and database storage. 

| Tool Name | Parameters | Returns | Description |
| :--- | :--- | :--- | :--- |
| `read_emails` | None | `List[Email]` | Reads raw synthetic inbox emails from JSON. |
| `read_zoom_meetings` | None | `List[ZoomMeeting]` | Reads raw synthetic Zoom transcripts and notes from JSON. |
| `read_professional_profile` | `profile_id: str` | `Optional[ProfessionalProfile]` | Reads a single synthetic professional profile by its ID from JSON. |
| `get_crm_records` | `query: str` | `List[Dict]` | Executes read-only SQL queries on `leadthread.db`. |
| `stage_crm_updates` | `updates: list` | `bool` | Writes proposed changes to the `staged_updates` SQLite table. |
| `commit_crm_updates` | `staged_ids: list` | `bool` | Executes approved changes from `staged_updates` into final tables. |
| `save_email_draft` | `email_payload: dict` | `str` (Path) | Saves the approved email draft to `/output/email_draft_human.txt`. |

---

## 6. Agent Skills

To maintain a lean implementation, the system is reduced to exactly four core agent skills.

### 6.1. `lead-identification`
*   **Context**: Used by the Lead Discovery Agent.
*   **Action**: Scans raw email logs using structural prompts. Extracts potential prospects, their companies, and their intent levels.
*   **Format**: Returns a structured list of candidates matching the Pydantic `Lead` structure.

### 6.2. `identity-resolution`
*   **Context**: Used by the Identity Resolution Agent.
*   **Action**: Matches names across emails, Zoom attendees, and professional profile records. Analyzes similarities and outputs confidence weights. If confidence is below `0.90`, flags them as conflicts.
*   **Format**: Returns unified `IdentityMapping` lists and populates the `uncertain_mappings` buffer.

### 6.3. `meeting-action-extraction`
*   **Context**: Used by the Meeting Intelligence Agent.
*   **Action**: Extracts needs, objections, and seller/buyer commitments from transcript steps.
*   **Format**: Returns clean descriptions, timeline specifications, and exact quote snippets.

### 6.4. `sales-strategy`
*   **Context**: Used by the Strategy Agent.
*   **Action**: Considers active context (missed actions, active objections) to determine next logical step. Generates email draft body ensuring tone matches buyer profiles.
*   **Format**: Returns the draft email payload and strategy rationale.

---

## 7. Security Checkpoints

Security rules are enforced programmatically by ADK workflow nodes, the SQLite schema, and the local MCP server.

```
       [ADK 2.0 Workflow Execution]
                   │
                   ▼
       Checkpoint 1: Boundary Check (Local-Only Synthetic Files)
                   │
                   ▼
       Checkpoint 2: Identity Certainty (Confidence Check) ───[Score < 0.90]──► Pause Workflow
                   │
                   ▼
       Checkpoint 3: Deterministic Evidence Check (Validate Citations)
                   │
                   ▼
       Checkpoint 4: CRM Staging (staged_updates Table Only) ───[Unapproved]──► Block Persistence
                   │
                   ▼
       Checkpoint 5: Outbound Guard (Draft File Only) ────[No Send API]────► Safe Local Output
```

*   **Checkpoint 1: Synthetic Boundary Enforcement**
    *   *Implementation*: The MCP server configuration is hardcoded to reference only local files (`emails_inbox.json`, `zoom_meetings.json`, `professional_profiles.json`, `leadthread.db`). It contains no networking libraries or API wrappers for live platforms.
*   **Checkpoint 2: Identity Resolution Guard**
    *   *Implementation*: ADK conditional transitions enforce a pause if any mapping returns confidence below `0.90`. The execution cannot proceed to subsequent steps until human input resolves the conflict.
*   **Checkpoint 3: Evidence Check Validation Node**
    *   *Implementation*: Prior to pausing for final approval, a deterministic validation node executes python checks to match the `evidence` string fields in proposed updates against raw input JSON file contents. If citations do not match exactly, the workflow refuses to progress.
*   **Checkpoint 4: CRM Write Restriction**
    *   *Implementation*: Agents have no access to run `INSERT` or `UPDATE` directly on tables like `accounts`, `contacts`, or `opportunities`. They may only call `stage_crm_updates` which writes to `staged_updates`. Merging into main tables requires manual approval execution via the local execution engine.
*   **Checkpoint 5: Outbound Communication Guard**
    *   *Implementation*: The system has no physical capability to connect to SMTP servers or email APIs. Outbound content is strictly printed to terminal and saved locally to the `/output` folder.

---

## 8. Synthetic Data Structure

All inputs are mock JSON files, and the CRM is SQLite.

### 8.1. Email Inbox JSON (`emails_inbox.json`)
```json
[
  {
    "id": "msg_001",
    "sender": "sarah.connor@cyberdyne.com",
    "recipient": "sales_ae@leadthread.ai",
    "subject": "Inquiry regarding security architecture",
    "body": "Hi team, we are reviewing your product. Can we schedule a Zoom to discuss security? Please bring pricing details.",
    "timestamp": "2026-06-28T09:00:00Z"
  },
  {
    "id": "msg_002",
    "sender": "sales_ae@leadthread.ai",
    "recipient": "sarah.connor@cyberdyne.com",
    "subject": "Re: Inquiry regarding security architecture",
    "body": "Hi Sarah, absolutely. Let's schedule a Zoom call tomorrow. I will send over our basic pricing list ahead of time.",
    "timestamp": "2026-06-28T10:30:00Z"
  },
  {
    "id": "msg_003",
    "sender": "sales_ae@leadthread.ai",
    "recipient": "sarah.connor@cyberdyne.com",
    "subject": "Pricing Document",
    "body": "Hi Sarah, attached is our standard pricing sheet. Looking forward to our Zoom session.",
    "timestamp": "2026-06-28T14:00:00Z"
  }
]
```

### 8.2. Zoom Meeting Transcripts JSON (`zoom_meetings.json`)
```json
[
  {
    "id": "zoom_101",
    "meeting_date": "2026-06-29T11:00:00Z",
    "summary": "Initial technical and commercial alignment meeting with Cyberdyne systems.",
    "transcript": [
      { "speaker": "Sales AE", "timestamp": "00:02:15", "text": "Hi Sarah, welcome. I see you also have Dave on the call." },
      { "speaker": "Sarah Connor", "timestamp": "00:02:30", "text": "Yes, Dave is our security specialist. We reviewed the pricing list you sent yesterday, but we need details on your data hosting model." },
      { "speaker": "Dave", "timestamp": "00:04:10", "text": "Correct. We need to see your SOC2 Type II compliance reports and security questionnaire before moving forward." },
      { "speaker": "Sales AE", "timestamp": "00:04:55", "text": "I can certainly send that. I will email you our full Security Compliance Pack by the end of today." },
      { "speaker": "Sarah Connor", "timestamp": "00:18:20", "text": "Sounds good. If we receive that security pack, we can make a decision by next week." }
    ]
  }
]
```

### 8.3. Synthetic Professional Profile Records JSON (`professional_profiles.json`)
```json
[
  {
    "id": "prof_sarahconnor",
    "name": "Sarah Connor",
    "company": "Cyberdyne Systems",
    "title": "Director of IT Operations",
    "experience": ["Director of IT @ Cyberdyne (2 years)", "IT Lead @ Skynet Corp (5 years)"]
  },
  {
    "id": "prof_davidmiller",
    "name": "David Miller",
    "company": "Cyberdyne Systems",
    "title": "Principal Security Engineer",
    "experience": ["Security Engineer @ Cyberdyne (3 years)", "Security Architect @ TechCorp (4 years)"]
  }
]
```

---

## 9. Evaluation Plan

The workflow will be evaluated locally using mock regression datasets that map to specific customer journeys.

### 9.1. Evaluation Metrics (To Be Measured Post-Implementation)

The following metrics represent target evaluation benchmarks. Baseline performance and actual success rates will be measured and logged using test suites written during the build phase:

*   **Lead & Attribute Extraction (F1 Score)**: Measures the accuracy of extracting name, company, and contact fields from unstructured email logs compared to ground-truth labels.
*   **Identity Matching Precision**: Evaluates the rate of correct identity resolution and confirms that all ambiguous matches (confidence $< 0.90$) are correctly intercepted and routed to the HITL Step.
*   **Commitment Recall**: Assesses the system's ability to find all verbal seller/buyer commitments present in the Zoom transcript dataset.
*   **Reconciliation Accuracy**: Measures the correctness of matching active inbox history to extracted commitments (e.g. validating that a missing email with security documentation results in a `MISSED` action status).
*   **HITL Execution Integration**: Validates that the workflow engine halts properly when conflict transitions occur, and resumes correctly after receiving state inputs.
*   **Security Guardrail Enforcement**: Tested via mock pipeline scripts trying to execute bypass attempts (e.g., executing writes to tables outside `staged_updates` or bypassing citation validation checks).

---

## 10. Recommended Project Folder Structure

This local-only folder structure holds files in the active workspace.

```
LeadThread-AI/
│
├── PROJECT_SPEC.md            # Product specifications
├── ARCHITECTURE.md            # [This Document] Revised design blueprint
├── README.md                  # Project overview & running instructions
├── requirements.txt           # Python packages
├── config.py                  # Path configuration & settings
├── run.py                     # Entry script to trigger local workflow CLI
│
├── mcp_server/                # MCP tool layer
│   ├── __init__.py
│   ├── database.py            # SQLite database helper (leadthread.db)
│   └── server.py              # Exposes local MCP tools
│
├── data/                      # Local synthetic data store
│   ├── leadthread.db          # Local SQLite CRM database
│   ├── emails_inbox.json      # Inbox data
│   ├── zoom_meetings.json     # Zoom notes & transcripts
│   └── professional_profiles.json # Synthetic professional profile records
│
├── agents/                    # ADK 2.0 workflow steps definition
│   ├── __init__.py
│   ├── state.py               # Shared state schema
│   ├── workflow.py            # Workflow composition & ADK graph setup
│   ├── discovery.py           # Discovery Agent step
│   ├── identity.py            # Identity Resolution Agent step
│   ├── meeting.py             # Meeting Intelligence Agent step
│   ├── crm_agent.py           # CRM Reconciliation Agent step
│   └── strategy.py            # Sales Strategy Agent step
│
├── skills/                    # Specialized LLM skills (prompts & parse wrappers)
│   ├── __init__.py
│   ├── lead_identification.py # Extraction prompts for leads
│   ├── identity_resolution.py # Heuristics/LLM matching logic
│   ├── meeting_action_extraction.py # Transcript action extractor
│   └── sales_strategy.py      # Strategic decision & email drafting
│
├── tests/                     # Validation & local test suites
│   ├── __init__.py
│   ├── test_skills.py         # Unit tests for skills
│   ├── test_mcp.py            # Validation of SQLite MCP tools
│   ├── test_workflow.py       # Local workflow integration tests
│   └── eval_dataset.json      # Evaluation dataset containing ground-truth mappings
│
└── output/                    # Staged folder for execution products
    ├── email_draft_human.txt  # Approved follow-up email draft
    └── audit_report.json      # Programmatic citation audits
```
