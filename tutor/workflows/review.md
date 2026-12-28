# Review

The paper slug is optional. A lesson warm-up uses its existing guide and goes straight to **Review one concept** for each concept in `warmup`.

## Start a standalone review

1. Use a fresh chat. Select the named paper or the only folder under `papers/`. If ambiguous, list only folder names and ask.
2. Run `python tools/progress.py status <slug> --brief`. For unfinished setup, relay the resume command and stop. If nothing is due, give the next date or action and stop unless the learner is disputing a grade. The study day starts at 04:00, so a review dated today opens then.
3. Read `tutor/professor.md` once and run `python tools/progress.py guide <slug> review` once.
4. For a dispute, use **Reconsider a grade** for the named concept. Otherwise select the oldest eight due concepts at most. Mix the order as described in the guide.

## Review one concept

1. Run `python tools/progress.py context <slug> <concept> --review`. It leaves out the evidence the lesson accumulated, which stays in the lesson file. Use the checkpoint, names, open misconceptions and review prompts. For a placement pass without a lesson, use placement evidence and the concept summary.
2. Consult an earlier log only for missing context. Verify paper-specific details against their passages. Use `source_papers` and the guide's Accuracy rules, including for older prompts with bare figure or table numbers. Keep the answer key private.
3. Check for a pending review prompt or reply before asking or grading anything.
   - If a pending attempt's checkpoint Stage date is on or before `last_review.date`, it is already graded. Finish step 6 using `last_review.result`, `due` and only the evidence available. Skip step 5 for that attempt. When due, ask a fresh question.
   - For an ungraded attempt, recover the replies from the dated log. If the pending prompt was answered, go to step 4 with the saved replies. Resume an unanswered prompt as written. For a pending follow-up, restate the original question and the learner's first reply verbatim from the dated log, then ask only the outstanding part as saved in `--next`, without feedback or rewording.
   - For a fresh attempt, ask one application or explanation question aimed at a weak point and wait without hinting.
4. Apply **Common grading rubric**. Pass a complete answer immediately. Before asking the one neutral follow-up, save `checkpoint` with `--stage complete`, the exact follow-up in `--next` and the original question and first reply verbatim in `--log` marked as awaiting clarification. Leave the review due. Ask and wait before giving feedback or recording a grade. Grade both replies together, even on resume. Explain any unmet requirement for a Partial.
5. Record one result with `python tools/progress.py review <slug> <concept> easy|pass|partial|fail`. Choose between `easy` and `pass` by the guide's Review section. If interrupted, check the due date and recorded result before retrying.
6. After recording the result, save the lesson once with `python tools/progress.py checkpoint <slug> <concept> --stage complete --next "<next review>" --review "<priorities>" --log "<question, replies, grade and reason>"`. Include any follow-up and distinguish help from independent work. If progress returned to `in-progress`, use `--stage reteach` and the specific gap as the next step instead.
7. In the same save, use `--resolve` only for independently corrected misconceptions. Use `--open` only for a confirmed error. For text with maths, code or a quotation, pass the values through `checkpoint-values.json` and `--values`. See `tutor/formats.md` for exact arguments and older lessons.
8. Address deferred questions for this concept after grading. Save resolutions by target in `questions.json`.
9. Skip this step if cards are disabled. After a Pass, consider a card only on explicit request. For that request or a Fail, follow **Flashcards** in `tutor/method.md`. Require a benefit beyond scheduled review and propose at most one card for this concept.

## Reconsider a grade

1. Read the current `context` and use the date check in **Review one concept** step 3 to identify any newer unfinished attempt. Use the original disputed exchange or recover it from the relevant dated log. If evidence is missing, ask for it. Reassess the question and unaided replies under the guide's rubric, even if the next review is weeks away.
2. Explain what the learner already demonstrated and any remaining requirement. If you graded the concept's latest review incorrectly, run `python tools/progress.py regrade <slug> <concept> easy|pass|partial|fail` once. Lower an easy review to `pass` whenever the learner says it was hard. Never add another review for a dispute.
3. Run `python tools/progress.py status <slug> --brief` and report the revised schedule. If the concept is absent from the oldest eight, check its updated `context` for the individual `due` date.
   - If a newer attempt is open and the concept is still due, append only the correction and reason with `checkpoint` and `--log`. Leave `--next` and the Stage date unchanged. Resume the pending follow-up or other unfinished task at **Review one concept** step 3.
   - If a newer attempt is open and the concept is no longer due, set `--next` to the new review date. In `--log`, explain the correction and record that the open attempt was dropped ungraded. If progress returned to `in-progress`, use the reteaching instructions in step 6 instead of a date.
   - With no open attempt, update the checkpoint as in steps 6–7 and append the correction and reason to `--log`.

## Continue or close

1. Follow the guide's adaptive pacing. Prefer a break after feedback and recording. If interrupted before grading, leave the review due. Keep any pending follow-up from step 4. For other unanswered prompts save `python tools/progress.py checkpoint <slug> <concept> --stage complete --next "<pending review>"`. If a reply awaits assessment, save `--stage complete`, preserve the exchange verbatim with `--log` and set `--next` to assess it. Leave unasked reviews due too.
2. After a warm-up, return to the lesson or give its resume command at a break.
3. After a standalone review, run `python tools/progress.py validate <slug>` and recheck brief status.
4. Show each reviewed concept, result and next due date or need for reteaching. Give the next command and recommend a fresh chat.
