# LeadThread AI

**Which promises from a sales call still need attention?** LeadThread compares a meeting transcript with follow-up emails and shows the evidence behind each proposed action. A sales rep decides whether to update the CRM and what to say to the buyer.

**[Call review](https://elenamoseyko.github.io/Leadthread-AI/)** · **[Rules vs. LLM](https://elenamoseyko.github.io/Leadthread-AI/#compare)** · **[ROI calculator](https://elenamoseyko.github.io/Leadthread-AI/#roi)** · [Applied AI Lab](https://elenamoseyko.github.io/#leadthread)

[Architecture](ARCHITECTURE.md) · [Evaluation](EVALUATION.md) · [Pilot plan](PILOT.md)

A rep promised both a price sheet and a security pack. The buyer needs the security documents to move forward. Two emails later, only the price sheet appears in the file list. LeadThread flags the outstanding commitment before the rep asks the buyer for another update.

[![Aether Dynamics review showing one overdue commitment, one completed action, one pending buyer review and two possible contacts](docs/preview.jpg)](https://elenamoseyko.github.io/Leadthread-AI/)

## Try it in a minute

1. Open **Aether Dynamics**. Select the overdue security pack and expand the two emails under **Evidence**. Compare them with the completed pricing item.
2. Choose **Resolve identity**. Two profiles could match the same participant. Defer to keep approvals locked, or choose a fictional profile to continue.
3. Approve or reject the simulated **CRM changes**. Review the **Follow-up** separately. You can edit and download the draft and export the **Activity log**.
4. Switch to **Beacon Systems**. Under **Edit inputs**, enter `proposal.pdf` in the file list for the proposal email. Select **Analyze changes**. The proposal moves from *Verify file* to *Completed*.

Use fictional text only. The page processes edits in the current tab. Reloading clears the session. No sign-in, API key, live CRM or mail service is involved.

## Where should the agent stop?

Try **Resolve identity → Defer** in Aether Dynamics. The call identifies a participant as David. Two profiles fit. After deferring, you can inspect the call and later emails. Both the CRM approval and the draft approval stay locked. Confirming a profile unlocks the decisions without accepting either one. Rejecting the CRM update still leaves the draft available for separate review. No email leaves the demo.

## Rules vs. LLM

The earlier parser missed “I'll get you our full security documentation pack by the end of today.” Try it in **Mariner Supply**. The updated rules preserve the original quote, speaker and deadline. Open **Timeline** to check which turns produced no action.

In the [comparison](https://elenamoseyko.github.io/Leadthread-AI/#compare), select **Missed by current rules** to inspect the four remaining misses. The default sample contains 30 new synthetic turns with 25 action–topic pairs.

| Method | Matched | Missed | Extra | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original rules | 15 | 10 | 2 | 88.2% | 60.0% | 71.4% |
| Current rules | 21 | 4 | 1 | 95.5% | 84.0% | 89.4% |
| Qwen2.5-1.5B-Instruct | 14 | 11 | 26 | 35.0% | 56.0% | 43.1% |

Qwen found two promises the updated rules missed. It also generated 26 extra predictions, so the model stays outside the CRM workflow. The page shows a recorded local run. You can [rerun it in Python](EVALUATION.md) and test new fictional statements. The full set contains 90 development turns plus the 30 challenge turns. These results describe this sample and configuration only.

## Would deployment pay off?

Try the [ROI calculator](https://elenamoseyko.github.io/Leadthread-AI/#roi). Change the number of calls, review time, usable share of released capacity, labor rate, rollout costs and model usage. Compare hours freed, monthly inference costs, net value, payback and first-year ROI. Export either analysis as CSV.

With the illustrative sales team settings, 800 monthly calls at six minutes saved per call release 80 hours. At $65 per hour and 70% usable capacity, that time is worth $3,640 per month. The rules scenario returns $26,680 in estimated first-year net value after overhead and rollout. Switching to the small pilot produces a loss. No actual cash savings have been measured.

## What the eight scenarios test

| Synthetic account | Decision | Expected result |
| --- | --- | --- |
| Aether Dynamics | Did the seller deliver both items? | One overdue, one completed, one buyer review pending. Identity requires a choice. |
| Beacon Systems | Is an attachment mentioned in the email enough? | One completed, one file to verify, one pending. No seller reminder. |
| Juniper Works | What if everything arrived? | Two completed. No proposed CRM changes or draft. |
| Westmere Labs | Does “I haven't sent the NDA yet” count as delivery? | Two overdue seller actions with separate deadlines. The buyer's review is still pending. |
| Mariner Supply | Does “I'll get you” count as a promise? | The security documents are overdue, pricing is complete and the buyer review is pending. |
| Slate Freight | Should an offer subject to legal approval become a task? | Only the unconditional deck delivery and NDA signature appear. |
| Poppy Harbor | Can a correction resolve missing evidence? | The later file confirms the references. The recording still needs verification. |
| Birch Market | Do questions or quoted promises create tasks? | No commitments or follow-up draft. |

An overdue flag means the supplied thread lacks evidence by the review date. The rep can check other channels before acting. A filename indicates a listed attachment. It does not verify the file's contents or receipt.

## How it works

Five workflow roles cover lead discovery, identity resolution, meeting analysis, CRM review and follow-up planning. The Python implementation uses a shared state, deterministic English text rules and a local SQLite database. The browser implements the review experience in JavaScript with the same vocabulary and synthetic scenarios. The optional Python benchmark runs a local model on synthetic text. The browser uses the saved results for comparison only.

- **Evidence** links the speaker, statement, deadline and relevant follow-up messages. Changing a statement ID only changes its citation.
- **Human review** keeps ambiguous identities open until someone makes a selection. Only overdue seller actions generate a follow-up proposal.
- **Separate decisions** allow a person to reject a CRM change and still edit a draft. The system has no email sending function.

## Run locally

Use Python 3.10 or later. The Python workflow uses only the standard library. Run these commands from the repository root.

```bash
python run.py --preview
python run.py
```

The CLI loads the Aether example. Choose a profile by number or press Enter to defer. Preview mode skips the database and output files. In the second command, type `APPROVE` or `REJECT` to review local changes. Pressing Enter leaves the batch pending. A separate `SAVE` decision writes a reviewed draft. Use `python run.py --preview --as-of 2026-06-26` to inspect the deadline day.

To run the web demo locally, start the static server and visit [localhost](http://127.0.0.1:8000/).

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

## Check the results

```bash
python -m unittest discover -s tests
python -m tools.compare
npm test
```

The JavaScript tests use Node.js 20 or later and require no npm packages. The parity check also uses Python. Set the `PYTHON` environment variable if your interpreter is named `python3`. The two test suites compare topic, owner, date, status and source references against the same **19 labeled commitments**. They also change the text, identifiers, recipients, dates and attachment metadata. These examples verify expected behavior on a small synthetic set. Generalization to real conversations is unmeasured.

The [pilot plan](PILOT.md) describes how to evaluate review time, false reminders and user decisions before considering an integration.

[Elena Moseyko](https://github.com/elenamoseyko) · Enterprise AI strategy and delivery · [Project background](SUBMISSION_NOTES.md)
