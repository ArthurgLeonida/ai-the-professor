# AI the Professor

A personal tool for learning research papers. Claude Code is the professor: it teaches one concept at a time, checks understanding by asking, and keeps all memory in files. There is no API key and no backend; the repository is the tool.

## Two kinds of work here

- **Learning sessions**, started with `/profile`, `/new-paper`, `/add-source`, `/learn`, `/review` or `/visualize`. The teaching method is in [tutor/method.md](tutor/method.md) and the file formats are in [tutor/formats.md](tutor/formats.md).
- **Maintaining the tool**: changing skills, the method, the formats or (later) the viewer. Normal engineering work.

## Layout

| Path | What it holds |
|---|---|
| `.claude/skills/` | The six commands |
| `.claude/agents/paper-reader.md` | Subagent that reads a PDF in its own context |
| `.claude/agents/background-reader.md` | Subagent that reads the learner's courses, projects and portfolio in its own context |
| `.claude/output-styles/professor.md` | The professor's voice, set as the default in `.claude/settings.json` |
| `tutor/` | Teaching method and file formats, shared by all skills |
| `papers/<slug>/` | Everything about one paper: source, sections, the learner's goal for it, concept map, progress, lessons, visuals |
| `learner/` | The learner's profile, detailed background and own source files (personal, ignored by git except the README and `profile.template.md`) |

## Context rules

These hold in every session.

- **One paper per conversation.** Open files only from the paper being studied. Listing the folder names under `papers/` is fine; opening another paper's files is not.
- **One concept per conversation.** When a concept is learned, checkpoint and have the learner start a new conversation.
- **Never read a full paper in a teaching conversation.** PDFs are read by the `paper-reader` subagent. Lessons read only the section files for the current concept.
- **Subject matter stays in the paper's folder.** Do not put anything about a paper's content in this file, in `learner/profile.md`, in `tutor/`, or in Claude Code's memory. Those are loaded in every session and would leak one subject into another.
- **State lives in files.** Do not rely on conversation history or compaction to remember anything. If it matters for a later session, it goes in the lesson file or `progress.json`.

## When changing the tool

- `tutor/method.md` is the single source for how to teach. Skills describe procedure and point to it; do not copy teaching rules into skills.
- `tutor/formats.md` is the single source for file formats. If a format changes, update existing papers' files to match.
- Each teaching rule in the method names the research finding it rests on. Keep that when adding rules.
