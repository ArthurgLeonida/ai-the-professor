# Learn

Arguments are an optional paper slug and concept id. Teach one concept or run the capstone. Follow the guide's adaptive pacing throughout.

## Choose the session

1. Start a fresh chat after setup, a completed lesson or a standalone review. Use the named folder under `papers/` or the only paper. If ambiguous, list only folder names and ask.
2. Run `python tools/progress.py status <slug> --brief`. Use this short form for all schedule checks.
3. Follow the returned action.
   - **new-paper** — relay the setup resume command and stop.
   - **wait** — give the next review date and stop.
   - **review** — recommend `professor review <slug>` and wait. If there is a next concept, the learner can choose a lesson with a short warm-up. Finish all due reviews before a capstone.
   - **capstone** — read `tutor/professor.md`, run `python tools/progress.py guide <slug> capstone` and skip to Capstone.
4. Choose the concept: the id the learner requested, otherwise the id in the status report's `next` field. Run `python tools/progress.py context <slug> <concept>` with that id. Offer any missing prerequisite first.
5. If already learned, offer ungraded practice or intentional reopening. Wait for a choice.
   - **Practice** — use the guide and a fresh example. Skip the progress commands and leave mastery and scheduling unchanged.
   - **Reopen** — only after agreement, run `python tools/progress.py reopen <slug> <concept> --evidence "<gap>"` and refresh the concept context.
6. Read `tutor/professor.md` once. Run `python tools/progress.py guide <slug> learn` once for the method, study history, preferences, goals and orientation.

## Prepare and warm up

1. From the concept context, check the role, stage, working example, names, what worked before, open issues and any placement evidence. For an old or ambiguous record, consult the earlier Next step and only the relevant log entry.
2. If a lesson reopened, use the latest gap even if the checkpoint still says complete. If closing tasks alone remain, resume at Close the lesson.
3. Give the path position, the box this concept opens and the notebook page if applicable.
4. For due reviews, follow **Review one concept** in `tutor/workflows/review.md` for up to three of the oldest due concepts. Reuse this guide.
5. Recheck brief status after the warm-up. If a prerequisite reopened, stop and recommend its lesson.

## Teach and check

1. Read the mapped source passage for the current step. Expand around a heading or equation as needed. State gaps in coverage. For overview, use the ordered path and titles. Leave the full concept map, older logs, the card file and sections for later concepts unread, and do not read a file twice.
2. For a **new lesson**, run `python tools/progress.py start <slug> <concept>`. Create the checkpoint before the first probe using the lesson template in `tutor/formats.md`.
3. For a new lesson, frame and probe using a relevant course or project from the guide when available. Check recall of faded ideas before relying on them. Follow the lesson loop.
4. For a **resume**, continue at the saved step. Restore the example and terminology. Preserve passed checks and follow the guide for a pending prompt or recall question.
5. Address deferred questions when their topics arise. Record each resolution by target in `questions.json`. Save useful diagrams in `visuals/`.
6. Run the unhinted mastery check. Record independent explanation, transfer and connection separately from assistance and retries. Use the overview rubric for overview.
7. If a check needs help, teach the gap and retry with a fresh case. Only proceed to closing after all required parts pass.

## Save throughout the lesson

1. Refresh the checkpoint after the probe, every check and any change of stage or pending task. Append significant events to the dated log. Preserve existing notes.
2. Record first attempts and subsequent help separately. Include session length only when known and useful for pacing.
3. For implementation or extension goals, maintain `implementation.md` for method concepts. Keep any profile observations short, general and free of paper details.
4. If a mastered prerequisite needs reteaching, run `python tools/progress.py reopen <slug> <prerequisite> --evidence "<gap>"`. Checkpoint both lessons and pause.
5. At a pause, save the example, reasoning and exact next task. Leave unfinished progress intact. Give `professor learn <slug> <concept>` for a new chat.
6. If saving fails, say what was saved and give a brief handoff. Recheck status before retrying a progress update.

## Close the lesson

1. Save the passed check and the remaining closing tasks. After an interruption, resume the first unfinished task without repeating mastery checks.
2. If the learner keeps notes, follow **Notes by hand** in the guide. Record their open question.
3. If cards are enabled, follow **Flashcards** in `tutor/method.md`. Skip proposals that add nothing beyond scheduled review. Save the learner's decision and any pending delivery.
4. Once closing tasks are settled, run `python tools/progress.py learned <slug> <concept> --evidence "<independent demonstration and remaining review targets>"` once. Pending Anki delivery never blocks completion.
5. Mark the checkpoint complete only after the write succeeds. Run `python tools/progress.py validate <slug>` and recheck brief status.
6. Summarize what the learner demonstrated, the next review date, remaining due count, card delivery and next command. Recommend a fresh chat even after a quick test-out.

## Capstone

1. Resume from `lessons/capstone.md` if present. Use the guide, ordered map, unresolved questions and relevant implementation notes, misconceptions and parking lots.
2. Follow the capstone parts in order. Verify answers against individual source sections as needed.
3. Save each part and any pending prompt before pausing. Give `professor learn <slug>` to resume in a new chat.
4. After all parts, run `python tools/progress.py session <slug> capstone --outcome "<summary>"` before reopening any serious gaps.
5. Record the affected parts and reopen each affected concept with evidence. Preserve the previous log. After relearning, reassess those parts and their connections in a fresh capstone.
6. Finish with the next scheduled action and the learner's own goal.
