# Learn

Arguments are an optional paper slug and concept id. Teach one concept or run the capstone. Follow the guide's adaptive pacing throughout.

## Choose the session

1. Start a fresh chat after setup, a completed lesson or a standalone review. Use the named folder under `papers/` or the only paper. If ambiguous, list only folder names and ask.
2. Run `python tools/progress.py lesson <slug> [concept]`. Omit the concept unless the learner specified one. This reads the schedule and selects the next eligible concept without starting it.
3. Follow `schedule.action` before teaching.
   - **new-paper** — relay the setup resume command and stop.
   - **wait** — give the next review date and stop.
   - **review** — recommend `professor review <slug>` and wait. If there is a next concept, the learner can choose a lesson with a short warm-up. Finish all due reviews before a capstone.
   - **capstone** — read `tutor/professor.md`, run `python tools/progress.py guide <slug> capstone` and skip to Capstone.
4. Use the returned `context.concept` and prerequisite states. Offer any missing prerequisite first. If the learner chooses it, load its `lesson` result instead.
5. If already learned, offer ungraded practice or intentional reopening. Wait for a choice.
   - **Practice** — use the guide and a fresh example. Skip the progress commands and leave mastery and scheduling unchanged.
   - **Reopen** — only after agreement, run `python tools/progress.py reopen <slug> <concept> --evidence "<gap>"` then save `python tools/progress.py checkpoint <slug> <concept> --stage reteach --next "<specific gap>"` and refresh with `python tools/progress.py context <slug> <concept>`. Treat earlier passes as history.
6. Read `tutor/professor.md` once. Run `python tools/progress.py guide <slug> learn --rules-only` once. Pair these rules with `material` from `lesson` for study history, preferences, goals and orientation. If output was truncated, retrieve the missing sections before teaching.

## Prepare and warm up

1. From the concept context, check the role, stage, working example, names, what worked before, open issues and any placement evidence. For an old or ambiguous record, consult the earlier Next step and only the relevant log entry.
2. When `relearning` is set, use only checks from the new assessment. If the old checkpoint still says complete, recover the gap and save `--stage reteach --next "<specific gap>"` before proceeding. For an interrupted closing, resume at Close the lesson.
3. Give the path position, the box this concept opens and the notebook page if applicable.
4. For each concept in `warmup` from `lesson`, follow **Review one concept** in `tutor/workflows/review.md`. It lists at most two, with a due prerequisite of this concept first. Reuse this guide. If the learner prefers to start the lesson, leave the reviews due and go on.
5. After any warm-up, recheck `python tools/progress.py status <slug> --brief`. If a prerequisite reopened, stop and recommend its lesson.

## Teach and check

1. Read the mapped source passage for the current step. Match it to `source_papers` and apply the guide's Accuracy rules whenever you refer to the paper. Expand around a heading or equation as needed. State gaps in coverage. For overview, use the returned `titles` in path order. Leave the full concept map, older logs, the card file and sections for later concepts unread, and do not read a file twice.
2. For a **new lesson**, run `python tools/progress.py start <slug> <concept>`. Save the first prompt with `python tools/progress.py checkpoint <slug> <concept> --stage probe --next "<exact prompt>"` before asking it.
3. For a new lesson, frame and probe using a relevant course or project from the guide when available. Check recall of faded ideas before relying on them. Follow the lesson loop.
4. For a **resume**, continue at the saved step. Restore the example and terminology. Follow the guide for a pending prompt or recall question. For a missing checkpoint, reconstruct only verified facts and save the stage and next task.
5. Address deferred questions when their topics arise. Record each resolution by target in `questions.json`. Save useful diagrams in `visuals/`.
6. Apply **When a check already happened** and **Common grading rubric** in the guide. Check explain-back, transfer and connection separately. Keep a fresh unhinted application after teaching. Use the full overview task for overview.
7. Teach any gaps and retry with a fresh case. Recheck open misconceptions. Proceed to closing only after all required parts pass.

## Save throughout the lesson

1. After the probe, each check or any change of stage or pending task, save all changes together with `python tools/progress.py checkpoint <slug> <concept> --next "<exact task>"` and the relevant flags below. Skip unchanged fields and redundant saves. Never defer a pending prompt to a later turn.
   - Use `--stage` for a transition and `--example` for the current givens and reasoning. Use `teach` for gaps in the current lesson. Reserve `reteach` for reopening a previously mastered concept. Keep answers out of prompts.
   - Before a neutral follow-up, save the original question and first reply verbatim in `--log` and the exact pending question in `--next`. For a pending follow-up, restate the original question and the learner's first reply verbatim from the dated log, then ask only the outstanding part as saved in `--next`, without feedback or rewording.
   - Use `--independent` for a demonstrated part with the task and reasoning, including any neutral clarification. Use `--assisted` for help given and any remaining gap. Distinguish initial attempts from retries.
   - Use `--log` for a significant event or decision. Include duration only if known and useful. See `tutor/formats.md` for names, review prompts, misconceptions and older records.
   - A shell rewrites `$`, backticks, quotation marks and backslashes inside an argument, and the saved text is then wrong with no error. Put only plain words on the command line, in single quotes. When any value contains maths, code or a quotation, write all the values with your file tool as one JSON object keyed by flag name to `papers/<slug>/checkpoint-values.json`, then run `python tools/progress.py checkpoint <slug> <concept> --values`. The helper reads the file, saves and deletes it.
2. Before counting a saved pass, confirm it meets the guide's criteria for this lesson. A field label alone earns no credit.
3. For implementation or extension goals, maintain `implementation.md` for method concepts. Keep any profile observations short, general and free of paper details.
4. If a mastered prerequisite needs reteaching, run `python tools/progress.py reopen <slug> <prerequisite> --evidence "<gap>"`. Set the prerequisite checkpoint to `--stage reteach` with the specific gap, save the current lesson and pause.
5. At a pause, save the example, reasoning and exact next task. Leave unfinished progress intact. Give `professor learn <slug> <concept>` for a new chat.
6. If saving fails, say what was saved and give a brief handoff. Recheck status before retrying a progress update.

## Close the lesson

1. Save the final pass together with `--stage closing` and the remaining tasks. After an interruption, resume the first unfinished task without repeating mastery checks.
2. If the learner keeps notes, follow **Notes by hand** in the guide. Record their open question.
3. If cards are enabled, follow **Flashcards** in `tutor/method.md`. Skip proposals that add nothing beyond scheduled review. Save the learner's decision and any pending delivery.
4. Once closing tasks are settled, run `python tools/progress.py learned <slug> <concept> --evidence "<independent demonstration and remaining review targets>"` once. Pending Anki delivery never blocks completion.
5. After the write succeeds, use `checkpoint` with `--stage complete --next "<next review>"` and review priorities. Run `python tools/progress.py validate <slug>` and recheck brief status.
6. Summarize what the learner demonstrated, the next review date, remaining due count, card delivery and next command. Recommend a fresh chat even after a quick test-out.

## Capstone

1. Resume from `lessons/capstone.md` if present. Use the guide, ordered map, unresolved questions and relevant implementation notes, misconceptions and parking lots.
2. Follow the capstone parts in order. Verify answers against individual source sections as needed.
3. Save each part and any pending prompt before pausing. Give `professor learn <slug>` to resume in a new chat.
4. After all parts, run `python tools/progress.py session <slug> capstone --outcome "<summary>"` before reopening any serious gaps.
5. Record the affected parts and reopen each affected concept with evidence. Save each reopened checkpoint with `--stage reteach` and the specific gap. Preserve the previous log. After relearning, reassess those parts and their connections in a fresh capstone.
6. Finish with the next scheduled action and the learner's own goal.
