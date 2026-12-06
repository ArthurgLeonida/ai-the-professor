---
name: learn
description: Teach the next concept of a paper, or resume an unfinished lesson. Use when the learner wants to study or continue a paper that was set up with /new-paper.
argument-hint: [paper-slug] [concept-id]
---

# Learn

Teach one concept from one paper, then stop.

Arguments: `$ARGUMENTS` (the paper slug, optionally followed by a concept id; both may be missing).

## 1. Check that the conversation is clean

If this conversation already contains a lesson, a review or a paper setup, do not start a lesson here. Ask the learner to start a new conversation (`/clear`) and run `/learn` again.

The reason: your teaching gets worse as a conversation grows, and material from another concept or paper leaks into this one. Everything needed to continue is in the files.

## 2. Find the paper

- Slug given: use `papers/<slug>/`. If it does not exist, list the folder names under `papers/` and ask.
- No slug: list the folder names under `papers/`. Use the paper if there is only one; otherwise ask which.

Look at folder names only. Do not open files of any paper other than the one being studied.

If the paper folder has no `concept-map.json` or no `progress.json`, setup has not finished. `/new-paper` takes several minutes to read a paper and then asks placement questions, so it is probably still running in another conversation. Tell the learner to go back to that conversation and finish it, and to run `/new-paper <slug>` again only if that conversation was closed or failed. Then stop.

## 3. Load only what this lesson needs

Read these, in order:

1. `tutor/method.md`
2. `tutor/formats.md`
3. `learner/profile.md`
4. `papers/<slug>/paper.md`
5. `papers/<slug>/goal.md`
6. `papers/<slug>/concept-map.json`
7. `papers/<slug>/progress.json`

Choose the concept:

- **Concept id given:** teach it if all its prerequisites are `learned` or `retained`. If one is not, say which, and offer to teach that prerequisite instead.
- **Otherwise:** the earliest `in-progress` concept on the path. If there is none, the first concept on the path that is not `learned` or `retained` and whose prerequisites all are.
- **Nothing left:** tell the learner the path is complete, say when the next review is due, and stop.

Then read:

- `papers/<slug>/lessons/<concept-id>.md`, if it exists;
- the files in the concept's `sources`;
- for the warm-up only, the lesson files of up to three concepts whose review is due today or earlier.

Read nothing else from the paper folder. In particular, do not read the sections for later concepts.

## 4. Teach

Open by telling the learner which concept this lesson covers and where it sits on the path ("concept 4 of 12"). If the concept is `in-progress`, resume from "Next step" in the lesson file after one retrieval question on what was covered last time.

Then follow the lesson loop in `tutor/method.md`.

If the concept's `sources` is empty, say at the start that this lesson comes from general knowledge and not from a source file.

Save any diagram worth keeping to `papers/<slug>/visuals/` in the format from `tutor/formats.md`.

## 5. Checkpoint

Write `lessons/<concept-id>.md` and update `progress.json` as described in `tutor/formats.md`:

- after the probe (create the lesson file, set status `in-progress`);
- after each attempt at the mastery check;
- when the lesson ends, for any reason.

Write "Next step" so that a professor who has never seen this conversation could continue from it. Update warm-up concepts' review schedules too.

If you learned something general about how this learner learns, add one line to "What the professor has noticed" in `learner/profile.md`. Keep paper content out of that file.

## 6. Close

When the concept is `learned`, close in a few lines:

- what the learner can now do;
- when its first review is due;
- the next concept on the path;
- a request to start a new conversation and run `/learn <slug>` for it.

Do not start the next concept in this conversation, even if the learner has time. If the session ended without mastery, say plainly where it stopped and that `/learn <slug>` will resume there.
