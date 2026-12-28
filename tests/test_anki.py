import contextlib
import io
import json
import unittest
from unittest.mock import patch

from tests import paper_root
from tools import anki


class AnkiTests(unittest.TestCase):
    def setUp(self):
        papers = patch.object(anki, "PAPERS", paper_root(self))
        papers.start()
        self.addCleanup(papers.stop)
        folder = anki.PAPERS / "sample"
        folder.mkdir()
        (folder / "concept-map.json").write_text(json.dumps({"concepts": [{"id": "basis"}]}))
        self.file = folder / "flashcards.md"
        self.card = ("### basis\n- Added: 2026-01-01\n- Anki: 123\n- Verified: section 3\n\n"
                     "Q: What is $x$?\nA: Updated\n")
        self.file.write_text(self.card, encoding="utf-8")
        self.note = {"noteId": 123, "modelName": anki.MODEL,
                     "tags": ["professor", "paper::sample", "concept::basis"],
                     "fields": {"Front": {"value": "Original"}, "Back": {"value": "Old"}}}
        mock = patch.object(anki, "anki", side_effect=self.respond)
        self.api = mock.start()
        self.addCleanup(mock.stop)

    def respond(self, action, **params):
        if action == "notesInfo":
            self.assertEqual(params["notes"], [123])
            return [self.note]
        if action == "updateNoteFields":
            self.assertEqual(params["note"]["id"], 123)
            for key, value in params["note"]["fields"].items():
                self.note["fields"][key]["value"] = value
            return
        self.fail(f"unexpected call: {action}")

    def run_cli(self, *args, error=None):
        out = io.StringIO()
        with patch("sys.argv", ["anki.py", *args]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            if error:
                with self.assertRaises(SystemExit):
                    anki.main()
                self.assertIn(error, out.getvalue())
            else:
                anki.main()
        return out.getvalue()

    def test_update_uses_preview_id_and_verifies_result(self):
        result = self.run_cli("update", "sample", "123")
        self.assertIn("Original", result)
        self.assertEqual(self.api.call_count, 1)
        self.run_cli("update", "sample", "123", "--apply", result.split()[-1])
        self.assertEqual(self.note["fields"]["Front"]["value"], r"What is \(x\)?")
        self.assertEqual(self.note["fields"]["Back"]["value"], "Updated")
        self.assertEqual(self.api.call_count, 4)
        self.assertIn("Already", self.run_cli("update", "sample", "123"))
        self.assertEqual(self.card, self.file.read_text())

    def test_stale_preview_and_wrong_note_rejected(self):
        token = self.run_cli("update", "sample", "123").split()[-1]
        self.note["fields"]["Back"]["value"] = "edited elsewhere"
        self.run_cli("update", "sample", "123", "--apply", token, error="preview mismatch")
        self.note["tags"].remove("paper::sample")
        self.run_cli("update", "sample", "123", error="tags")
        self.run_cli("update", "sample", "321", error="exactly one")
        self.assertEqual(self.note["fields"]["Back"]["value"], "edited elsewhere")

    def test_push_only_verified_pending_cards_and_handles_offline(self):
        self.run_cli("push", "sample")
        self.api.assert_not_called()
        card = self.card.replace("123", "pending")
        self.file.write_text(card.replace("- Verified: section 3\n", ""))
        self.run_cli("push", "sample", error="Verified")
        self.api.assert_not_called()
        self.file.write_text(card)
        self.api.side_effect = anki.AnkiUnreachable("closed")
        self.assertIn("pending", self.run_cli("push", "sample"))
        self.assertEqual(self.file.read_text(), card)
        self.api.side_effect = [[anki.MODEL], 1, 321]
        self.run_cli("push", "sample")
        self.assertIn("- Anki: 321", self.file.read_text())

    def pending(self, *questions):
        self.file.write_text("\n".join(
            self.card.replace("123", "pending").replace("What is $x$?", question) for question in questions))

    def ids(self):
        return [card["anki"] for card in anki.parse_cards(self.file.read_text())[1]]

    def test_interrupted_push_keeps_the_ids_already_received(self):
        for stop, caught in ((anki.AnkiUnreachable("closed"), None), (KeyboardInterrupt(), KeyboardInterrupt)):
            with self.subTest(stop=type(stop).__name__):
                self.pending("One?", "Two?")
                self.api.side_effect = [[anki.MODEL], 1, 321, stop]
                with self.assertRaises(caught) if caught else contextlib.nullcontext():
                    self.run_cli("push", "sample")
                self.assertEqual(self.ids(), ["321", "pending"])

    def test_duplicate_recovers_its_id_only_from_one_identical_note(self):
        same = {"noteId": 321, "modelName": anki.MODEL, "tags": ["professor", "paper::sample", "concept::basis"],
                "fields": {"Front": {"value": "One?"}, "Back": {"value": "Updated"}}}
        edited = {**same, "fields": {**same["fields"], "Back": {"value": "Edited in Anki"}}}
        other = {**same, "tags": ["professor", "paper::other", "concept::basis"]}
        marker = "duplicate, already in Anki"
        for notes, expected in (([same], "321"), ([edited, same], "321"), ([], marker), ([edited], marker),
                                ([other], marker), ([same, {**same, "noteId": 322}], marker),
                                ([{**same, "modelName": "Basic"}], marker)):
            with self.subTest(expected=expected, notes=len(notes)):
                self.pending("One?")
                found = [[n["noteId"] for n in notes]] + ([notes] if notes else [])
                self.api.side_effect = [[anki.MODEL], 1, anki.AnkiError("cannot create note: duplicate"), *found]
                self.run_cli("push", "sample")
                self.assertEqual(self.ids(), [expected])

    def test_duplicate_never_claims_a_note_linked_to_another_card(self):
        self.pending("One?", "One?")
        same = {"noteId": 321, "modelName": anki.MODEL, "tags": ["professor", "paper::sample", "concept::basis"],
                "fields": {"Front": {"value": "One?"}, "Back": {"value": "Updated"}}}
        self.api.side_effect = [[anki.MODEL], 1, 321, anki.AnkiError("duplicate"), [321], [same]]
        self.run_cli("push", "sample")
        self.assertEqual(self.ids(), ["321", "duplicate, already in Anki"])

    def test_duplicate_stays_pending_when_the_lookup_fails(self):
        self.pending("One?")
        self.api.side_effect = [[anki.MODEL], 1, anki.AnkiError("duplicate"), anki.AnkiUnreachable("closed")]
        self.assertIn("1 pending", self.run_cli("push", "sample"))
        self.assertEqual(self.ids(), ["pending"])
