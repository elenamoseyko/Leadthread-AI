"""Reconcile each obligation with later messages on the same account."""

import re
from dataclasses import replace

from agents.state import CRMDraft, StrategyRecommendation
from skills.lead_identification import address, identify_leads
from skills.meeting_action_extraction import RULES, topics, utc


def matches(item, text):
    if item.topic:
        return item.topic in topics(text.replace("_", " ").replace("-", " "))
    words = {w for w in re.findall(r"[a-z0-9]+", item.object_text.lower()) if len(w) > 2}
    return bool(words) and words.issubset(set(re.findall(r"[a-z0-9]+", text.lower())))


def delivery(item, message):
    """Require positive, topic-specific evidence. An unsupported attachment claim is flagged."""
    transfer = item.verb in RULES["transfer"]
    if transfer and any(matches(item, filename) for filename in message.attachments):
        return "COMPLETED", "Matching attachment recorded"
    proof = RULES["delivery"] if transfer else RULES["done"].get(item.verb)
    if not proof:
        return None
    body = re.split(RULES["quoted"], message.body, maxsplit=1, flags=re.I | re.M)[0]
    for clause in re.split(r"[.!;\n]|\bbut\b", body.replace("’", "'"), flags=re.I):
        if "?" in clause or re.search(RULES["negative"], clause, re.I) or not matches(item, clause):
            continue
        if not re.search(r"\b(?:" + proof + r")\b", clause, re.I):
            continue
        if transfer and re.search(r"\b(?:attached|enclosed|attachment)\b", clause, re.I):
            return "REVIEW", "Attachment mentioned without matching file metadata"
        return "COMPLETED", "Delivery reported in a later message"
    return None


def reconcile(item, emails, lead, seller_domain, as_of):
    a = replace(item, fulfillment=None, checked_messages=[], status="PENDING")
    if not lead or not a.promised_at:
        a.status, a.reason = "REVIEW", "Confirm the account and date"
        return a
    for msg in sorted(emails, key=lambda e: utc(e.timestamp)):
        if not utc(a.promised_at) < utc(msg.timestamp) <= as_of:
            continue
        sender, recipient = address(msg.sender), address(msg.recipient)
        seller, buyer = (sender, recipient) if a.assigned_to == "seller" else (recipient, sender)
        if buyer != lead.email or seller.partition("@")[2] != seller_domain:
            continue
        a.checked_messages.append(msg.id)
        outcome = delivery(a, msg)
        if outcome and a.status != "COMPLETED":
            a.status, a.reason = outcome
            a.fulfillment = msg.id
    if a.fulfillment:
        return a
    if a.due_date and a.due_date < as_of.date().isoformat():
        a.status, a.reason = "MISSED", "Past due with no matching delivery in this thread"
    else:
        a.reason = "Deadline has not passed" if a.due_date else "No explicit deadline"
    return a


def reconcile_and_recommend(emails, action_items, *, lead=None, as_of=None, opportunity_id=None):
    candidates = identify_leads(emails) if lead is None else [lead]
    lead = candidates[0] if len(candidates) == 1 else None
    inquiry = next((m for m in emails if lead and m.id == lead.source_message_id), None)
    domain = address(inquiry.recipient).partition("@")[2] if inquiry else ""
    dates = [e.timestamp for e in emails] + [a.promised_at for a in action_items if a.promised_at]
    cutoff = utc(as_of) if as_of else max((utc(d) for d in dates), default=None)
    items = [reconcile(a, emails, lead, domain, cutoff) for a in action_items]
    draft = CRMDraft()
    missing = [a for a in items if a.status == "MISSED" and a.assigned_to == "seller"]
    uncertain = [a for a in items if a.status == "REVIEW"]
    if not missing or not lead:
        advice = "Verify delivery evidence" if uncertain else "Monitor open commitments"
        if not items:
            advice = "No explicit commitments found"
        return items, draft, StrategyRecommendation(advice, "No overdue seller follow-up to draft.", {})
    if opportunity_id:
        draft.opportunity_updates.append(
            {
                "id": opportunity_id,
                "stage": "Objection Handling",
                "last_activity_date": max(
                    (
                        utc(m.timestamp)
                        for m in emails
                        if utc(m.timestamp) <= cutoff
                        and lead.email in (address(m.sender), address(m.recipient))
                    ),
                    default=cutoff,
                )
                .date()
                .isoformat(),
            }
        )
    for a in missing:
        draft.task_creations.append(
            {
                "id": "follow_" + a.id,
                "description": f"{a.verb.capitalize()} missing {a.object_text}",
                "evidence": a.evidence,
                "source": a.source,
            }
        )
    refs = list(dict.fromkeys(ref for a in missing for ref in [a.evidence, *a.checked_messages]))
    objects = " and ".join(a.object_text for a in missing)
    sender = missing[0].speaker.split()[0] if missing[0].speaker else "Sales team"
    body = (
        f"Hi {lead.name.split()[0]},\n\nI’m following up on the {objects}. "
        "Could you confirm what you’ve received so far? I’ll check on any outstanding items.\n\n"
        f"Best,\n{sender}"
    )
    strategy = StrategyRecommendation(
        next_best_action=f"Send {objects} follow-up",
        rationale=f"No matching delivery for {objects} in the available thread. Sources include "
        + ", ".join(refs),
        draft_email={"recipient": lead.email, "subject": "Following up on " + objects, "body": body},
    )
    return items, draft, strategy
