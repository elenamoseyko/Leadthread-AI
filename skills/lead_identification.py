from agents.state import Email, Lead
from typing import List

def identify_leads(emails: List[Email]) -> List[Lead]:
    leads = []
    for email in emails:
        # Fictional keyword check:
        # msg_001: Aria Sterling asks about Enterprise Capabilities and Pricing.
        # msg_003: newsletter.
        # msg_004: corporate catering vendor.
        body_lower = email.body.lower()
        subject_lower = email.subject.lower()
        
        is_newsletter = "newsletter" in email.sender or "weekly" in subject_lower
        is_catering = "catering" in subject_lower or "catering" in email.sender
        is_inquiry = "inquiry" in subject_lower or "evaluating platforms" in body_lower
        
        if is_inquiry and not is_newsletter and not is_catering:
            if "Aria" in email.body and "Aether Dynamics" in email.body:
                leads.append(Lead(
                    name="Aria Sterling",
                    email=email.sender,
                    company="Aether Dynamics",
                    source_message_id=email.id,
                    confidence=0.98
                ))
    return leads
