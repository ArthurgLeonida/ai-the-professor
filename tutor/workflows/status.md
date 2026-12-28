# Study status

Arguments are an optional paper slug and optional `--outcomes [--compare-from YYYY-MM-DD]`. Keep status read-only. Never launch a lesson.

## Routine status

1. Run `python tools/progress.py status [slug] --brief`, with the slug only if given.
2. With a slug, summarize the learned and retained counts, reviews due, next lesson or capstone and the recommended command. Report `due_count` for the total, as `due` contains at most eight items.
3. Without a slug, give one line per paper. If the list is empty, suggest `professor new-paper <pdf>`.
4. If setup is unfinished, relay the resume command. If the command is null, give the next due date. The study day starts at 04:00, so a review dated today opens then.
5. Recommend a fresh conversation before learning or reviewing.

## Learning outcomes

Use this for `--outcomes` or a request to assess learning.

1. Run `python tools/progress.py status [slug] --outcomes` instead of the brief form.
2. Compare first, second and later delayed reviews with counts for each grade. An easy review is already counted as a pass. Use `by_delay` to see whether passes hold up after longer waits, and say so if partials and failures gather there. Mention excluded records if any.
3. If the learner requests a comparison from a date, append `--compare-from YYYY-MM-DD`. Compare `before` and `since` by lesson completion date, including relearning. Report how many lessons lack a first delayed grade. The comparison omits placement passes, which use a different interval. The overall counts still include them.
4. Account for differences in difficulty, assistance and actual delay when known. A lesson spanning the change may use both approaches. Avoid conclusions from small or incomplete groups. If new cases show weaker independent reasoning, restore separate fresh checks for those skills and reassess.
5. When the learner asks about a specific concept in one paper, use its `context` command to discuss transfer to a new case, independence from hints and connections to the paper.
6. Compare time or context use last, and only when known for comparable tasks. Never load client logs. Otherwise use the returned schedule and counts alone.
