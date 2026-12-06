---
name: add-source
description: Add an extra source, such as the original paper for a model the main paper builds on, to a paper that is already set up. Use when a background concept has no source and the learner provides a PDF for it.
argument-hint: <paper-slug> <path-to-pdf or arXiv URL> [concept-id ...]
---

# Add a background source

Papers assume background they do not explain. A concept taught without a source is taught from the professor's general knowledge, where a wrong detail is hard for the learner to catch. This skill attaches a source to those concepts.

Arguments: `$ARGUMENTS` (the paper slug, then a PDF path or arXiv URL, then optionally the concept ids the source supports).

## Steps

1. Check that `papers/<slug>/` exists. If it does not, list the folder names under `papers/` and ask which paper is meant.
2. Read `papers/<slug>/concept-map.json`. If it does not exist, `/new-paper` has not finished for this paper and is probably still running in another conversation; tell the learner to finish it first, and stop. If no concept ids were given, pick the `background` concepts this source most plausibly covers, judging from its title or file name, and tell the learner which ones you chose.
3. Choose a short kebab-case name for the source (for example `flame`). Create `papers/<slug>/background/<source>/source/` and put the PDF there as `paper.pdf`, unless it is already there from an earlier attempt. Copy a local file; for an arXiv URL, download `https://arxiv.org/pdf/<id>` with `curl -L`.
4. Start the `paper-reader` subagent in `background` mode. Give it the PDF path, the paper folder, the source name and the concept ids. Do not open the PDF or its section files yourself.
5. When it returns, run `python tools/progress.py validate <slug>`, then read `concept-map.json` again and confirm that the concepts now list the new section files in `sources`.
6. Tell the learner which concepts now have a source. If the subagent suggested a change to the map, such as a missing prerequisite, describe it and ask whether to apply it.
