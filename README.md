# AI the Professor

A personal professor for research papers, running inside Claude Code on your Claude subscription. It teaches one concept at a time, makes you answer questions before it moves on, and brings concepts back for review days later.

## Quick start

1. Open this folder in Claude Code (the VS Code extension or the desktop app).
2. Set up a paper:
   ```
   /new-paper C:\path\to\edgar.pdf
   ```
   The professor reads the paper, builds a concept map, asks about your background, and checks what you already know. Reading takes several minutes. Stay in that conversation until it tells you setup is finished; the next steps do not work before then.
3. If the paper builds on something it does not explain, add that source too:
   ```
   /add-source edgar C:\path\to\flame.pdf
   ```
4. Start a new conversation and learn the first concept:
   ```
   /learn edgar
   ```
5. When the lesson ends, start a new conversation and run `/learn edgar` again for the next concept.

## Commands

| Command | What it does |
|---|---|
| `/profile [github-username] [portfolio-url]` | Builds your profile from files in `learner/sources/`, your GitHub projects and your portfolio |
| `/new-paper <pdf or arXiv URL> [slug]` | Sets up a paper: sections, concept map, placement questions |
| `/add-source <slug> <pdf or arXiv URL>` | Attaches an extra source for background the paper assumes |
| `/learn [slug] [concept]` | Teaches the next concept, or resumes an unfinished one |
| `/review [slug]` | Quizzes you on the concepts that are due |
| `/visualize [slug] <what>` | Draws a mind map or diagram |

## A good routine

- **One concept per conversation.** Start a new conversation (`/clear`) before every `/learn` and `/review`. The professor will ask you to if you forget. Long conversations make the teaching worse, and nothing is lost: everything is saved to files.
- **Review before you learn.** Run `/review <slug>` when a day or more has passed. Each lesson also opens with up to three review questions.
- **Try before you ask for the answer.** The professor will give you the answer if you insist. A wrong attempt first makes the answer stick better.

It will feel slower than reading an explanation. That effort is what makes it last.

## How it works

- **The method** is in [tutor/method.md](tutor/method.md), with the research each rule rests on. Edit it to change how the professor teaches.
- **Your state** is in files, described in [tutor/formats.md](tutor/formats.md). Each paper has a concept map, your progress, and a lesson record per concept under `papers/<slug>/`.
- **Your profile** is in `learner/profile.md`, built by `/profile` from your courses, projects and portfolio. The professor uses it to connect new ideas to your own work, and still checks what you know before relying on it. Edit it whenever your background or preferences change. See [learner/README.md](learner/README.md).
- **Papers stay separate.** A conversation loads one paper's files and nothing from any other.

## Seeing diagrams and equations

In the VS Code extension, Mermaid diagrams and LaTeX render in the chat when the extension's new chat look is turned on in its settings. If a diagram appears as a block of code, that setting is off.

## Folder map

```
.claude/
  skills/            the six commands
  agents/            readers for PDFs and for your own background, each in a separate context
  output-styles/     the professor's voice
  settings.json      makes the professor the default style
tutor/               teaching method and file formats
papers/<slug>/       one folder per paper
learner/             your profile, background and source files
```

## Roadmap

- **Phase 1 (this version):** the professor, the six commands, file-based memory, diagrams in chat.
- **Phase 2:** a local viewer app for mind maps, interactive demos and progress.
- **Phase 3:** a shared concept library, so a concept learned for one paper counts for the next.
