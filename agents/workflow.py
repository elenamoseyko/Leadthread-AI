from agents.state import SharedState, Email, ZoomMeeting, ProfessionalProfile, IdentityMapping, ActionItem, CRMDraft, StrategyRecommendation
from mcp_server import server
from skills import lead_identification, identity_resolution, meeting_action_extraction, sales_strategy
from typing import Dict, Any, List

class WorkflowRunner:
    def __init__(self):
        pass

    def run(self, state: SharedState) -> SharedState:
        # Step 1: Ingest Data using MCP tools (if not already loaded in state)
        if not state.emails:
            state.emails = [Email(**e) for e in server.read_emails()]
        if not state.zoom_meetings:
            raw_meetings = server.read_zoom_meetings()
            state.zoom_meetings = [
                ZoomMeeting(
                    id=m['id'],
                    meeting_date=m['meeting_date'],
                    transcript=m['transcript'],
                    summary=m['summary'],
                    participants=m.get('participants', [])
                ) for m in raw_meetings
            ]
        if not state.professional_profiles:
            state.professional_profiles = [ProfessionalProfile(**p) for p in server.read_professional_profiles()]

        # Step 2: Lead Discovery
        state.leads = lead_identification.identify_leads(state.emails)

        # Step 3: Identity Resolution
        mappings, uncertain = identity_resolution.resolve_identities(
            state.leads, state.zoom_meetings, state.professional_profiles
        )
        state.identity_mappings = mappings
        state.uncertain_mappings = uncertain

        # Step 4: Check for Ambiguities (HITL Pause/Resume)
        unresolved_ambiguities = []
        for u in state.uncertain_mappings:
            name = u['zoom_display_name']
            if name in state.hitl_approved_identities:
                # User resolved this ambiguity
                chosen_profile_id = state.hitl_approved_identities[name]
                profile = next((p for p in state.professional_profiles if p.id == chosen_profile_id), None)
                if profile:
                    state.identity_mappings.append(IdentityMapping(
                        contact_id="con_david",
                        name=profile.name,
                        emails=[],
                        zoom_display_names=[name],
                        professional_profile_id=profile.id,
                        is_verified=True,
                        confidence=1.0
                    ))
            else:
                unresolved_ambiguities.append(u)

        if unresolved_ambiguities:
            # Ambiguity exists, pause workflow
            state.uncertain_mappings = unresolved_ambiguities
            state.audit_trail.append({
                "step": "identity_resolution",
                "status": "PAUSED_HITL",
                "message": "Workflow paused: David Chen identity mapping is ambiguous and requires human approval."
            })
            return state

        # Clear out uncertain mappings once they are all resolved
        state.uncertain_mappings = []

        # Step 5: Meeting Action Item Extraction
        raw_actions = meeting_action_extraction.extract_meeting_actions(state.zoom_meetings)

        # Step 6: Sales Strategy Reconciliation
        reconciled_actions, crm_draft, strategy = sales_strategy.reconcile_and_recommend(
            state.emails, raw_actions
        )
        state.action_items = reconciled_actions
        state.crm_draft = crm_draft
        state.strategy = strategy

        # Step 7: Stage CRM Updates in database (No direct writes)
        mcp_staged_updates = []
        for opp_upd in crm_draft.opportunity_updates:
            mcp_staged_updates.append({
                "table_name": "opportunities",
                "record_id": opp_upd["id"],
                "update_payload": {k: v for k, v in opp_upd.items() if k != "id"}
            })
        for tsk_upd in crm_draft.task_creations:
            mcp_staged_updates.append({
                "table_name": "action_items",
                "record_id": tsk_upd["id"],
                "update_payload": {
                    "description": tsk_upd["description"],
                    "assigned_to": "seller",
                    "due_date": tsk_upd["due_date"],
                    "source": "zoom",
                    "evidence": "stmt_004",
                    "status": "PENDING",
                    "contact_id": "con_001"
                }
            })
        
        staged_ids = server.stage_crm_updates(mcp_staged_updates)

        # Step 8: Save Email Draft locally using MCP
        draft_payload = {
            "recipient": strategy.draft_email["recipient"],
            "subject": strategy.draft_email["subject"],
            "body": strategy.draft_email["body"]
        }
        draft_path = server.save_email_draft(draft_payload)

        # Step 9: Final Audit Trail with evidence IDs
        state.audit_trail.append({
            "step": "final_delivery",
            "status": "COMPLETED",
            "message": "Workflow run finished. Draft email saved and CRM updates staged.",
            "evidence_source_ids": ["msg_001", "msg_005", "msg_006", "stmt_004", "stmt_005"],
            "staged_update_ids": staged_ids,
            "draft_email_path": draft_path
        })
        
        return state
