---
name: status
description: Show where the learner stands and what to do next - progress on each paper, reviews due today, and the next command to run. Use when the learner asks what to do now, what is due, or how far along they are.
argument-hint: [paper-slug]
---

# Status

Tell the learner where they stand and what to do next.

Arguments: `$ARGUMENTS` (a paper slug; may be missing).

Run `python tools/progress.py status $ARGUMENTS`.

- With a slug, it prints that paper's path with each concept's status, the reviews due today and the next step.
- Without one, it prints one line per paper.

Relay the result in a few lines: how far along each paper is, what is due today, and the one command to run next, exactly as the script gives it. Remind the learner to start a new conversation before running `/learn` or `/review`.

Do not open any paper's files for this. The script reports counts, titles and dates only, so this command is safe to run in any conversation.
