---
name: new-paper
description: Set up a new paper for learning. Asks what the learner wants from it, has the PDF read in a separate context, builds the concept map, and finds out what the learner already knows. Use when the learner wants to start studying a paper that is not yet under papers/, or to finish a setup that was interrupted.
argument-hint: <path-to-pdf or arXiv URL> [slug]
---

# New paper

Set up one paper so that `/learn` can teach it. No teaching happens here.

Arguments: `$ARGUMENTS` (a PDF path or an arXiv URL, optionally followed by a slug).

If no PDF or URL was given, ask for one and stop.

## 1. Create the folder

- Choose the slug: the one given, otherwise a short kebab-case name from the paper's title or file name.
- If `papers/<slug>/progress.json` already exists, the paper is set up. Stop, and tell the learner to use `/learn <slug>` to study it or `/add-source <slug> <pdf>` to add material.
- If `papers/<slug>/` exists without `progress.json`, an earlier setup did not finish. Ask the learner whether that setup is still running in another conversation. If it is, stop. If it is not, resume here: go through the steps below in order and skip each one whose result already exists (a filled profile, a `goal.md` with no field saying `Not asked yet`, a `concept-map.json`).
- Otherwise create `papers/<slug>/source/` and put the PDF there as `paper.pdf`. Copy a local file. For an arXiv URL, download `https://arxiv.org/pdf/<id>` with `curl -L`.

## 2. Make sure there is a learner profile

The paper is read with the learner's level in mind, so the profile comes first.

If `learner/profile.md` does not exist, create it as a copy of `learner/profile.template.md`. If it says `Profile status: empty`, ask the profile questions in one message: background in maths, machine learning and programming; general goals (long-term aim, current step, how they choose papers, what "understood" means by default); preferred language for lessons; usual session length; kinds of example that help; whether and how they keep their own notes; whether they use Anki flashcards. Write the answers and set the status to `filled`.

Mention once that `/profile` can build a fuller profile later from transcripts, GitHub projects and a portfolio.

## 3. Ask for the goal

Ask what the learner wants from this paper, in one message: why this paper, what "understood" needs to mean here (use it, implement it, extend it, discuss it), which parts matter most and which can stay shallow, and whether there is a deadline or occasion. If the profile has general goals, say how you would apply them to this paper and ask the learner to confirm or change that.

Write the answer to `papers/<slug>/goal.md` in the format from `tutor/formats.md`.

## 4. Have the paper read in a separate context

Tell the learner that reading the paper takes several minutes, and that they should stay in this conversation and not run `/add-source` or `/learn` until setup finishes.

Start the `paper-reader` subagent in `main` mode. Give it the PDF path and the paper folder. It reads the profile and `goal.md` itself.

Do not open the PDF or the section files yourself. A full paper in this conversation would crowd out everything that follows, and the subagent's files are all you need.

## 5. Check what came back

If the subagent reported that it could not read the PDF, tell the learner what is needed and stop.

Run `python tools/progress.py validate <slug>` and fix every error and warning it reports in `concept-map.json`. Then read `tutor/formats.md`, `papers/<slug>/paper.md` and `papers/<slug>/concept-map.json`, and check what the script cannot:

- the path starts with `overview`, and each background concept sits just before the first concept that needs it;
- each concept looks like one sitting of 20 to 40 minutes;
- the map fits `goal.md`: more and finer concepts where the focus is, fewer where the learner said shallow is enough;
- the map starts at the learner's level: no background concept the profile shows they clearly have, and no gap below the first one.

Adjust the map where it fails, and validate again.

## 6. Show the map

Give the learner:

- one paragraph on what the paper does, from `paper.md`;
- the concept map as a Mermaid `flowchart` with an arrow from each prerequisite to the concept that needs it;
- the learning path as a numbered list, one line per concept.

Save the diagram as `papers/<slug>/visuals/concept-map.md`.

## 7. Placement

Placement decides which background concepts can be skipped. Only an answered question can skip a concept: a self-rating and a line on a transcript are both weak evidence of what someone can explain today.

Run `python tools/progress.py init <slug>` first.

1. **Predict from the record.** Read `learner/profile.md`, and `learner/background.md` if it exists. For each `background` concept, predict one of `likely known`, `partly known`, `faded` or `new`, with the evidence in one line (the course and its year, or the project and what the learner implemented in it). Compare each date with today's date, using the year of last use from the recency table: something last used more than about two years ago, or listed under "Likely faded", is `faded` however good the grade was. Having used a library is evidence for `partly known` at most. If there is no record, predict `new`.
2. **Show the prediction.** Give the learner the table and say that they may correct any line and do not have to. Do not ask them to rate every concept themselves. Say what is at stake: a concept wrongly left on the path costs one short lesson, because a lesson on something the learner knows turns into a quick test-out, and nothing is skipped without a question.
3. **Verify.** For each concept that is `likely known`, by your prediction or by the learner's correction, ask one question that makes them explain the idea or apply it. Ask one question at a time and at most six in total; if there are more candidates, pick the concepts that the most other concepts depend on. Give brief feedback after each answer.
4. **Record**, using `tools/progress.py`:
   - Passed: `learned <slug> <concept> --placement --evidence "<what they showed>"`.
   - Not passed, or not verified: `note <slug> <concept> --evidence "<prediction and its evidence>"`, so the lesson knows what to connect to and whether to run as a refresher.

Do not teach during placement. A wrong answer here only decides where lessons start.

## 8. Close

Run `python tools/progress.py status <slug>` and close with a short message:

- how many concepts are on the path and how many are already learned;
- which background concepts have no source and would benefit from one, with the reference from `paper.md`, and that `/add-source <slug> <pdf>` adds it;
- that the first lesson is the overview of the paper, and that the next step is to start a new conversation and run `/learn <slug>`.
