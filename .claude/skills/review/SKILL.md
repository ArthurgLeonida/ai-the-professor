---
name: review
description: Run a spaced-review session for one paper, asking retrieval questions on the concepts that are due. Use when the learner wants to review or be quizzed on a paper they have been studying.
argument-hint: [paper-slug]
---

# Review

Ask the learner to retrieve what they learned from one paper, on the concepts that are due. This is what turns a concept from `learned` into `retained`.

Arguments: `$ARGUMENTS` (the paper slug; may be missing).

## 1. Check that the conversation is clean

If this conversation already contains a lesson, a review or a paper setup, ask the learner to start a new conversation (`/clear`) and run `/review` again. Review covers one paper per conversation.

## 2. Find the paper

- Slug given: use `papers/<slug>/`. If it does not exist, list the folder names under `papers/` and ask.
- No slug: list the folder names under `papers/`. Use the paper if there is only one; otherwise ask which.

Look at folder names only. Do not open files of any other paper.

## 3. Load

Read `tutor/method.md`, `tutor/formats.md`, `learner/profile.md`, `papers/<slug>/goal.md` and `papers/<slug>/concept-map.json`. Then run `python tools/progress.py status <slug>`, which lists the reviews due today.

If none are due, tell the learner the next due date and stop.

Take at most eight due concepts, oldest due date first, and read the lesson file of each. Do not read section files unless you need one to verify an answer.

## 4. Ask

Follow "Review" in `tutor/method.md`.

- Put the concepts in an order that differs from the learning path.
- One question per message. Start from the lesson file's "Review questions", reworded, and prefer a question that needs the concept applied or explained, in the form that `goal.md` calls for.
- For a concept with an `[open]` misconception, ask a question that would expose it.
- Wait for the answer before giving anything away.
- After each answer: grade it `pass`, `partial` or `fail`, say what was right and what was missing, and correct any error plainly. Keep the correction short; review is not a lesson.

## 5. Record

After each concept, run `python tools/progress.py review <slug> <concept> pass|partial|fail` and add a dated line to the concept's lesson file with the question asked and the result. Mark a misconception `[resolved <date>]` when the learner answers correctly on the point.

If the learner uses flashcards and a concept failed on something small enough for a card, propose one as "Flashcards" in `tutor/method.md` describes. When they accept, append it to `flashcards.md` and run `python tools/anki.py push <slug>`.

## 6. Close

Run `python tools/progress.py status <slug>`. Show a small table of concept, result and next due date. Name any concept that went back to `in-progress`, and say that `/learn <slug>` will re-teach it. Say when the next review is due.
