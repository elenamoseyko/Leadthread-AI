# Evaluating sales commitment review

[Demo](https://elenamoseyko.github.io/Leadthread-AI/) · [Architecture](ARCHITECTURE.md)

**Decision for a sales operations lead** — Would a rep spend less time checking promises while preserving the quality of follow-up?

The highest-cost error may be telling a customer a document is missing after someone else sent it. A second risk is associating a call with the wrong contact. This prototype makes both decisions visible to the reviewer.

## What we can demonstrate today

Eight synthetic conversations contain 19 labeled commitments. The expected outcomes are seven completed items, four overdue items, six pending items and two attachments requiring verification. The test suite checks the citations as well as the outcomes. No productivity, revenue or customer adoption results have been measured.

The [extraction evaluation](EVALUATION.md) separately compares 120 synthetic turns. On the 30 challenge turns, the updated rules missed four commitments and added one extra action. Qwen caught two of those misses and added 26 extra predictions overall. Keep model suggestions in shadow mode until a prospective review shows that they justify the extra work.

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

### What would cover the cost?

Use the [calculator](https://elenamoseyko.github.io/Leadthread-AI/#roi) to test the assumptions. The sales team example charges $8,000 once and $750 per month. At 800 calls, the illustrative hosted model processes 5,000 input and 550 output tokens per call. Rates of $2 and $8 per million tokens imply $11.52 in monthly model usage. At equal review times, that reduces first-year value by $138.24. These are hypothetical rates. The recorded comparison ran locally.

Count review, edits and corrections in assisted minutes. Discount positive time savings by the share usable elsewhere. Count added work at the full labor cost. Divide first-year net value by implementation and operating expense to obtain ROI. Keep setup out of recurring monthly cost. Use zero or negative net monthly value as a warning that rollout costs will not be recovered at that volume.

Expand only if the benefit survives the cost of human review and the quality thresholds agreed before the pilot. If paraphrases drive most missed actions, compare a model-assisted extractor with the rule baseline on held-out cases while keeping the same citations and approval checks.
