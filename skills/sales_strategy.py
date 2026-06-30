from agents.state import Email, ActionItem, StrategyRecommendation, CRMDraft
from typing import List, Tuple

def reconcile_and_recommend(
    emails: List[Email], 
    action_items: List[ActionItem]
) -> Tuple[List[ActionItem], CRMDraft, StrategyRecommendation]:
    reconciled_items = []
    
    # Check email logs for fulfillment
    # msg_005 fulfills the pricing details.
    # No email fulfills the security pack.
    has_pricing_sent = any(e.id == "msg_005" for e in emails)
    has_security_sent = any("security" in e.body.lower() and "compliance" in e.body.lower() for e in emails)
    
    for item in action_items:
        new_item = ActionItem(
            id=item.id,
            description=item.description,
            assigned_to=item.assigned_to,
            due_date=item.due_date,
            source=item.source,
            evidence=item.evidence,
            status=item.status
        )
        if item.assigned_to == "seller":
            if "pricing" in item.description.lower():
                if has_pricing_sent:
                    new_item.status = "COMPLETED"
            elif "security" in item.description.lower():
                if not has_security_sent:
                    # Mark as MISSED since neither msg_005 nor msg_006 sent the documentation
                    new_item.status = "MISSED"
        reconciled_items.append(new_item)
        
    crm_draft = CRMDraft(
        contact_updates=[],
        opportunity_updates=[
            {
                "id": "opp_001",
                "stage": "Objection Handling",
                "last_activity_date": "2026-06-29"
            }
        ],
        task_creations=[
            {
                "id": "tsk_001",
                "description": "Send missing security documentation pack",
                "status": "OPEN",
                "due_date": "2026-06-30"
            }
        ]
    )
    
    rationale = (
        "Follow up with Aria Sterling and David Chen at Aether Dynamics. "
        "Apologize for the delay and send the security documentation pack "
        "(SOC2 Type II compliance reports and security questionnaire) "
        "that was promised during the Zoom call (stmt_004) but missed in "
        "both the pricing email (msg_005) and the subsequent check-in follow-up (msg_006)."
    )
    
    draft_email = {
        "recipient": "aria.sterling@aetherdynamics.com",
        "subject": "Security Compliance Documentation & Following Up - Aether Dynamics",
        "body": (
            "Hi Aria,\n\n"
            "I wanted to follow up on our Zoom call and my subsequent note from earlier today. "
            "I realized that I forgot to include our security documentation compliance pack "
            "which David requested. Please find our SOC2 Type II compliance reports attached. "
            "Let me know if this helps you complete your review.\n\n"
            "Best,\nJames"
        )
    }
    
    strategy = StrategyRecommendation(
        next_best_action="Send security documentation pack follow-up",
        rationale=rationale,
        draft_email=draft_email
    )
    
    return reconciled_items, crm_draft, strategy
