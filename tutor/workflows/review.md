# Review

The paper slug is optional. A lesson warm-up uses its existing guide and goes straight to **Review one concept** for up to three of the oldest due concepts.

## Start a standalone review

1. Use a fresh chat. Select the named paper or the only folder under `papers/`. If ambiguous, list only folder names and ask.
2. Run `python tools/progress.py status <slug> --brief`. For unfinished setup, relay the resume command and stop. If nothing is due, give the next date or action and stop.
3. Read `tutor/professor.md` once and run `python tools/progress.py guide <slug> review` once.
4. Select the oldest eight due concepts at most. Mix the order as described in the guide.

## Review one concept

1. Run `python tools/progress.py context <slug> <concept>`. Use the checkpoint, names, open misconceptions and review prompts. For a placement pass without a lesson, use placement evidence and the concept summary.
2. Consult an earlier log only for missing context. Check the relevant source passage when needed. Keep the answer key private.
3. Resume an unanswered review prompt if one is pending. Otherwise ask one fresh application or explanation question aimed at a weak point. Wait without hinting.
4. Grade the first unaided response with the shared rubric. Give specific feedback and a short correction.
5. Record one result with `python tools/progress.py review <slug> <concept> pass|partial|fail`. Choose exactly one grade. If interrupted, check the due date and recorded result before retrying.
6. After success, append the dated question, response summary and result to the lesson. Create a checkpoint if missing, using the lesson template in `tutor/formats.md`.
7. Update review priorities and mark independently corrected misconceptions resolved. If progress returned to `in-progress`, set the next step to reteach the specific gap.
8. Address deferred questions for this concept after grading. Save resolutions by target in `questions.json`.
9. For a failed review with cards enabled, follow **Flashcards** in `tutor/method.md`. Require a benefit beyond scheduled review and propose at most one card for that failure.

## Continue or close

1. Follow the guide's adaptive pacing. Prefer a break after feedback and recording. If interrupted before grading, save the pending prompt and leave the review due. Leave unasked reviews due too.
2. After a warm-up, return to the lesson or give its resume command at a break.
3. After a standalone review, run `python tools/progress.py validate <slug>` and recheck brief status.
4. Show each reviewed concept, result and next due date or need for reteaching. Give the next command and recommend a fresh chat.
