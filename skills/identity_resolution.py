"""Restrict candidates to the lead's account. Short aliases require human review."""

import re

from agents.state import IdentityMapping


def canonical(name):
    return re.sub(r"\W+", "", name.casefold())


def resolve_identities(leads, zoom_meetings, profiles):
    mappings, uncertain = [], []
    for lead in leads:
        scope = [p for p in profiles if canonical(p.company) == canonical(lead.company)]
        speakers = {lead.name}
        for meeting in zoom_meetings:
            if meeting.lead_email and meeting.lead_email.casefold() != lead.email.casefold():
                continue
            sellers = set(meeting.seller_names)
            speakers.update(n for n in meeting.participants if n not in sellers)
        for alias in sorted(speakers):
            if not alias.strip():
                continue
            candidates = [
                p
                for p in scope
                if p.name.casefold() == alias.casefold()
                or p.name.split()[0].casefold() == alias.casefold()
            ]
            if not candidates:
                continue
            primary = alias.casefold() == lead.name.casefold()
            refs = ([lead.source_message_id] if primary else []) + [
                s["id"]
                for m in zoom_meetings
                for s in m.transcript
                if s["speaker"] == alias or re.search(r"\b" + re.escape(alias) + r"\b", s["text"])
            ]
            if len(candidates) == 1 and " " in alias.strip() and primary:
                profile = candidates[0]
                mappings.append(
                    IdentityMapping(
                        profile.id, profile.name, [lead.email], [alias], profile.id, True, 0.98
                    )
                )
            else:
                uncertain.append(
                    {
                        "zoom_display_name": alias,
                        "suspected_names": [p.name for p in candidates],
                        "candidate_profile_ids": [p.id for p in candidates],
                        "requires_hitl_approval": True,
                        "source_evidence_ids": refs,
                    }
                )
    return mappings, uncertain
