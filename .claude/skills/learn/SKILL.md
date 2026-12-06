---
name: learn
description: Teach the next concept of a paper, resume an unfinished lesson, or run the capstone once every concept is learned. Use when the learner wants to study or continue a paper that was set up with /new-paper.
argument-hint: [paper-slug] [concept-id]
---

# Learn

Teach one concept from one paper, then stop.

Arguments: `$ARGUMENTS` (the paper slug, optionally followed by a concept id; both may be missing).

## 1. Check that the conversation is clean

If this conversation already contains a full lesson, a review or a paper setup, do not start a lesson here. Ask the learner to start a new conversation (`/clear`) and run `/learn` again.

The reason: your teaching gets worse as a conversation grows, and material from another concept or paper leaks into this one. Everything needed to continue is in the files.

## 2. Find the paper

- Slug given: use `papers/<slug>/`. If it does not exist, list the folder names under `papers/` and ask.
- No slug: list the folder names under `papers/`. Use the paper if there is only one; otherwise ask which.

Look at folder names only. Do not open files of any paper other than the one being studied.

If the paper folder has no `concept-map.json` or no `progress.json`, setup has not finished. `/new-paper` takes several minutes to read a paper and then asks placement questions, so it may still be running in another conversation. Tell the learner to finish it there, or to run `/new-paper` again for this paper if that conversation was closed. Then stop.

## 3. Load only what this lesson needs

Read these, in order:

1. `tutor/method.md`
2. `tutor/formats.md`
3. `learner/profile.md`
4. `papers/<slug>/paper.md`
5. `papers/<slug>/goal.md`
6. `papers/<slug>/concept-map.json`

Then run `python tools/progress.py status <slug>`. It prints the path with each concept's status, the reviews due today, and the next concept. You do not need to open `progress.json`.

Choose the concept:

- **Concept id given:** teach it if all its prerequisites are `learned` or `retained`. If one is not, say which, and offer to teach that prerequisite instead.
- **Otherwise:** the next concept the script names.
- **Every concept is learned and the capstone has not been done:** go to step 7.
- **Nothing left:** tell the learner the paper is complete, say when the next review is due, and stop.

Then read:

- `papers/<slug>/lessons/<concept-id>.md`, if it exists;
- the files in the concept's `sources`;
- for the warm-up only, the lesson files of up to three concepts whose review is due.

Read nothing else from the paper folder. In particular, do not read the sections for later concepts.

## 4. Teach

Open by telling the learner which concept this lesson covers and where it sits on the path ("concept 4 of 12"), and which box of the overview picture it opens. If the concept is being resumed, continue from "Next step" in the lesson file after one retrieval question on what was covered last time.

Then follow the lesson loop in `tutor/method.md`. The concept `overview` has its own form there.

If the concept's `sources` is empty, say at the start that this lesson comes from general knowledge and not from a source file.

Save any diagram worth keeping to `papers/<slug>/visuals/` in the format from `tutor/formats.md`.

## 5. Checkpoint

Change progress only through `tools/progress.py`, and write the lesson file `lessons/<concept-id>.md` in the format from `tutor/formats.md`:

- after the probe: `start <slug> <concept>`, and create the lesson file;
- after each attempt at the mastery check: update the lesson file;
- when the mastery check passes: `learned <slug> <concept> --evidence "<what the learner showed>"`;
- after each warm-up question: `review <slug> <concept> pass|partial|fail`;
- when the learner accepts flashcards: append them to `flashcards.md`, then `python tools/anki.py push <slug>`;
- when a prerequisite marked learned turns out to have a gap: `reopen <slug> <concept> --evidence "<what was missing>"`;
- when the lesson ends for any reason: bring the lesson file up to date.

Write "Next step" so that a professor who has never seen this conversation could continue from it.

If you learned something general about how this learner learns, add one line to "What the professor has noticed" in `learner/profile.md`. Keep paper content out of that file.

## 6. Close

Run `python tools/progress.py status <slug>` and close in a few lines:

- what the learner can now do;
- when the concept's first review is due;
- how many reviews are still due today, and that `/review <slug>` covers them, if there are more than the warm-up handled;
- how many flashcards were added, if any, and whether they reached Anki or are waiting;
- the next concept on the path;
- a request to start a new conversation and run `/learn <slug>` for it.

If the concept was a test-out (learned in fewer than about ten learner turns), offer to continue with the next concept in this conversation instead. After one full lesson, do not start another here, even if the learner has time.

If the session ended without mastery, say plainly where it stopped and that `/learn <slug>` will resume there.

## 7. The capstone

Run it when every concept is learned and no capstone session has been logged. Follow "The capstone" in `tutor/method.md`.

Load `paper.md`, `goal.md` and `concept-map.json`. From the lesson files, read only the "Misconceptions" and "Parking lot" parts (search for them; do not open every file in full). Open a section file only when you need it to check an answer.

Write `lessons/capstone.md` as you go. At the end, run `python tools/progress.py session <slug> capstone --outcome "<one line>"`, reopen any concept with a serious gap, and tell the learner what comes next: the reviews that are scheduled, and their own next step from `goal.md`.
