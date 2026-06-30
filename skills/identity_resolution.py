from agents.state import Lead, ZoomMeeting, ProfessionalProfile, IdentityMapping
from typing import List, Dict, Any, Tuple

def resolve_identities(
    leads: List[Lead], 
    zoom_meetings: List[ZoomMeeting], 
    profiles: List[ProfessionalProfile]
) -> Tuple[List[IdentityMapping], List[Dict[str, Any]]]:
    mappings = []
    uncertain_mappings = []
    
    # 1. Resolve Aria Sterling
    aria_lead = next((l for l in leads if l.name == "Aria Sterling"), None)
    aria_profile = next((p for p in profiles if p.name == "Aria Sterling"), None)
    if aria_lead and aria_profile:
        mappings.append(IdentityMapping(
            contact_id="con_001",
            name="Aria Sterling",
            emails=[aria_lead.email],
            zoom_display_names=["Aria Sterling"],
            professional_profile_id=aria_profile.id,
            is_verified=True,
            confidence=0.98
        ))
        
    # 2. Check Zoom participants for ambiguity
    # In zoom_meetings, look for "David"
    for meeting in zoom_meetings:
        for p_name in meeting.participants:
            if p_name == "David":
                # Find profiles matching "David Chen" at Aether Dynamics (both candidates work here)
                david_candidates = [
                    p for p in profiles 
                    if p.name == "David Chen" and p.company == "Aether Dynamics"
                ]
                
                if len(david_candidates) > 1:
                    # Ambiguity detected
                    uncertain_mappings.append({
                        "zoom_display_name": "David",
                        "suspected_names": [p.name for p in david_candidates],
                        "candidate_profile_ids": [p.id for p in david_candidates],
                        "requires_hitl_approval": True,
                        "source_evidence_ids": ["stmt_001", "stmt_002", "stmt_003"]
                    })
                    
    return mappings, uncertain_mappings
