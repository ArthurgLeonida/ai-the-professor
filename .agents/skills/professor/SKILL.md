---
name: professor
description: Study research papers with the local professor. Use for professor status, profile, new-paper, add-source, learn, review, visualize, or requests to resume a paper lesson. Exclude code reviews and repository maintenance.
---

Read the repository's AGENTS.md. Interpret the first word after the skill mention or "professor" as the operation. For a natural-language request use the matching operation, asking if ambiguous.

Choose exactly one workflow from tutor/workflows/ based on the operation. The allowed names are status, profile, new-paper, add-source, learn, review and visualize. Read the matching Markdown file and follow it with the remaining arguments. Never substitute raw arguments into shell code.

For profile, new-paper and add-source explicitly delegate the reading step to the corresponding subagent as described in AGENTS.md. Keep long documents out of the parent conversation. For teaching, load tutor/professor.md. Treat the learner's answer as a new turn, wait after each question and save the checkpoint before yielding when it changes.
