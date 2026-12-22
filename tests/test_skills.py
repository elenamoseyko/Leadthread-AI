import os
import unittest

from agents import state
from skills import (
    identity_resolution,
    lead_identification,
    meeting_action_extraction,
    sales_strategy,
)


class TestAgentSkills(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Set up mock objects representing our synthetic data
        cls.emails = [
            state.Email(
                id="msg_001",
                sender="aria.sterling@aetherdynamics.com",
                recipient="sales@leadthread.ai",
                subject="Inquiry: Enterprise Solutions for Aether Dynamics",
                body="Hello LeadThread Team, I am the Director of Cloud Operations at Aether Dynamics. We are evaluating platforms for our automation workflows and would love to set up a Zoom call to discuss your enterprise capabilities. Can you share details on pricing and compliance? Best, Aria",
                timestamp="2026-06-25T10:00:00Z",
            ),
            state.Email(
                id="msg_002",
                sender="james.mercer@leadthread.ai",
                recipient="aria.sterling@aetherdynamics.com",
                subject="Re: Inquiry: Enterprise Solutions for Aether Dynamics",
                body="Hi Aria, thank you for reaching out. We would love to discuss this with you. Let's schedule a Zoom call for tomorrow, June 26th, at 11 AM Eastern Time. Looking forward to it! Best, James",
                timestamp="2026-06-25T11:30:00Z",
            ),
            state.Email(
                id="msg_003",
                sender="newsletter@techinsights.com",
                recipient="sales@leadthread.ai",
                subject="Weekly Tech Insights: The Future of Serverless Architectures",
                body="Hello subscribers, in this week's issue we dive deep into serverless compute trends and how edge databases are scaling. Read more at our site...",
                timestamp="2026-06-25T13:00:00Z",
            ),
            state.Email(
                id="msg_004",
                sender="catering@bitesizefoods.com",
                recipient="sales@leadthread.ai",
                subject="Corporate Catering Packages for LeadThread Office",
                body="Hi LeadThread team, BiteSize Foods is offering discounted corporate lunch packages in your area this month. Let us know if you want a free sample platter delivered next Tuesday. Thanks, Clara",
                timestamp="2026-06-25T14:45:00Z",
            ),
            state.Email(
                id="msg_005",
                attachments=["enterprise-pricing.pdf"],
                sender="james.mercer@leadthread.ai",
                recipient="aria.sterling@aetherdynamics.com",
                subject="LeadThread Enterprise Pricing Sheet - Aether Dynamics",
                body="Hi Aria, great speaking with you and David today. As promised, I have attached our standard Enterprise pricing document detailing tier options. Please let me know if you have any questions. Best, James",
                timestamp="2026-06-26T18:00:00Z",
            ),
            state.Email(
                id="msg_006",
                sender="james.mercer@leadthread.ai",
                recipient="aria.sterling@aetherdynamics.com",
                subject="Following up: LeadThread Enterprise Pricing - Aether Dynamics",
                body="Hi Aria, I wanted to follow up and see if you and David had a chance to review the Enterprise pricing sheet I sent over last week. Let me know if you would like to schedule some time to discuss your feedback or next steps. Best, James",
                timestamp="2026-06-29T18:00:00Z",
            ),
        ]

        cls.zoom_meetings = [
            state.ZoomMeeting(
                id="zoom_101",
                meeting_date="2026-06-26T15:00:00Z",
                summary="Initial technical and commercial alignment meeting with Aether Dynamics.",
                participants=["James Mercer", "Aria Sterling", "David"],
                transcript=[
                    {
                        "id": "stmt_001",
                        "speaker": "James Mercer",
                        "text": "Hi Aria, thanks for hopping on. I see we have David here as well.",
                    },
                    {
                        "id": "stmt_002",
                        "speaker": "Aria Sterling",
                        "text": "Yes, David is joining to cover our security requirements.",
                    },
                    {
                        "id": "stmt_003",
                        "speaker": "David",
                        "text": "Hi James. We are migrating our core infrastructure to the cloud, and security is our top priority. We need to see your SOC2 Type II compliance reports and security questionnaire before moving forward.",
                    },
                    {
                        "id": "stmt_004",
                        "speaker": "James Mercer",
                        "text": "Absolutely, David. I will send over our full security documentation pack by the end of today. I'll also send our enterprise pricing details.",
                    },
                    {
                        "id": "stmt_005",
                        "speaker": "Aria Sterling",
                        "text": "Perfect. If we can get that security documentation and the pricing sheet, we will review them next week and let you know if we can proceed.",
                    },
                ],
            )
        ]

        cls.profiles = [
            state.ProfessionalProfile(
                id="prof_ariasterling",
                name="Aria Sterling",
                company="Aether Dynamics",
                title="Director of Cloud Operations",
                experience=[],
            ),
            state.ProfessionalProfile(
                id="prof_davidchen_aether",
                name="David Chen",
                company="Aether Dynamics",
                title="Principal Security Architect",
                experience=[],
            ),
            state.ProfessionalProfile(
                id="prof_davidchen_aether_spec",
                name="David Chen",
                company="Aether Dynamics",
                title="Senior Cloud Security Specialist",
                experience=[],
            ),
        ]

    def test_lead_extraction_and_exclusion(self):
        """1. Verify lead extraction works and excludes newsletters and vendors."""
        leads = lead_identification.identify_leads(self.emails)
        # Should identify exactly one lead (Aria Sterling from msg_001)
        self.assertEqual(len(leads), 1)
        lead = leads[0]
        self.assertEqual(lead.name, "Aria Sterling")
        self.assertEqual(lead.email, "aria.sterling@aetherdynamics.com")
        self.assertEqual(lead.company, "Aether Dynamics")
        self.assertEqual(lead.source_message_id, "msg_001")

        # Verify that newsletters (msg_003) and vendor emails (msg_004) are excluded
        sources = {l.source_message_id for l in leads}
        self.assertNotIn("msg_003", sources)
        self.assertNotIn("msg_004", sources)

    def test_identity_resolution(self):
        """2. Verify Aria's identity maps and David Chen matches flag for HITL approval."""
        leads = lead_identification.identify_leads(self.emails)
        mappings, uncertain_mappings = identity_resolution.resolve_identities(
            leads, self.zoom_meetings, self.profiles
        )

        # Verify Aria is resolved
        aria_mapping = next((m for m in mappings if m.name == "Aria Sterling"), None)
        self.assertIsNotNone(aria_mapping)
        self.assertEqual(aria_mapping.professional_profile_id, "prof_ariasterling")
        self.assertTrue(aria_mapping.is_verified)

        # Verify David is ambiguous
        self.assertEqual(len(uncertain_mappings), 1)
        david_uncertain = uncertain_mappings[0]
        self.assertEqual(david_uncertain["zoom_display_name"], "David")
        self.assertTrue(david_uncertain["requires_hitl_approval"])
        self.assertEqual(
            set(david_uncertain["candidate_profile_ids"]),
            {"prof_davidchen_aether", "prof_davidchen_aether_spec"},
        )

    def test_meeting_action_extraction(self):
        """3. Verify action item extraction and evidence citation retention."""
        actions = meeting_action_extraction.extract_meeting_actions(self.zoom_meetings)

        # Verify three actions extracted
        self.assertEqual(len(actions), 3)

        pricing_item = next((a for a in actions if "pricing" in a.description.lower()), None)
        self.assertIsNotNone(pricing_item)
        self.assertEqual(pricing_item.assigned_to, "seller")
        self.assertEqual(pricing_item.evidence, "stmt_004")

        security_item = next(
            (a for a in actions if "security" in a.description.lower() and a.assigned_to == "seller"),
            None,
        )
        self.assertIsNotNone(security_item)
        self.assertEqual(security_item.evidence, "stmt_004")

        review_item = next((a for a in actions if a.assigned_to == "buyer"), None)
        self.assertIsNotNone(review_item)
        self.assertEqual(review_item.evidence, "stmt_005")

    def test_sales_strategy_reconciliation(self):
        """4. Verify sales strategy reconciles completed pricing and missed security documentation."""
        actions = meeting_action_extraction.extract_meeting_actions(self.zoom_meetings)
        reconciled, crm_draft, strategy = sales_strategy.reconcile_and_recommend(self.emails, actions)

        # Verify pricing status is COMPLETED
        pricing_item = next((a for a in reconciled if "pricing" in a.description.lower()), None)
        self.assertIsNotNone(pricing_item)
        self.assertEqual(pricing_item.status, "COMPLETED")

        # Verify security status is MISSED (neither msg_005 nor msg_006 sent it)
        security_item = next(
            (
                a
                for a in reconciled
                if "security" in a.description.lower() and a.assigned_to == "seller"
            ),
            None,
        )
        self.assertIsNotNone(security_item)
        self.assertEqual(security_item.status, "MISSED")

        # Verify CRM Draft task exists
        self.assertEqual(len(crm_draft.task_creations), 1)
        self.assertEqual(
            crm_draft.task_creations[0]["description"], "Send missing security documentation pack"
        )

        # Verify Strategy next best action and rationale references msg_006 and stmt_004
        self.assertIn("stmt_004", strategy.rationale)
        self.assertIn("msg_006", strategy.rationale)
        self.assertEqual(strategy.next_best_action, "Send security documentation pack follow-up")

    def test_no_email_sending(self):
        """5. Confirm no functions import or call email sending libraries."""
        skills_dir = os.path.dirname(lead_identification.__file__)
        for file in os.listdir(skills_dir):
            if file.endswith(".py"):
                filepath = os.path.join(skills_dir, file)
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                self.assertNotIn(
                    "smtplib", content, f"Forbidden email library 'smtplib' imported in {file}"
                )
                self.assertNotIn(
                    "sendmail", content, f"Forbidden email sending logic 'sendmail' used in {file}"
                )
                self.assertNotIn(
                    "requests", content, f"Forbidden network library 'requests' imported in {file}"
                )
                self.assertNotIn(
                    "urllib", content, f"Forbidden network library 'urllib' imported in {file}"
                )


if __name__ == "__main__":
    unittest.main()
