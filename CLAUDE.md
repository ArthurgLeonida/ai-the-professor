# AI the Professor

A personal tool for learning research papers. Claude Code is the professor: it teaches one concept at a time, checks understanding by asking, and keeps all memory in files. There is no API key and no backend; the repository is the tool.

## Two kinds of work here

- **Learning sessions**, started with `/profile`, `/new-paper`, `/add-source`, `/learn`, `/review`, `/visualize` or `/status`. The teaching method is in [tutor/method.md](tutor/method.md) and the file formats are in [tutor/formats.md](tutor/formats.md).
- **Maintaining the tool**: changing skills, the method, the formats, the script or (later) the viewer. Normal engineering work.

## Layout

| Path | What it holds |
|---|---|
| `.claude/skills/` | The seven commands |
| `.claude/agents/paper-reader.md` | Subagent that reads a PDF in its own context |
| `.claude/agents/background-reader.md` | Subagent that reads the learner's courses, projects and portfolio in its own context |
| `.claude/output-styles/professor.md` | The professor's voice, set as the default in `.claude/settings.json` |
| `tutor/method.md` | How to teach. Loaded in every lesson and review |
| `tutor/formats.md` | The files of one paper. Loaded in every lesson |
| `tutor/learner-files.md` | The files under `learner/`. Loaded when the profile is built |
| `tutor/research.md` | The research finding behind each rule of the method. Not loaded in sessions |
| `tools/progress.py` | Reads and updates `progress.json`, computes review dates, validates concept maps |
| `tools/anki.py` | Sends a paper's flashcards to Anki through the AnkiConnect add-on |
| `papers/<slug>/` | Everything about one paper: source, sections, the learner's goal for it, concept map, progress, lessons, flashcards, visuals |
| `learner/` | The learner's profile, detailed background and own source files (personal, ignored by git except the README and `profile.template.md`) |

## Context rules

These hold in every session.

- **One paper per conversation.** Open files only from the paper being studied. Listing the folder names under `papers/` and running `tools/progress.py status` are fine; opening another paper's files is not.
- **One concept per conversation.** When a concept is learned, checkpoint and have the learner start a new conversation. A concept learned in a few turns (a test-out) is the one exception, described in the method.
- **Never read a full paper in a teaching conversation.** PDFs are read by the `paper-reader` subagent. Lessons read only the section files for the current concept.
- **Subject matter stays in the paper's folder.** Do not put anything about a paper's content in this file, in `learner/profile.md`, in `tutor/`, or in Claude Code's memory. Those are loaded in every session and would leak one subject into another.
- **State lives in files.** Do not rely on conversation history or compaction to remember anything. If it matters for a later session, it goes in the lesson file or, through `tools/progress.py`, in `progress.json`.

## When changing the tool

- `tutor/method.md` is the single source for how to teach. Skills describe procedure and point to it; do not copy teaching rules into skills.
- `tutor/formats.md` and `tutor/learner-files.md` are the single source for file formats. If a format changes, update existing papers' files and `tools/progress.py` to match.
- Every rule in the method has a row in `tutor/research.md` naming the finding it rests on. Add a row when adding a rule, and say so when a number is a rule of thumb.
- Keep what every lesson loads small: `method.md`, `formats.md`, the profile, `paper.md` and `goal.md`. Material that only setup needs belongs in another file.
- `progress.json` is changed only by `tools/progress.py`. After changing the script, run each of its commands against a throwaway paper folder.
