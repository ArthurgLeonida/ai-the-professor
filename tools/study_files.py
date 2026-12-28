"""Read compact lesson context and check paper-local files. Python 3.9+."""

import datetime as dt
import json
import re
from pathlib import Path

SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DONE = ("learned", "retained")
STATUSES = ("not-started", "in-progress", *DONE)
CHECKPOINT = ("Stage", "Next step", "Independent", "Assisted", "Review", "Visuals")


def valid_date(value):
    try:
        return dt.date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def strings(values):
    return isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)


def map_errors(data, folder, check_files=False):
    if not isinstance(data, dict) or data.get("paper") != folder.name:
        return ["concept-map.json needs a matching paper slug"]
    concepts, path = data.get("concepts"), data.get("path")
    if not isinstance(concepts, list) or not concepts or not strings(path):
        return ["concept-map.json needs a nonempty concepts list and a path of ids"]
    ids = [c.get("id") for c in concepts if isinstance(c, dict)]
    if len(ids) != len(concepts) or not strings(ids) or not all(SLUG.fullmatch(i) for i in ids):
        return ["each concept needs a kebab-case id"]
    if len(set(ids)) != len(ids) or sorted(ids) != sorted(path):
        return ["every concept id must be unique and appear in the path exactly once"]
    errors = []
    base = folder.resolve()
    position = {key: i for i, key in enumerate(path)}
    for c in concepts:
        key = c["id"]
        if c.get("kind") not in ("background", "paper"):
            errors.append(f"{key}: invalid kind")
        for field in ("title", "role", "summary"):
            if not strings([c.get(field)]):
                errors.append(f"{key}: missing {field}")
        if not strings(c.get("prerequisites")) or not strings(c.get("sources")):
            errors.append(f"{key}: prerequisites and sources must be lists of strings")
            continue
        # A strict topological order excludes both cycles and self-dependencies.
        for prereq in c["prerequisites"]:
            if prereq not in position or position[prereq] >= position[key]:
                errors.append(f"{key}: prerequisite '{prereq}' must appear earlier in the path")
        for source in c["sources"]:
            file = (folder / source).resolve()
            if (not file.is_relative_to(base) or Path(source).is_absolute()
                    or file.suffix != ".md" or "sections" not in file.relative_to(base).parts):
                errors.append(f"{key}: invalid section path '{source}'")
            elif check_files and not file.is_file():
                errors.append(f"{key}: missing source '{source}'")
    return errors


def progress_errors(data, folder, known):
    if not isinstance(data, dict) or data.get("paper") != folder.name:
        return ["progress.json needs a matching paper slug"]
    errors = []
    if data.get("setup", "ready") not in ("placement", "ready"):
        errors.append("invalid setup state")
    if not valid_date(data.get("updated")):
        errors.append("invalid progress update date")
    if not isinstance(data.get("concepts"), dict) or not isinstance(data.get("sessions"), list):
        return errors + ["progress.json needs a concepts object and a sessions list"]
    for key, entry in data["concepts"].items():
        if key not in known or not isinstance(entry, dict) or entry.get("status") not in STATUSES:
            errors.append(f"invalid progress entry for '{key}'")
            continue
        if entry["status"] not in DONE:
            if "review" in entry:
                errors.append(f"{key}: unfinished concept has a review")
            continue
        review = entry.get("review")
        if not valid_date(entry.get("learned_on")):
            errors.append(f"{key}: invalid learned_on date")
        if not isinstance(review, dict):
            errors.append(f"{key}: missing review schedule")
            continue
        if not valid_date(review.get("due")):
            errors.append(f"{key}: invalid review due date")
        elif valid_date(entry.get("learned_on")) and review["due"] <= entry["learned_on"]:
            errors.append(f"{key}: review must be due after learning")
        for field, minimum in (("interval_days", 1), ("passes", 0), ("lapses_in_a_row", 0)):
            if type(review.get(field)) is not int or review[field] < minimum:
                errors.append(f"{key}: invalid review {field}")
    for index, session in enumerate(data["sessions"]):
        if (not isinstance(session, dict) or not valid_date(session.get("date"))
                or session.get("kind") not in ("learn", "review", "placement", "capstone")
                or ("concept" in session and session["concept"] not in known)):
            errors.append(f"invalid session {index + 1}")
    return errors


def questions(folder, known):
    path = folder / "questions.json"
    if not path.exists():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError("questions.json must contain a list")
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict) or not strings([item.get("question")]):
            raise ValueError(f"questions.json: missing question #{i}")
        targets, answers = item.get("targets"), item.get("resolved", {})
        if (not strings(targets) or not targets or not set(targets).issubset(known)
                or not isinstance(answers, dict) or not set(answers).issubset(targets)
                or not strings(list(answers.values()))):
            raise ValueError(f"questions.json: invalid targets or resolutions for question #{i}")
    return items


def markdown_sections(file):
    parts = re.split(r"^## +(.+?) *$", file.read_text(encoding="utf-8"), flags=re.M)
    return {name: body.strip() for name, body in zip(parts[1::2], parts[2::2])}


COMMON_RULES = ("The learner and the goal", "The goal for the paper", "Checks and mastery",
                "Feedback and hints", "Accuracy", "Pacing and context")
MODE_RULES = {
    "learn": ("The lesson loop", "The overview lesson", "Choosing the mode",
              "Using the learner's background", 'When the learner says "just tell me"',
              "Representations", "Notes by hand", "Review"),
    "review": ("Review",),
    "capstone": ("The capstone", "Notes by hand"),
}
PROFILE_SECTIONS = ("General goals", "Preferences", "What the professor has noticed")
STUDY_HISTORY = ("Background in your own words", "Formal study", "Applied experience", "Likely faded")
PAPER_SECTIONS = ("What the paper does", "Limits of background coverage",
                  "Background the paper assumes but does not explain")  # Earlier template


def teaching_guide(root, folder, mode, *, rules_only=False):
    """Select existing sections so each rule has one editable source."""
    method = markdown_sections(root / "tutor" / "method.md")
    required = set(COMMON_RULES + MODE_RULES[mode])
    missing = required.difference(method)
    if missing:
        raise ValueError("missing tutor/method.md sections: " + ", ".join(sorted(missing)))
    blocks = [f"## {name}\n{body}" for name, body in method.items() if name in required]
    if not rules_only:
        blocks.extend(study_material(root, folder, mode))
    return "\n\n".join(blocks)


def study_material(root, folder, mode):
    """Personal and paper-specific part of the guide, also used by lesson startup."""
    blocks = []
    profile_file = root / "learner" / "profile.md"
    profile = markdown_sections(profile_file) if profile_file.is_file() else {}
    sections = STUDY_HISTORY + PROFILE_SECTIONS if mode == "learn" else PROFILE_SECTIONS
    for name in sections:
        if profile.get(name):
            blocks.append(f"## {name}\n{profile[name]}")
    if not profile.get("Preferences"):
        blocks.append("Preferences unavailable. Check the learner profile or ask the learner.")
    goal = folder / "goal.md"
    if goal.is_file():
        blocks.append(goal.read_text(encoding="utf-8").strip())
    if mode != "review":
        paper = folder / "paper.md"
        orientation = markdown_sections(paper) if paper.is_file() else {}
        for name in PAPER_SECTIONS:
            if orientation.get(name):
                blocks.append(f"## {name}\n{orientation[name]}")
    return blocks


def source_papers(folder, concept_map, sources):
    """Identify papers by source folder. A background concept can cite the main paper."""
    papers = {}
    for source in sources:
        parts = Path(source.replace("\\", "/")).parts
        if not parts or ".." in parts:
            continue  # A nonstandard path needs manual verification.
        if parts[0] == "sections":
            papers["sections/"] = {"role": "main", "slug": folder.name}
            if concept_map.get("title"):
                papers["sections/"]["reference"] = concept_map["title"]
        elif len(parts) >= 4 and parts[0] == "background" and parts[2] == "sections":
            papers[f"background/{parts[1]}/sections/"] = {"role": "background", "slug": parts[1]}

    # Keep the slug as a fallback for older papers without a source table.
    paper = folder / "paper.md"
    if any(p["role"] == "background" for p in papers.values()) and paper.is_file():
        table = markdown_sections(paper).get("Background sources", "")
        for line in table.splitlines():
            cells = line.strip().strip("|").split("|", 2)
            if len(cells) < 2 or not cells[1].strip():
                continue
            slug = cells[0].strip().strip("`").replace("\\", "/").strip("/").removeprefix("background/")
            prefix = f"background/{slug}/sections/"
            if prefix in papers:
                papers[prefix]["reference"] = cells[1].strip()
    return papers


def without_evidence(checkpoint):
    """Shorten a checkpoint for a review. The lesson file keeps every line."""
    return "\n".join(line for line in checkpoint.splitlines()
                     if not re.match(r"- (Independent|Assisted)[,:]", line))


def lesson_context(folder, key, known, entry):
    """Exclude old logs, unrelated questions and resolved misconceptions."""
    file = folder / "lessons" / f"{key}.md"
    sections = markdown_sections(file) if file.exists() else {}
    result = {"concept": key, "checkpoint": sections.get("Checkpoint"),
              "names": sections.get("Names used"), "review_questions": sections.get("Review questions"),
              "open": [line for line in sections.get("Misconceptions", "").splitlines()
                       if line.startswith("- [open]")],
              "questions": [q["question"] for q in questions(folder, known)
                            if key in q["targets"] and key not in q.get("resolved", {})]}
    if entry.get("status") == "in-progress" and sections.get("What worked"):
        result["what_worked"] = sections["What worked"]
    if not result["checkpoint"]:
        result["legacy_lesson"] = file.exists()
    if entry.get("status") == "in-progress" and entry.get("learned_on"):
        # A second lapse leaves the old mastery evidence in progress.json.
        result["relearning"] = True
        if str(entry.get("evidence")).startswith("reopened:"):
            result["evidence"] = entry["evidence"]
    elif not result["checkpoint"] or entry.get("status") == "in-progress":
        result["evidence"] = entry.get("evidence")
    return result


def material_errors(folder, known):
    errors = []
    try:
        questions(folder, known)
    except ValueError as error:
        errors.append(str(error))
    for file in (folder / "lessons").glob("*.md"):
        if file.stem == "capstone":
            continue
        if file.stem not in known:
            errors.append(f"unknown lesson {file.name}")
        sections = markdown_sections(file)
        if "Checkpoint" in sections:
            if len(re.findall(r"^## +Checkpoint *$", file.read_text(encoding="utf-8"), re.M)) > 1:
                errors.append(f"{file.name}: duplicate Checkpoint")
            for label in CHECKPOINT:
                if not re.search(rf"^- {label}: +\S", sections["Checkpoint"], re.M):
                    errors.append(f"{file.name}: checkpoint needs '{label}'")
        elif not re.search(r"^- Next step: +\S", file.read_text(encoding="utf-8"), re.M):
            errors.append(f"{file.name}: missing Checkpoint or legacy Next step")
    cards = folder / "flashcards.md"
    if cards.exists():
        for key in re.findall(r"^### +(\S+)\s*$", cards.read_text(encoding="utf-8"), re.M):
            if key not in known:
                errors.append(f"flashcards.md: unknown concept '{key}'")
    return errors
