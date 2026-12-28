import contextlib
import datetime as dt
import io
import json
import shutil
import sys
import unittest
from unittest.mock import patch

from tests import paper_root
from tools import progress


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.root = paper_root(self)
        papers = patch.object(progress, "PAPERS", self.root)
        papers.start()
        self.addCleanup(papers.stop)
        self.folder = self.root / "sample"
        self.folder.mkdir()
        self.file = self.folder / "progress.json"
        ids = ["overview", "basis", "method", "result"]
        self.data = {
            "paper": "sample", "title": "Sample", "path": ids,
            "concepts": [dict(id=key, title=key, summary="Explain", role="Build",
                              kind="background" if key == "basis" else "paper",
                              prerequisites=ids[max(0, i-1):i], sources=[])
                         for i, key in enumerate(ids)]
        }
        self.write("concept-map.json", self.data)

    def write(self, name, obj):
        (self.folder / name).write_text(json.dumps(obj), encoding="utf-8")

    def run_cli(self, *args, day=1, error=None):
        out, err = io.StringIO(), io.StringIO()
        before = self.file.read_bytes() if self.file.exists() else None
        argv = ["progress.py", *args, "--date", f"2026-01-{day:02}"]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if error:
                with self.assertRaises(SystemExit) as caught:
                    progress.main()
                self.assertNotEqual(caught.exception.code, 0)
                self.assertIn(error, err.getvalue() + out.getvalue())
                self.assertEqual(before, self.file.read_bytes() if self.file.exists() else None)
            else:
                progress.main()
        return out.getvalue()

    def status(self, day=1):
        return json.loads(self.run_cli("status", "sample", "--json", day=day))

    def learn(self, key="overview", **kwargs):
        self.run_cli("learned", "sample", key, "--evidence", "independently", **kwargs)

    def entry(self):
        return json.loads(self.file.read_text(encoding="utf-8"))["concepts"]["overview"]

    def test_setup_resume_placement_and_legacy(self):
        self.assertEqual(self.status()["setup"], "incomplete")
        self.run_cli("init", "sample", "--placement")
        self.run_cli("finish-setup", "sample", error="basis")
        self.run_cli("start", "sample", "overview", error="placement")
        self.run_cli("learned", "sample", "basis", "--placement", "--evidence", "solved")
        self.run_cli("init", "sample")
        self.assertEqual(self.status()["placed"], ["basis"])
        self.run_cli("finish-setup", "sample")
        self.assertEqual(self.status()["next_due"], "2026-01-08")
        self.assertEqual(self.status()["next"], "overview")
        old = json.loads(self.file.read_text())
        del old["setup"]
        self.write("progress.json", old)
        self.assertEqual(self.status()["setup"], "ready")
        self.assertEqual(json.loads(self.run_cli("status", "--json")), [self.status()])

    def test_placement_prediction(self):
        self.run_cli("init", "sample", "--placement")
        self.run_cli("note", "sample", "basis", "--evidence", "private")
        self.run_cli("finish-setup", "sample")
        self.learn()
        self.assertNotIn("private", str(self.status()))
        self.assertNotIn("private", self.run_cli("status", "sample"))
        self.assertIn("private", self.run_cli("context", "sample", "basis"))

    def test_consecutive_failures(self):
        self.run_cli("init", "sample")
        self.learn()
        for day, grade in ((2, "fail"), (3, "partial"), (5, "fail")):
            self.run_cli("review", "sample", "overview", grade, day=day)
        self.assertEqual(self.entry()["review"]["lapses_in_a_row"], 1)
        self.run_cli("review", "sample", "overview", "fail", day=6)
        self.assertEqual(self.entry()["status"], "in-progress")
        self.assertNotIn("review", self.entry())
        context = json.loads(self.run_cli("context", "sample", "overview", day=6))
        self.assertIsNone(context["due"])
        self.assertEqual(context["last_review"], {"date": "2026-01-06", "result": "fail"})
        self.assertEqual(self.status(6)["reason"], "resume")

    def test_duplicate_reviews_and_mastery(self):
        self.run_cli("init", "sample")
        self.learn()
        self.run_cli("review", "sample", "overview", "pass", error="not due")
        self.run_cli("review", "sample", "overview", "pass", day=2)
        self.run_cli("review", "sample", "overview", "pass", day=2, error="not due")
        self.learn(day=2, error="reopen")
        self.assertEqual(self.entry()["status"], "retained")
        self.assertEqual(self.entry()["review"]["due"], "2026-01-06")

    def at(self, day, clock, *args, error=None):
        """Run a command by the wall clock, as in a real session without --date."""
        now = dt.datetime.fromisoformat(f"2026-01-{day:02}T{clock}")
        out, study_day = io.StringIO(), progress.study_day
        with patch.object(progress, "study_day", lambda _: study_day(now)), \
                patch.object(sys, "argv", ["progress.py", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            if error:
                with self.assertRaises(SystemExit):
                    progress.main()
                self.assertIn(error, out.getvalue())
            else:
                progress.main()
        return out.getvalue()

    def test_study_day_starts_at_four(self):
        for day, clock, expected in ((1, "23:59", 1), (2, "00:05", 1), (2, "03:59", 1), (2, "04:00", 2)):
            with self.subTest(day=day, clock=clock):
                now = dt.datetime.fromisoformat(f"2026-01-{day:02}T{clock}")
                self.assertEqual(progress.study_day(now), dt.date(2026, 1, expected))

    def test_review_after_midnight_waits_for_the_next_study_day(self):
        review = ("review", "sample", "overview")
        self.at(1, "23:00", "init", "sample")
        self.at(1, "23:46", "learned", "sample", "overview", "--evidence", "independently")
        self.assertEqual(self.entry()["review"]["due"], "2026-01-02")
        for clock in ("00:05", "03:59"):
            self.at(2, clock, *review, "easy", error="study day starts at 04:00")
        self.assertEqual(self.entry()["status"], "learned")
        self.at(2, "04:00", *review, "partial")
        self.assertEqual(self.entry()["last_review"]["date"], "2026-01-02")
        # A correction after midnight still counts from the day of the review.
        self.at(3, "00:30", "regrade", "sample", "overview", "pass")
        self.assertEqual(self.entry()["review"]["due"], "2026-01-06")
        self.assertEqual(json.loads(self.file.read_text())["updated"], "2026-01-02")

    def test_records_saved_by_calendar_date_keep_working_before_four(self):
        # At 01:00 on January 2 the former rule dated a lesson January 2.
        self.run_cli("init", "sample", day=2)
        self.learn(day=2)
        before = self.entry()
        self.at(2, "02:00", "validate", "sample")
        self.assertIn("0 reviews due", self.at(2, "02:00", "status", "sample"))
        self.at(2, "02:00", "review", "sample", "overview", "pass", error="not due until 2026-01-03")
        self.assertEqual(self.entry(), before)
        self.at(3, "20:00", "review", "sample", "overview", "pass")
        self.assertEqual(self.entry()["status"], "retained")
        self.at(3, "20:01", "validate", "sample")

    def test_review_context_leaves_out_accumulated_evidence_only(self):
        self.run_cli("init", "sample")
        self.assertIsNone(json.loads(self.run_cli("context", "sample", "overview", "--review"))["checkpoint"])
        self.run_cli("start", "sample", "overview")
        self.run_cli("checkpoint", "sample", "overview", "--stage", "check", "--next", "Pending prompt",
                     "--independent", "First proof", "--assisted", "Early hint", "--review", "Weak point")
        file = self.folder / "lessons" / "overview.md"
        file.write_bytes(file.read_bytes().replace(b"- Review:", b"- Independent, early: older proof\n- Review:"))
        self.learn()
        saved = file.read_bytes()
        full = json.loads(self.run_cli("context", "sample", "overview"))
        short = json.loads(self.run_cli("context", "sample", "overview", "--review"))
        for detail in ("First proof", "Early hint", "older proof"):
            self.assertIn(detail, full["checkpoint"])
            self.assertNotIn(detail, short["checkpoint"])
        for detail in ("- Stage: check, 2026-01-01", "- Next step: Pending prompt", "- Review: Weak point", "- Visuals:"):
            self.assertIn(detail, short["checkpoint"])
        del full["checkpoint"], short["checkpoint"]
        self.assertEqual(full, short)
        self.assertEqual(file.read_bytes(), saved)

    def save_review_follow_up(self, day):
        attempt = "Awaiting clarification. How much does the mean rise if each value rises by 3, and why? By 3."
        prompt = "What's your reasoning?"
        self.run_cli("checkpoint", "sample", "overview", "--stage", "complete",
                     "--next", prompt, "--log", attempt, day=day)
        return prompt, attempt

    def test_review_follow_up_stays_due_and_counts_as_one_attempt(self):
        self.run_cli("init", "sample")
        self.learn()
        before = self.file.read_bytes()
        prompt, attempt = self.save_review_follow_up(day=2)

        # A new chat gets the exact prompt from context and the first reply from the dated log.
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(self.status(3)["due"], [{"concept": "overview", "due": "2026-01-02"}])
        context = json.loads(self.run_cli("context", "sample", "overview", day=3))
        self.assertEqual(context["due"], "2026-01-02")
        self.assertIsNone(context["last_review"])
        self.assertIn("Next step: " + prompt, context["checkpoint"])
        lesson = self.folder / "lessons" / "overview.md"
        self.assertIn("### 2026-01-02\n- " + attempt, progress.files.markdown_sections(lesson)["Session log"])

        self.run_cli("review", "sample", "overview", "pass", day=3)
        graded = json.loads(self.run_cli("context", "sample", "overview", day=3))
        self.assertIn("Stage: complete, 2026-01-02", graded["checkpoint"])
        self.assertEqual(graded["last_review"], {"date": "2026-01-03", "result": "pass"})
        self.run_cli("checkpoint", "sample", "overview", "--stage", "complete", "--next", "Review on January 8",
                     "--log", "The sum rises by 3 times the count. Pass, explained independently.", day=3)
        self.assertEqual(self.entry()["review"]["due"], "2026-01-08")
        self.assertEqual(self.entry()["review"]["passes"], 1)
        self.assertEqual(progress.files.markdown_sections(lesson)["Session log"].count(attempt), 1)
        self.assertFalse((self.folder / "flashcards.md").exists())
        self.run_cli("validate", "sample", day=3)

    def test_interruption_after_review_exposes_grade_when_old_prompt_is_due_again(self):
        self.run_cli("init", "sample")
        self.learn()
        prompt, _ = self.save_review_follow_up(day=2)
        self.run_cli("review", "sample", "overview", "pass", day=2)
        before = self.file.read_bytes()

        # The process stopped before step 6. The prompt and grade have the same date.
        context = json.loads(self.run_cli("context", "sample", "overview", day=6))
        self.assertIn("Stage: complete, 2026-01-02", context["checkpoint"])
        self.assertIn("Next step: " + prompt, context["checkpoint"])
        self.assertEqual(context["last_review"], {"date": "2026-01-02", "result": "pass"})
        self.assertEqual(context["due"], "2026-01-06")
        self.run_cli("checkpoint", "sample", "overview", "--stage", "complete", "--next", context["due"],
                     "--log", "Pass already recorded on January 2.", day=6)
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(self.status(6)["due"], [{"concept": "overview", "due": "2026-01-06"}])

    def regrade_during_follow_up(self, day):
        self.run_cli("init", "sample")
        self.learn()
        self.run_cli("review", "sample", "overview", "partial", day=2)
        self.save_review_follow_up(day=4)
        context = json.loads(self.run_cli("context", "sample", "overview", day=day))
        self.assertIn("Stage: complete, 2026-01-04", context["checkpoint"])
        self.assertEqual(context["last_review"], {"date": "2026-01-02", "result": "partial"})
        self.run_cli("regrade", "sample", "overview", "pass", day=day)
        status = json.loads(self.run_cli("status", "sample", "--brief", day=day))
        self.assertEqual(status["next_due"], "2026-01-06")
        return context["checkpoint"], status

    def test_regrade_still_due_preserves_follow_up_and_its_date(self):
        original, status = self.regrade_during_follow_up(day=7)
        self.assertEqual(status["due"], [{"concept": "overview", "due": "2026-01-06"}])
        correction = "January 2 corrected to Pass. All requested parts were present."
        self.run_cli("checkpoint", "sample", "overview", "--log", correction, day=7)
        context = json.loads(self.run_cli("context", "sample", "overview", day=7))
        self.assertEqual(context["checkpoint"], original)
        self.assertEqual(context["last_review"], {"date": "2026-01-02", "result": "pass"})
        log = progress.files.markdown_sections(self.folder / "lessons" / "overview.md")["Session log"]
        self.assertIn("### 2026-01-04\n- Awaiting clarification.", log)
        self.assertIn("### 2026-01-07\n- " + correction, log)
        self.run_cli("review", "sample", "overview", "pass", day=7)
        self.assertEqual(self.entry()["review"]["passes"], 2)

    def test_context_excludes_old_grades_after_relearning(self):
        self.run_cli("init", "sample")
        self.learn()
        for day in (2, 3):
            self.run_cli("review", "sample", "overview", "fail", day=day)
        self.learn(day=4)
        context = json.loads(self.run_cli("context", "sample", "overview", day=5))
        self.assertIsNone(context["last_review"])
        self.assertEqual(context["due"], "2026-01-05")

    def test_regrade_no_longer_due_drops_follow_up_ungraded(self):
        _, status = self.regrade_during_follow_up(day=5)
        self.assertEqual(status["due"], [])
        before = self.file.read_bytes()
        context = json.loads(self.run_cli("context", "sample", "overview", day=5))
        self.assertEqual(context["due"], "2026-01-06")
        correction = "January 2 answered in full, corrected to Pass. Open attempt dropped ungraded."
        self.run_cli("checkpoint", "sample", "overview", "--stage", "complete", "--next", context["due"],
                     "--log", correction, day=5)
        lesson = progress.files.markdown_sections(self.folder / "lessons" / "overview.md")
        self.assertIn("Next step: 2026-01-06", lesson["Checkpoint"])
        self.assertIn("### 2026-01-05\n- " + correction, lesson["Session log"])
        self.assertIn("### 2026-01-04\n- Awaiting clarification.", lesson["Session log"])
        self.run_cli("review", "sample", "overview", "pass", day=5, error="not due")
        self.assertEqual(self.file.read_bytes(), before)

    def test_regrade_replays_the_latest_review_from_its_starting_state(self):
        def regrade(grade, **kwargs):
            return self.run_cli("regrade", "sample", "overview", grade, **kwargs)

        def stored():
            return json.loads(self.file.read_text(encoding="utf-8"))

        self.run_cli("init", "sample")
        self.learn()
        regrade("pass", error="not a graded review")
        self.run_cli("review", "sample", "overview", "partial", day=2)
        regrade("partial", error="already recorded")
        # The schedule counts from the review day, not from the day of the correction.
        self.assertIn("partial corrected to pass", regrade("pass", day=4))
        self.assertEqual(self.entry()["status"], "retained")
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-06", "interval_days": 4, "passes": 1, "lapses_in_a_row": 0})
        self.assertEqual(stored()["sessions"][-1],
                         {"date": "2026-01-02", "kind": "review", "concept": "overview",
                          "outcome": "pass", "regraded_from": "partial"})
        report = json.loads(self.run_cli("status", "sample", "--outcomes", day=4))
        self.assertEqual(report["delayed_reviews"]["first"], {"pass": 1, "partial": 0, "fail": 0})
        regrade("fail", day=4)
        self.assertEqual(self.entry()["status"], "learned")
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-03", "interval_days": 1, "passes": 0, "lapses_in_a_row": 1})
        self.assertEqual(stored()["sessions"][-1]["regraded_from"], "partial")

        # A second failure sends the concept back to teaching; correcting it restores the schedule.
        self.run_cli("review", "sample", "overview", "fail", day=3)
        self.assertEqual(self.entry()["status"], "in-progress")
        regrade("pass", day=3)
        self.assertEqual(self.entry()["status"], "retained")
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-07", "interval_days": 4, "passes": 1, "lapses_in_a_row": 0})
        self.run_cli("validate", "sample", day=3)

        # Once a new lesson has started, the failed review stands.
        regrade("fail", day=3)
        self.run_cli("start", "sample", "overview", day=3)
        regrade("pass", day=3, error="not kept")

    def test_regrade_rebuilds_only_partial_to_pass_for_older_records(self):
        self.run_cli("init", "sample")
        self.learn()
        self.run_cli("review", "sample", "overview", "partial", day=2)
        old = json.loads(self.file.read_text(encoding="utf-8"))
        # A partial used to leave a one-day interval in place, and no saved state.
        del old["concepts"]["overview"]["last_review"]
        old["concepts"]["overview"]["review"].update(due="2026-01-03", interval_days=1)
        self.write("progress.json", old)
        context = json.loads(self.run_cli("context", "sample", "overview", day=3))
        self.assertEqual(context["last_review"], {"date": "2026-01-02", "result": "partial"})
        self.run_cli("regrade", "sample", "overview", "fail", day=2, error="only partial to pass")
        self.run_cli("regrade", "sample", "overview", "pass", day=2)
        self.assertEqual(self.entry()["status"], "retained")
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-06", "interval_days": 4, "passes": 1, "lapses_in_a_row": 0})
        self.run_cli("regrade", "sample", "overview", "partial", day=2)
        self.assertEqual(self.entry()["review"]["due"], "2026-01-04")

    def test_prerequisites_and_capstone(self):
        self.run_cli("init", "sample")
        self.run_cli("start", "sample", "method", error="prerequisites")
        self.learn("method", error="prerequisites")
        self.run_cli("session", "sample", "capstone", error="finish")
        for key in self.data["path"]:
            self.run_cli("start", "sample", key)
            self.learn(key)
        self.assertEqual(self.status()["action"], "capstone")
        self.assertEqual(self.status(2)["action"], "review")
        self.run_cli("session", "sample", "capstone", "--outcome", "gap")
        self.assertEqual(self.status()["action"], "wait")
        self.run_cli("reopen", "sample", "method", "--evidence", "gap")
        self.run_cli("reopen", "sample", "basis", "--evidence", "gap")
        self.assertEqual(self.status()["next"], "basis")
        self.learn("basis")
        self.learn("method")
        self.assertEqual(self.status()["action"], "capstone")

    def test_warmup_threshold(self):
        self.run_cli("init", "sample")
        for key in self.data["path"][:3]:
            self.learn(key)
        self.assertEqual(self.status(2)["action"], "learn")
        self.assertEqual(len(self.status(2)["due"]), 3)
        self.learn("result")
        self.assertEqual(self.status(2)["command"], "professor review sample")

    def test_interval_grows_with_the_grade_and_the_days_remembered(self):
        def on_time(grade):
            steps = [progress.FIRST_INTERVAL]
            while steps[-1] < progress.MAX_INTERVAL:
                steps.append(progress.next_interval(grade, steps[-1], 0))
            return steps

        self.assertEqual(on_time("pass"), [1, 4, 10, 25, 63, 150])
        self.assertEqual(on_time("easy"), [1, 7, 28, 112, 150])
        for grade, interval, late, expected in (
                ("pass", 4, 2, 15), ("easy", 4, 2, 24),
                # Credit for waiting stops at double the interval, and an early date earns none.
                ("pass", 4, 4, 20), ("pass", 4, 300, 20), ("pass", 4, -2, 10),
                ("partial", 1, 9, 2), ("partial", 7, 9, 7), ("partial", 63, 0, 14), ("fail", 63, 9, 1)):
            with self.subTest(grade=grade, interval=interval, late=late):
                self.assertEqual(progress.next_interval(grade, interval, late), expected)

    def test_easy_review_waits_longer_and_can_be_lowered(self):
        self.run_cli("init", "sample")
        self.learn()
        self.assertIn("interval 7 days", self.run_cli("review", "sample", "overview", "easy", day=2))
        self.assertEqual(self.entry()["status"], "retained")
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-09", "interval_days": 7, "passes": 1, "lapses_in_a_row": 0})
        context = json.loads(self.run_cli("context", "sample", "overview", day=2))
        self.assertEqual(context["last_review"], {"date": "2026-01-02", "result": "easy"})
        self.run_cli("regrade", "sample", "overview", "pass", day=2)
        self.assertEqual(self.entry()["review"],
                         {"due": "2026-01-06", "interval_days": 4, "passes": 1, "lapses_in_a_row": 0})
        self.run_cli("validate", "sample", day=2)

    def test_schedule_from_before_adaptive_intervals_keeps_working(self):
        self.run_cli("init", "sample")
        self.learn()
        data = json.loads(self.file.read_text(encoding="utf-8"))
        # The former schedule moved a 35-day interval to 75 days, however late the review was.
        data["concepts"]["overview"].update(
            status="retained", learned_on="2025-10-01",
            review={"due": "2026-03-17", "interval_days": 75, "passes": 5, "lapses_in_a_row": 0},
            last_review={"date": "2026-01-01", "result": "pass", "status": "retained", "review": {
                "due": "2025-12-22", "interval_days": 35, "passes": 4, "lapses_in_a_row": 0}})
        data["sessions"] = [{"date": "2026-01-01", "kind": "review", "concept": "overview", "outcome": "pass"}]
        self.write("progress.json", data)
        # Nothing moves until the next grade.
        self.assertEqual(self.status(2)["next_due"], "2026-03-17")
        self.run_cli("validate", "sample")
        # A correction applies the current rule to the saved state, with the same result each time.
        for _ in range(2):
            self.run_cli("regrade", "sample", "overview", "partial", day=2)
            self.assertEqual(self.entry()["review"],
                             {"due": "2026-01-15", "interval_days": 14, "passes": 4, "lapses_in_a_row": 0})
            self.run_cli("regrade", "sample", "overview", "pass", day=2)
            self.assertEqual(self.entry()["review"],
                             {"due": "2026-04-24", "interval_days": 113, "passes": 5, "lapses_in_a_row": 0})
        self.run_cli("validate", "sample")

    def test_warmup_starts_with_a_due_prerequisite_and_stops_at_two(self):
        self.run_cli("init", "sample")
        for day, key in enumerate(self.data["path"][:3], 1):
            self.learn(key, day=day)

        def warmup(day):
            lesson = json.loads(self.run_cli("lesson", "sample", day=day))
            self.assertEqual(lesson["schedule"]["action"], "learn")
            return [item["concept"] for item in lesson["warmup"]]

        self.assertEqual(warmup(1), [])
        self.assertEqual(warmup(3), ["overview", "basis"])
        self.assertEqual(warmup(4), ["method", "overview"])
        # The prerequisite counts even when a long backlog hides it from the brief status.
        backlog = [{"concept": f"c{n}", "due": f"2026-01-{n:02}"} for n in range(1, 13)]
        self.assertEqual(progress.warmup_reviews(backlog, {"c11": "learned", "c12": "learned"}),
                         [backlog[10], backlog[0]])

    def test_brief_status_bounds_backlog_and_preserves_full_report(self):
        def brief(*slug):
            return json.loads(self.run_cli("status", *slug, "--brief", day=2))

        self.assertEqual(brief("sample")["setup"], "incomplete")
        for n in range(6):
            key = f"extra-{n}"
            self.data["path"].append(key)
            self.data["concepts"].append(dict(self.data["concepts"][0], id=key))
        self.write("concept-map.json", self.data)
        self.run_cli("init", "sample")
        for key in self.data["path"]:
            self.learn(key)
        full = self.status(2)
        short = brief("sample")
        self.assertEqual(short["command"], "professor review sample")
        self.assertEqual(short["due_count"], 10)
        self.assertEqual(short["due"], full["due"][:8])
        self.assertNotIn("path", short)
        self.assertEqual(brief(), [short])
        self.assertEqual(self.status(2), full)

    def test_delayed_reviews_are_read_only_and_opt_in(self):
        self.run_cli("init", "sample")
        self.run_cli("learned", "sample", "basis", "--placement", "--evidence", "private")
        self.learn()
        for day, result in ((2, "partial"), (4, "pass"), (9, "easy")):
            self.run_cli("review", "sample", "overview", result, day=day)
        self.run_cli("review", "sample", "basis", "fail", day=9)
        snapshot = self.file.read_bytes()
        with progress.progress_lock("sample"):
            report = json.loads(self.run_cli("status", "sample", "--outcomes", day=9))
            aggregate = json.loads(self.run_cli("status", "--outcomes", day=9))
        self.assertEqual(aggregate, [report])
        self.assertEqual(snapshot, self.file.read_bytes())
        self.assertNotIn("private", str(report))
        self.assertNotIn("path", report)
        results = report.pop("delayed_reviews")
        self.assertEqual(results["first"], {"pass": 0, "partial": 1, "fail": 1})
        self.assertEqual(results["second"], {"pass": 1, "partial": 0, "fail": 0})
        self.assertEqual(results["later"], results["second"])
        self.assertEqual(results["excluded"], 0)
        # Easy is one of the passes, and the actual delay is counted, not the scheduled one.
        self.assertEqual(results["easy"], 1)
        self.assertEqual(results["by_delay"], {
            "1-6": {"pass": 2, "partial": 1, "fail": 0}, "7-20": {"pass": 0, "partial": 0, "fail": 1},
            "21-59": {"pass": 0, "partial": 0, "fail": 0}, "60+": {"pass": 0, "partial": 0, "fail": 0}})
        self.assertEqual(report, json.loads(self.run_cli("status", "sample", "--brief", day=9)))
        self.assertNotIn("delayed_reviews", self.status(9))

    def test_outcomes_require_a_delay_and_restart_after_relearning(self):
        self.run_cli("init", "sample")
        self.run_cli("session", "sample", "review", "--concept", "overview", "--outcome", "pass")
        self.learn()
        self.run_cli("session", "sample", "review", "--concept", "overview", "--outcome", "pass")
        self.run_cli("review", "sample", "overview", "partial", day=2)
        self.run_cli("reopen", "sample", "overview", "--evidence", "gap", day=2)
        self.run_cli("session", "sample", "review", "--concept", "overview", "--outcome", "fail", day=3)
        self.learn(day=4)
        self.run_cli("session", "sample", "review", "--outcome", "ungraded", day=5)
        self.run_cli("review", "sample", "overview", "pass", day=5)
        report = json.loads(self.run_cli("status", "sample", "--outcomes", day=5))
        self.assertEqual(report["delayed_reviews"]["first"], {"pass": 1, "partial": 1, "fail": 0})
        self.assertEqual(sum(report["delayed_reviews"]["second"].values()), 0)
        self.assertEqual(report["delayed_reviews"]["excluded"], 4)

    def test_compare_reviews_by_learning_date_not_review_date(self):
        self.run_cli("init", "sample")
        self.run_cli("learned", "sample", "basis", "--placement", "--evidence", "private")
        self.learn()
        self.run_cli("review", "sample", "overview", "easy", day=3)
        self.run_cli("review", "sample", "overview", "partial", day=11)
        self.run_cli("reopen", "sample", "overview", "--evidence", "gap", day=11)
        self.learn(day=11)
        self.run_cli("review", "sample", "overview", "fail", day=12)
        self.run_cli("review", "sample", "basis", "pass", day=12)
        self.learn("method", day=12)
        args = ("status", "sample", "--outcomes")
        old = self.run_cli(*args, day=12)
        snapshot = self.file.read_bytes()
        with progress.progress_lock("sample"):
            report = json.loads(self.run_cli(*args, "--compare-from", "2026-01-03", day=12))
        self.assertEqual(self.file.read_bytes(), snapshot)
        comparison = report["delayed_reviews"].pop("comparison")
        self.assertEqual(report, json.loads(old))
        self.assertNotIn("private", str(comparison))
        self.assertEqual(comparison["placements_omitted"], 1)
        before, since = comparison["before"], comparison["since"]
        self.assertEqual((before["lessons"], before["without_first"]), (1, 0))
        self.assertEqual(before["first"], {"pass": 1, "partial": 0, "fail": 0})
        self.assertEqual(before["second"]["partial"], 1)
        self.assertEqual((since["lessons"], since["without_first"]), (2, 1))
        self.assertEqual(since["first"], {"pass": 0, "partial": 0, "fail": 1})
        self.assertEqual(sum(since["second"].values()), 0)
        boundary = json.loads(self.run_cli(*args, "--compare-from", "2026-01-11", day=12))
        self.assertEqual(boundary["delayed_reviews"]["comparison"]["since"], since)
        self.run_cli(*args, "--compare-from", "2026-02-30", error="YYYY-MM-DD")
        self.run_cli("status", "--compare-from", "2026-01-01", error="requires --outcomes")

    def test_outcomes_group_grades_by_the_actual_delay(self):
        day = progress.dt.date(2026, 1, 1)
        sessions = [{"date": day.isoformat(), "kind": "learn", "concept": "overview", "outcome": "learned"}]
        for delay in (1, 6, 7, 20, 21, 59, 60, 400):
            day += progress.dt.timedelta(days=delay)
            sessions.append({"date": day.isoformat(), "kind": "review", "concept": "overview", "outcome": "easy"})
        report = progress.delayed_reviews(sessions)
        self.assertEqual({band: grades["pass"] for band, grades in report["by_delay"].items()},
                         {"1-6": 2, "7-20": 2, "21-59": 2, "60+": 2})
        self.assertEqual((report["easy"], report["excluded"]), (8, 0))

    def test_lesson_loads_the_same_guide_context_and_schedule_once(self):
        (self.root / "tutor").mkdir()
        shutil.copyfile(progress.ROOT / "tutor" / "method.md", self.root / "tutor" / "method.md")
        (self.root / "learner").mkdir()
        (self.root / "learner" / "profile.md").write_text(
            "## Formal study\nPrior course\n## Preferences\nShort examples", encoding="utf-8")
        (self.folder / "goal.md").write_text("Build it", encoding="utf-8")
        (self.folder / "paper.md").write_text("## What the paper does\nOrientation", encoding="utf-8")
        self.run_cli("init", "sample")
        snapshot = self.file.read_bytes()
        with patch.object(progress, "ROOT", self.root), progress.progress_lock("sample"):
            lesson = json.loads(self.run_cli("lesson", "sample"))
            self.assertEqual(lesson["schedule"], json.loads(self.run_cli("status", "sample", "--brief")))
            self.assertEqual(lesson["context"], json.loads(self.run_cli("context", "sample", "overview")))
            self.assertEqual(lesson["titles"], self.data["path"])
            rules = self.run_cli("guide", "sample", "learn", "--rules-only").rstrip()
            guide = self.run_cli("guide", "sample", "learn").rstrip()
            self.assertEqual(guide, rules + "\n\n" + lesson["material"])
            for item in ("Short examples", "Prior course", "Build it", "Orientation"):
                self.assertIn(item, lesson["material"])
                self.assertNotIn(item, rules)
            selected = json.loads(self.run_cli("lesson", "sample", "basis"))
            self.assertNotIn("titles", selected)
            self.assertEqual(selected["context"]["prerequisites"], {"overview": "not-started"})
            self.assertEqual(selected["context"]["concept"], "basis")
            self.run_cli("lesson", "sample", "unknown", error="no concept")
        self.assertEqual(snapshot, self.file.read_bytes())
        self.run_cli("start", "sample", "basis", error="prerequisite")

    def test_lesson_defers_to_setup_review_capstone_and_wait(self):
        def check(action, day=1):
            result = json.loads(self.run_cli("lesson", "sample", day=day))
            self.assertEqual(list(result), ["schedule"])
            self.assertEqual(result["schedule"]["action"], action)

        check("new-paper")
        self.run_cli("init", "sample", "--placement")
        check("new-paper")
        self.run_cli("note", "sample", "basis", "--evidence", "new")
        self.run_cli("finish-setup", "sample")
        for key in self.data["path"]:
            self.learn(key)
        check("capstone")
        self.run_cli("session", "sample", "capstone", "--outcome", "done")
        check("wait")
        check("review", day=2)

    def test_checkpoint_saves_changes_together_and_preserves_unfamiliar_fields(self):
        self.run_cli("init", "sample")
        cmd = ("checkpoint", "sample", "overview")
        self.run_cli(*cmd, "--stage", "probe", "--next", "Why?", error="start the lesson")
        self.run_cli("start", "sample", "overview")
        snapshot = self.file.read_bytes()
        self.run_cli(*cmd, "--stage", "probe", error="requires --stage and --next")
        self.run_cli(*cmd, "--stage", "probe", "--next", "Why?", "--log", "Opened")
        file = self.folder / "lessons" / "overview.md"
        original = file.read_text(encoding="utf-8").replace(
            "- Review:", "- Independent, early: personal reasoning\n- Still to cover: detail\n- Review:")
        file.write_bytes(original.replace("\n", "\r\n").encode())
        change = (*cmd, "--stage", "check", "--example", "Unseen case", "--next", "Explique a ligação",
                  "--independent", "Transfer on case B", "--assisted", "First explanation",
                  "--worked", "A drawing", "--name", "Gate", "--question", "Apply to C",
                  "--open", "Reversed the inputs", "--log", "Reasoning", "--log", "Pending check")
        with patch.object(progress.checkpoint.os, "replace", wraps=progress.checkpoint.os.replace) as replace:
            self.assertIn("saved", self.run_cli(*change))
            self.assertIn("unchanged", self.run_cli(*change))
            self.assertEqual(replace.call_count, 1)
        self.run_cli(*cmd, "--resolve", "Reversed the inputs (2026-01-01)", "--log", "Corrected",
                     "--independent", "Explanation on retry", day=2)
        body = file.read_bytes().decode()
        self.assertNotIn("\n", body.replace("\r\n", ""))
        for line in ("Independent, early: personal reasoning", "Still to cover: detail",
                     "Independent: Transfer on case B | Explanation on retry", "Assisted: First explanation",
                     "Next step: Explique a ligação", "Working example: Unseen case", "### 2026-01-01",
                     "### 2026-01-02", "[resolved 2026-01-02] Reversed the inputs", "Pending check"):
            self.assertEqual(body.count(line), 1, line)
        self.assertEqual(self.file.read_bytes(), snapshot)
        self.run_cli("validate", "sample")
        context = json.loads(self.run_cli("context", "sample", "overview"))
        self.assertEqual(context["open"], [])
        self.assertIn("A drawing", context["what_worked"])
        self.assertNotIn("Pending check", str(context))
        self.assertEqual(context["status"], "in-progress")
        self.run_cli(*cmd, "--stage", "complete", error="record mastery")
        self.run_cli(*cmd, "--stage", "reteach", "--next", "Gap", error="previously learned")
        self.assertEqual(file.read_bytes(), body.encode())
        self.learn(day=2)
        self.run_cli(*cmd, "--stage", "complete", "--next", "Review later", day=2)
        self.run_cli(*cmd, "--stage", "teach", error="reopen")

    def test_reteaching_archives_old_passes_once_and_keeps_the_review_target(self):
        self.run_cli("init", "sample")
        self.learn()
        cmd = ("checkpoint", "sample", "overview")
        self.run_cli(*cmd, "--stage", "complete", "--next", "Scheduled",
                     "--independent", "Old pass", "--assisted", "Original hint",
                     "--review", "Boundary", "--visuals", "drawing.md", "--open", "Swapped labels")
        file = self.folder / "lessons" / "overview.md"
        file.write_bytes(file.read_bytes().replace(b"- Review:", b"- Independent, extra: detail\n- Review:"))
        for day in (2, 3):
            self.run_cli("review", "sample", "overview", "fail", day=day)
        stale = json.loads(self.run_cli("context", "sample", "overview", day=3))
        self.assertTrue(stale["relearning"])
        self.assertNotIn("evidence", stale)
        self.run_cli(*cmd, "--stage", "reteach", day=3, error="requires --next")
        for result in ("saved", "unchanged"):
            self.assertIn(result, self.run_cli(*cmd, "--stage", "reteach", "--next", "Rebuild", day=3))
        self.run_cli(*cmd, "--stage", "check", "--independent", "New pass", day=3)
        fresh = json.loads(self.run_cli("context", "sample", "overview", day=3))
        for new in ("New pass", "Boundary", "drawing.md", "Swapped labels"):
            self.assertIn(new, str(fresh))
        archive = progress.files.markdown_sections(file)["Previous assessments"]
        for old in ("Old pass", "Original hint", "Independent, extra: detail"):
            self.assertNotIn(old, str(fresh))
            self.assertEqual(archive.count(old), 1)
        self.learn(day=3)
        self.run_cli(*cmd, "--stage", "complete", "--next", "Scheduled", day=3)
        self.run_cli("reopen", "sample", "overview", "--evidence", "New gap", day=4)
        self.run_cli(*cmd, "--stage", "reteach", "--next", "Redo", day=4)
        again = json.loads(self.run_cli("context", "sample", "overview", day=4))
        self.assertIn("New gap", again["evidence"])
        self.assertNotIn("New pass", str(again))
        self.assertIn("New pass", progress.files.markdown_sections(file)["Previous assessments"])
        self.run_cli("validate", "sample", day=4)

    def test_checkpoint_preserves_legacy_handoff_and_log_on_migration(self):
        self.run_cli("init", "sample")
        self.run_cli("start", "sample", "overview")
        lessons = self.folder / "lessons"
        lessons.mkdir()
        file = lessons / "overview.md"
        file.write_bytes(b"# Old\n## Session log\n### 2025-12-01\n- Old note\n- Next step: old prompt")
        self.run_cli("checkpoint", "sample", "overview", "--stage", "teach",
                     "--next", "new prompt", "--log", "New note")
        sections = progress.files.markdown_sections(file)
        self.assertIn("old prompt", sections["Archived handoff"])
        self.assertIn("new prompt", sections["Checkpoint"])
        self.assertIn("Old note", sections["Session log"])
        self.assertIn("New note", sections["Session log"])
        self.run_cli("validate", "sample")

    def test_checkpoint_rejects_ambiguous_edits_and_recovers_after_write_error(self):
        self.run_cli("init", "sample")
        self.run_cli("start", "sample", "overview")
        cmd = ("checkpoint", "sample", "overview")
        self.run_cli(*cmd, "--stage", "check", "--next", "Question", "--open", "Misread")
        file = self.folder / "lessons" / "overview.md"
        original = file.read_bytes()
        self.run_cli(*cmd, "--next", "Another\n## Checkpoint", error="single lines")
        self.run_cli(*cmd, "--next", "New", "--resolve", "Misread", error="exact open")
        with progress.progress_lock("sample"):
            self.run_cli(*cmd, "--log", "Another", error="already exists")
        with patch.object(progress.checkpoint.os, "replace", side_effect=OSError("interrupted")):
            self.run_cli(*cmd, "--log", "Another", error="interrupted")
        self.assertEqual(file.read_bytes(), original)
        self.assertEqual(list(file.parent.iterdir()), [file])
        self.assertFalse((self.folder / ".progress.lock").exists())
        for extra in (b"- Next step: conflict\n", b"## Checkpoint\n"):
            data = original.replace(b"## Checkpoint\n", b"## Checkpoint\n" + extra)
            file.write_bytes(data)
            self.run_cli(*cmd, "--next", "New", error="duplicate")
            self.assertEqual(file.read_bytes(), data)

    def test_checkpoint_values_file_keeps_text_a_shell_would_alter(self):
        self.run_cli("init", "sample")
        self.run_cli("start", "sample", "overview")
        cmd = ("checkpoint", "sample", "overview")
        values = self.folder / progress.checkpoint.VALUES_FILE
        lesson = self.folder / "lessons" / "overview.md"
        prompt = "Qual o papel de $x_t$ e de `forward()` em $W' = W + BA$? Ele disse \"não sei\"."
        self.run_cli(*cmd, "--stage", "probe", "--values", error="checkpoint-values.json")
        # What bash leaves of "$x_t$" and of "`cmd` twice" inside double quotes.
        for damaged in ("Qual o papel de $ aqui", "Use `forward"):
            self.run_cli(*cmd, "--stage", "probe", "--next", damaged, error="unbalanced")
        self.assertFalse(lesson.exists())

        self.write(values.name, {"stage": "probe", "next": prompt, "log": ["Opened with $x_t$", "Second"]})
        self.assertIn("saved", self.run_cli(*cmd, "--values", "--log", "From the flag"))
        self.assertFalse(values.exists())
        body = lesson.read_text(encoding="utf-8")
        for text in ("- Next step: " + prompt, "- Opened with $x_t$", "- Second", "- From the flag"):
            self.assertEqual(body.count(text), 1, text)

        for bad, message in (({"next": "A", "stage": "later"}, "invalid value"),
                             ({"next": ["A"]}, "invalid value"),
                             ({"log": [1]}, "list of strings"),
                             ({"mastery": "pass"}, "unknown key"),
                             (["next"], "one JSON object")):
            self.write(values.name, bad)
            self.run_cli(*cmd, "--values", error=message)
        self.write(values.name, {"next": "From the file"})
        self.run_cli(*cmd, "--values", "--next", "From the flag", error="both as a flag")
        self.assertTrue(values.exists())
        self.assertEqual(lesson.read_text(encoding="utf-8"), body)
        self.run_cli("learned", "sample", "overview", "--evidence", "Explained $ alone", error="unbalanced")
        self.run_cli("validate", "sample")

    def test_context_includes_only_the_selected_concept_and_prerequisite_states(self):
        self.data["concepts"][1].update(role="Target role", sources=["sections/02.md"])
        self.data["concepts"][2]["summary"] = "Unrelated material"
        self.write("concept-map.json", self.data)
        self.run_cli("init", "sample")
        before = json.loads(self.run_cli("context", "sample", "basis"))
        self.assertEqual(before["position"], 2)
        self.assertEqual(before["prerequisites"], {"overview": "not-started"})
        self.assertEqual(before["role"], "Target role")
        self.assertEqual(before["sources"], ["sections/02.md"])
        self.assertNotIn("Unrelated material", str(before))
        self.learn()
        self.run_cli("start", "sample", "basis")
        after = json.loads(self.run_cli("context", "sample", "basis"))
        self.assertEqual(after["prerequisites"], {"overview": "learned"})
        self.assertEqual(after["status"], "in-progress")

    def test_context_identifies_each_paper_in_a_mixed_background_concept(self):
        sources = ["sections/intro.md", "sections/method.md",
                   "background/birch/sections/method.md", "background/oak/sections/method.md"]
        self.data["concepts"][1]["sources"] = sources
        self.write("concept-map.json", self.data)
        (self.folder / "paper.md").write_text(
            "## Background sources\n| Folder | What it is | Concepts |\n|---|---|---|\n"
            "| `background/birch/` | Birch et al. | basis |\n"
            "| background/oak/ | Oak et al. | basis |\n"
            "| background/pine/ | Unrelated paper | method |\n"
            "## Sections\n| background/birch/ | Unrelated section | example |\n", encoding="utf-8")
        self.run_cli("init", "sample")
        report = json.loads(self.run_cli("context", "sample", "basis"))
        self.assertEqual(report["kind"], "background")
        self.assertEqual(report["sources"], sources)
        self.assertEqual(report["source_papers"], {
            "sections/": {"role": "main", "slug": "sample", "reference": "Sample"},
            "background/birch/sections/": {"role": "background", "slug": "birch",
                                           "reference": "Birch et al."},
            "background/oak/sections/": {"role": "background", "slug": "oak",
                                         "reference": "Oak et al."},
        })

    def test_source_papers_handle_missing_metadata_without_guessing(self):
        self.assertEqual(progress.files.source_papers(self.folder, {}, []), {})
        sources = ["sections/main.md", r"background\oak\sections\part.md",
                   "archive/sections/unknown.md", "sections/../archive/sections/old.md"]
        papers = progress.files.source_papers(self.folder, {}, sources)
        self.assertEqual(papers, {
            "sections/": {"role": "main", "slug": "sample"},
            "background/oak/sections/": {"role": "background", "slug": "oak"},
        })

    def test_every_method_section_has_a_loading_path(self):
        sections = progress.files.markdown_sections(progress.ROOT / "tutor" / "method.md")
        automatic = set(progress.files.COMMON_RULES).union(*progress.files.MODE_RULES.values())
        # Lessons and reviews consult the card criteria separately when enabled.
        self.assertEqual(set(sections) - automatic, {"Flashcards"})

    def test_lessons_warmups_and_reviews_get_the_same_grading_rules(self):
        for mode in ("learn", "review"):
            with self.subTest(mode=mode):
                guide = self.run_cli("guide", "sample", mode, "--rules-only")
                self.assertIn("Grade what you asked", guide)
                self.assertIn("A short, complete answer passes immediately", guide)
                self.assertIn("Count both replies as one unaided attempt", guide)
                self.assertIn("name the unmet requirement", guide)
                self.assertIn("compare the original question and unaided replies", guide)
                self.assertNotIn("An omitted essential step on a clear task is partial at best", guide)

    def test_guide_includes_adaptive_pacing_and_general_observations(self):
        (self.root / "tutor").mkdir()
        method = self.root / "tutor" / "method.md"
        shutil.copyfile(progress.ROOT / "tutor" / "method.md", method)
        (self.root / "learner").mkdir()
        profile = self.root / "learner" / "profile.md"
        profile.write_text("## Formal study\nOld classes\n## Preferences\nShort answers\n"
                           "## What the professor has noticed\nDiagrams help", encoding="utf-8")
        (self.folder / "goal.md").write_text("Implement it", encoding="utf-8")
        (self.folder / "paper.md").write_text("## What the paper does\nOverview text\n"
                                             "## Sections\nLong index", encoding="utf-8")
        with patch.object(progress, "ROOT", self.root), progress.progress_lock("sample"):
            for mode in ("learn", "review", "capstone"):
                output = self.run_cli("guide", "sample", mode)
                for included in ("Short answers", "Diagrams help", "Implement it", "## Pacing and context",
                                 "25 learner replies", "20%", "35%", "50%", "No number alone ends a session",
                                 "## Accuracy", "### Common grading rubric", "what stays fixed",
                                 "Never substitute lesson evidence", "on an unseen case",
                                 "Reopening starts a new assessment", "Verify the misconception"):
                    self.assertIn(included, output)
                self.assertIn("## The learner and the goal", output)
                self.assertEqual("Old classes" in output, mode == "learn")
                for omitted in ("Long index", "## Flashcards"):
                    self.assertNotIn(omitted, output)
                self.assertEqual("## The capstone" in output, mode == "capstone")
                self.assertEqual("## The lesson loop" in output, mode == "learn")
                self.assertEqual("Overview text" in output, mode != "review")
            profile.write_text("# Empty", encoding="utf-8")
            self.assertIn("Preferences unavailable", self.run_cli("guide", "sample", "learn"))
            method.write_text("## Accuracy\nA rule.", encoding="utf-8")
            self.run_cli("guide", "sample", "learn", error="missing tutor/method.md sections")

    def test_learn_loads_the_profile_summary_but_not_raw_history(self):
        (self.root / "tutor").mkdir()
        shutil.copyfile(progress.ROOT / "tutor" / "method.md", self.root / "tutor" / "method.md")
        learner = self.root / "learner"
        learner.mkdir()
        (learner / "profile.md").write_text(
            "## Background in your own words\nSelf taught\n## Formal study\nLinear algebra (2020)\n"
            "## Applied experience\nBuilt a renderer (2025)\n## Likely faded\nMatrix products\n"
            "## General goals\nImplement papers\n## Preferences\nShort examples\n"
            "## What the professor has noticed\nDrawings help\n## Unrelated\nPrivate note",
            encoding="utf-8")
        (learner / "background.md").write_text("Full transcript", encoding="utf-8")
        with patch.object(progress, "ROOT", self.root):
            for mode in ("learn", "review", "capstone"):
                with self.subTest(mode=mode):
                    guide = self.run_cli("guide", "sample", mode)
                    for entry in ("Self taught", "Linear algebra (2020)", "Built a renderer (2025)",
                                  "Matrix products"):
                        self.assertEqual(entry in guide, mode == "learn")
                    for entry in ("Implement papers", "Short examples", "Drawings help"):
                        self.assertIn(entry, guide)
                    self.assertNotIn("Private note", guide)
                    self.assertNotIn("Full transcript", guide)
                    self.assertEqual(guide.count("## The learner and the goal\n"), 1)
                    self.assertIn("Name the paper at every specific reference", guide)
                    self.assertIn("source_papers", guide)

    def test_guide_reads_paper_template_and_legacy_background_headings(self):
        (self.root / "tutor").mkdir()
        shutil.copyfile(progress.ROOT / "tutor" / "method.md", self.root / "tutor" / "method.md")
        formats = (progress.ROOT / "tutor" / "formats.md").read_text(encoding="utf-8")
        template = formats.split("## paper.md\n", 1)[1].split("```markdown\n", 1)[1].split("```", 1)[0]
        current = "Limits of background coverage"
        legacy = "Background the paper assumes but does not explain"
        self.assertIn("## " + current + "\n", template)
        paper = self.folder / "paper.md"
        with patch.object(progress, "ROOT", self.root):
            for heading in (current, legacy):
                paper.write_text(template.replace(current, heading) + "Missing proof\n", encoding="utf-8")
                for mode in ("learn", "review", "capstone"):
                    with self.subTest(heading=heading, mode=mode):
                        guide = self.run_cli("guide", "sample", mode)
                        self.assertEqual("Missing proof" in guide, mode != "review")
                        self.assertNotIn("## Background sources", guide)
            paper.write_text(f"## {current}\nGap A\n## {legacy}\nGap B\n", encoding="utf-8")
            guide = self.run_cli("guide", "sample", "learn")
            self.assertIn("Gap A", guide)
            self.assertIn("Gap B", guide)

    def test_invalid_map_schedule_and_lock(self):
        self.run_cli("validate", "sample")
        self.run_cli("init", "sample")
        with progress.progress_lock("sample"):
            self.learn(error="lock")
        self.learn()
        raw = json.loads(self.file.read_text())
        raw["concepts"]["overview"]["review"]["due"] = "bad"
        self.write("progress.json", raw)
        for command in ("validate", "status"):
            self.run_cli(command, "sample", error="invalid review due")
        del raw["concepts"]["overview"]["review"]
        self.write("progress.json", raw)
        self.run_cli("validate", "sample", error="missing review")
        for dep in ("basis", "method"):
            self.data["concepts"][1]["prerequisites"] = [dep]
            self.write("concept-map.json", self.data)
            self.run_cli("validate", "sample", error="prerequisite")
        self.run_cli("validate", "../sample", error="slug")

    def test_compact_context_and_validation(self):
        self.run_cli("init", "sample")
        lessons = self.folder / "lessons"
        lessons.mkdir()
        file = lessons / "overview.md"
        file.write_text("## Checkpoint\n- Stage: probe", encoding="utf-8")
        self.run_cli("validate", "sample", error="Next step")
        file.write_text("## Checkpoint\n" + "\n".join(f"- {name}: item" for name in
                        progress.files.CHECKPOINT) + "\n## Names used\n- name\n## Misconceptions\n"
                        "- [open] wrong\n- [resolved] old\n## Session log\nbig history", encoding="utf-8")
        self.write("questions.json", [{"question": "why?", "targets": ["oops"]}])
        self.run_cli("validate", "sample", error="targets")
        self.write("questions.json", [{"question": "why?", "targets": ["overview", "method"],
                                       "resolved": {"method": "answer"}}])
        self.run_cli("validate", "sample")
        result = json.loads(self.run_cli("context", "sample", "overview"))
        self.assertEqual(result["open"], ["- [open] wrong"])
        self.assertEqual(result["questions"], ["why?"])
        self.assertNotIn("big history", str(result))
        self.assertEqual(json.loads(self.run_cli("context", "sample", "method"))["questions"], [])
        (self.folder / "flashcards.md").write_text("### unknown\n", encoding="utf-8")
        self.run_cli("validate", "sample", error="unknown concept")
