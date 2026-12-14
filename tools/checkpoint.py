"""Patch one lesson's Markdown in one atomic write. The caller holds the paper lock."""

import json
import os
import re
import tempfile
from pathlib import Path

FIELDS = {"stage": "Stage", "next": "Next step", "example": "Working example",
          "independent": "Independent", "assisted": "Assisted", "review": "Review",
          "visuals": "Visuals"}
SECTIONS = {"worked": "What worked", "name": "Names used", "open": "Misconceptions",
            "question": "Review questions", "park": "Parking lot", "log": "Session log"}
STAGES = ("probe", "teach", "check", "closing", "complete", "reteach")
VALUES_FILE = "checkpoint-values.json"


def arguments(parser):
    parser.add_argument("--stage", choices=STAGES)
    for field in FIELDS:
        if field != "stage":
            parser.add_argument("--" + field)
    for field in (*SECTIONS, "resolve"):
        parser.add_argument("--" + field, action="append")
    parser.add_argument("--values", action="store_true",
                        help=f"also read flag values from {VALUES_FILE} in the paper folder, "
                             "for text a shell would alter (maths, code, quotations)")


def shell_damaged(value):
    """A shell that expands part of a value usually leaves an odd number of $ or backticks."""
    return value.count("$") % 2 == 1 or value.count("`") % 2 == 1


def read_values(folder, args):
    """Merge values from a JSON file, so that maths, code and quotations never pass through a shell.

    Returns the file to delete once the checkpoint is saved, or None.
    """
    given = {key: getattr(args, key) for key in (*FIELDS, *SECTIONS, "resolve")}
    for key, value in given.items():
        for item in [value] if isinstance(value, str) else value or ():
            if shell_damaged(item):
                raise ValueError(f"--{key} has an unbalanced $ or backtick, which is what a shell leaves "
                                 f"after rewriting a value. Put the values in {VALUES_FILE} and pass --values.")
    if not args.values:
        return None
    path = folder / VALUES_FILE
    if path.is_symlink():
        raise ValueError(f"{VALUES_FILE} must be a regular file in the paper folder")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{VALUES_FILE} must hold one JSON object keyed by flag name")
    for key, value in data.items():
        if key in FIELDS:
            if not isinstance(value, str) or (key == "stage" and value not in STAGES):
                raise ValueError(f"{VALUES_FILE}: invalid value for '{key}'")
            if given[key] is not None:
                raise ValueError(f"'{key}' is given both as a flag and in {VALUES_FILE}")
            setattr(args, key, value)
        elif key in given:
            items = [value] if isinstance(value, str) else value
            if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
                raise ValueError(f"{VALUES_FILE}: '{key}' needs a string or a list of strings")
            setattr(args, key, (given[key] or []) + items)
        else:
            raise ValueError(f"{VALUES_FILE}: unknown key '{key}'")
    return path


def line(value):
    if not value.strip() or value.splitlines() != [value]:
        raise ValueError("checkpoint values must be nonempty single lines")
    return value.strip()


def section(lines, title):
    """Return the body range. Never silently pick one of two conflicting sections."""
    headings = [i for i, s in enumerate(lines) if re.match(r"^## +", s)]
    matches = [i for i in headings if lines[i][2:].strip() == title]
    if len(matches) > 1:
        raise ValueError(f"duplicate {title} section")
    if not matches:
        return None
    start = matches[0]
    return start + 1, next((i for i in headings if i > start), len(lines))


def create_checkpoint(lines, title, args, required, newline):
    if not args.stage or not args.next:
        raise ValueError("first checkpoint requires --stage and --next")
    if not lines:
        lines.extend(["# " + line(title) + newline, newline])
    # Preserve an older handoff verbatim in the history.
    old = [s for s in lines if s.startswith("- Next step:")]
    if len(old) > 1:
        raise ValueError("ambiguous legacy Next step, inspect before migrating")
    if old:
        lines.remove(old[0])
        lines.extend([newline, "## Archived handoff" + newline, old[0].rstrip("\r\n") + newline])
    pos = next((i for i, s in enumerate(lines) if s.startswith("## ")), len(lines))
    if pos and not lines[pos - 1].endswith("\n"):
        lines[pos - 1] += newline
    lines[pos:pos] = ["## Checkpoint" + newline] + [
        f"- {key}: none{newline}" for key in required] + [newline]


def field_positions(lines, bounds, required):
    start, end = bounds
    positions = {}
    for label in FIELDS.values():
        matches = [i for i in range(start, end) if lines[i].startswith(f"- {label}:")]
        if len(matches) > 1 or (not matches and label in required):
            raise ValueError(f"missing or duplicate checkpoint field: {label}")
        if matches:
            positions[label] = matches[0]
    return positions


def archive_assessment(lines, bounds, positions, required, today, newline):
    """Keep prior evidence, including custom fields, outside the new assessment."""
    start, end = bounds
    previous = lines[start:end]
    if not previous[-1].endswith("\n"):
        previous[-1] += newline
    carry = ("Review", "Visuals")
    lines[start:end] = [lines[positions[key]].rstrip("\r\n") + newline if key in carry
                        else f"- {key}: none{newline}" for key in required] + [newline]
    archive = section(lines, "Previous assessments")
    if archive is None:
        if not lines[-1].endswith("\n"):
            lines[-1] += newline
        lines.extend([newline, "## Previous assessments" + newline])
        pos = len(lines)
    else:
        pos = archive[1]
    lines[pos:pos] = [f"### Reopened {today}{newline}", *previous, newline]


def update_fields(lines, fields, args, today, required, newline):
    bounds = section(lines, "Checkpoint")
    positions = field_positions(lines, bounds, required)
    stage = lines[positions["Stage"]].split(":", 1)[1].strip().split(",")[0]
    if args.stage == "reteach" and stage not in ("reteach", "none"):
        if not args.next:
            raise ValueError("restarting an assessment requires --next")
        archive_assessment(lines, bounds, positions, required, today, newline)
        positions = field_positions(lines, section(lines, "Checkpoint"), required)
    for label, value in fields.items():
        if label not in positions:
            continue
        i = positions[label]
        old = lines[i].split(":", 1)[1].strip()
        if label in ("Independent", "Assisted") and old and old.lower() != "none":
            if value in old.split(" | "):
                continue
            value = old + " | " + value
        lines[i] = f"- {label}: {value}{newline}"

    if "Working example" in fields and "Working example" not in positions:
        line_text = f"- Working example: {fields['Working example']}{newline}"
        lines.insert(positions["Next step"] + 1, line_text)


def update_sections(lines, args, today, newline):
    for item in args.resolve or ():
        item = line(item)
        lo, hi = section(lines, "Misconceptions") or (0, 0)
        hits = [i for i in range(lo, hi) if lines[i].rstrip() == "- [open] " + item]
        resolved = f"- [resolved {today}] {item}{newline}"
        if not hits and resolved in lines[lo:hi]:
            continue
        if len(hits) != 1:
            raise ValueError("--resolve needs one exact open misconception, including its date")
        lines[hits[0]] = resolved

    for key, name in SECTIONS.items():
        for value in getattr(args, key) or ():
            value = line(value)
            bounds = section(lines, name)
            if bounds is None:
                pos = next((i for i, s in enumerate(lines) if s.rstrip() == "## Session log"), len(lines))
                if pos and not lines[pos - 1].endswith("\n"):
                    lines[pos - 1] += newline
                lines[pos:pos] = ["## " + name + newline, newline]
                bounds = section(lines, name)
            lo, hi = bounds
            while hi > lo and not lines[hi - 1].strip():
                hi -= 1
            if hi and not lines[hi - 1].endswith("\n"):
                lines[hi - 1] += newline
            if key == "log":
                dates = [i for i in range(lo, hi) if lines[i].startswith("### ")]
                if dates and lines[dates[-1]].startswith(f"### {today}"):
                    lo = dates[-1] + 1
                else:
                    lines.insert(hi, f"### {today}{newline}")
                    hi += 1
                    lo = hi
            if key == "open":
                value = f"[open] {value} ({today})"
            bullet = f"- {value}{newline}"
            if bullet not in lines[lo:hi]:
                lines.insert(hi, bullet)


def patch_lesson(text, title, args, today, required):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    fields = {label: line(getattr(args, key)) for key, label in FIELDS.items()
              if getattr(args, key) is not None}
    if "Stage" in fields:
        fields["Stage"] += f", {today}"
    if not fields and not any(getattr(args, k) for k in (*SECTIONS, "resolve")):
        raise ValueError("no checkpoint changes supplied")

    if section(lines, "Checkpoint") is None:
        create_checkpoint(lines, title, args, required, newline)
    update_fields(lines, fields, args, today, required, newline)
    update_sections(lines, args, today, newline)
    return "".join(lines)


def save(folder, concept, args, today, required):
    directory = folder / "lessons"
    path = directory / (concept["id"] + ".md")
    if directory.resolve() != folder.resolve() / "lessons" or path.is_symlink():
        raise ValueError("lesson must stay inside the paper's lessons folder")
    old = path.read_bytes() if path.exists() else b""
    updated = patch_lesson(old.decode("utf-8"), concept["title"], args, today, required).encode("utf-8")
    if updated == old:
        return False
    directory.mkdir(exist_ok=True)
    temp = tempfile.NamedTemporaryFile(dir=directory, delete=False, suffix=".tmp")
    try:
        with temp:
            temp.write(updated)
        os.replace(temp.name, path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return True
