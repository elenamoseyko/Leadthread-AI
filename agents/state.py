from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Email:
    id: str
    sender: str
    recipient: str
    subject: str
    body: str
    timestamp: str
    attachments: List[str] = field(default_factory=list)


@dataclass
class ZoomMeeting:
    id: str
    meeting_date: str
    transcript: List[Dict[str, str]]
    summary: str
    participants: List[str] = field(default_factory=list)
    seller_names: List[str] = field(default_factory=list)
    lead_email: str = ""


@dataclass
class ProfessionalProfile:
    id: str
    name: str
    company: str
    title: str
    experience: List[str]


@dataclass
class Lead:
    name: str
    email: str
    company: str
    source_message_id: str
    confidence: float


@dataclass
class IdentityMapping:
    contact_id: str
    name: str
    emails: List[str]
    zoom_display_names: List[str]
    professional_profile_id: Optional[str]
    is_verified: bool
    confidence: float


@dataclass
class ActionItem:
    id: str
    description: str
    assigned_to: str  # "seller" | "buyer"
    due_date: Optional[str]
    source: str  # "zoom" | "email"
    evidence: str  # statement or message id
    status: str
    speaker: str = ""
    quote: str = ""
    promised_at: str = ""
    topic: str = ""
    verb: str = ""
    object_text: str = ""
    fulfillment: Optional[str] = None
    checked_messages: List[str] = field(default_factory=list)
    reason: str = ""


@dataclass
class CRMDraft:
    contact_updates: List[Dict[str, Any]] = field(default_factory=list)
    opportunity_updates: List[Dict[str, Any]] = field(default_factory=list)
    task_creations: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class StrategyRecommendation:
    next_best_action: str
    rationale: str
    draft_email: Dict[str, str]  # {"recipient": str, "subject": str, "body": str}


@dataclass
class SharedState:
    # Inputs
    emails: List[Email] = field(default_factory=list)
    zoom_meetings: List[ZoomMeeting] = field(default_factory=list)
    professional_profiles: List[ProfessionalProfile] = field(default_factory=list)

    # Processed states
    leads: List[Lead] = field(default_factory=list)
    identity_mappings: List[IdentityMapping] = field(default_factory=list)
    uncertain_mappings: List[Dict[str, Any]] = field(default_factory=list)
    action_items: List[ActionItem] = field(default_factory=list)

    # Outputs
    crm_draft: Optional[CRMDraft] = None
    strategy: Optional[StrategyRecommendation] = None

    # HITL state
    hitl_approved_identities: Dict[str, str] = field(default_factory=dict)
    hitl_approved_crm: bool = False
    hitl_approved_email: bool = False

    selected_email: str = ""
    as_of: Optional[str] = None
    phase: str = "START"
    staged_ids: List[str] = field(default_factory=list)
    timeline: List[Dict[str, str]] = field(default_factory=list)
    signals: List[Dict[str, str]] = field(default_factory=list)

    review_snapshot: str = field(default="", repr=False)
    proposed_updates: List[Dict[str, Any]] = field(default_factory=list, repr=False)

    # Audit log
    audit_trail: List[Dict[str, Any]] = field(default_factory=list)
