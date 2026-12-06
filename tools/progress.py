"""Read and update a paper's progress, and check its concept map.

The professor calls this instead of editing progress.json by hand, so that
dates, review intervals and the JSON itself are always right.

    python tools/progress.py status [slug]
    python tools/progress.py validate <slug>
    python tools/progress.py init <slug>
    python tools/progress.py start <slug> <concept>
    python tools/progress.py learned <slug> <concept> --evidence "..." [--placement]
    python tools/progress.py note <slug> <concept> --evidence "..."
    python tools/progress.py review <slug> <concept> pass|partial|fail
    python tools/progress.py reopen <slug> <concept> --evidence "..."
    python tools/progress.py session <slug> <kind> [--concept id] [--outcome text]

Every command accepts --date YYYY-MM-DD to stand in for today.
The file formats are described in tutor/formats.md.
"""

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "papers"

STATUSES = ("not-started", "in-progress", "learned", "retained")
DONE = ("learned", "retained")
KINDS = ("background", "paper")
LADDER = (1, 3, 7, 16, 35, 75, 150)
PLACEMENT_INTERVAL = 7
LAPSES_BEFORE_RETEACH = 2
WARMUP_LIMIT = 3


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def paper_dir(slug):
    folder = PAPERS / slug
    if not folder.is_dir():
        fail(f"no paper folder papers/{slug}/")
    return folder


def load_map(slug):
    path = paper_dir(slug) / "concept-map.json"
    if not path.exists():
        fail(f"papers/{slug}/concept-map.json does not exist; /new-paper has not finished")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"papers/{slug}/concept-map.json is not valid JSON: {error}")


def load_progress(slug, required=True):
    path = paper_dir(slug) / "progress.json"
    if not path.exists():
        if required:
            fail(f"papers/{slug}/progress.json does not exist; run: python tools/progress.py init {slug}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        fail(f"papers/{slug}/progress.json is not valid JSON: {error}")


def save_progress(slug, progress, today):
    progress["updated"] = today.isoformat()
    path = paper_dir(slug) / "progress.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(progress, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def concept_ids(concept_map):
    return [concept["id"] for concept in concept_map.get("concepts", [])]


def require_concept(concept_map, concept_id):
    if concept_id not in concept_ids(concept_map):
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


def next_concept(concept_map, progress):
    """The concept /learn should teach, and why nothing is offered when it is None."""
    by_id = {concept["id"]: concept for concept in concept_map["concepts"]}
    path = concept_map["path"]
    for concept_id in path:
        if status_of(progress, concept_id) == "in-progress":
            return concept_id, "resume"
    blocked = False
    for concept_id in path:
        if status_of(progress, concept_id) in DONE:
            continue
        prerequisites = by_id[concept_id].get("prerequisites", [])
        if all(status_of(progress, p) in DONE for p in prerequisites):
            return concept_id, "new"
        blocked = True
    return None, "blocked" if blocked else "complete"


# ---------------------------------------------------------------- validate

def find_problems(slug):
    """Return (errors, warnings) for the concept map and the progress file."""
    errors, warnings = [], []
    folder = paper_dir(slug)
    concept_map = load_map(slug)

    concepts = concept_map.get("concepts")
    path = concept_map.get("path")
    if not isinstance(concepts, list) or not isinstance(path, list):
        return ["concept-map.json needs a 'concepts' list and a 'path' list"], warnings

    ids = [concept.get("id") for concept in concepts]
    for concept_id in sorted({i for i in ids if ids.count(i) > 1}, key=str):
        errors.append(f"concept id '{concept_id}' appears more than once")
    known = set(ids)

    for concept in concepts:
        concept_id = concept.get("id")
        for field in ("id", "title", "summary", "role", "kind", "prerequisites", "sources"):
            if field not in concept:
                errors.append(f"concept '{concept_id}' has no '{field}'")
        if concept.get("kind") not in KINDS:
            errors.append(f"concept '{concept_id}' has kind '{concept.get('kind')}', expected one of {KINDS}")
        for prerequisite in concept.get("prerequisites", []):
            if prerequisite not in known:
                errors.append(f"concept '{concept_id}' lists unknown prerequisite '{prerequisite}'")
        for source in concept.get("sources", []):
            if not (folder / source).is_file():
                errors.append(f"concept '{concept_id}' lists source '{source}', which does not exist")

    for concept_id in path:
        if concept_id not in known:
            errors.append(f"path contains unknown concept '{concept_id}'")
    for concept_id in sorted({i for i in path if path.count(i) > 1}, key=str):
        errors.append(f"path contains '{concept_id}' more than once")
    for concept_id in ids:
        if concept_id not in path:
            errors.append(f"concept '{concept_id}' is missing from the path")

    by_id = {concept.get("id"): concept for concept in concepts}
    position = {concept_id: index for index, concept_id in enumerate(path)}
    for concept_id in path:
        for prerequisite in by_id.get(concept_id, {}).get("prerequisites", []):
            if prerequisite in position and position[prerequisite] > position[concept_id]:
                errors.append(f"path puts '{concept_id}' before its prerequisite '{prerequisite}'")

    if path and path[0] in by_id:
        first = by_id[path[0]]
        if first.get("id") != "overview" or first.get("prerequisites"):
            warnings.append("the path does not start with an 'overview' concept that has no prerequisites")

    progress = load_progress(slug, required=False)
    if progress is not None:
        for concept_id, entry in progress.get("concepts", {}).items():
            if concept_id not in known:
                errors.append(f"progress.json has concept '{concept_id}', which is not in the map")
            if entry.get("status") not in STATUSES:
                errors.append(f"progress.json gives '{concept_id}' status '{entry.get('status')}'")
    return errors, warnings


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

def summarise(slug, today):
    concept_map = load_map(slug)
    progress = load_progress(slug, required=False)
    if progress is None:
        return None
    path = concept_map["path"]
    statuses = [status_of(progress, concept_id) for concept_id in path]
    concept_id, reason = next_concept(concept_map, progress)
    capstone_done = any(s.get("kind") == "capstone" for s in progress.get("sessions", []))
    upcoming = sorted(
        entry["review"]["due"]
        for entry in progress["concepts"].values()
        if entry.get("review", {}).get("due")
    )
    return {
        "map": concept_map,
        "progress": progress,
        "total": len(path),
        "done": sum(status in DONE for status in statuses),
        "retained": statuses.count("retained"),
        "due": due_reviews(progress, today),
        "next": concept_id,
        "reason": reason,
        "capstone_done": capstone_done,
        "next_due": upcoming[0] if upcoming else None,
    }


def advice(slug, summary):
    due = len(summary["due"])
    if summary["next"] is None and summary["reason"] == "blocked":
        return f"The path is blocked; run: python tools/progress.py validate {slug}"
    if due > WARMUP_LIMIT:
        return f"/review {slug}   ({due} reviews are due; a lesson's warm-up only covers {WARMUP_LIMIT})"
    if summary["next"] is not None:
        return f"/learn {slug}"
    if not summary["capstone_done"]:
        return f"/learn {slug}   (all concepts are learned; this runs the capstone)"
    if due:
        return f"/review {slug}"
    if summary["next_due"]:
        return f"Nothing to do today. Next review is due {summary['next_due']}."
    return "Nothing to do. The paper is complete."


def cmd_status(args, today):
    if args.slug:
        summary = summarise(args.slug, today)
        if summary is None:
            print(f"{args.slug}: setup is not finished (no progress.json). Finish /new-paper for this paper.")
            return
        by_id = {concept["id"]: concept for concept in summary["map"]["concepts"]}
        print(f"{args.slug}: {summary['done']} of {summary['total']} concepts learned, "
              f"{summary['retained']} of them retained")
        print()
        print("Path")
        for index, concept_id in enumerate(summary["map"]["path"], start=1):
            status = status_of(summary["progress"], concept_id)
            concept = by_id[concept_id]
            marker = " <- next" if concept_id == summary["next"] else ""
            print(f"  {index:>2}. [{status:<11}] {concept['title']} ({concept_id}, {concept['kind']}){marker}")
        print()
        if summary["due"]:
            print(f"Reviews due ({len(summary['due'])})")
            for due, concept_id in summary["due"]:
                print(f"  {concept_id} (due {due})")
        else:
            print("Reviews due: none" + (f" (next on {summary['next_due']})" if summary["next_due"] else ""))
        print()
        if summary["next"]:
            entry = summary["progress"]["concepts"].get(summary["next"], {})
            kind = "resume the lesson file" if summary["reason"] == "resume" else "prerequisites are met"
            print(f"Next concept: {summary['next']} ({kind})")
            if entry.get("evidence"):
                print(f"  What is known so far: {entry['evidence']}")
        elif summary["reason"] == "complete":
            print("Next concept: none, every concept is learned"
                  + ("" if summary["capstone_done"] else "; the capstone has not been done"))
        print(f"Do next: {advice(args.slug, summary)}")
        return

    slugs = sorted(p.name for p in PAPERS.iterdir() if p.is_dir()) if PAPERS.is_dir() else []
    if not slugs:
        print("No papers yet. Start one with /new-paper <path-to-pdf>.")
        return
    for slug in slugs:
        if not (PAPERS / slug / "concept-map.json").exists():
            print(f"{slug}: setup is not finished. Finish /new-paper for this paper.")
            continue
        summary = summarise(slug, today)
        if summary is None:
            print(f"{slug}: setup is not finished (placement not done). Finish /new-paper for this paper.")
            continue
        print(f"{slug}: {summary['done']} of {summary['total']} learned, {len(summary['due'])} reviews due. "
              f"Do next: {advice(slug, summary)}")


# ----------------------------------------------------------------- updates

def cmd_init(args, today):
    load_map(args.slug)
    if load_progress(args.slug, required=False) is not None:
        print(f"papers/{args.slug}/progress.json already exists; nothing changed")
        return
    save_progress(args.slug, {"paper": args.slug, "updated": "", "concepts": {}, "sessions": []}, today)
    print(f"created papers/{args.slug}/progress.json")


def cmd_start(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug)
    entry = entry_for(progress, args.concept)
    if entry["status"] in DONE:
        fail(f"'{args.concept}' is already {entry['status']}; use 'reopen' to teach it again")
    entry["status"] = "in-progress"
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: in-progress")


def cmd_learned(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug)
    entry = entry_for(progress, args.concept)
    interval = PLACEMENT_INTERVAL if args.placement else LADDER[0]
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
    progress = load_progress(args.slug)
    entry_for(progress, args.concept)["evidence"] = args.evidence
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: evidence recorded; status stays {status_of(progress, args.concept)}")


def cmd_review(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug)
    entry = progress["concepts"].get(args.concept)
    if not entry or "review" not in entry:
        fail(f"'{args.concept}' has no review scheduled")
    review = entry["review"]
    interval = review.get("interval_days", LADDER[0])
    message = ""

    if args.result == "pass":
        interval = next((step for step in LADDER if step > interval), LADDER[-1])
        review.update({"interval_days": interval, "passes": review.get("passes", 0) + 1, "lapses_in_a_row": 0})
        review["due"] = (today + dt.timedelta(days=interval)).isoformat()
        learned_on = dt.date.fromisoformat(entry.get("learned_on", today.isoformat()))
        if entry["status"] == "learned" and today > learned_on:
            entry["status"] = "retained"
        message = f"{entry['status']}; next review due {review['due']}"
    elif args.result == "partial":
        review["due"] = (today + dt.timedelta(days=interval)).isoformat()
        message = f"{entry['status']}; interval kept, next review due {review['due']}"
    else:
        lapses = review.get("lapses_in_a_row", 0) + 1
        if lapses >= LAPSES_BEFORE_RETEACH:
            entry["status"] = "in-progress"
            del entry["review"]
            message = "failed twice in a row; back to in-progress, the next lesson re-teaches it"
        else:
            review.update({"interval_days": LADDER[0], "lapses_in_a_row": lapses})
            review["due"] = (today + dt.timedelta(days=LADDER[0])).isoformat()
            message = f"{entry['status']}; next review due {review['due']}"

    log_session(progress, today, "review", args.concept, args.result)
    save_progress(args.slug, progress, today)
    print(f"{args.concept}: {args.result}; {message}")


def cmd_reopen(args, today):
    concept_map = load_map(args.slug)
    require_concept(concept_map, args.concept)
    progress = load_progress(args.slug)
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
    progress = load_progress(args.slug)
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
    status.set_defaults(handler=cmd_status)

    add("validate", cmd_validate, "slug")
    add("init", cmd_init, "slug")
    add("start", cmd_start, "slug", "concept")
    add("learned", cmd_learned, "slug", "concept",
        evidence={"required": True}, placement={"action": "store_true"})
    add("note", cmd_note, "slug", "concept", evidence={"required": True})
    review = add("review", cmd_review, "slug", "concept")
    review.add_argument("result", choices=("pass", "partial", "fail"))
    add("reopen", cmd_reopen, "slug", "concept", evidence={"required": True})
    session = add("session", cmd_session, "slug")
    session.add_argument("kind", choices=("placement", "learn", "review", "capstone"))
    session.add_argument("--concept")
    session.add_argument("--outcome")

    args = parser.parse_args()
    today = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    args.handler(args, today)


if __name__ == "__main__":
    main()
