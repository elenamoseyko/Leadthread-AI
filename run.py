import sys
import os
from agents.state import SharedState
from agents.workflow import WorkflowRunner

def main():
    print("=========================================")
    print("      LeadThread AI Workflow CLI Demo    ")
    print("=========================================")
    print()

    runner = WorkflowRunner()
    state = SharedState()

    print("--- PHASE 1: Initial Workflow Run ---")
    print("Loading synthetic data and CRM records...")
    state = runner.run(state)

    # Print discoveries
    print(f"> Detected Lead: {state.leads[0].name} (Company: {state.leads[0].company}, Source: {state.leads[0].source_message_id})")
    print(f"> Resolved Identity: {state.identity_mappings[0].name} matches {state.identity_mappings[0].professional_profile_id}")
    
    if state.uncertain_mappings:
        u = state.uncertain_mappings[0]
        print(f"> WARNING: Ambiguous Identity Detected!")
        print(f"  Zoom display name: {u['zoom_display_name']}")
        print(f"  Suspected names: {u['suspected_names']}")
        print(f"  Candidate profile IDs: {u['candidate_profile_ids']}")
        print("  [Workflow Paused: Requires Human-in-the-Loop approval]")
        print()

    print("--- PHASE 2: Simulating Human Approval ---")
    print("Resolving David -> prof_davidchen_aether (Principal Security Architect)")
    state.hitl_approved_identities["David"] = "prof_davidchen_aether"
    
    print("Resuming Workflow...")
    state = runner.run(state)
    print()

    print("> Extracted Action Items:")
    for item in state.action_items:
        print(f"  - {item.description} (Assigned: {item.assigned_to}, Evidence: {item.evidence}, Status: {item.status})")
    print()

    print("> Sales Strategy Reconciliation:")
    pricing_item = next((a for a in state.action_items if "pricing" in a.description.lower()), None)
    sec_item = next((a for a in state.action_items if "security" in a.description.lower() and a.assigned_to == "seller"), None)
    
    if pricing_item:
        print(f"  - Pricing Details: {pricing_item.status} (Fulfillment: msg_005)")
    if sec_item:
        print(f"  - Security Documentation: {sec_item.status} (Omitted in msg_005 and msg_006)")
    print()

    print(f"Next Best Action: {state.strategy.next_best_action}")
    print(f"Rationale: {state.strategy.rationale}")
    print()

    final_event = state.audit_trail[-1]
    print(f"> Staged CRM Updates: {final_event['staged_update_ids']} (Written to staged_updates table)")
    print(f"> Draft Email Path: {final_event['draft_email_path']}")
    print(f"> Audit Evidence IDs: {final_event['evidence_source_ids']}")
    print()

    print("=========================================")
    print("  Demo Workflow Completed Successfully!  ")
    print("=========================================")

if __name__ == '__main__':
    # Make sure we run from workspace root
    base_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, base_dir)
    main()
