"""Discover inbound buying intent, restricted to a configured sales inbox."""

import re
from email.utils import parseaddr

from agents.state import Lead

INTENT = re.compile(
    r"\b(?:pricing|sales inquiry|request for (?:proposal|quote)|evaluating|interested in|"
    r"inquiry|demo|quotation|quote|trial|procurement|purchase|enterprise plans?|enterprise solutions?)\b",
    re.I,
)
SKIP = re.compile(r"\b(?:newsletter|unsubscribe|weekly digest|no-reply|noreply|catering)\b", re.I)


def address(value):
    return parseaddr(value)[1].casefold().strip()


def identify_leads(emails, inbox=None):
    leads = {}
    inbox = address(inbox) if inbox else None
    for message in sorted(emails, key=lambda m: m.timestamp):
        sender = address(message.sender)
        target = address(message.recipient)
        if not sender or "@" not in sender or sender in leads:
            continue
        sales_alias = target.partition("@")[0] in {"sales", "hello", "info", "inquiries", "team"}
        if (inbox and target != inbox) or (not inbox and not sales_alias):
            continue
        if sender.partition("@")[2] == target.partition("@")[2]:
            continue
        text = message.subject + " " + message.body
        if SKIP.search(sender + " " + text) or not INTENT.search(text):
            continue
        company = re.search(
            r"\b(?:at|from|with|for)\s+([A-Z][\w&'-]*(?: [A-Z][\w&'-]*){0,4})", message.body
        )
        if not company:
            company = re.search(r"\bfor\s+([A-Z][\w&'-]*(?: [A-Z][\w&'-]*){0,4})", message.subject)
        local, domain = sender.split("@", 1)
        name = parseaddr(message.sender)[0] or re.sub(r"[._+-]+", " ", local).title()
        organization = company.group(1) if company else domain.split(".")[0].title()
        leads[sender] = Lead(name, sender, organization, message.id, 0.95 if company else 0.75)
    return list(leads.values())
