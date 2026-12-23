# LeadThread AI architecture

[Demo](https://elenamoseyko.github.io/Leadthread-AI/) · [Project overview](README.md) · [Pilot plan](PILOT.md)

The local workflow separates evidence gathering, recommendations and permission to act. A reviewer can inspect the source before accepting a proposed change. Each run covers one account.

```mermaid
flowchart TD
  A[Synthetic inbox] --> B[Select a lead]
  B --> C[Match participants within the account]
  D[Meeting and profiles] --> C
  C --> E{Ambiguous match?}
  E -->|Yes| F{Human decision}
  F -->|Defer| G[Pause]
  F -->|Choose a profile| H[Extract promises and deadlines]
  E -->|No| H
  H --> I[Check later messages and file names]
  I --> J{Overdue seller action?}
  J -->|No| K[Show evidence or request verification]
  J -->|Yes| L[Propose CRM changes]
  J -->|Yes| M[Prepare local draft]
  L --> N{CRM approval?}
  N -->|Approve| O[Apply one SQLite transaction]
  N -->|Reject| P[Leave business records unchanged]
  M --> Q{Approve draft?}
  Q -->|Yes| R[Save reviewed text]
  Q -->|No| S[Keep draft unapproved]
```

## Execution paths

| Responsibility | Local Python | Browser |
| --- | --- | --- |
| Account selection | [Discovery](skills/lead_identification.py) filters the sales inbox. More than one lead requires a choice. | Select a prepared scenario. |
| Identity | [Identity resolution](skills/identity_resolution.py) narrows candidates by company. The runner pauses for ambiguous names. | Inspect a preview while both approvals are locked. |
| Extraction | [Meeting analysis](skills/meeting_action_extraction.py) parses explicit promises and records buyer signals separately. | [Analysis engine](docs/engine.js) reruns on edited statements and email evidence. |
| Reconciliation | [Sales strategy](skills/sales_strategy.py) assigns a status and prepares proposals. | Select a finding to inspect the cited statement and checked messages. |
| Decisions | [Workflow runner](agents/workflow.py) validates sources and stages local records. | [Review interface](docs/app.js) maintains account state in memory and allows explicit downloads. |

The runtimes share [English patterns and topic aliases](docs/grammar.json). Their implementations are separate. [Python tests](tests/test_commitments.py) and [JavaScript tests](tests/browser.mjs) check the same [expected results](tests/eval_dataset.json). Interface differences are intentional. The browser works without a backend, while Python demonstrates local persistence.

## Comparing extraction and cost

[Call review](https://elenamoseyko.github.io/Leadthread-AI/) uses the rules on the current editable account. The parser normalizes delivery and review phrases for matching, while each action retains the unmodified source quote. The timeline marks lines that produced no action. A reviewer can use it to catch omissions.

[Rules vs. LLM](https://elenamoseyko.github.io/Leadthread-AI/#compare) reads a separate synthetic corpus. It verifies the input fingerprint, replays the original rules and local Qwen predictions, and runs the updated parser per turn. The [offline runner](tools/compare.py) imports the model library only for an explicit local run. Model output has no path to identity resolution, email or CRM writes. The [evaluation protocol](EVALUATION.md) lists errors and scope limits.

[ROI calculator](https://elenamoseyko.github.io/Leadthread-AI/#roi) reads numeric assumptions only. [Shared calculations](docs/analysis.js) price two alternatives against the same manual baseline. Rates stay independent of the benchmark. No measured conversion from an extraction error to a lost deal exists here.

## Evidence rules

1. Read the speaker, statement text and meeting date. Match explicit commitments such as “I'll send the NDA today.” Requests and negative statements alone do not create tasks. The source ID is a citation.
2. Calculate dates in UTC. A weekday refers to its next occurrence including today. “Next Friday” refers to Friday of the next calendar week. “Next week” means seven days later. Deadlines are inclusive. The CLI defaults to the latest relevant activity. The web cases use fixed review times.
3. Check messages after the call, up to the review time, between the lead and the seller domain in the expected direction. Look for the promised topic and positive evidence. A matching filename can support a transfer. A claim of attachment with no matching filename requires review.
4. Propose a task only for an overdue seller commitment. A missing or future deadline stays open when there is no delivery evidence. Buyer tasks never trigger seller reminders.

| Internal value | UI | Interpretation |
| --- | --- | --- |
| `COMPLETED` | Completed | A matching file is listed or a later message reports completion. |
| `REVIEW` | Verify file | An attachment claim lacks supporting file metadata. |
| `PENDING` | Pending | The deadline has not passed or was unspecified. |
| `MISSED` | Overdue | The date has passed without matching evidence in this thread. |

The Open filter groups Pending and Verify file. The demo proposes moving a Discovery opportunity to Objection Handling when a seller action is overdue. This is an illustrative stage policy. A sales operations owner would need to validate that mapping before any live use.

## Review and storage

- [The CLI](run.py) initializes a fresh local database only when missing. Set `LEADTHREAD_HOME` to choose a separate run directory. By default it uses `output/`. The historical `data/leadthread.db` snapshot is unused.
- [The local tool layer](mcp_server/server.py) exposes constrained reads and staging operations. [SQLite](mcp_server/database.py) records pending changes separately. Only one matching contact can receive a task. A stage change also needs a single eligible opportunity.
- The runner checks for changes to the reviewed inputs and proposal. The database compares every staged payload inside the transaction. A changed or already decided record rolls back the batch. Existing task IDs are skipped on a later run.
- An undecided batch stays pending in SQLite. The CLI does not resume earlier sessions. Use `--preview` for repeated read-only experiments. Logs in `reviews.jsonl` are local history. The latest unapproved draft and approved copy use separate files, `email_draft_human.txt` and `reviewed_email.txt`.
- The browser holds each scenario's edits in memory. Reanalysis resets that scenario's decisions. Downloaded text and JSON files remain on the user's device.

## Limits and maintenance

The text rules cover a limited English vocabulary. They can miss implied commitments, resolve pronouns incorrectly or misread complex quoted correspondence. The tool cannot inspect the contents of files, verify a real identity or monitor other channels. A confirmed choice in the demo is a simulated reviewer decision. The system has no authenticated users, production connectors or email transport. The public browser demo uses no model runtime.

After editing the synthetic inputs in `data/`, run `python tools/build_cases.py` and review the regenerated `docs/cases.json`. The builder reads only the specified JSON fixtures. GitHub Pages publishes `docs/`. Keep all examples fictional. Review the expected outcomes separately before running both test suites.

The [original architecture proposal](https://github.com/elenamoseyko/Leadthread-AI/blob/bb8d7eca0737fc4e0c6336db0c2f1074c9747f60/ARCHITECTURE.md) records the course design.
