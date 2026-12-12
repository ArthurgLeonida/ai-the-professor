# Add a background source

Papers assume background they do not explain. A concept taught without a source is taught from the professor's general knowledge, where a wrong detail is hard for the learner to catch. This skill attaches a source to those concepts.

Arguments: the remaining input (the paper slug, then a PDF path or arXiv URL, then optionally the concept ids the source supports).

## Steps

1. Check that `papers/<slug>/` exists. If it does not, list the folder names under `papers/` and ask which paper is meant.
2. Check `python tools/progress.py status <slug> --json` and stop with the resume command unless ready. Read `concept-map.json` in that folder. Check supplied concept ids or infer the most relevant background concepts from the source title and say which ones you chose.
3. Choose a short kebab-case name for the source (for example `baseline`). Create `papers/<slug>/background/<source>/source/` and put the PDF there as `paper.pdf`, unless it is already there from an earlier attempt. Copy a local file; for an arXiv URL, download `https://arxiv.org/pdf/<id>` with `curl -fL` (`curl.exe` in PowerShell).
4. Start the `paper-reader` subagent in `background` mode. Give it the PDF path, the paper folder, the source name and the concept ids. Do not open the PDF or its section files yourself.
5. When it returns, run `python tools/progress.py validate <slug>`, then read `concept-map.json` again and confirm that the concepts now list the new section files in `sources`.
6. Tell the learner which concepts now have a source. If the subagent suggested a change to the map, such as a missing prerequisite, describe it and ask whether to apply it.
