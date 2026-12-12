# Learner files

The files under `learner/`. They are read and written when the profile is built and when a paper is set up. Lessons load only `learner/profile.md`.

## Layout

```
learner/
├─ profile.md            preferences, goals and general observations for teaching
├─ background.md         detailed record, read only when a paper is set up
├─ sources/              the learner's own files: course lists, transcripts, a CV
├─ profile.template.md   the blank profile (tracked by git)
└─ README.md
```

Everything except the template and the README is personal and ignored by git. None of these files ever contains material from a paper, because sessions for every paper load the profile.

## learner/profile.md

Use the sections in `profile.template.md` and keep the profile under about 60 lines. `professor profile` and `professor new-paper` create it from the template when it is missing.

- Every guide includes General goals, Preferences and What the professor has noticed when present.
- Lesson guides also include Background in your own words, Formal study, Applied experience and Likely faded. Keep dates and distinguish writing an implementation from using a library.
- Keep observations concise, general and useful for teaching. Consolidate recurring patterns, preserve explicit preferences and keep paper-specific examples in the lesson files. Raw sources and the detailed background file stay out of the guide.

## learner/sources/local-projects.md

The registry of project folders on this machine that are not on GitHub. The folders are read in place and never copied or changed, because they can be large and the originals stay current.

```markdown
# Local project folders

| Path | What it is | Year | Notes |
|---|---|---|---|
| `D:\courses\ml` | Exercises and final project for a machine learning course | 2025 | Final project done with a classmate. |
```

"Notes" holds what the files do not show: who the learner worked with, which parts were provided, which parts an AI tool wrote.

## learner/background.md

Written by the `background-reader` subagent, which rewrites the whole file on each run.

```markdown
# Learner background

- Built on: 2026-12-05
- From: <the files, GitHub account and site that were read>

## Courses
| Course | Area | Year | Grade | Topics covered |
|---|---|---|---|---|

## Projects
### <project name> (<year>, <link>)
- What it does:
- What the learner implemented themselves:
- What libraries did for them:
- Techniques it demonstrates:

## Portfolio
- What the site claims that no repository or course shows.

## Recency
| Topic | First learned | Last used | Evidence of last use |
|---|---|---|---|
| Linear algebra: SVD, PCA | 2022 (Linear Algebra) | 2025 | <project>, PCA features through a library |

## Summary
- Strongest areas:
- Thin areas:
```
