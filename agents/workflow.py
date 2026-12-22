"""One account per run. Unresolved contacts and unreviewed changes stay pending."""

import json
from dataclasses import asdict

from agents.state import (
    Email,
    IdentityMapping,
    ProfessionalProfile,
    SharedState,
    ZoomMeeting,
)
from mcp_server import server
from skills.identity_resolution import resolve_identities
from skills.lead_identification import address, identify_leads
from skills.meeting_action_extraction import (
    extract_meeting_actions,
    extract_signals,
    utc,
)
from skills.sales_strategy import reconcile_and_recommend


def sources(state):
    rows = [s for m in state.zoom_meetings for s in m.transcript]
    ids = [r["id"] for r in rows] + [e.id for e in state.emails]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Each email and statement needs a unique source ID")
    return {r["id"]: r for r in rows}, {e.id: e for e in state.emails}


def check_evidence(state):
    statements, messages = sources(state)
    cited = [lead.source_message_id for lead in state.leads]
    for action in state.action_items:
        line = statements.get(action.evidence)
        if not line or action.quote != line["text"] or action.speaker != line["speaker"]:
            raise ValueError("Missing or mismatched commitment evidence")
        if action.status == "COMPLETED" and not action.fulfillment:
            raise ValueError("Completed action without evidence")
        if action.fulfillment and action.fulfillment not in action.checked_messages:
            raise ValueError("Delivery is outside the reviewed thread")
        if any(ref not in messages for ref in action.checked_messages):
            raise ValueError("Unknown message reference")
        cited.extend([action.evidence, *action.checked_messages])
    if any(ref not in messages for ref in cited[: len(state.leads)]):
        raise ValueError("Missing lead evidence")
    return list(dict.fromkeys(cited))


def snapshot(state):
    """Bind approval to the same input, analysis and batch that the reviewer saw."""
    data = asdict(state)
    for key in ("audit_trail", "review_snapshot", "hitl_approved_email"):
        data.pop(key)
    return json.dumps(data, sort_keys=True)


def source_state():
    return SharedState(
        emails=[Email(**e) for e in server.read_emails()],
        zoom_meetings=[ZoomMeeting(**m) for m in server.read_zoom_meetings()],
        professional_profiles=[ProfessionalProfile(**p) for p in server.read_professional_profiles()],
    )


def thread(state, lead):
    single = len(state.leads) == 1
    state.leads = [lead]
    state.emails = [e for e in state.emails if lead.email in (address(e.sender), address(e.recipient))]
    state.zoom_meetings = [
        m
        for m in state.zoom_meetings
        if (
            m.lead_email.casefold() == lead.email
            if m.lead_email
            else single or lead.name in m.participants
        )
    ]
    state.timeline = sorted(
        [{"time": e.timestamp, "id": e.id, "event": e.subject} for e in state.emails]
        + [{"time": m.meeting_date, "id": m.id, "event": m.summary} for m in state.zoom_meetings],
        key=lambda row: utc(row["time"]),
    )


class WorkflowRunner:
    def run(self, state: SharedState, *, preview=False):
        if state.phase in {"PREVIEW", "STAGED", "APPROVED", "REJECTED"}:
            return state
        if state.phase == "START" and not any(
            (state.emails, state.zoom_meetings, state.professional_profiles)
        ):
            state = source_state()
        if state.as_of:
            state.emails = [e for e in state.emails if utc(e.timestamp) <= utc(state.as_of)]
            state.zoom_meetings = [
                m for m in state.zoom_meetings if utc(m.meeting_date) <= utc(state.as_of)
            ]
        sources(state)
        state.leads = identify_leads(state.emails)
        if not state.leads:
            state.phase = "NO_LEAD"
            return state
        if len(state.leads) > 1 and not state.selected_email:
            state.phase = "CHOOSE_LEAD"
            return state
        lead = (
            next((l for l in state.leads if l.email == state.selected_email), None)
            if state.selected_email
            else state.leads[0]
        )
        if not lead:
            raise ValueError("Choose an account from the current inbox")
        thread(state, lead)
        mappings, uncertain = resolve_identities(
            state.leads, state.zoom_meetings, state.professional_profiles
        )
        state.identity_mappings, state.uncertain_mappings = mappings, []
        for conflict in uncertain:
            alias = conflict["zoom_display_name"]
            choice = state.hitl_approved_identities.get(alias)
            if not choice:
                state.uncertain_mappings.append(conflict)
                continue
            if choice not in conflict["candidate_profile_ids"]:
                raise ValueError("Choose one of the displayed candidates")
            profile = next(p for p in state.professional_profiles if p.id == choice)
            mappings.append(IdentityMapping(profile.id, profile.name, [], [alias], choice, True, 1.0))
            state.audit_trail.append({"step": "identity_review", "alias": alias, "profile_id": choice})
        if state.uncertain_mappings:
            state.phase = "IDENTITY"
            state.audit_trail.append(
                {
                    "step": "identity_resolution",
                    "status": "PAUSED_HITL",
                    "message": "An ambiguous identity needs review.",
                }
            )
            return state

        state.signals = extract_signals(state.zoom_meetings)
        raw = extract_meeting_actions(state.zoom_meetings)
        contact, opp_id = None, None
        if not preview:
            contacts = server.get_crm_records("contacts", {"email": lead.email})
            if len(contacts) == 1:
                contact = contacts[0]
                opportunities = server.get_crm_records(
                    "opportunities", {"account_id": contact["account_id"]}
                )
                if len(opportunities) == 1 and opportunities[0]["stage"] == "Discovery":
                    opp_id = opportunities[0]["id"]
        state.action_items, draft, strategy = reconcile_and_recommend(
            state.emails, raw, lead=lead, as_of=state.as_of, opportunity_id=opp_id
        )
        state.crm_draft, state.strategy = draft, strategy
        refs = check_evidence(state)
        state.phase = "PREVIEW"
        event = {"step": "analysis", "status": "COMPLETED", "evidence_source_ids": refs}
        if not preview:
            updates = [
                {
                    "table_name": "opportunities",
                    "record_id": p["id"],
                    "update_payload": {k: v for k, v in p.items() if k != "id"},
                }
                for p in draft.opportunity_updates
            ]
            if contact:
                for task in draft.task_creations:
                    if server.get_crm_records("action_items", {"id": task["id"]}):
                        event.setdefault("existing_tasks", []).append(task["id"])
                        continue
                    updates.append(
                        {
                            "table_name": "action_items",
                            "record_id": task["id"],
                            "update_payload": {
                                **{k: v for k, v in task.items() if k != "id"},
                                "assigned_to": "seller",
                                "due_date": None,
                                "contact_id": contact["id"],
                                "status": "PENDING",
                            },
                        }
                    )
            elif draft.task_creations:
                event["warning"] = "No matching local CRM contact. No changes staged."
            if strategy.draft_email:
                event["draft_email_path"] = server.save_email_draft(strategy.draft_email)
            if updates:
                state.proposed_updates = updates
                state.staged_ids = server.stage_crm_updates(updates)
                event["staged_update_ids"] = list(state.staged_ids)
                state.phase = "STAGED"
                state.review_snapshot = snapshot(state)
        state.audit_trail.append(event)
        return state

    def decide(self, state, approved):
        if state.phase != "STAGED" or type(approved) is not bool:
            raise ValueError("Expected an explicit decision on pending changes")
        if state.review_snapshot != snapshot(state):
            raise ValueError("Inputs or proposed changes have changed. Analyze again before review.")
        if approved:
            check_evidence(state)
            server.commit_crm_updates(state.staged_ids, approved=True, expected=state.proposed_updates)
        else:
            server.reject_crm_updates(state.staged_ids, expected=state.proposed_updates)
        state.hitl_approved_crm = approved
        state.phase = "APPROVED" if approved else "REJECTED"
        state.audit_trail.append(
            {"step": "crm_review", "status": state.phase, "ids": list(state.staged_ids)}
        )
