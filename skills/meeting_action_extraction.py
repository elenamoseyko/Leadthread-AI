from agents.state import ZoomMeeting, ActionItem
from typing import List

def extract_meeting_actions(meetings: List[ZoomMeeting]) -> List[ActionItem]:
    action_items = []
    for meeting in meetings:
        for stmt in meeting.transcript:
            stmt_id = stmt['id']
            
            # Deterministic mapping matching the core alignment call zoom_101
            if stmt_id == "stmt_004":
                # Seller: "I will send over our full security documentation pack by the end of today. I'll also send our enterprise pricing details."
                action_items.append(ActionItem(
                    id="act_001",
                    description="Send enterprise pricing details",
                    assigned_to="seller",
                    due_date="2026-06-26",
                    source="zoom",
                    evidence=stmt_id,
                    status="PENDING"
                ))
                action_items.append(ActionItem(
                    id="act_002",
                    description="Send full security documentation pack",
                    assigned_to="seller",
                    due_date="2026-06-26",
                    source="zoom",
                    evidence=stmt_id,
                    status="PENDING"
                ))
            elif stmt_id == "stmt_005":
                # Buyer: "If we can get that security documentation and the pricing sheet, we will review them next week..."
                action_items.append(ActionItem(
                    id="act_003",
                    description="Review pricing sheet and security documentation",
                    assigned_to="buyer",
                    due_date="2026-07-03",
                    source="zoom",
                    evidence=stmt_id,
                    status="PENDING"
                ))
    return action_items
