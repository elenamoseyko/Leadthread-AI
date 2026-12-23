"""Independent checks for the release fixtures, scorer and evidence boundaries."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agents.state import ZoomMeeting
from skills.meeting_action_extraction import extract_meeting_actions, promises
from tools import compare as bench
from tools.build_cases import build_cases


class TestLanguage(unittest.TestCase):
    def test_original_miss_keeps_citation_and_deadline(self):
        data = build_cases()[0]["meeting"]
        for prefix in [
            "I'll get you",
            "I will get you",
            "I’ll send over",
            "We’ll pass along",
        ]:
            text = f"{prefix} our full security documentation pack by the end of today."
            data["transcript"][3]["text"] = text
            result = extract_meeting_actions([ZoomMeeting(**data)])[0]
            self.assertEqual(
                (
                    result.topic,
                    result.assigned_to,
                    result.evidence,
                    result.quote,
                    result.due_date,
                ),
                ("security", "seller", "stmt_004", text, "2026-06-26"),
            )

    def test_actions_are_not_created_for_uncertain_or_quoted_language(self):
        for text in [
            "If legal signs off, I'll send the proposal.",
            "I'll send you a price sheet only if we get written approval.",
            "She said “I'll get you the contract” on Monday.",
            "I might get you a copy tomorrow.",
            "We won't send you the deck.",
            "Could you get us a price list?",
            "I will get you to review the invoice.",
            "Once we have approval, we will sign the contract.",
        ]:
            self.assertEqual(list(promises(text)), [], text)

    def test_two_dates_and_no_false_transfer(self):
        self.assertEqual(
            [
                (topic, due)
                for _, topic, _, due in promises(
                    "I'll get you the contract today and pricing tomorrow."
                )
            ],
            [("contract", "today"), ("pricing", "tomorrow")],
        )
        self.assertEqual(
            next(promises("I will get back to you about the NDA."))[0], "get back"
        )


class TestComparison(unittest.TestCase):
    def test_reference_and_replay_agree_on_scope(self):
        rows = bench.examples()
        replay = json.loads(bench.REPLAY.read_text())
        self.assertEqual(replay["prompt"], bench.PROMPT)
        self.assertEqual(replay["grammar"], bench.GRAMMAR)
        self.assertEqual(replay["weights_sha256"], bench.MODEL_SHA)
        self.assertEqual(len({r["text"] for r in rows}), 120)
        self.assertEqual(len({r["account"] for r in rows}), 20)
        self.assertEqual(sum(len(t["expected"]) for t in rows), 101)
        a, b = (
            {r["account"] for r in rows if r["split"] == s}
            for s in ("Challenge", "Development")
        )
        self.assertFalse(a & b)
        self.assertTrue(
            all(
                v["usage"]["total_tokens"]
                == v["usage"]["completion_tokens"] + v["usage"]["prompt_tokens"]
                for v in replay["outputs"].values()
            )
        )

    def test_challenge_totals(self):
        data = [r for r in bench.examples() if r["split"] == "Challenge"]
        self.assertEqual(len(data), 30)
        old = json.loads((bench.ROOT / "docs/original-rules.json").read_text())
        self.assertEqual(old["input_sha256"], bench.digest(bench.DATA))
        for preds, counts in [
            (old["outputs"], (15, 2, 10)),
            ({r["id"]: bench.rules_for(r["text"]) for r in data}, (21, 1, 4)),
            (bench.read_predictions(bench.REPLAY), (14, 26, 11)),
        ]:
            s = bench.totals(data, preds)
            self.assertEqual((s["matched"], s["extra"], s["missed"]), counts)

    def test_wrong_pair_and_duplicate_are_extras(self):
        rows = [{"id": "line", "expected": ["sign:contract", "send:deck"]}]
        out = bench.totals(rows, {"line": ["send:deck", "send:deck", "sign:nda"]})
        self.assertEqual((out["matched"], out["extra"], out["missed"]), (1, 2, 1))
        self.assertIsNone(bench.totals([], {})["precision"])

    def test_invalid_or_stale_response_is_rejected(self):
        for raw in ["send:unlisted", "approve:nda", "NONE,sign:nda", ""]:
            with self.assertRaises(ValueError):
                bench.validate(bench.decode(raw))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "replay.json"
            p.write_text('{"input_sha256":"stale","outputs":{}}')
            with self.assertRaises(ValueError):
                bench.read_predictions(p)

    def test_only_text_reaches_model(self):
        row = bench.examples()[0]
        with (
            patch.object(bench, "examples", return_value=[row]),
            patch.object(bench, "predict") as predict,
            patch.dict(
                "sys.modules", {"llama_cpp": type("Fake", (), {"__version__": "test"})}
            ),
            patch.object(bench, "local_model", return_value="local"),
            patch("builtins.print"),
        ):
            predict.return_value = {"raw": "NONE"}
            bench.generate(Path("unused"), 1)
            predict.assert_called_once_with("local", row["text"])
