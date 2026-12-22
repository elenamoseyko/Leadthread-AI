"""LeadThread CLI. No message transport. Only explicit decisions change the local CRM."""

import argparse
import json
from datetime import date
from pathlib import Path

from agents.workflow import WorkflowRunner, source_state
from data.init_db import init_database
from mcp_server import database, server


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def choose(label, options):
    print(label)
    for index, (_, description) in enumerate(options, 1):
        print(f"  {index}. {description}")
    answer = ask("Select a number or press Enter to defer > ")
    if answer.isdecimal() and 0 < int(answer) <= len(options):
        return options[int(answer) - 1][0]
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preview", action="store_true", help="Read-only analysis without CRM or file writes"
    )
    parser.add_argument("--as-of", type=date.fromisoformat, help="Inclusive date in UTC, YYYY-MM-DD")
    args = parser.parse_args()
    if not args.preview:
        init_database(database.get_db_path())
    runner = WorkflowRunner()
    state = source_state()
    if args.as_of:
        state.as_of = f"{args.as_of}T23:59:59Z"
    while True:
        state = runner.run(state, preview=args.preview)
        if state.phase == "NO_LEAD":
            print("No matching inbound inquiry.")
            return
        if state.phase == "CHOOSE_LEAD":
            state.selected_email = choose(
                "Choose one account", [(l.email, l.company) for l in state.leads]
            )
            if not state.selected_email:
                return
        elif state.phase == "IDENTITY":
            for issue in state.uncertain_mappings:
                alias = issue["zoom_display_name"]
                options = [
                    (p.id, f"{p.name} · {p.title} · {p.company}")
                    for p in state.professional_profiles
                    if p.id in issue["candidate_profile_ids"]
                ]
                selection = choose(f"Confirm the identity of {alias}", options)
                if not selection:
                    print("Deferred. No CRM changes or draft created.")
                    return
                state.hitl_approved_identities[alias] = selection
        else:
            break

    print("\n", state.leads[0].company, "·", state.leads[0].name)
    for row in state.timeline:
        print(f"{row['time']}  {row['event']}  [{row['id']}]")
    for signal in state.signals:
        print(f"{signal['speaker']} · {signal['quote']} [{signal['evidence']}]")
    for a in state.action_items:
        print(f"\n{a.status} · {a.description} · {a.speaker} · Due {a.due_date or 'unspecified'}")
        print(f"  [{a.evidence}] {a.quote}")
        print(f"  {a.reason} · Checked {', '.join(a.checked_messages) or 'no matching messages'}")
        if a.fulfillment:
            print(f"  Evidence [{a.fulfillment}]")
    print("\n", state.strategy.next_best_action, state.strategy.rationale)
    if args.preview:
        return
    print(state.audit_trail[-1].get("warning", ""))
    if state.phase == "STAGED":
        for uid in state.staged_ids:
            row = server.get_crm_records("staged_updates", {"id": uid})[0]
            print(row["table_name"], row["record_id"], row["update_payload"])
        choice = ask("Type APPROVE or REJECT for the local CRM, or Enter to leave pending > ")
        if choice in ("APPROVE", "REJECT"):
            runner.decide(state, choice == "APPROVE")
        print("Local CRM", state.phase)
    draft = state.strategy.draft_email
    if draft:
        print("\nLocal draft only. No email will be sent.")
        print(draft["recipient"], draft["subject"], draft["body"], sep="\n")
        choice = ask("Type SAVE to approve a local copy, or Enter to keep the draft unapproved > ")
        if choice == "SAVE":
            path = Path(server.get_output_dir()) / "reviewed_email.txt"
            path.write_text(
                f"To: {draft['recipient']}\nSubject: {draft['subject']}\n\n{draft['body']}\n",
                encoding="utf-8",
            )
            state.hitl_approved_email = True
            print("Saved locally", path)
        state.audit_trail.append({"step": "draft_review", "approved": state.hitl_approved_email})
    with (Path(server.get_output_dir()) / "reviews.jsonl").open("a", encoding="utf-8") as output:
        output.write(json.dumps(state.audit_trail) + "\n")


if __name__ == "__main__":
    main()
