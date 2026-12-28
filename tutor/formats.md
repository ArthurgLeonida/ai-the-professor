# File formats

Everything the professor knows between conversations is in these files. A new conversation starts with no memory, so write each file so that a tutor who has never seen the learner can continue from it.

This file covers the files of one paper. The files under `learner/` are described in `tutor/learner-files.md`.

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
├─ lessons/capstone.md      the record of the capstone session
├─ questions.json          deferred questions by destination concept
├─ implementation.md       evidence, decisions and proposed experiments
├─ placement.md            candidate queue during setup
├─ flashcards.md            the cards made for Anki, and whether each was sent
└─ visuals/                 saved diagrams
```

`<slug>` and concept ids are short kebab-case names (`my-paper`, `feature-scaling`).

## sections/NN-name.md

Study text for one section of the paper, numbered in reading order (`01-introduction.md`, `03-method.md`). Long sections are split by subsection (`03a-`, `03b-`).

- Follow the paper's structure and keep its section and subsection titles.
- Identify the paper by title or acronym in the section header and record the source PDF page range. For a targeted background note, explicitly mark its limited scope and link the original paper. Keep every equation in scope, written in LaTeX with the paper's own equation number.
- Keep every definition, symbol, dimension and stated number exactly.
- Describe each figure and table in a short paragraph under its number.
- Prose may be condensed. Nothing may be added from outside the paper.
- Write `[unclear in source]` where the PDF could not be read reliably.

## paper.md

Keep the orientation under about 60 lines. Lesson and capstone guides include the paper summary and background limits. Use `Limits of background coverage` for new papers. The guide also reads the older heading `Background the paper assumes but does not explain`.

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
| background/<source>/ | <paper title or acronym, authors and year> | <concept ids> |

## Limits of background coverage
- <assumed concept>: <what the available sections leave unexplained and the best primary reference, if known>
```

## goal.md

What the learner wants from this paper. The learner's general goals are in `learner/profile.md`; this file says how they apply here and overrides them where they differ. `professor new-paper` asks for it before the paper is read, and the learner can edit it at any time.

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
  "paper": "my-paper",
  "title": "Full paper title",
  "concepts": [
    {
      "id": "overview",
      "title": "Overview",
      "summary": "What the learner will be able to explain or do, in one line.",
      "role": "Why this paper needs it, in one line.",
      "kind": "paper",
      "prerequisites": [],
      "sources": ["sections/01-introduction.md"]
    }
  ],
  "path": ["overview"]
}
```

- `kind` is `background` (general knowledge the paper builds on) or `paper` (what this paper contributes).
- `prerequisites` lists the concepts that must be learned first. Every id must exist in `concepts`.
- `sources` lists section files, relative to the paper folder, that teach the concept. It is empty for a background concept with no source; that concept is taught from general knowledge.
- `path` is the teaching order. It contains every concept once, with each concept after all of its prerequisites.
- The path starts with the concept `overview`: `kind` `paper`, no prerequisites, the paper as closed boxes (problem, input, output, stages). Its `sources` are the sections that introduce the paper.
- After the overview, each `background` concept sits as late on the path as its dependents allow, just before the first concept that needs it. Background is easier to learn when the learner is about to use it.
- Size each concept for one sitting of 20 to 40 minutes. Split anything bigger.

Check a map with `python tools/progress.py validate <slug>`.

## progress.json

The learner's state. Do not edit it by hand: change it with `tools/progress.py`, which keeps the dates, the review intervals and the JSON right.

| Command | When |
|---|---|
| `python tools/progress.py status <slug>` | To see the path with statuses, the reviews due today, and the next concept |
| `python tools/progress.py status [slug] --json` | Machine-readable schedule and portable next command |
| `python tools/progress.py status [slug] --brief` | Compact JSON for study sessions. Omits the path and placement list. `due_count` is the total and `due` contains the oldest eight at most |
| `python tools/progress.py status [slug] --outcomes` | Brief status plus delayed review grades, for on-demand learning reports |
| `python tools/progress.py status [slug] --outcomes --compare-from YYYY-MM-DD` | The same, with first, second and later grades split into lessons finished before and since that date. Placement passes are left out of the split |
| `python tools/progress.py lesson <slug> [concept]` | One read at the start of a lesson: the brief schedule, the context of the next or named concept, the due reviews to open with (`warmup`), and the learner's study history, preferences, goal and paper orientation. Changes nothing |
| `python tools/progress.py guide <slug> learn --rules-only` | The teaching rules alone, for a lesson that already has the rest from `lesson` |
| `python tools/progress.py guide <slug> learn` | Teaching rules, brief study history, preferences, observations, goals and orientation. Use `review` or `capstone` for those modes |
| `python tools/progress.py context <slug> <concept>` | Position, status, prerequisites and their statuses, concept details, sources, source papers, checkpoint, names, open issues, review prompts and targeted questions |
| `python tools/progress.py context <slug> <concept> --review` | The same without the checkpoint's Independent and Assisted lines, which can grow to many times the rest. For grading a scheduled review |
| `python tools/progress.py init <slug> --placement` | Begin resumable setup |
| `python tools/progress.py finish-setup <slug>` | Finish once each background concept has placement evidence |
| `python tools/progress.py start <slug> <concept>` | A lesson on the concept has begun |
| `python tools/progress.py checkpoint <slug> <concept> [flags] [--values]` | Save the lesson file's checkpoint, notes and log. See `lessons/<concept-id>.md` below |
| `python tools/progress.py learned <slug> <concept> --evidence "..."` | The mastery check passed |
| `python tools/progress.py learned <slug> <concept> --evidence "..." --placement` | A placement question passed |
| `python tools/progress.py note <slug> <concept> --evidence "..."` | Record what is known about a concept without changing its status |
| `python tools/progress.py review <slug> <concept> easy\|pass\|partial\|fail` | A review question was graded |
| `python tools/progress.py regrade <slug> <concept> easy\|pass\|partial\|fail` | The tutor graded the concept's latest review wrongly, or the learner lowers an easy to a pass |
| `python tools/progress.py reopen <slug> <concept> --evidence "..."` | A concept marked learned turned out to have a gap |
| `python tools/progress.py session <slug> capstone --outcome "..."` | The capstone session ended |

For the selected concept, `context` and `lesson.context` give the current `due` date and just the `date` and `result` of `last_review` in this learning cycle. Each is `null` when unavailable. A correction keeps the original review date. The earlier schedule used to replay a grade stays private to the progress tool.

In `context`, match each `sources` path to a folder prefix in `source_papers`. Each entry gives the source's role, slug and, when available, the main title from `concept-map.json` or the background reference from `paper.md`. One concept can cite several papers. Check the cited item in the passage itself. If the path is unrecognized, verify the paper from the section or flag the uncertainty.

The optional `setup` field is `placement` or `ready`. Older files and plain `init` default to ready. During placement keep an ordered candidate list and asked ids in `placement.md`, including a pending question if any. Record a note or placement result for each decision. Status includes `placed` ids while placement is active.

JSON status returns one object for a slug or an array for all papers. Use `setup`, `action` and `command` before reading the path. For ready papers, `next` and `reason` identify a new lesson, resume or completion. Each path item includes its due date. The earliest scheduled date is `next_due` and `due` is ordered oldest first. Actions are `new-paper`, `learn`, `review`, `capstone` or `wait`. Capstone uses the learn command. A later reopening or relearning invalidates a previous capstone.

The optional `delayed_reviews` report groups pass, partial and fail counts by first, second and later reviews. A recorded lesson or placement pass starts a sequence. Relearning starts another sequence and preserves the earlier counts. The report excludes review entries missing a recognized grade, a matching learning record or a date later than the preceding learning or review date. It reports how many it excluded. An easy review counts as a pass, and `easy` gives how many of the passes were easy. `by_delay` groups the same grades by the days that actually passed since the lesson or previous review. Counts describe recorded attempts. A missing review gives no evidence of forgetting.

The file it maintains:

```json
{
  "paper": "my-paper",
  "updated": "2026-12-05",
  "concepts": {
    "overview": {
      "status": "learned",
      "evidence": "Explained the pipeline unaided and predicted the output for a new input.",
      "learned_on": "2026-12-05",
      "review": { "due": "2026-12-06", "interval_days": 1, "passes": 0, "lapses_in_a_row": 0 }
    }
  },
  "sessions": [
    { "date": "2026-12-05", "kind": "learn", "concept": "overview", "outcome": "learned" }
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

`sessions[].kind` is `placement`, `learn`, `review` or `capstone`. A concept with no entry in `concepts` is `not-started`.

`review` also keeps the state the review started from in the concept's optional `last_review` (date, result, status and schedule). `regrade` replays the latest review from that state, counts the new interval from the review date and marks the session with `regraded_from`. Starting a new lesson discards the saved state. For a review recorded without it, only partial to pass can be rebuilt, with no credit for a late review. A correction always uses the current schedule rules, including for a review recorded under earlier rules.

### Review schedule

The script applies these rules:

- The study day starts at 04:00 local time. Anything saved between midnight and 04:00 carries the date of the evening before. `--date` replaces that date. Records saved before this rule keep their calendar dates.
- A concept learned in a lesson is due the next day.
- A concept learned by a placement question is due in 7 days.
- A scheduled review can only be entered when due. The next one counts from the day it was graded.
- A success is credited with the scheduled interval plus the days it was late, up to double the interval.
- Review `pass`: the next interval is 2.5 times the credited days, rounded up, and at least 4. On time that gives 1, 4, 10, 25, 63 and 150 days. A `learned` concept becomes `retained` if at least a day has passed since it was learned.
- Review `easy`: a pass with 4 times the credited days, and at least 7. On time that gives 1, 7, 28, 112 and 150 days. It has the same effect on status.
- Review `partial`: the interval stays, kept between 2 and 14 days. It ends a run of failures.
- Review `fail`: the concept is due the next day. After two fails in a row it goes back to `in-progress`, and the next lesson re-teaches it.
- No interval exceeds 150 days. Dates saved under earlier rules stay until the next grade.

## lessons/<concept-id>.md

Keep a short checkpoint at the top. Update changed fields together after a stage change, mastery attempt, pause or review. Use `python tools/progress.py checkpoint <slug> <concept>` with the relevant flags. For example, after `start` and then after the learner's answer, two separate saves might look like this.

```powershell
python tools/progress.py checkpoint sample basis --stage probe --next 'What does the filter do?'
python tools/progress.py checkpoint sample basis --stage teach --example 'Two filters, learner recalled the first' --next 'Predict the second output.' --log 'Probe showed a gap in combining filters.'
```

- The first save needs `--stage` and `--next`. These and `--example`, `--review`, `--visuals` replace the named value. The stage carries its change date. Supply all current visual paths when changing that field.
- `--independent` and `--assisted` append concise evidence to their separate fields. Name the part, case and reasoning. On reopening, use `--stage reteach --next "<specific gap>"` once. The helper archives the previous checkpoint under `Previous assessments`, keeps the review priorities and visual paths, and starts fresh evidence fields. Names, open misconceptions and the session log remain available.
- `--worked`, `--name`, `--question`, `--park` and `--log` append bullets to the corresponding sections. `--log` groups events by day. `--open` adds the date. To resolve a misconception pass `--resolve` the exact text after `- [open] `, including its date. These bullet flags can repeat.
- Pass each value as a single line and preserve the exact wording of pending prompts. On the command line use single quotes and plain words only: a shell rewrites `$`, backticks, quotation marks and backslashes, and the helper rejects a flag value with an unbalanced `$` or backtick.
- For text with maths, code or a quotation, write the values as one JSON object to `papers/<slug>/checkpoint-values.json` and run the command with `--values`. Keys are the flag names without dashes. The repeatable flags take a string or a list. Flags and the file can be combined, but a single-value field may come from only one of them. The helper deletes the file after a successful save and leaves it in place after an error.

  ```json
  {"stage": "check", "next": "What does $x_t$ become after `forward()`?", "log": ["Probe passed", "Asked the transfer case"]}
  ```

- The helper writes only the lesson file, in one replacement under the paper lock. A checkpoint never awards mastery or records a review grade.
- A legacy lesson without a checkpoint sets `legacy_lesson` in context. Read its old Next step and relevant log entry first. The helper archives that handoff on migration. If the record is ambiguous, inspect the original and preserve the history before repairing it. Missing optional sections can be added when needed.

```markdown
# <Concept title>

- Mode: teach-first

## Checkpoint
- Stage: <probe, teach, check, closing, complete or reteach, plus date>
- Next step: <exact next action or unanswered prompt>
- Working example: <optional, keep the givens, the learner's reasoning so far and where they got stuck>
- Independent: <which checks passed and what was demonstrated>
- Assisted: <what was provided or needs a fresh attempt>
- Review: <priority for the next review>
- Visuals: <relative diagram paths or none>

## What worked
- Examples, analogies and diagrams that landed, so a later session can reuse them.

## Names used
- <short name>: <the part or reason it stands for>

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
- Check result: <explanation, new case and paper connection, or the overview task. Separate first attempts, assistance and independent retries>
- Session length: <optional, if known and useful for judging pacing>
- Answers given on request:
- Notes asked for (page name, and which moments):
```

Keep the working example brief and avoid revealing the answer in the pending prompt. On resume, `context` includes the current checkpoint and, for an in-progress lesson, the "What worked" section. Older checkpoints without a working example remain valid.

"Names used" holds the short names given to the parts of an explanation (see "Representations" in the method), so that a later lesson or review asks for them in the same words. A lesson that named nothing leaves the section out.

## questions.json

An optional list. Each entry has one question, target ids and optional answers by target. Merge duplicates. Context returns only questions still open for that target. Save a resolution after discussing the point, including the source or an explicit statement that it remains unspecified. Other targets stay pending.

```json
[
  {
    "question": "Which parameters receive gradients?",
    "targets": ["training", "evaluation"],
    "resolved": {"training": "Section 3 lists the trainable weights."}
  }
]
```

## implementation.md

Use one heading per studied method concept with three short lists. **Confirmed** identifies each paper, its role and the location supporting each claim. Include relevant shapes, trained parameters or pseudocode. **Unspecified** names choices the paper leaves open. **Experiments** records proposed changes, predicted effects and tests. Label learner suggestions and inferences. Never claim an experiment was run without evidence.

## lessons/capstone.md

The record of the capstone session: for each of its parts, what the learner produced (condensed, in their words), what was right, and which gaps were found, with the concept each gap belongs to.

## flashcards.md

The cards made for this paper. The professor appends a block per card; `python tools/anki.py push <slug>` sends every block marked `pending` to Anki and replaces the mark with the note's id as soon as Anki accepts it. If Anki already holds exactly one identical note for that concept, the push records its id. Any other duplicate is marked as such and skipped. The script refuses to push more than three cards with the same concept and date.

```markdown
# Flashcards for <paper title>

### <concept-id>
- Added: 2026-12-06
- Why: confused the two groups twice. Quick recall is needed to trace the next training step.
- Verified: Atlas (main), Figure 2, sections/03-method.md
- Anki: pending

Q: In Atlas (main), Figure 2, which weights are trained and which stay frozen?
A: <Answer in the learner's own corrected words> (Atlas, main, Figure 2).
```

The question and the answer may run over several lines. Use `$...$` for maths, for example `$W' = W + BA$`. Cards go to the deck `Professor::<slug>` with the tags `professor`, `paper::<slug>` and `concept::<concept-id>`.

For an already sent note edit the local proposal while keeping its numeric id. Preview `python tools/anki.py update <slug> <note-id>`. After explicit approval rerun with the printed `--apply <token>`. If the remote or proposed fields changed, preview again. Push only handles new pending cards. Old cards without a Verified line remain readable.

## visuals/<name>.md

Save a title, a short caption and the Mermaid block. Identify each source by paper name, role and location beside the relevant panel or in a single-source caption.
