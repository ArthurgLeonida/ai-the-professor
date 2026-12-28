"""Check client routing and the shared file interface without model/API calls."""

import importlib.util
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests import paper_root

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = {"learn", "review", "visualize", "status", "new-paper", "add-source", "profile"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class ClientTests(unittest.TestCase):
    def test_both_clients_route_to_the_same_workflows(self):
        self.assertIn("@AGENTS.md", read("CLAUDE.md"))
        root = read("AGENTS.md")
        codex = read(".agents/skills/professor/SKILL.md")
        self.assertIn("tutor/workflows/", root)
        self.assertIn("tutor/workflows/", codex)
        self.assertIn("name: professor", codex)
        for name in WORKFLOWS:
            self.assertIn(name, codex)
            self.assertIn(f"`{name}`", root)
            path = f"tutor/workflows/{name}.md"
            adapter = read(f".claude/skills/{name}/SKILL.md")
            self.assertIn(f"name: {name}", adapter)
            self.assertIn(path, adapter)
            self.assertNotIn("$ARGUMENTS", read(path))
        self.assertIn("tutor/professor.md", read(".claude/output-styles/professor.md"))
        self.assertIn("tutor/professor.md", codex)

    def test_both_clients_keep_the_core_teaching_rules_in_their_instructions(self):
        style = read(".claude/output-styles/professor.md")
        settings = json.loads(read(".claude/settings.json"))
        self.assertEqual(settings["outputStyle"], "professor")
        for instructions in (style, read("AGENTS.md")):
            for rule in ("one idea per message", "150 words", "one question or task",
                         "wait for the learner's answer", "no hints before the first attempt",
                         "figure, table, equation", "main or background", "verified location"):
                self.assertIn(rule, instructions)

    def test_teaching_workflows_use_the_short_reports(self):
        for mode in ("learn", "review"):
            workflow = read(f"tutor/workflows/{mode}.md")
            self.assertIn("status <slug> --brief", workflow)
            self.assertIn(f"guide <slug> {mode}", workflow)
            self.assertIn("context <slug> <concept>", workflow)
        # Only grading a review can do without the evidence from the lesson.
        self.assertIn("context <slug> <concept> --review", read("tutor/workflows/review.md"))
        for name in ("learn", "status", "visualize"):
            self.assertNotIn("<concept> --review`", read(f"tutor/workflows/{name}.md"))
            self.assertNotIn("status <slug> --json", workflow)
            self.assertIn("**Flashcards** in `tutor/method.md`", workflow)
            self.assertIn("beyond scheduled review", workflow)
            self.assertIn("checkpoint <slug> <concept>", workflow)
        learn = read("tutor/workflows/learn.md")
        self.assertIn("lesson <slug> [concept]", learn)
        self.assertIn("guide <slug> learn --rules-only", learn)
        self.assertIn("When a check already happened", learn)
        self.assertIn("status [slug] --outcomes", read("tutor/workflows/status.md"))
        self.assertIn("--compare-from", read("tutor/workflows/status.md"))

    def test_shared_workflows_preserve_the_attempt_and_gate_review_cards(self):
        learn = read("tutor/workflows/learn.md")
        review = read("tutor/workflows/review.md")
        self.assertIn("**Review one concept** in `tutor/workflows/review.md`", learn)
        for workflow in (learn, review):
            self.assertIn("**Common grading rubric**", workflow)
            self.assertIn("neutral follow-up", workflow)
            self.assertIn("original question and the learner's first reply verbatim from the dated log", workflow)
            self.assertIn("ask only the outstanding part", workflow)
            self.assertIn("without feedback or rewording", workflow)
        self.assertIn("each concept in `warmup`", learn)
        self.assertIn("each concept in `warmup`", review)
        self.assertEqual(review.count("easy|pass|partial|fail"), 2)
        self.assertIn("Leave the review due", review)
        self.assertIn("regrade <slug> <concept>", review)
        self.assertIn("After a Pass, consider a card only on explicit request", review)
        cards = read("tutor/method.md").split("## Flashcards\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("only if the learner explicitly asks", cards)
        self.assertIn("wait for the learner to accept, edit or reject", cards)

    def test_review_checks_saved_grade_before_resuming_and_schedule_after_correction(self):
        workflow = read("tutor/workflows/review.md")
        review, correction = workflow.split("## Reconsider a grade\n")
        self.assertLess(review.index("on or before `last_review.date`"), review.index("restate the original"))
        self.assertIn("Finish step 6 using `last_review.result`, `due`", review)
        self.assertLess(correction.index("current `context`"), correction.index("regrade <slug>"))
        self.assertLess(correction.index("regrade <slug>"), correction.index("status <slug> --brief"))
        self.assertIn("Leave `--next` and the Stage date unchanged", correction)
        self.assertIn("dropped ungraded", correction)

    def test_both_clients_use_isolated_reader_instructions(self):
        for role in ("paper-reader", "background-reader"):
            path = f"tutor/readers/{role}.md"
            self.assertTrue((ROOT / path).is_file())
            self.assertIn(path, read(f".claude/agents/{role}.md"))
            config = read(f".codex/agents/{role}.toml")
            self.assertIn(path, config)
            if sys.version_info >= (3, 11):
                import tomllib
                data = tomllib.loads(config)
                self.assertEqual(data["name"], role)
                self.assertIn(path, data["developer_instructions"])

    def test_resume_in_a_new_process(self):
        root = paper_root(self)
        shutil.copytree(ROOT / "tools", root / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        paper = root / "papers" / "demo"
        lessons = paper / "lessons"
        lessons.mkdir(parents=True)
        data = {"paper": "demo", "title": "Demo", "path": ["overview"],
                "concepts": [dict(id="overview", title="Overview", kind="paper",
                                  role="Frame", summary="Explain", prerequisites=[], sources=[])]}
        (paper / "concept-map.json").write_text(json.dumps(data), encoding="utf-8")

        def run(*args):
            return subprocess.check_output([sys.executable, "-B", "tools/progress.py", *args],
                                           cwd=root, encoding="utf-8")

        run("init", "demo")
        run("start", "demo", "overview")
        run("checkpoint", "demo", "overview", "--stage", "check", "--next", "Desenhe a conexão",
            "--example", "Two filters, learner predicted the first output", "--independent", "purpose",
            "--assisted", "second filter", "--review", "boundary", "--worked", "Drawing the intermediate output",
            "--log", "irrelevant historical detail")
        run("validate", "demo")
        resume = json.loads(run("status", "demo", "--json"))
        self.assertEqual((resume["next"], resume["reason"]), ("overview", "resume"))
        brief = json.loads(run("status", "demo", "--brief"))
        self.assertEqual((brief["next"], brief["reason"]), ("overview", "resume"))
        self.assertNotIn("path", brief)
        context = json.loads(run("context", "demo", brief["next"]))
        for detail in ("Desenhe a conexão", "learner predicted the first output",
                       "Independent: purpose", "Assisted: second filter"):
            self.assertIn(detail, context["checkpoint"])
        bundle = json.loads(run("lesson", "demo"))
        self.assertEqual(bundle["schedule"], brief)
        self.assertEqual(bundle["context"], context)
        self.assertEqual(context["what_worked"], "- Drawing the intermediate output")
        self.assertNotIn("historical detail", str(context))
        run("learned", "demo", "overview", "--evidence", "new attempt passed")
        self.assertNotIn("what_worked", json.loads(run("context", "demo", "overview")))

    @unittest.skipUnless(importlib.util.find_spec("pymupdf"), "optional PDF support")
    def test_pdf_fallback_with_spaces_and_unicode(self):
        import pymupdf
        root = paper_root(self)
        folder = root / "papers" / "demo"
        folder.mkdir(parents=True)
        script = root / "tools" / "pdf.py"
        script.parent.mkdir()
        shutil.copy(ROOT / "tools" / "pdf.py", script)
        file = folder / "two pages.pdf"
        with pymupdf.open() as doc:
            doc.new_page().insert_text((60, 60), "Primeira página")
            doc.new_page().insert_text((60, 60), "Segunda")
            doc.save(file)
        args = [sys.executable, "-B", str(script), str(file), "1"]
        out = subprocess.check_output(args, encoding="utf-8")
        self.assertIn("Primeira página", out)
        self.assertNotIn("Segunda", out)
        rendered = subprocess.check_output(args + ["--render"], encoding="utf-8").strip()
        self.assertTrue(Path(rendered).is_file())
