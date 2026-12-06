---
name: profile
description: Build or refresh the learner's profile from their own material - curriculum or transcript PDFs in learner/sources/, their public GitHub projects, and their portfolio site. Use when the learner wants the professor to know what they have studied and built.
argument-hint: [github-username] [portfolio-url]
---

# Profile

Record what the learner has studied and built, so lessons can start at the right level and connect to the learner's own work.

Arguments: `$ARGUMENTS` (a GitHub username and a portfolio URL, in either order; both optional).

## 1. Find the material

- List the files in `learner/sources/`.
- Take the GitHub username and the portfolio URL from the arguments. A value containing a dot or `://` is the URL.
- A value that is a folder path on this machine is a local project folder. Add a row for it to `learner/sources/local-projects.md` (create the file with the table from `tutor/learner-files.md` if it is missing), and ask the learner for the year and for anything the files will not show: who they worked with, what was provided, what an AI tool wrote.

If there are no files and no arguments, tell the learner what they can provide (course lists, transcripts or a CV as files in `learner/sources/`; a GitHub username; a portfolio URL; paths of project folders on this machine) and stop.

Only public pages the learner named are fetched: their GitHub account and their portfolio site. Local folders are read where they are and never changed. Claude Code asks for permission to read outside this repository; tell the learner to expect that prompt and that approving it for the session is enough.

## 2. Have it read in a separate context

If `learner/profile.md` does not exist, create it as a copy of `learner/profile.template.md`.

Start the `background-reader` subagent and tell it which kinds of material to read (files in `learner/sources/`, GitHub, portfolio, local project folders), with the username and URL. Do not open the source files, repositories or site yourself; the raw material is long and does not belong in a conversation.

## 3. Confirm with the learner

Read `learner/profile.md`. Show the learner the "Formal study", "Applied experience" and "Likely faded" sections and the strongest and thinnest areas from the subagent's report. Then ask, in one message:

- Is anything wrong or missing?
- "Likely faded" was inferred from dates. Is any line wrong, and is anything missing that you have not used in years?
- Is there anything you know well that none of this shows?

Write the corrections into `learner/profile.md`, marking lines the learner added or changed under "Likely faded" with `(learner)` so a later run keeps them. What the learner says about their own knowledge overrides what a transcript suggests.

## 4. Fill in the rest

If "General goals" or "Preferences" in the profile are empty, ask for them in one message (long-term aim, current step, how they choose papers, and what "understood" means by default; preferred language for lessons; usual session length; kinds of example that help). Write the answers and set `Profile status` to `filled`. Goals for one specific paper do not go here; they belong in that paper's `goal.md`, which `/new-paper` asks for.

Keep `learner/profile.md` under about 60 lines. Every lesson loads it, so detail belongs in `learner/background.md`.

## 5. Close

Tell the learner that lessons will use the profile from the next conversation on, and that papers already set up do not need to be set up again: each lesson checks what the learner knows before teaching.
