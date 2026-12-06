# AI the Professor

A personal professor for research papers, running inside Claude Code on your Claude subscription. It teaches one concept at a time, makes you answer questions before it moves on, and brings concepts back for review days later.

## Requirements

- Claude Code (the VS Code extension or the desktop app), signed in with a Claude subscription. No API key.
- Python 3.9 or later on your PATH, for the small script that keeps your progress and review dates.

## Quick start

1. Open this folder in Claude Code.
2. Build your profile, so lessons start at your level and connect to your own work. Put transcripts, course lists or a CV in `learner/sources/`, then run:
   ```
   /profile <github-username> <portfolio-url>
   ```
   Both arguments are optional. See [learner/README.md](learner/README.md).
3. Start a new conversation and set up a paper:
   ```
   /new-paper C:\path\to\paper.pdf
   ```
   The professor asks what you want from the paper, reads it, builds a concept map, and checks what you already know. Reading takes several minutes. Stay in that conversation until it says setup is finished.
4. If the paper builds on something it does not explain, add that source too:
   ```
   /add-source <slug> C:\path\to\other-paper.pdf
   ```
5. Start a new conversation and take the first lesson, an overview of the whole paper:
   ```
   /learn <slug>
   ```
6. After each lesson, start a new conversation and run `/learn <slug>` again. Run `/status` whenever you are not sure what to do next.

## Commands

| Command | What it does |
|---|---|
| `/status [slug]` | Shows your progress, the reviews due today, and the next command to run |
| `/profile [github-username] [portfolio-url]` | Builds your profile from files in `learner/sources/`, your GitHub projects, your portfolio and local project folders |
| `/new-paper <pdf or arXiv URL> [slug]` | Sets up a paper: your goal for it, sections, concept map, placement questions |
| `/add-source <slug> <pdf or arXiv URL>` | Attaches an extra source for background the paper assumes |
| `/learn [slug] [concept]` | Teaches the next concept, resumes an unfinished one, or runs the capstone at the end |
| `/review [slug]` | Quizzes you on the concepts that are due |
| `/visualize [slug] <what>` | Draws a mind map or diagram |

## How a paper is learned

1. **Overview.** The first lesson shows the paper as closed boxes: the problem, what goes in, what comes out, and what each stage is for.
2. **One concept per lesson.** Background concepts come just before the part of the paper that needs them, and only as deep as the paper requires. If you already know a concept, the lesson becomes a short check and moves on.
3. **Reviews.** Each concept comes back after 1 day, then 3, 7, 16 and so on. A concept counts as retained only after you pass a review at least a day later.
4. **Capstone.** When every concept is learned, one last session has you rebuild the whole method from memory, explain the design choices, and do a task shaped by your goal.

## A good routine

- **One concept per conversation.** Start a new conversation (`/clear`) before every `/learn` and `/review`. Long conversations make the teaching worse, and nothing is lost: everything is saved to files.
- **Start with `/status`.** It tells you whether to review or learn today.
- **Try before you ask for the answer.** The professor will give you the answer if you insist. A wrong attempt first makes the answer stick better.
- **Write when the professor asks.** If your profile says you keep notes, the professor names the page and tells you when to write or draw something from memory.

It will feel slower than reading an explanation. That effort is what makes it last.

## How it works

- **The method** is in [tutor/method.md](tutor/method.md), and the research behind each rule is in [tutor/research.md](tutor/research.md). Edit the method to change how the professor teaches.
- **Your state** is in files, described in [tutor/formats.md](tutor/formats.md). Each paper has your goal for it, a concept map, your progress, and a lesson record per concept under `papers/<slug>/`.
- **Your profile** is in `learner/profile.md`, built by `/profile`. The professor uses it to connect new ideas to your own work, checks dates to see what may have faded, and still asks before relying on anything.
- **Papers stay separate.** A conversation loads one paper's files and nothing from any other.
- **Your papers and profile stay on your machine.** Both folders are ignored by git.

## Flashcards in Anki (optional)

The professor can add flashcards to Anki for you. It proposes a card only for something you were weak on in the lesson, that matters for your goal, and that is small enough for a card. That is at most three per lesson and usually none, and you accept, edit or reject each one.

Setup, once:

1. Install [Anki](https://apps.ankiweb.net) on this computer.
2. In Anki, open Tools > Add-ons > Get Add-ons and enter the code `2055492159` (AnkiConnect). Restart Anki.
3. Say in `learner/profile.md`, under Preferences, that you use Anki flashcards.
4. To study on a phone or tablet, sync Anki with a free AnkiWeb account and install the Anki app there.

Keep Anki open during lessons. If it is closed, the cards wait in `papers/<slug>/flashcards.md` and are sent the next time a lesson or review adds cards with Anki open. Cards land in the deck `Professor::<slug>`.

## Seeing diagrams and equations

In the VS Code extension, LaTeX renders in the chat panel. Mermaid diagrams render when the setting `claudeCode.newLook` is turned on in your user settings, followed by "Developer: Reload Window". If a diagram appears as a block of code, that setting is off.

## Folder map

```
.claude/
  skills/            the seven commands
  agents/            readers for PDFs and for your own background, each in a separate context
  output-styles/     the professor's voice
  settings.json      makes the professor the default style
tutor/               teaching method, research basis and file formats
tools/               progress.py keeps progress and review dates; anki.py sends flashcards to Anki
papers/<slug>/       one folder per paper
learner/             your profile, background and source files
```

## Roadmap

- **Phase 1 (this version):** the professor, the seven commands, file-based memory, diagrams in chat.
- **Phase 2:** a local viewer app for mind maps, interactive demos and progress.
- **Phase 3:** a shared concept library, so a concept learned for one paper counts for the next.
