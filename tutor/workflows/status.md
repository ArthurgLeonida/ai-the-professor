# Study status

Arguments are an optional paper slug and optional `--outcomes`. Keep status read-only. Never launch a lesson.

## Routine status

1. Run `python tools/progress.py status [slug] --brief`, with the slug only if given.
2. With a slug, summarize the learned and retained counts, reviews due, next lesson or capstone and the recommended command. Report `due_count` for the total, as `due` contains at most eight items.
3. Without a slug, give one line per paper. If the list is empty, suggest `professor new-paper <pdf>`.
4. If setup is unfinished, relay the resume command. If the command is null, give the next due date.
5. Recommend a fresh conversation before learning or reviewing.

## Learning outcomes

Use this for `--outcomes` or a request to assess learning.

1. Run `python tools/progress.py status [slug] --outcomes` instead of the brief form.
2. Compare first, second and later delayed reviews with counts for each grade. Mention excluded records if any.
3. Avoid conclusions from missing reviews or small samples. Report gaps in the evidence.
4. When the learner asks about a specific concept in one paper, use its `context` command to discuss transfer to a new case, independence from hints and connections to the paper.
5. Compare time or context use last, and only when known for comparable tasks. Never load client logs. Otherwise use the returned schedule and counts alone.
