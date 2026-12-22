"""Build public demo inputs from synthetic fixtures. Never export the working CRM."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / "data" / (name + ".json")).read_text(encoding="utf-8"))


def build_cases():
    meeting = read("zoom_meetings")[0]
    case = {
        "company": "Aether Dynamics",
        "seller": meeting["seller_names"][0],
        "lead": "Aria Sterling",
        "email": meeting["lead_email"],
        "meeting": meeting,
        "profiles": read("professional_profiles"),
        "messages": [
            m for m in read("emails_inbox") if meeting["lead_email"] in (m["sender"], m["recipient"])
        ],
        "asOf": "2026-06-29T19:00:00Z",
    }
    data = [case]
    for seed in read("scenarios"):
        lead = seed["lead"]
        email = seed["email"]
        seller = seed["seller"]
        date = seed["date"]
        messages = [
            {
                "id": "inquiry",
                "sender": email,
                "recipient": "sales@leadthread.ai",
                "subject": "Pricing inquiry for " + seed["company"],
                "body": f"I'm {lead} at {seed['company']}. Could you share information on pricing and a demo?",
                "timestamp": date + "T09:00:00Z",
            }
        ]
        for i, (sent, subject, body, files) in enumerate(seed["outbound"]):
            messages.append(
                {
                    "id": f"outbound-{i + 1}",
                    "sender": seller.lower().replace(" ", ".") + "@leadthread.ai",
                    "recipient": email,
                    "subject": subject,
                    "body": body,
                    "timestamp": sent + "T17:00:00Z",
                    "attachments": files,
                }
            )
        meeting = {
            "id": "intro-call",
            "lead_email": email,
            "seller_names": [seller],
            "summary": seed["summary"],
            "meeting_date": date + "T12:00:00Z",
            "participants": [seller, lead],
            "transcript": [
                {"id": f"line-{i + 1}", "speaker": [seller, lead][role], "text": text}
                for i, (role, text) in enumerate(seed["lines"])
            ],
        }
        data.append(
            {
                "company": seed["company"],
                "lead": lead,
                "email": email,
                "seller": seller,
                "meeting": meeting,
                "messages": messages,
                "asOf": seed["asOf"] + "T20:00:00Z",
                "profiles": [
                    {
                        "id": "lead",
                        "name": lead,
                        "company": seed["company"],
                        "title": "Head of operations",
                        "experience": [],
                    }
                ],
            }
        )
    return data


if __name__ == "__main__":
    path = ROOT / "docs" / "cases.json"
    path.write_text(json.dumps(build_cases(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
