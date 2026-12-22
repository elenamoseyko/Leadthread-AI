# Evaluating sales commitment review

[Demo](https://elenamoseyko.github.io/Leadthread-AI/) · [Architecture](ARCHITECTURE.md)

**Decision for a sales operations lead** — Would a rep spend less time checking promises while preserving the quality of follow-up?

The highest-cost error may be telling a customer a document is missing after someone else sent it. A second risk is associating a call with the wrong contact. This prototype makes both decisions visible to the reviewer.

## What we can demonstrate today

Four synthetic conversations contain 11 labeled commitments. The expected outcomes are four completed items, three overdue items, three pending items and one attachment requiring verification. The test suite checks the citations as well as the outcomes. No productivity, revenue or customer adoption results have been measured.

## How to test the business case

| Step | Owner | Decision |
| --- | --- | --- |
| Establish a baseline | Sales operations | Time a manual review from call end to a reviewed task list and draft. Record corrections. |
| Evaluate on unseen cases | Sales enablement and QA | Have two reviewers independently label owners, deadlines, actual delivery and missing evidence. Resolve disagreements before scoring. |
| Run a read-only pilot | Sales managers | Randomize comparable cases between manual and assisted review. Count review, editing and correction time in both groups. |
| Review exceptions | Operations and risk owners | Inspect false reminders, wrong-contact matches, omitted tasks, overrides and unverified attachments. Agree on acceptable error rates before expansion. |

Keep pilot materials out of the public demo. Any real-data pilot would require a separately approved environment with access controls, retention limits and an accountable data owner. Start with read-only access. Pause on a wrong-account action or an approval bypass.

## Measures that change the decision

- **False reminder rate** equals unwarranted reminders divided by all proposed reminders. Break out cases resolved through another channel.
- **Missed follow-up rate** equals overdue seller actions the system missed divided by all verified overdue seller actions.
- **Review effort** includes median time per case, edits, deferrals and escalations. Track the long cases separately.
- **Monthly capacity value** equals eligible reviews multiplied by mean minutes saved per review and loaded hourly cost, divided by 60. Subtract integration, operations and oversight costs. Report any recovered capacity separately from cash savings.

Expand only if the benefit survives the cost of human review and the quality thresholds agreed before the pilot. If paraphrases drive most missed actions, compare a model-assisted extractor with the rule baseline on held-out cases while keeping the same citations and approval checks.
