"""Read and update a paper's progress, and check its concept map.

The professor calls this instead of editing progress.json by hand, so that
dates, review intervals and the JSON itself are always right.

    python tools/progress.py status [slug] [--json | --brief | --outcomes [--compare-from YYYY-MM-DD]]
    python tools/progress.py lesson <slug> [concept]
    python tools/progress.py guide <slug> learn|review|capstone [--rules-only]
    python tools/progress.py context <slug> <concept> [--review]
    python tools/progress.py validate <slug>
    python tools/progress.py init <slug> [--placement]
    python tools/progress.py finish-setup <slug>
    python tools/progress.py start <slug> <concept>
    python tools/progress.py checkpoint <slug> <concept> [--stage probe] [--next '...'] [--log '...'] [--values]
    python tools/progress.py learned <slug> <concept> --evidence "..." [--placement]
    python tools/progress.py note <slug> <concept> --evidence "..."
    python tools/progress.py review <slug> <concept> easy|pass|partial|fail
    python tools/progress.py regrade <slug> <concept> easy|pass|partial|fail
    python tools/progress.py reopen <slug> <concept> --evidence "..."
    python tools/progress.py session <slug> <kind> [--concept id] [--outcome text]

Every command accepts --date YYYY-MM-DD to stand in for today. Without it, the
study day starts at 04:00, so work after midnight belongs to the evening before.
The file formats are described in tutor/formats.md.
"""

import argparse
import datetime as dt
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path

if __package__:
    from . import checkpoint
    from . import study_files as files
else:
    import checkpoint
    import study_files as files

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "papers"

DONE = files.DONE
GRADES = ("easy", "pass", "partial", "fail")
# Rules of thumb, explained in tutor/research.md.
DAY_STARTS_AT = 4  # local hour
FIRST_INTERVAL = 1
PLACEMENT_INTERVAL = 7
PARTIAL_RANGE = (2, 14)
MAX_INTERVAL = 150
LAPSES_BEFORE_RETEACH = 2
WARMUP_LIMIT = 2
BACKLOG_LIMIT = 3
REVIEW_LIMIT = 8
# Lower bounds, in days, of the actual delays that the outcome report groups together.
DELAY_BANDS = ((60, "60+"), (21, "21-59"), (7, "7-20"), (1, "1-6"))


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def study_day(now):
    """Return the date a session belongs to. Before 04:00 it is still the evening before."""
    return (now - dt.timedelta(hours=DAY_STARTS_AT)).date()


def paper_dir(slug):
    if not files.SLUG.fullmatch(slug):
        fail("paper slug must be kebab-case")
    folder = PAPERS / slug
    if folder.resolve().parent != PAPERS.resolve():
        fail("paper must be inside papers/")
    if not folder.is_dir():
        fail(f"no paper folder papers/{slug}/")
    return folder


@contextmanager
def progress_lock(slug):
    """Serialize the whole read-modify-write operation, including initialization."""
    lock = paper_dir(slug) / ".progress.lock"
    try:
        stream = lock.open("x", encoding="utf-8")
    except FileExistsError:
        fail(f"{lock} already exists. Wait for the other writer or check for a stale lock.")
    try:
        with stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        lock.unlink()


def load_map(slug):
    path = paper_dir(slug) / "concept-map.json"
    if not path.exists():
        fail(f"papers/{slug}/concept-map.json does not exist; professor new-paper has not finished")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"papers/{slug}/concept-map.json is not valid JSON: {error}")
    errors = files.map_errors(data, path.parent)
    if errors:
        fail(f"{slug}: " + "\n".join(errors))
    return data


def load_progress(slug, concept_map, required=True, allow_placement=True):
    path = paper_dir(slug) / "progress.json"
    if not path.exists():
        if required:
            fail(f"papers/{slug}/progress.json does not exist; run: python tools/progress.py init {slug}")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"papers/{slug}/progress.json is not valid JSON: {error}")
    errors = files.progress_errors(data, path.parent, concept_map["path"])
    if errors:
        fail(f"{slug}: " + "\n".join(errors))
    if not allow_placement and data.get("setup") == "placement":
        fail("finish placement first")
    return data


def save_progress(slug, progress, today):
    progress["updated"] = today.isoformat()
    path = paper_dir(slug) / "progress.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(progress, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def require_concept(concept_map, concept_id):
    if concept_id not in concept_map["path"]:
        fail(f"no concept '{concept_id}' in the concept map")


def status_of(progress, concept_id):
    return progress["concepts"].get(concept_id, {}).get("status", "not-started")


def entry_for(progress, concept_id):
    return progress["concepts"].setdefault(concept_id, {"status": "not-started"})


def log_session(progress, today, kind, concept=None, outcome=None):
    entry = {"date": today.isoformat(), "kind": kind}
    if concept:
        entry["concept"] = concept
    if outcome:
        entry["outcome"] = outcome
    progress.setdefault("sessions", []).append(entry)


def due_reviews(progress, today):
    due = []
    for concept_id, entry in progress["concepts"].items():
        review = entry.get("review")
        if review and review.get("due") and dt.date.fromisoformat(review["due"]) <= today:
            due.append((review["due"], concept_id))
    return sorted(due)


def warmup_reviews(due, prerequisites):
    """Choose the reviews that open a lesson: the oldest due prerequisite, then the oldest of the rest."""
    first = next((item for item in due if item["concept"] in prerequisites), None)
    return sorted(due, key=lambda item: item is not first)[:WARMUP_LIMIT]


def missing_prerequisites(concept_map, progress, key):
    concept = next(c for c in concept_map["concepts"] if c["id"] == key)
    return [p for p in concept["prerequisites"] if status_of(progress, p) not in DONE]


def check_ready(concept_map, progress, key):
    missing = missing_prerequisites(concept_map, progress, key)
    if missing:
        fail("missing prerequisites: " + ", ".join(missing))
    if status_of(progress, key) in DONE:
        fail(f"'{key}' already learned. Use 'reopen' to teach it again.")


def next_concept(concept_map, progress):
    if progress.get("setup") == "placement":
        return None, "placement"
    for status, reason in (("in-progress", "resume"), ("not-started", "new")):
        for key in concept_map["path"]:
            if status_of(progress, key) == status and not missing_prerequisites(concept_map, progress, key):
                return key, reason
    return None, "complete"


# ---------------------------------------------------------------- validate

def find_problems(slug):
    folder = paper_dir(slug)
    concept_map = load_map(slug)
    progress = load_progress(slug, concept_map, required=False)
    errors = files.map_errors(concept_map, folder, check_files=True)
    errors.extend(files.material_errors(folder, concept_map["path"]))
    warnings = []
    if concept_map["path"][0] != "overview":
        warnings.append("the path does not start with overview")
    if progress:
        for key, entry in progress["concepts"].items():
            if entry["status"] == "in-progress" and not (folder / "lessons" / f"{key}.md").exists():
                warnings.append(f"{key}: missing lesson checkpoint")
    return errors, warnings


def cmd_guide(args, today):
    """Load the shared teaching rules and preferences once per conversation."""
    folder = paper_dir(args.slug)
    print(files.teaching_guide(ROOT, folder, args.mode, rules_only=args.rules_only))


def cmd_context(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map)
    context = concept_context(paper_dir(args.slug), concept_map, progress, args.concept)
    if args.review and context["checkpoint"]:
        context["checkpoint"] = files.without_evidence(context["checkpoint"])
    print(json.dumps(context, ensure_ascii=False))


def last_review_summary(entry, sessions, key):
    """Return only a grade from the current learning cycle, without the replay state."""
    saved = entry.get("last_review")
    # Relearning can finish without another start to clear the old snapshot.
    if saved and saved["date"] > entry.get("learned_on", ""):
        return {"date": saved["date"], "result": saved["result"]}
    # Older schedules predate snapshots. A recorded grade always advances the due date.
    if "review" in entry:
        for session in reversed(sessions):
            if (session.get("concept") == key and session["kind"] == "review"
                    and session.get("outcome") in GRADES
                    and entry["learned_on"] < session["date"] < entry["review"]["due"]):
                return {"date": session["date"], "result": session["outcome"]}
    return None


def concept_context(folder, concept_map, progress, key):
    entry = progress["concepts"].get(key, {})
    context = files.lesson_context(folder, key, concept_map["path"], entry)
    concept = next(c for c in concept_map["concepts"] if c["id"] == key)
    context.update(
        position=concept_map["path"].index(key) + 1,
        status=status_of(progress, key),
        due=entry.get("review", {}).get("due"),
        last_review=last_review_summary(entry, progress["sessions"], key),
        prerequisites={key: status_of(progress, key) for key in concept["prerequisites"]},
        source_papers=files.source_papers(folder, concept_map, concept["sources"]),
        **{key: concept[key] for key in ("title", "kind", "role", "summary", "sources")},
    )
    return context


def cmd_lesson(args, today):
    """Read the schedule, selected concept and personal material without starting a lesson."""
    report, concept_map, progress = schedule_data(args.slug, today)
    result = {"schedule": brief_status(report)}
    if report["setup"] == "ready":
        key = args.concept or report["next"]
        if key:
            require_concept(concept_map, key)
            folder = paper_dir(args.slug)
            result["context"] = concept_context(folder, concept_map, progress, key)
            result["warmup"] = warmup_reviews(report["due"], result["context"]["prerequisites"])
            result["material"] = "\n\n".join(files.study_material(ROOT, folder, "learn"))
            if key == "overview":
                result["titles"] = [item["title"] for item in report["path"]]
    print(json.dumps(result, ensure_ascii=False))


def cmd_validate(args, today):
    errors, warnings = find_problems(args.slug)
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}")
    if errors:
        sys.exit(1)
    count = len(load_map(args.slug)["concepts"])
    print(f"ok: papers/{args.slug} has {count} concepts and a valid path")


# ------------------------------------------------------------------ status

def delayed_reviews(sessions, compare_from=None):
    """Count grades by review number since learning, including earlier learning cycles.

    An easy review counts as a pass, so that totals stay comparable with reviews recorded
    before that grade existed. `easy` says how many of the passes were easy.
    """
    groups = ("first", "second", "later")
    grades = ("pass", "partial", "fail")

    def empty():
        return {group: dict.fromkeys(grades, 0) for group in groups}

    counts = {**empty(), "easy": 0,
              "by_delay": {label: dict.fromkeys(grades, 0) for _, label in reversed(DELAY_BANDS)}}
    if compare_from:
        # Placement skips teaching and has a different first review interval.
        comparison = {"from": compare_from, "placements_omitted": 0}
        for cohort in ("before", "since"):
            comparison[cohort] = {"lessons": 0, "without_first": 0, **empty()}
        counts["comparison"] = comparison
    previous = {}
    excluded = 0
    for session in sessions:
        key = session.get("concept")
        kind, outcome, date = session["kind"], session.get("outcome"), session["date"]
        if key and kind in ("learn", "placement") and outcome == "learned":
            cohort = None
            if compare_from:
                if kind == "placement":
                    comparison["placements_omitted"] += 1
                else:
                    cohort = comparison["before" if date < compare_from else "since"]
                    cohort["lessons"] += 1
                    cohort["without_first"] += 1
            previous[key] = (date, 0, cohort)
        elif kind == "learn" and outcome == "reopened":
            previous.pop(key, None)
        elif kind == "review":
            # Unlinked, ungraded, same-day and out-of-order records prove no delay.
            if key not in previous or outcome not in GRADES or date <= previous[key][0]:
                excluded += 1
                continue
            last_date, index, cohort = previous[key]
            if outcome == "easy":
                counts["easy"] += 1
                outcome = "pass"
            counts[groups[index]][outcome] += 1
            delay = (dt.date.fromisoformat(date) - dt.date.fromisoformat(last_date)).days
            counts["by_delay"][next(label for least, label in DELAY_BANDS if delay >= least)][outcome] += 1
            if cohort is not None:
                cohort[groups[index]][outcome] += 1
                if index == 0:
                    cohort["without_first"] -= 1
            previous[key] = (date, min(index + 1, len(groups) - 1), cohort)
    return {**counts, "excluded": excluded}


def summarise(slug, today, *, outcomes=False, compare_from=None):
    """Return scheduling metadata and optional grade counts, never learner evidence."""
    return schedule_data(slug, today, outcomes=outcomes, compare_from=compare_from)[0]


def schedule_data(slug, today, *, outcomes=False, compare_from=None):
    """Keep the validated map and progress available to the lesson that uses this schedule."""
    folder = paper_dir(slug)
    result = {"paper": slug, "setup": "incomplete", "action": "new-paper",
              "command": f"professor new-paper --resume {slug}"}
    if not (folder / "concept-map.json").is_file():
        return result, None, None
    concept_map = load_map(slug)
    progress = load_progress(slug, concept_map, required=False)
    if progress is None:
        return result, concept_map, None
    if outcomes:
        result["delayed_reviews"] = delayed_reviews(progress["sessions"], compare_from)
    by_id = {c["id"]: c for c in concept_map["concepts"]}
    path = [{"id": key, "title": by_id[key]["title"], "kind": by_id[key]["kind"],
             "status": status_of(progress, key),
             "due": progress["concepts"].get(key, {}).get("review", {}).get("due")}
            for key in concept_map["path"]]
    key, reason = next_concept(concept_map, progress)
    # An earlier capstone is stale once a concept is reopened or relearned.
    capstone = False
    for session in progress["sessions"]:
        if session["kind"] == "capstone":
            capstone = True
        elif session["kind"] == "learn" and session.get("outcome") in ("learned", "reopened"):
            capstone = False
    due = [{"due": date, "concept": concept} for date, concept in due_reviews(progress, today)]
    result.update(setup=progress.get("setup", "ready"), total=len(path),
                  done=sum(c["status"] in DONE for c in path),
                  retained=sum(c["status"] == "retained" for c in path), path=path,
                  due=due, next=key, reason=reason, capstone_done=capstone and reason == "complete",
                  next_due=min((c["due"] for c in path if c["due"]), default=None))
    if reason == "placement":
        result["placed"] = list(progress["concepts"])
        return result, concept_map, progress
    if len(due) > BACKLOG_LIMIT or (due and not key):
        action = "review"
    elif key:
        action = "learn"
    elif not capstone:
        action = "capstone"
    else:
        action = "wait"
    command = "learn" if action == "capstone" else action
    result.update(action=action, command=None if action == "wait" else f"professor {command} {slug}")
    return result, concept_map, progress


def brief_status(report):
    """Return one batch at most. Keep the full --json contract for other clients."""
    result = {k: v for k, v in report.items() if k not in ("path", "placed", "due")}
    if "due" in report:
        result["due_count"] = len(report["due"])
        result["due"] = report["due"][:REVIEW_LIMIT]
    return result


def cmd_status(args, today):
    if args.compare_from is not None:
        if not args.outcomes:
            fail("--compare-from requires --outcomes")
        if not files.valid_date(args.compare_from):
            fail("expected --compare-from YYYY-MM-DD")
    if args.slug:
        slugs = [args.slug]
    elif PAPERS.is_dir():
        slugs = sorted(p.name for p in PAPERS.iterdir() if p.is_dir() and files.SLUG.fullmatch(p.name))
    else:
        slugs = []
    reports = [summarise(slug, today, outcomes=args.outcomes, compare_from=args.compare_from)
               for slug in slugs]
    if args.brief or args.outcomes:
        reports = [brief_status(r) for r in reports]
        print(json.dumps(reports[0] if args.slug else reports, ensure_ascii=False))
        return
    if args.json:
        print(json.dumps(reports[0] if args.slug else reports, ensure_ascii=False, indent=2))
        return
    if not reports:
        print("No papers yet. Start one with professor new-paper <path-to-pdf>.")
    for r in reports:
        if r["setup"] != "ready":
            print(f"{r['paper']}: setup unfinished ({r['setup']}). Do next: {r['command']}")
            continue
        print(f"{r['paper']}: {r['done']} of {r['total']} concepts learned, "
              f"{r['retained']} of them retained, {len(r['due'])} reviews due.")
        if args.slug:
            for index, c in enumerate(r["path"], start=1):
                marker = " <- next" if c["id"] == r["next"] else ""
                print(f"  {index:>2}. [{c['status']:<11}] {c['title']} ({c['id']}, {c['kind']}){marker}")
            for item in r["due"]:
                print(f"  {item['concept']} (due {item['due']})")
            if r["command"] and not r["due"] and r["next_due"]:
                print(f"Next review: {r['next_due']}")
            if r["next"]:
                print(f"Next concept: {r['next']} ({r['reason']})")
        if r["command"]:
            suffix = " (capstone)" if r["action"] == "capstone" else ""
            print(f"Do next: {r['command']}{suffix}")
        else:
            print(f"Next review: {r['next_due']}" if r["next_due"] else "The paper is complete.")


# ----------------------------------------------------------------- updates

def cmd_init(args, today):
    concept_map = load_map(args.slug)
    if load_progress(args.slug, concept_map, required=False) is not None:
        print(f"papers/{args.slug}/progress.json already exists; nothing changed")
        return
    setup = "placement" if args.placement else "ready"
    save_progress(args.slug, {"paper": args.slug, "setup": setup, "concepts": {}, "sessions": []}, today)
    print(f"created papers/{args.slug}/progress.json")


def cmd_finish_setup(args, today):
    concept_map = load_map(args.slug)
    progress = load_progress(args.slug, concept_map)
    if progress.get("setup") != "placement":
        fail("placement is not in progress")
    missing = [c["id"] for c in concept_map["concepts"]
               if c["kind"] == "background" and not progress["concepts"].get(c["id"], {}).get("evidence")]
    if missing:
        fail("placement still needs a result or prediction for: " + ", ".join(missing))
    progress["setup"] = "ready"
    save_progress(args.slug, progress, today)
    print("placement complete")


def cmd_start(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    check_ready(concept_map, progress, args.concept)
    entry = entry_for(progress, args.concept)
    entry["status"] = "in-progress"
    # A new lesson builds on the recorded grade, so it can no longer be corrected.
    entry.pop("last_review", None)
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: in-progress")


def cmd_checkpoint(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    values_file = checkpoint.read_values(paper_dir(args.slug), args)
    status = status_of(progress, args.concept)
    if status == "not-started":
        fail("start the lesson before saving a checkpoint")
    if args.stage == "complete" and status not in DONE:
        fail("record mastery before marking the checkpoint complete")
    if args.stage and status in DONE and args.stage != "complete":
        fail("reopen the concept before starting another lesson")
    if args.stage == "reteach" and not progress["concepts"][args.concept].get("learned_on"):
        fail("reteach is for a previously learned concept. Use teach for a gap in this lesson.")
    concept = next(c for c in concept_map["concepts"] if c["id"] == args.concept)
    changed = checkpoint.save(paper_dir(args.slug), concept, args, today, files.CHECKPOINT)
    if values_file:
        # Used values must not leak into the next save.
        values_file.unlink()
    print(f"{args.concept}: checkpoint {'saved' if changed else 'unchanged'}")


def cmd_learned(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=args.placement)
    if args.placement:
        if status_of(progress, args.concept) != "not-started":
            fail("placement can only skip a new concept")
        if not any(c["id"] == args.concept and c["kind"] == "background" for c in concept_map["concepts"]):
            fail("only background concepts qualify for placement")
    else:
        check_ready(concept_map, progress, args.concept)
    entry = entry_for(progress, args.concept)
    interval = PLACEMENT_INTERVAL if args.placement else FIRST_INTERVAL
    due = today + dt.timedelta(days=interval)
    entry.update({
        "status": "learned",
        "evidence": "placement: " + args.evidence if args.placement else args.evidence,
        "learned_on": today.isoformat(),
        "review": {"due": due.isoformat(), "interval_days": interval, "passes": 0, "lapses_in_a_row": 0},
    })
    log_session(progress, today, "placement" if args.placement else "learn", args.concept, "learned")
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: learned; first review due {due.isoformat()}")


def cmd_note(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map)
    entry_for(progress, args.concept)["evidence"] = args.evidence
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: evidence recorded; status stays {status_of(progress, args.concept)}")


def cmd_review(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    entry = progress["concepts"].get(args.concept)
    if not entry or "review" not in entry:
        fail(f"'{args.concept}' has no review scheduled")
    review = entry["review"]
    if today < dt.date.fromisoformat(review["due"]):
        fail(f"review is not due until {review['due']}; the study day starts at {DAY_STARTS_AT:02}:00")
    # Kept so that regrade can replay this review from the state it started in.
    entry["last_review"] = {"date": today.isoformat(), "result": args.result,
                            "status": entry["status"], "review": dict(review)}
    message = apply_review(entry, args.result, today)
    log_session(progress, today, "review", args.concept, args.result)
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: {args.result}; {message}")


def next_interval(result, interval, days_late):
    """Return the days until the next review.

    A success is credited with the days the learner actually went without a review, up to
    double the scheduled interval, so one long absence cannot push a concept out of sight.
    """
    credited = interval + min(max(days_late, 0), interval)
    if result == "easy":
        return min(max(7, 4 * credited), MAX_INTERVAL)
    if result == "pass":
        return min(max(4, (5 * credited + 1) // 2), MAX_INTERVAL)  # 2.5 times, rounded up
    if result == "partial":
        shortest, longest = PARTIAL_RANGE
        return min(max(shortest, interval), longest)
    return FIRST_INTERVAL


def apply_review(entry, result, day):
    """Move the schedule for one grade given on `day` and describe the outcome."""
    review = entry["review"]
    lapses = review.get("lapses_in_a_row", 0) + 1 if result == "fail" else 0
    if lapses >= LAPSES_BEFORE_RETEACH:
        entry["status"] = "in-progress"
        del entry["review"]
        return "failed twice in a row; back to in-progress, the next lesson re-teaches it"
    days_late = (day - dt.date.fromisoformat(review["due"])).days
    interval = next_interval(result, review["interval_days"], days_late)
    due = (day + dt.timedelta(days=interval)).isoformat()
    review.update({"due": due, "interval_days": interval, "lapses_in_a_row": lapses})
    if result in ("easy", "pass"):
        review["passes"] = review.get("passes", 0) + 1
        learned_on = dt.date.fromisoformat(entry.get("learned_on", day.isoformat()))
        if entry["status"] == "learned" and day > learned_on:
            entry["status"] = "retained"
    return f"{entry['status']}; next review due {due}, interval {interval} day{'s' * (interval != 1)}"


def cmd_regrade(args, today):
    """Replace the grade of a concept's latest review and recalculate its schedule."""
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    entry = progress["concepts"].get(args.concept, {})
    session = next((s for s in reversed(progress["sessions"]) if s.get("concept") == args.concept), None)
    if not session or session["kind"] != "review" or session.get("outcome") not in GRADES:
        fail(f"the latest record for '{args.concept}' is not a graded review")
    old = session["outcome"]
    if old == args.result:
        fail(f"the review is already recorded as {old}")
    saved = entry.get("last_review")
    if saved and (saved["date"], saved["result"]) != (session["date"], old):
        fail("the saved review state does not match the session log")
    if not saved:
        # Older reviews, and reviews followed by a new lesson, have no saved state. In those
        # records a partial changed only the due date and cleared lapses, which a pass clears
        # too, so that one correction can be rebuilt.
        if old != "partial" or args.result != "pass" or "review" not in entry:
            fail("the state before this review was not kept; only partial to pass can be rebuilt")
        saved = {"date": session["date"], "result": old, "status": entry["status"], "review": dict(entry["review"])}
    entry["status"] = saved["status"]
    entry["review"] = dict(saved["review"])
    message = apply_review(entry, args.result, dt.date.fromisoformat(saved["date"]))
    entry["last_review"] = {**saved, "result": args.result}
    session["outcome"] = args.result
    session.setdefault("regraded_from", old)
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: {old} corrected to {args.result}; {message}")


def cmd_reopen(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    if status_of(progress, args.concept) not in DONE:
        fail("only a learned or retained concept can be reopened")
    entry = entry_for(progress, args.concept)
    entry["status"] = "in-progress"
    entry["evidence"] = "reopened: " + args.evidence
    entry.pop("review", None)
    log_session(progress, today, "learn", args.concept, "reopened")
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: back to in-progress")


def cmd_session(args, today):
    concept_map = load_map(args.slug)
    if args.concept:
        require_concept(concept_map, args.concept)
    progress = load_progress(args.slug, concept_map, allow_placement=False)
    if args.kind == "capstone" and next_concept(concept_map, progress)[1] != "complete":
        fail("finish all concepts before recording the capstone")
    log_session(progress, today, args.kind, args.concept, args.outcome)
    save_progress(args.slug, progress, today)
    print(f"logged a {args.kind} session")


# -------------------------------------------------------------------- main

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--date", help="stand in for today's date (YYYY-MM-DD)")

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, handler, *arguments, **options):
        sub = commands.add_parser(name, parents=[common])
        for argument in arguments:
            sub.add_argument(argument)
        for flag, settings in options.items():
            sub.add_argument("--" + flag, **settings)
        sub.set_defaults(handler=handler)
        return sub

    status = commands.add_parser("status", parents=[common])
    status.add_argument("slug", nargs="?")
    output = status.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--brief", action="store_true", help="compact JSON with the oldest eight reviews")
    output.add_argument("--outcomes", action="store_true", help="compact JSON with delayed review grades")
    status.add_argument("--compare-from", metavar="YYYY-MM-DD", help="compare outcomes by lesson date")
    status.set_defaults(handler=cmd_status)
    lesson = add("lesson", cmd_lesson, "slug")
    lesson.add_argument("concept", nargs="?")
    guide = add("guide", cmd_guide, "slug")
    guide.add_argument("--rules-only", action="store_true", help="omit material already returned by lesson")
    guide.add_argument("mode", choices=("learn", "review", "capstone"))
    add("context", cmd_context, "slug", "concept",
        review={"action": "store_true", "help": "leave out the evidence the lesson accumulated"})

    add("validate", cmd_validate, "slug")
    add("init", cmd_init, "slug", placement={"action": "store_true"})
    add("finish-setup", cmd_finish_setup, "slug")
    add("start", cmd_start, "slug", "concept")
    checkpoint.arguments(add("checkpoint", cmd_checkpoint, "slug", "concept"))
    add("learned", cmd_learned, "slug", "concept",
        evidence={"required": True}, placement={"action": "store_true"})
    add("note", cmd_note, "slug", "concept", evidence={"required": True})
    review = add("review", cmd_review, "slug", "concept")
    review.add_argument("result", choices=GRADES)
    add("regrade", cmd_regrade, "slug", "concept").add_argument("result", choices=GRADES)
    add("reopen", cmd_reopen, "slug", "concept", evidence={"required": True})
    session = add("session", cmd_session, "slug")
    session.add_argument("kind", choices=("placement", "learn", "review", "capstone"))
    session.add_argument("--concept")
    session.add_argument("--outcome")

    args = parser.parse_args()
    if args.date is not None and not files.valid_date(args.date):
        fail("expected --date YYYY-MM-DD")
    today = dt.date.fromisoformat(args.date) if args.date else study_day(dt.datetime.now())
    try:
        if args.command in ("status", "lesson", "context", "guide", "validate"):
            args.handler(args, today)
            return
        with progress_lock(args.slug):
            if hasattr(args, "evidence"):
                if not args.evidence.strip():
                    fail("evidence cannot be empty")
                if checkpoint.shell_damaged(args.evidence):
                    fail("evidence has an unbalanced $ or backtick, which is what a shell leaves after "
                         "rewriting a value. Write it in plain words inside single quotes.")
            args.handler(args, today)
    except (OSError, ValueError, OverflowError) as error:
        fail(str(error))


if __name__ == "__main__":
    main()
