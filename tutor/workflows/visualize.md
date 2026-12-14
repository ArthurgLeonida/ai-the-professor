# Visualize

Draw one diagram that helps the learner think about something in a paper.

Arguments: the remaining input (optionally the paper slug, then what to visualize).

## 1. Scope

During a lesson or review, reuse the current context and follow the same pacing. Draw for that paper only.

Otherwise find the paper as `professor learn` does (the slug given, or the only folder under `papers/`, or ask), then read `tutor/professor.md`, `learner/profile.md`, `tutor/method.md`, `papers/<slug>/paper.md` and `papers/<slug>/concept-map.json`, and the source files of the concept being drawn. Do not open files of any other paper.

For a specific concept use `python tools/progress.py context <slug> <concept>` for the names already taught. For a whole-paper diagram, use the orientation and map. Draw from the source files. In chat and saved diagrams, label each paper-specific detail or group of related nodes with the paper name, main or background role and verified location. Distinguish your own sketch from a numbered figure in a paper. A diagram that shows a stage or a connection the paper does not have teaches something false.

## 2. Choose the form

| The learner needs to see | Mermaid diagram |
|---|---|
| How one idea breaks into parts | `mindmap` |
| A pipeline or the order of computation | `flowchart LR` |
| Which concepts depend on which | `flowchart TD` |
| Who sends what to whom over time | `sequenceDiagram` |
| How two approaches differ | two small flowcharts side by side, or a table |

Keep it to about twelve nodes. If the subject needs more, draw the overview and offer to zoom into one part. Label arrows with what flows along them (a tensor and its shape, a parameter vector) when that is known from the source.

## 3. Make the learner use it

A diagram that is only looked at teaches little. Choose one:

- **Predict first.** Before drawing, ask the learner to list the parts or stages they expect. Then draw it and compare with what they said. Use this when they have already studied the concept.
- **Question after.** Draw it, then ask one question that can only be answered by reading the diagram ("which of these boxes changes when the expression changes and the identity stays the same?").

## 4. Save

Save the diagram to `papers/<slug>/visuals/<name>.md` in the format from `tutor/formats.md`, and mention it under "What worked" in the concept's lesson file if a lesson is under way.

## Limits for now

This skill draws Mermaid diagrams in the chat. Interactive visuals, such as sliders that change a model's parameters, arrive with the viewer app. If the learner asks for one, say so and offer the closest static diagram or a worked numeric example.

If the learner says a `mindmap` shows as code or fails to render, redraw it as a `flowchart` laid out as a tree.
