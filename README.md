# LeadThread AI

**Which promises from a sales call still need attention?** LeadThread compares a meeting transcript with follow-up emails and shows the evidence behind each proposed action. A sales rep decides whether to update the CRM and what to say to the buyer.

**[Open the interactive demo](https://elenamoseyko.github.io/Leadthread-AI/)** · [Architecture](ARCHITECTURE.md) · [Evaluation cases](tests/eval_dataset.json) · [Pilot plan](PILOT.md)

A rep promised both a price sheet and a security pack. The buyer needs the security documents to move forward. Two emails later, only the price sheet appears in the file list. LeadThread flags the outstanding commitment before the rep asks the buyer for another update.

[![Aether Dynamics review showing one overdue commitment, one completed action, one pending buyer review and two possible contacts](docs/preview.jpg)](https://elenamoseyko.github.io/Leadthread-AI/)

## Try it in a minute

1. Open **Aether Dynamics**. Select the overdue security pack and expand the two emails under **Evidence**. Compare them with the completed pricing item.
2. Choose **Resolve identity**. Two profiles could match the same participant. Defer to keep approvals locked, or choose a fictional profile to continue.
3. Approve or reject the simulated **CRM changes**. Review the **Follow-up** separately. You can edit and download the draft and export the **Activity log**.
4. Switch to **Beacon Systems**. Under **Edit inputs**, enter `proposal.pdf` in the file list for the proposal email. Select **Analyze changes**. The proposal moves from *Verify file* to *Completed*.

Use fictional text only. The page processes edits in the current tab. Reloading clears the session. No sign-in, API key, live CRM or mail service is involved.

## What the four scenarios test

| Synthetic account | Decision | Expected result |
| --- | --- | --- |
| Aether Dynamics | Did the seller deliver both items? | One overdue, one completed, one buyer review pending. Identity requires a choice. |
| Beacon Systems | Is an attachment mentioned in the email enough? | One completed, one file to verify, one pending. No seller reminder. |
| Juniper Works | What if everything arrived? | Two completed. No proposed CRM changes or draft. |
| Westmere Labs | Does “I haven't sent the NDA yet” count as delivery? | Two overdue seller actions with separate deadlines. The buyer's review is still pending. |

An overdue flag means the supplied thread lacks evidence by the review date. The rep can check other channels before acting. A filename indicates a listed attachment. It does not verify the file's contents or receipt.

## How it works

Five workflow roles cover lead discovery, identity resolution, meeting analysis, CRM review and follow-up planning. The Python implementation uses a shared state, deterministic English text rules and a local SQLite database. The browser implements the review experience in JavaScript with the same vocabulary and synthetic scenarios. Neither version calls an LLM.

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
node --test tests/browser.mjs
```

The JavaScript tests use Node.js 20 or later and require no packages. The two test suites compare topic, owner, date, status and source references against the same **11 hand-labeled commitments**. They also change the text, identifiers, recipients, dates and attachment metadata. These examples verify expected behavior on a small synthetic set. Generalization to real conversations is unmeasured.

The [pilot plan](PILOT.md) describes how to evaluate review time, false reminders and user decisions before considering an integration.

[Elena Moseyko](https://github.com/elenamoseyko) · Enterprise AI strategy and delivery · [Project background](SUBMISSION_NOTES.md)
