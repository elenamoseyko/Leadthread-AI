"""Text-first English commitment extraction. IDs are used for attribution only."""

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from agents.state import ActionItem

RULES = json.loads(
    (Path(__file__).resolve().parents[1] / "docs/grammar.json").read_text(encoding="utf-8")
)
INTENT = re.compile(RULES["commit"], re.I)
VERB = re.compile(r"^(" + RULES["verbs"] + r")\b\s*(?:over\s+)?", re.I)
REWRITES = [(re.compile(pattern, re.I), value) for pattern, value in RULES["rewrite"]]
WHEN = re.compile(RULES["time"], re.I)
TOPICS = {k: re.compile(r"\b(?:" + row[1] + r")\b", re.I) for k, row in RULES["topics"].items()}
WEEK = "monday tuesday wednesday thursday friday saturday sunday".split()


def utc(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt.replace(tzinfo=dt.tzinfo or timezone.utc).astimezone(timezone.utc)


def due_day(phrase, start):
    if not phrase:
        return None
    day = utc(start).date()
    word = phrase.lower()
    if re.fullmatch(r"\d{4}-\d\d-\d\d", word):
        try:
            return date.fromisoformat(word).isoformat()
        except ValueError:
            return None
    if word.split()[-1] in WEEK:
        days = (WEEK.index(word.split()[-1]) - day.weekday()) % 7
        if word.startswith("next "):
            days = 7 - day.weekday() + WEEK.index(word.split()[-1])
    elif word[0].isdigit():
        days = int(word.split()[0])
    else:
        days = {"tomorrow": 1, "next week": 7}.get(word, 0)
    return (day + timedelta(days=days)).isoformat()


def topics(text):
    found = [(m.start(), key) for key, pattern in TOPICS.items() if (m := pattern.search(text))]
    keys = [key for _, key in sorted(found)]
    if "dpa" in keys and "contract" in keys and "contract" not in text.lower():
        keys.remove("contract")
    if "nda" in keys and "contract" in keys and "contract" not in text.lower():
        keys.remove("contract")
    return keys


def clean_object(text):
    text = WHEN.sub("", text)
    text = re.split(
        r"\s+(?:so that|once|as soon as|and let you know|if we|if you|after we)\b", text, flags=re.I
    )[0]
    text = re.sub(
        r"^(?:(?:you|you all|them|over|our|your|the|a|an|my|both|full)\s+)+",
        "",
        text.strip(),
        flags=re.I,
    )
    return text.strip(" ,;-.")


def promises(text):
    """Split statements into promises, including lists and conjoined verbs."""
    text = re.sub(RULES["quoted_promise"], "", text.replace("’", "'"), flags=re.I)
    for sentence in re.findall(r"[^.!?;\n]+[.!?;]?", text):
        if sentence.endswith("?") or re.search(RULES["uncertain"], sentence, re.I):
            continue
        sentence = " ".join(sentence.split())
        for pattern, replacement in REWRITES:
            sentence = pattern.sub(replacement, sentence)
        parts = INTENT.split(sentence)
        for phrase in parts[1:]:
            if not VERB.match(phrase):
                continue
            clauses = re.split(
                r"\s*(?:,|\band\b|\bthen\b)\s+(?=(?:" + RULES["verbs"] + r")\b)", phrase, flags=re.I
            )
            for clause in clauses:
                match = VERB.match(clause)
                if not match:
                    continue
                verb = match[1].lower()
                obj = clause[match.end() :]
                obj = re.split(r"\b(?:but|except|although|and not|and won't)\b", obj, flags=re.I)[0]
                if re.search(r"\b(?:nothing|neither|never|no|not|instead of)\b", obj, re.I):
                    continue
                if verb in RULES["transfer"]:
                    obj = re.sub(RULES["transfer_tail"], "", obj, flags=re.I)
                deadline = WHEN.search(obj)
                pieces = (
                    re.split(r",\s*(?:and\s+)?|\s+and\s+", obj, flags=re.I)
                    if verb in RULES["transfer"]
                    else [obj]
                )
                for piece in pieces:
                    if not piece.strip(" ,;-."):
                        continue
                    label = clean_object(piece)
                    if not label or label.lower() in {"you", "it", "them", "that", "these"}:
                        label = "requested materials" if verb == "review" else ""
                    if not label:
                        continue
                    key = next(iter(topics(label)), "")
                    # Keep the source phrase for unknown deliverables.
                    if key:
                        label = RULES["topics"][key][0]
                    part_due = WHEN.search(piece) or deadline
                    yield verb, key, label, part_due[1] if part_due else None


def extract_meeting_actions(meetings):
    items = []
    for meeting in meetings:
        sellers = meeting.seller_names or meeting.participants[:1]
        for statement in meeting.transcript:
            name, text, ref = statement["speaker"], statement["text"], statement["id"]
            role = statement.get("role") or ("seller" if name in sellers else "buyer")
            seen = set()
            for verb, key, label, deadline in promises(text):
                if (verb, label) in seen:
                    continue
                seen.add((verb, label))
                identifier = uuid5(NAMESPACE_URL, f"{meeting.id}|{ref}|{verb}|{label}")
                items.append(
                    ActionItem(
                        id="act_" + identifier.hex,
                        description=f"{verb.capitalize()} {label}",
                        assigned_to=role,
                        source="zoom",
                        evidence=ref,
                        status="PENDING",
                        due_date=due_day(deadline, meeting.meeting_date),
                        speaker=name,
                        quote=text,
                        promised_at=meeting.meeting_date,
                        topic=key,
                        verb=verb,
                        object_text=label,
                    )
                )
    return items


def extract_signals(meetings):
    """Show buyer needs and blockers verbatim. They are not promises."""
    signals = []
    for meeting in meetings:
        for line in meeting.transcript:
            if line["speaker"] in (meeting.seller_names or meeting.participants[:1]):
                continue
            for text in re.split(r"(?<=[.!?])\s+", line["text"]):
                if re.search(
                    r"\b(need|require|blocker|concern|before moving|cannot proceed)\b", text, re.I
                ):
                    signals.append({"speaker": line["speaker"], "quote": text, "evidence": line["id"]})
    return signals
