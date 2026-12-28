"""Send a paper's flashcards to Anki through the AnkiConnect add-on.

The professor writes cards to papers/<slug>/flashcards.md and then runs
`push`. Cards that cannot be sent (Anki closed, add-on missing) stay marked
`pending` in the file and go out on the next push, so a lesson never waits
on Anki.

    python tools/anki.py update <slug> <note-id> [--apply <preview-token>]
    python tools/anki.py check
    python tools/anki.py list <slug>
    python tools/anki.py push <slug> [--sync] [--force]

Needs Anki desktop running with the AnkiConnect add-on (code 2055492159).
The card file format is described in tutor/formats.md.
"""

import argparse
import hashlib
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

if __package__:
    from .study_files import SLUG
else:
    from study_files import SLUG

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "papers"
URL = os.environ.get("ANKI_CONNECT_URL", "http://127.0.0.1:8765")

MODEL = "Professor Basic"
DECK_ROOT = "Professor"
MAX_PER_LESSON = 3

CARD_CSS = """.card { font-family: sans-serif; font-size: 20px; text-align: left; color: #222; background: #fff; }
.source { margin-top: 1.5em; font-size: 13px; color: #888; }"""
FRONT_TEMPLATE = "{{Front}}"
BACK_TEMPLATE = '{{FrontSide}}<hr id="answer">{{Back}}<div class="source">{{Source}}</div>'


class AnkiUnreachable(Exception):
    pass


class AnkiError(Exception):
    pass


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def anki(action, **params):
    payload = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    request = urllib.request.Request(URL, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            reply = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as error:
        raise AnkiUnreachable(str(error)) from error
    if reply.get("error"):
        raise AnkiError(reply["error"])
    return reply.get("result")


# ------------------------------------------------------------- card file

HEADER = re.compile(r"^### +(\S+)\s*$")
FIELD = re.compile(r"^- (Added|Why|Anki|Verified): *(.*)$")


def card_file(slug):
    folder = PAPERS / slug
    if not SLUG.fullmatch(slug) or folder.resolve().parent != PAPERS.resolve() or not folder.is_dir():
        fail(f"no paper folder papers/{slug}/")
    return folder / "flashcards.md"


def parse_cards(text):
    """Return (preamble_lines, cards). Each card keeps its lines so the file can be rewritten."""
    preamble, cards, current = [], [], None
    for line in text.splitlines():
        match = HEADER.match(line)
        if match:
            current = {"concept": match.group(1), "lines": [line]}
            cards.append(current)
        elif current is None:
            preamble.append(line)
        else:
            current["lines"].append(line)

    for card in cards:
        card.update({"added": "", "why": "", "verified": "", "anki": "pending", "front": "", "back": ""})
        section, front, back = None, [], []
        for line in card["lines"][1:]:
            field = FIELD.match(line)
            if field and section is None:
                card[field.group(1).lower()] = field.group(2).strip()
            elif line.startswith("Q:"):
                section = "front"
                front.append(line[2:].strip())
            elif line.startswith("A:"):
                section = "back"
                back.append(line[2:].strip())
            elif section == "front":
                front.append(line)
            elif section == "back":
                back.append(line)
        card["front"] = "\n".join(front).strip()
        card["back"] = "\n".join(back).strip()
    return preamble, cards


def set_anki_field(card, value):
    card["anki"] = value
    for index, line in enumerate(card["lines"]):
        if line.startswith("- Anki:"):
            card["lines"][index] = f"- Anki: {value}"
            return
    card["lines"].insert(1, f"- Anki: {value}")


def write_cards(path, preamble, cards):
    lines = list(preamble)
    for card in cards:
        lines.extend(card["lines"])
    temporary = path.with_suffix(".md.tmp")
    temporary.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    os.replace(temporary, path)


def to_html(text):
    """Escape the text, turn $...$ maths into Anki's MathJax delimiters, keep line breaks."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\$\$(.+?)\$\$", lambda m: r"\[" + m.group(1) + r"\]", text, flags=re.S)
    text = re.sub(r"(?<![\\$])\$(?!\s)(.+?)(?<![\\\s])\$", lambda m: r"\(" + m.group(1) + r"\)", text)
    return text.replace("\n", "<br>")


def concept_titles(slug):
    path = PAPERS / slug / "concept-map.json"
    if not path.exists():
        return slug, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("title", slug), {c["id"]: c.get("title", c["id"]) for c in data.get("concepts", [])}


# ---------------------------------------------------------------- commands

def cmd_check(args):
    try:
        version = anki("version")
    except AnkiUnreachable:
        print("Anki is not reachable. Open Anki desktop and make sure the AnkiConnect add-on "
              "(code 2055492159) is installed. Cards stay pending until then.")
        sys.exit(2)
    print(f"Anki is reachable (AnkiConnect version {version}).")


def cmd_list(args):
    path = card_file(args.slug)
    if not path.exists():
        print(f"{args.slug}: no flashcards yet")
        return
    _, cards = parse_cards(path.read_text(encoding="utf-8"))
    pending = [c for c in cards if c["anki"] == "pending"]
    print(f"{args.slug}: {len(cards)} cards, {len(pending)} pending")
    per_concept = {}
    for card in cards:
        per_concept[card["concept"]] = per_concept.get(card["concept"], 0) + 1
    for concept, count in per_concept.items():
        print(f"  {concept}: {count}")


def same_note(note, taken):
    """Return the id of the one unclaimed note that is this exact card, or None.

    A push interrupted after Anki stored the card leaves it pending here.
    """
    ids = anki("findNotes", query=" ".join(f'"tag:{tag}"' for tag in note["tags"]))
    found = [n["noteId"] for n in (anki("notesInfo", notes=ids) if ids else [])
             if n.get("modelName") == MODEL and set(note["tags"]).issubset(n.get("tags", []))
             and str(n["noteId"]) not in taken
             and all(n["fields"].get(key, {}).get("value") == note["fields"][key] for key in ("Front", "Back"))]
    return found[0] if len(found) == 1 else None


def cmd_push(args):
    path = card_file(args.slug)
    if not path.exists():
        print(f"{args.slug}: no flashcards.md, nothing to push")
        return
    preamble, cards = parse_cards(path.read_text(encoding="utf-8"))

    problems = [f"card for '{c['concept']}' has no question or no answer"
                for c in cards if not c["front"] or not c["back"]]
    title, titles = concept_titles(args.slug)
    for card in cards:
        if card["concept"] not in titles:
            problems.append(f"unknown concept '{card['concept']}'")
        if card["anki"] == "pending" and not card["verified"]:
            problems.append(f"verify the source for '{card['concept']}' and add a Verified line first")
    lessons = {}
    for card in cards:
        key = (card["concept"], card["added"])
        lessons[key] = lessons.get(key, 0) + 1
    if not args.force:
        problems += [f"{count} cards were added for '{concept}' on {added}; the limit is {MAX_PER_LESSON} per lesson"
                     for (concept, added), count in lessons.items() if count > MAX_PER_LESSON]
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        print("Nothing was pushed. Fix flashcards.md and push again.", file=sys.stderr)
        sys.exit(1)

    pending = [c for c in cards if c["anki"] == "pending"]
    if not pending:
        print(f"{args.slug}: {len(cards)} cards, none pending")
        return

    deck = f"{DECK_ROOT}::{args.slug}"
    try:
        if MODEL not in anki("modelNames"):
            anki("createModel", modelName=MODEL, inOrderFields=["Front", "Back", "Source"], css=CARD_CSS,
                 cardTemplates=[{"Name": "Card 1", "Front": FRONT_TEMPLATE, "Back": BACK_TEMPLATE}])
        anki("createDeck", deck=deck)
    except AnkiUnreachable:
        print(f"Anki is not reachable. {len(pending)} cards stay pending in papers/{args.slug}/flashcards.md "
              "and will be added the next time this runs with Anki open.")
        return
    except AnkiError as error:
        fail(f"Anki refused the setup: {error}")

    added = 0
    for card in pending:
        note = {
            "deckName": deck,
            "modelName": MODEL,
            "fields": {
                "Front": to_html(card["front"]),
                "Back": to_html(card["back"]),
                "Source": html.escape(f"{title}: {titles.get(card['concept'], card['concept'])}"),
            },
            "tags": ["professor", f"paper::{args.slug}", f"concept::{card['concept']}"],
            "options": {"allowDuplicate": False},
        }
        try:
            try:
                note_id = anki("addNote", note=note)
                added += 1
            except AnkiError as error:
                if "duplicate" not in str(error).lower():
                    raise
                note_id = same_note(note, {c["anki"] for c in cards})
                print(f"  {card['concept']}: already in Anki, "
                      + ("skipped" if note_id is None else f"linked to note {note_id}"))
        except AnkiUnreachable:
            print("Anki stopped responding; the remaining cards stay pending.")
            break
        except AnkiError as error:
            print(f"  {card['concept']}: Anki refused the card ({error}); it stays pending")
            continue
        set_anki_field(card, "duplicate, already in Anki" if note_id is None else str(note_id))
        # Save each id at once, so an interruption cannot separate a sent card from its note.
        write_cards(path, preamble, cards)

    still = sum(c["anki"] == "pending" for c in cards)
    print(f"{args.slug}: added {added} cards to the deck '{deck}'. {len(cards)} cards in total, {still} pending.")

    if args.sync and added:
        try:
            anki("sync")
            print("Asked Anki to sync.")
        except (AnkiUnreachable, AnkiError) as error:
            print(f"Sync did not start ({error}); sync from Anki yourself.")


def note_fields(note_id, slug, concept):
    notes = anki("notesInfo", notes=[note_id])
    if not notes or len(notes) != 1 or notes[0].get("noteId") != note_id:
        fail("Anki did not return the selected note. Check the active profile and note id.")
    note = notes[0]
    tags = {"professor", f"paper::{slug}", f"concept::{concept}"}
    if note.get("modelName") != MODEL or not tags.issubset(note.get("tags", [])):
        fail("note model or paper/concept tags do not match the local card")
    try:
        return {key: note["fields"][key]["value"] for key in ("Front", "Back")}
    except (KeyError, TypeError):
        fail("Anki note is missing the expected Front or Back field")


def cmd_update(args):
    """Change one verified note in place only after an exact preview."""
    path = card_file(args.slug)
    if not path.exists():
        fail("no flashcards.md")
    _, cards = parse_cards(path.read_text(encoding="utf-8"))
    matches = [c for c in cards if c["anki"] == str(args.note_id)]
    if len(matches) != 1:
        fail("expected exactly one local card with that Anki id")
    card = matches[0]
    if card["concept"] not in concept_titles(args.slug)[1]:
        fail("unknown concept")
    if not all(card[field] for field in ("front", "back", "verified")):
        fail("check the question, answer and Verified source before updating")
    desired = {"Front": to_html(card["front"]), "Back": to_html(card["back"])}
    try:
        current = note_fields(args.note_id, args.slug, card["concept"])
        if current == desired:
            print("Already up to date.")
            return
        preview = [args.slug, card["concept"], args.note_id, current, desired, card["verified"]]
        token = hashlib.sha256(json.dumps(preview, sort_keys=True).encode()).hexdigest()[:16]
        if not args.apply:
            print(f"Preview only. Note {args.note_id}, verified against {card['verified']}")
            for field in desired:
                if current[field] != desired[field]:
                    print(f"{field}\n- {current[field]}\n+ {desired[field]}")
            print(f"After approval: python tools/anki.py update {args.slug} {args.note_id} --apply {token}")
            return
        if args.apply != token:
            fail("preview mismatch. Preview the current changes again.")
        anki("updateNoteFields", note={"id": args.note_id, "fields": desired})
        if note_fields(args.note_id, args.slug, card["concept"]) != desired:
            fail("could not verify the update. Close any note editor and preview again.")
        print(f"Verified changes to note {args.note_id}.")
    except (AnkiError, AnkiUnreachable) as error:
        fail(f"Anki could not confirm this operation ({error}). Preview again when available.")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").set_defaults(handler=cmd_check)
    listing = commands.add_parser("list")
    listing.add_argument("slug")
    listing.set_defaults(handler=cmd_list)
    push = commands.add_parser("push")
    push.add_argument("slug")
    push.add_argument("--sync", action="store_true", help="ask Anki to sync with AnkiWeb afterwards")
    push.add_argument("--force", action="store_true", help="push even if a lesson has more cards than the limit")
    push.set_defaults(handler=cmd_push)
    update = commands.add_parser("update", help="preview or apply changes to one existing note")
    update.add_argument("slug")
    update.add_argument("note_id", type=int)
    update.add_argument("--apply", metavar="PREVIEW_TOKEN")
    update.set_defaults(handler=cmd_update)
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
