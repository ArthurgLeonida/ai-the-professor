# AI the Professor

Study a research paper one concept at a time in Claude Code or Codex. The tutor asks you to explain ideas, apply them to unfamiliar cases and recall them days later. Lessons, reviews and goals live in your local project. There is no separate tutor server or API integration.

## Start here

For a new setup, clone the project once.

```sh
git clone https://github.com/ArthurgLeonida/ai-the-professor.git
cd ai-the-professor
```

Open the **same local folder** in either client. Sign in to that client, review its workspace trust prompts and allow local file edits for sessions you want saved. Have Python 3.9 or newer on your PATH. On Windows check with `python --version` in PowerShell.

If you already have a paper, start a new chat and send **`professor status`**. Follow the recommended command. You can switch assistants at a checkpoint. Close or pause the previous session before writing in the other one. A separate clone, worktree or hosted environment will not automatically contain the ignored study files.

### First paper

1. Optionally place a course list, CV or transcripts in `learner/sources/` and send `professor profile`. You can also give it a public GitHub username, portfolio URL or local project path. See [learner setup](learner/README.md).
2. In a new chat send `professor new-paper "C:\Papers\My Paper.pdf" my-paper` or use an arXiv URL. Describe your goals. An isolated reader builds the sections and concept map. Stay for the placement questions. If interrupted, use `professor new-paper --resume my-paper`.
3. Add an important background source with `professor add-source my-paper "C:\Papers\Background.pdf"` when needed.
4. In a fresh chat send `professor learn my-paper`. Start another chat when the tutor pauses or finishes a concept. The first lesson gives the big picture.

### Chat commands

Type these in the assistant's chat. In examples, replace `my-paper` with your paper's short folder name.

| Portable command | Claude Code | Codex skill | Purpose |
|---|---|---|---|
| `professor status [slug] [--outcomes]` | `/status` | `$professor status` | Review dates, next action and optional delayed review results |
| `professor profile [username] [url]` | `/profile` | `$professor profile` | Build or refresh your profile |
| `professor new-paper <pdf-or-url> [slug]` | `/new-paper` | `$professor new-paper` | Set up a paper |
| `professor add-source <slug> <pdf-or-url> [concept ...]` | `/add-source` | `$professor add-source` | Attach background reading |
| `professor learn [slug] [concept]` | `/learn` | `$professor learn` | Start, resume or take the capstone |
| `professor review [slug]` | `/review` | `$professor review` | Review up to eight due concepts |
| `professor visualize [slug] <topic>` | `/visualize` | `$professor visualize` | Draw and save a diagram |

For example, send `/learn my-paper` in Claude Code or `$professor learn my-paper` in Codex. Both understand `professor learn my-paper` and plain requests like “Continue my lesson on my-paper.” You can answer the tutor directly during a lesson.

Append the same arguments to a shortcut. Use the portable command if a client reserves a slash command or the skill picker is unavailable. A slug uses lowercase letters, numbers and hyphens.

## Learning routine

- The tutor identifies the paper and location beside specific details, even in follow-up questions. For example, “Atlas (main), Figure 2” and “Birch (background), Figure 2” point to different sources.
- Try before requesting help. A concept qualifies as learned after an independent explanation, a new application and a connection to the paper. If you need help on an essential point, the tutor checks it again with a different case.
- A complete, unaided answer during a lesson can satisfy the matching mastery check. After teaching, the tutor still asks you to apply the concept to an unseen case. The overview has its own drawing task. Delayed reviews always require a new attempt.
- **Short answers count.** A correct answer that covers everything asked earns a pass. If the tutor asks for a prediction and a reason and you give only the correct prediction, it asks once for your reasoning without giving a hint. Both replies count as one attempt. A partial comes with an explanation of what was missing and why it mattered.
- A lesson starts with up to two due reviews, beginning with a prerequisite of that day's concept. You can postpone them. With more than three due, run a review session first.
- **The better a review goes, the longer the next wait.** The first review comes one day after the lesson. A study day starts at 04:00, so a session after midnight counts as the evening before. A pass then waits 2.5 times the days you went without a review, rounded up, and an easy one 4 times. The shortest waits are 4 days after a pass and 7 after an easy one, and the longest is 150. Reviewing late counts in your favor, up to double the scheduled wait. An easy review is one you answered completely at the first reply, with nothing to correct. If it felt hard, say so and the tutor lowers it to a pass. A partial repeats the wait, between 2 and 14 days. A failure comes back the next day, and two in a row reopen the lesson. A delayed pass earns retained status.
- If you keep notes, a review may ask you to draw or write pseudo-code from memory on a blank page. Compare it with your original note after the grade. Sharing the page is optional.
- If the tutor overlooked your reasoning or expected a detail it never asked for or taught, say so. It can correct the concept's latest review grade and recalculate the schedule from the original review date.
- Keep working through a useful exercise or mastery check. Around 25 learner replies the tutor looks for a natural break. It can keep going, or pause earlier if you are tired or it starts losing the thread. Where available, context usage helps guide that decision. You can ask to stop at any time.
- When the tutor pauses, open a **new chat in the same folder** and send the suggested resume command. If you just finished a concept, use `professor learn my-paper` for the next one. Ask the tutor to checkpoint before switching clients mid-lesson. A fresh chat uses the saved stage, terminology and outstanding questions. A learner profile can specify different languages for explanations and explain-backs, handwritten notes and optional cards.
- To see how much you remember, send `professor status my-paper --outcomes`. It compares first, second and later delayed reviews. Ask about a particular concept for evidence of applying it independently to a new case and connecting it to the paper.
- To compare lessons before and after a change, send `professor status my-paper --outcomes --compare-from 2026-12-13` with your own start date. This groups grades by when you finished the lesson and shows how many lessons still lack a first delayed grade. Placement skips are excluded from this comparison. Small samples and different topics make attribution uncertain.
- Method lessons can build an implementation notebook with confirmed details, uncertainties and proposed experiments. The capstone asks you to reconstruct the paper, explain its choices and complete a task matched to your goal.

## Optional Anki cards

Install [Anki desktop](https://apps.ankiweb.net/) and add AnkiConnect through Tools > Add-ons > Get Add-ons with code `2055492159`. Restart Anki and enable flashcards in your learner preferences. Keep Anki running during lessons.

The tutor proposes a card only when quick recall adds something beyond scheduled review. A lesson can end with no cards. After you pass a review, the tutor moves on unless you ask for a card about a specific fact. You still approve the wording before the tutor adds it. Each card has a source in the Verified field. If Anki is closed, new cards wait in `flashcards.md`. Use AnkiWeb sync if you want to study on another device.

To inspect or retry delivery, use a terminal in the repository root.

```powershell
python tools/anki.py list my-paper
python tools/anki.py check
python tools/anki.py push my-paper
```

Cards go to `Professor::<slug>`. Push handles pending cards only. To correct an existing card, keep its numeric Anki id and update the local question, answer and Verified line. Run `python tools/anki.py update my-paper <note-id>` to compare against Anki. After approving the preview, run the displayed command with its token. The update checks the note id, model, tags and preview again, edits the existing fields and reads them back. It never recreates the note or asks Anki to sync.

## Troubleshooting

- **Missing shortcuts** — open a new session at the project root. Claude imports [AGENTS.md](AGENTS.md) through [CLAUDE.md](CLAUDE.md). Codex uses the same root instructions and a project skill in `.agents/skills/`. Review client trust settings if local readers or edits are unavailable. The chat commands also work directly through the project instructions.
- **PDFs** — native reading is preferred. For text extraction and page rendering without native support, install the optional dependency with `python -m pip install pymupdf`. Another text fallback is `pdftotext`. See [reader guidance](tutor/readers/pdf.md). Without subagents use a dedicated reader conversation and resume setup afterwards.
- **Windows** — quote paths containing spaces, use `curl.exe` for downloads and read Markdown with `Get-Content -Encoding UTF8`. Run the Python commands from the repository root. The Python tools use UTF-8.
- **Math and diagrams** — rendering varies by client. If Claude Code in VS Code shows Mermaid as text and your extension offers `claudeCode.newLook`, enable it in **User Settings**, then run **Developer: Reload Window** from the Command Palette. You can also open a saved diagram from `visuals/` in a Mermaid-capable preview or ask for a text version.
- **Interrupted write** — if a progress lock remains, check the process id in the paper's `.progress.lock`. Only remove a stale lock once you know no writer is active. Validate before resuming. Never hand-edit progress to resolve a duplicate result.

## Privacy

Keep personal material in `learner/` and `papers/`. Git ignores everything there except [the learner README](learner/README.md), [the blank template](learner/profile.template.md) and [the papers README](papers/README.md). Put your answers in `learner/profile.md`. Keep a separate private backup of your work.

Git ignore rules [apply to untracked files](https://git-scm.com/docs/gitignore). They cannot remove previously committed data or control what your AI client sends to its provider. Check the files you share with the client, especially transcripts, unpublished research and other people's data.

## Maintenance

The [teaching method](tutor/method.md), [research notes](tutor/research.md), [voice](tutor/professor.md), [workflows](tutor/workflows/) and [reader instructions](tutor/readers/) are shared. Keep client-specific files thin. The [paper formats](tutor/formats.md) and [learner formats](tutor/learner-files.md) describe the state. Existing progress defaults to ready and older lessons retain their history.

Run these checks from a terminal. Tests use temporary synthetic papers and mock AnkiConnect.

```powershell
python -m unittest discover -s tests -v
python tools/progress.py validate my-paper
python tools/progress.py status my-paper --json
```

Future work includes a local viewer and cross-paper concept reuse. For now each paper has separate progress and context.

## Contributing and license

For project questions, bug reports and suggestions, [open a GitHub issue](https://github.com/ArthurgLeonida/ai-the-professor/issues/new). Issues are public. Omit private study material and personal information.

Improvements to the teaching method, workflows, tools and documentation are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup and privacy checks.

This project's code, instructions and documentation are available under the [MIT License](LICENSE). Keep the copyright and license notice with copies or substantial portions. Papers and learner materials belong to their respective rights holders. External tools have their own terms, including the optional [PyMuPDF dependency](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright).
