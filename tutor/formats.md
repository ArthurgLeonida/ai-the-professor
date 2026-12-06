# File formats

Everything the professor knows between conversations is in these files. A new conversation starts with no memory, so write each file so that a tutor who has never seen the learner can continue from it.

## Layout of one paper

```
papers/<slug>/
├─ source/                  the original PDF
├─ sections/                the paper's text, one file per section
├─ background/<source>/     extra sources for background concepts (same shape: source/, sections/)
├─ paper.md                 one-page orientation
├─ goal.md                  what the learner wants from this paper
├─ concept-map.json         the concepts and how they depend on each other (structure)
├─ progress.json            the learner's state for each concept (changes every session)
├─ lessons/<concept-id>.md  the record of teaching one concept
└─ visuals/                 saved diagrams
```

`<slug>` and concept ids are short kebab-case names (`edgar`, `linear-blend-skinning`).

## sections/NN-name.md

Study text for one section of the paper, numbered in reading order (`01-introduction.md`, `03-method.md`). Long sections are split by subsection (`03a-`, `03b-`).

- Follow the paper's structure and keep its section and subsection titles.
- Keep every equation, written in LaTeX with the paper's own equation number.
- Keep every definition, symbol, dimension and stated number exactly.
- Describe each figure and table in a short paragraph under its number.
- Prose may be condensed. Nothing may be added from outside the paper.
- Write `[unclear in source]` where the PDF could not be read reliably.

## paper.md

Kept under about 60 lines, because every lesson loads it.

```markdown
# <Paper title>

- Authors, year, venue:
- Link:
- Slug:

## What the paper does
One paragraph: the problem, the approach, the main result.

## Sections
| File | Covers |
|---|---|
| sections/01-introduction.md | ... |

## Background sources
| Folder | What it is | Concepts it supports |
|---|---|---|

## Background the paper assumes but does not explain
- <concept>: <best primary reference, if known>
```

## goal.md

What the learner wants from this paper. The learner's general goals are in `learner/profile.md`; this file says how they apply here and overrides them where they differ. `/new-paper` asks for it before the paper is read, and the learner can edit it at any time.

```markdown
# Goal for <paper title>

- Set on: 2026-12-05
- Status: filled

## Why this paper
What the learner is reading it for.

## What "understood" needs to mean here
One or more of: use it, implement it, extend it, discuss it. With any specifics.

## Focus
Parts that matter most, and parts that can stay shallow.

## Deadline or occasion
A date or event the learning is for, if any.
```

A field that was not asked says `Not asked yet`, and `Status` says which fields were derived from the profile.

## concept-map.json

The structure of what there is to learn. It changes only when the map itself is corrected.

```json
{
  "paper": "edgar",
  "title": "Full paper title",
  "concepts": [
    {
      "id": "blendshapes",
      "title": "Blendshapes",
      "summary": "What the learner will be able to explain or do, in one line.",
      "role": "Why this paper needs it, in one line.",
      "kind": "background",
      "prerequisites": ["triangle-meshes", "pca"],
      "sources": ["background/flame/sections/02-model.md"]
    }
  ],
  "path": ["triangle-meshes", "pca", "blendshapes"]
}
```

- `kind` is `background` (general knowledge the paper builds on) or `paper` (what this paper contributes).
- `prerequisites` lists the concepts that must be learned first. Every id must exist in `concepts`.
- `sources` lists section files, relative to the paper folder, that teach the concept. It is empty for a background concept with no source; that concept is taught from general knowledge.
- `path` is the teaching order. It contains every concept once, with each concept after all of its prerequisites.
- Size each concept for one sitting of 20 to 40 minutes. Split anything bigger.

## progress.json

The learner's state. Update it at every checkpoint.

```json
{
  "paper": "edgar",
  "updated": "2026-12-05",
  "concepts": {
    "blendshapes": {
      "status": "learned",
      "evidence": "Explained shape vs expression bases unaided; solved a new 2-blendshape case.",
      "learned_on": "2026-12-05",
      "review": { "due": "2026-12-06", "interval_days": 1, "passes": 0, "lapses_in_a_row": 0 }
    }
  },
  "sessions": [
    { "date": "2026-12-05", "kind": "learn", "concept": "blendshapes", "outcome": "learned" }
  ]
}
```

`status` values:

| Status | Meaning |
|---|---|
| `not-started` | Not taught yet. |
| `in-progress` | Teaching has begun; the lesson file says where it stopped. |
| `learned` | Passed the mastery check in a lesson, or passed a placement question. Provisional. |
| `retained` | Passed at least one review a day or more after being learned. |

`sessions[].kind` is `placement`, `learn` or `review`. A concept with no entry in `concepts` is `not-started`.

### Review schedule

- When a concept becomes `learned` in a lesson: `interval_days` 1, `due` tomorrow.
- When a concept is marked `learned` by a placement question: `interval_days` 7, `due` in 7 days.
- Review `pass`: move `interval_days` to the next step of `1, 3, 7, 16, 35, 75, 150`, set `due` to today plus that interval, add 1 to `passes`, set `lapses_in_a_row` to 0. A `learned` concept becomes `retained`.
- Review `partial`: keep the interval, set `due` to today plus that interval.
- Review `fail`: set `interval_days` to 1 and `due` to tomorrow, add 1 to `lapses_in_a_row`. At 2, set `status` to `in-progress` and remove `review`; the next lesson re-teaches it.

Use today's date from your environment for all date arithmetic.

## lessons/<concept-id>.md

The memory of teaching one concept. Sessions append to it; nothing is deleted except to mark a misconception resolved.

```markdown
# <Concept title>

- Status: in-progress
- Mode: teach-first
- Next step: <the exact point to resume from, specific enough to act on>

## What worked
- Examples, analogies and diagrams that landed, so a later session can reuse them.

## Misconceptions
- [open] <the wrong idea, in the learner's terms> (2026-12-05)
- [resolved 2026-12-06] <...>

## Review questions
- <A question worth asking again> — a good answer includes: <key points>

## Parking lot
- Questions and tangents deferred.

## Session log
### 2026-12-05
- Covered:
- Learner's explanation, condensed in their words:
- Check result:
- Answers given on request:
```

## visuals/<name>.md

A saved diagram: a title line, one sentence on what it shows, then the Mermaid block.

## Learner files

```
learner/
├─ profile.md            short summary, loaded in every lesson
├─ background.md         detailed record, read only when a paper is set up
├─ sources/              the learner's own files: course lists, transcripts, a CV
├─ profile.template.md   the blank profile (tracked by git)
└─ README.md
```

Everything except the template and the README is personal and ignored by git. None of these files ever contains material from a paper, because sessions for every paper load the profile.

### learner/profile.md

The learner's background, goals and preferences, in the sections of `profile.template.md`. Keep it under about 60 lines. `/profile` and `/new-paper` create it from the template when it is missing.

### learner/background.md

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

## Summary
- Strongest areas:
- Thin areas:
```
