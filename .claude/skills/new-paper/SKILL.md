---
name: new-paper
description: Set up a new paper for learning. Reads the PDF in a separate context, builds the concept map, and finds out what the learner already knows. Use when the learner wants to start studying a paper that is not yet under papers/.
argument-hint: <path-to-pdf or arXiv URL> [slug]
---

# New paper

Set up one paper so that `/learn` can teach it. No teaching happens here.

Arguments: `$ARGUMENTS` (a PDF path or an arXiv URL, optionally followed by a slug).

If no PDF or URL was given, ask for one and stop.

## 1. Create the folder

- Choose the slug: the one given, otherwise a short kebab-case name from the paper's title or file name.
- If `papers/<slug>/progress.json` already exists, the paper is set up. Stop, and tell the learner to use `/learn <slug>` to study it or `/add-source <slug> <pdf>` to add material.
- If `papers/<slug>/` exists without `progress.json`, an earlier setup did not finish. Ask the learner whether that setup is still running in another conversation. If it is, stop. If it is not, resume here: go to step 2, then skip to step 4 when `concept-map.json` exists, otherwise continue from step 3 with the PDF already in `source/`.
- Create `papers/<slug>/source/` and put the PDF there as `paper.pdf`. Copy a local file. For an arXiv URL, download `https://arxiv.org/pdf/<id>` with `curl -L`.

## 2. Ask for the goal

Ask what the learner wants from this paper, in one message: why this paper, what "understood" needs to mean here (use it, implement it, extend it, discuss it), which parts matter most and which can stay shallow, and whether there is a deadline or occasion. If `learner/profile.md` has general goals, say how you would apply them to this paper and ask the learner to confirm or change that.

Write the answer to `papers/<slug>/goal.md` in the format from `tutor/formats.md`.

When resuming a setup: if `goal.md` is missing or has fields that say `Not asked yet`, ask for those now. If the concept map was already built, check it against the goal in step 4 and adjust it.

## 3. Have the paper read in a separate context

Tell the learner that reading the paper takes several minutes, and that they should stay in this conversation and not run `/add-source` or `/learn` until setup finishes.

Start the `paper-reader` subagent in `main` mode. Give it the PDF path and the paper folder. It reads `goal.md` itself.

Do not open the PDF or the section files yourself. A full paper in this conversation would crowd out everything that follows, and the subagent's files are all you need.

## 4. Check what came back

Read `tutor/formats.md`, then `papers/<slug>/paper.md` and `papers/<slug>/concept-map.json`. Fix the map if any of these fail:

- every prerequisite and every `path` entry is an existing concept id;
- `path` has every concept once, each after its prerequisites;
- each concept looks like one sitting of 20 to 40 minutes.

If the subagent reported that it could not read the PDF, tell the learner what is needed and stop.

## 5. Fill in the learner profile if it is empty

If `learner/profile.md` does not exist, create it as a copy of `learner/profile.template.md`. Read `learner/profile.md`. If it says `Profile status: empty`, ask the profile questions in a single message (background in maths, machine learning and programming, unless "Formal study" and "Applied experience" are already filled; their general goals: long-term aim, current step, how they choose papers, and what "understood" means by default; preferred language for lessons; usual session length; kinds of example that help). Write the answers into the file and set the status to `filled`.

If the answers show that the map starts too low or too high for this learner, adjust the map: remove background concepts they clearly have, or add a missing one.

## 6. Show the map

Give the learner:

- one paragraph on what the paper does, from `paper.md`;
- the concept map as a Mermaid `flowchart` with an arrow from each prerequisite to the concept that needs it;
- the learning path as a numbered list, one line per concept.

Save the diagram as `papers/<slug>/visuals/concept-map.md`.

## 7. Placement

Ask the learner to rate each `background` concept as one of: never seen it, seen it but shaky, could explain it.

A course or project in the profile is a reason to ask a placement question about a concept, never a reason to mark it learned without one.

People overestimate what they can explain, so verify each "could explain it" with one question that makes them produce the explanation or apply the idea. Ask one question at a time and at most six in total; if there are more candidates, pick the concepts that the most other concepts depend on. Give brief feedback after each answer.

- Passed: status `learned`, evidence `placement`, review due in 7 days.
- Not passed, or rated lower: status `not-started`, with the rating in `evidence`.

Do not teach during placement. A wrong answer here only decides where lessons start.

## 8. Write progress and close

Write `papers/<slug>/progress.json` with the placement results and a `placement` session entry.

Close with a short message:

- how many concepts are on the path and how many are already learned;
- which background concepts have no source and would benefit from one, with the reference from `paper.md`, and that `/add-source <slug> <pdf>` adds it;
- that the next step is to start a new conversation and run `/learn <slug>`.
