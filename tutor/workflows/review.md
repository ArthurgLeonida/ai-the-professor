# Review

The paper slug is optional. A lesson warm-up uses its existing guide and goes straight to **Review one concept** for up to three of the oldest due concepts.

## Start a standalone review

1. Use a fresh chat. Select the named paper or the only folder under `papers/`. If ambiguous, list only folder names and ask.
2. Run `python tools/progress.py status <slug> --brief`. For unfinished setup, relay the resume command and stop. If nothing is due, give the next date or action and stop.
3. Read `tutor/professor.md` once and run `python tools/progress.py guide <slug> review` once.
4. Select the oldest eight due concepts at most. Mix the order as described in the guide.

## Review one concept

1. Run `python tools/progress.py context <slug> <concept>`. Use the checkpoint, names, open misconceptions and review prompts. For a placement pass without a lesson, use placement evidence and the concept summary.
2. Consult an earlier log only for missing context. Verify paper-specific details against their passages. Use `source_papers` and the guide's Accuracy rules, including for older prompts with bare figure or table numbers. Keep the answer key private.
3. If an interrupted review has an ungraded answer, retrieve it from the dated log and grade that attempt. Resume an unanswered pending prompt as written. Otherwise ask one fresh application or explanation question aimed at a weak point and wait without hinting.
4. Use the guide's rules for clear questions and neutral clarification. Grade the first unaided attempt at a clear task. Keep that result even after a successful correction. Give specific feedback.
5. Record one result with `python tools/progress.py review <slug> <concept> pass|partial|fail`. Choose exactly one grade. If interrupted, check the due date and recorded result before retrying. If the grade rested on a tutor error, replace it with `python tools/progress.py regrade <slug> <concept> pass|partial|fail` and give the reason in the checkpoint's `--log`.
6. After recording the result, save the lesson once with `python tools/progress.py checkpoint <slug> <concept> --stage complete --next "<next review>" --review "<priorities>" --log "<question, response and grade>"`. If progress returned to `in-progress`, use `--stage reteach` and the specific gap as the next step instead.
7. In the same save, use `--resolve` only for independently corrected misconceptions. Use `--open` only for a confirmed error. For text with maths, code or a quotation, pass the values through `checkpoint-values.json` and `--values`. See `tutor/formats.md` for exact arguments and older lessons.
8. Address deferred questions for this concept after grading. Save resolutions by target in `questions.json`.
9. For a failed review with cards enabled, follow **Flashcards** in `tutor/method.md`. Require a benefit beyond scheduled review and propose at most one card for that failure.

## Continue or close

1. Follow the guide's adaptive pacing. Prefer a break after feedback and recording. If interrupted before grading, save the exact pending review prompt with `python tools/progress.py checkpoint <slug> <concept> --stage complete --next "<pending review>"` on the mastered concept and leave the review due. If the learner already answered, mark the next step as grading that answer and preserve the attempt with `--log`. Leave unasked reviews due too.
2. After a warm-up, return to the lesson or give its resume command at a break.
3. After a standalone review, run `python tools/progress.py validate <slug>` and recheck brief status.
4. Show each reviewed concept, result and next due date or need for reteaching. Give the next command and recommend a fresh chat.
