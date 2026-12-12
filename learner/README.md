# Learner

What the professor knows about you. Everything here except this file and the template is ignored by git.

| Path | What it holds |
|---|---|
| `profile.md` | Short summary of your background, goals and preferences. Loaded in every lesson. |
| `background.md` | Detailed record of your courses and projects. Read only when a paper is set up. |
| `sources/` | Your own files: course lists, transcripts, a CV. Put PDFs here before running `professor profile`. |
| `sources/local-projects.md` | A list of project folders on this machine that are not on GitHub. They are read where they are and never changed. |
| `profile.template.md` | The blank profile. |

Run `professor profile <github-username> <portfolio-url>` to build or refresh the profile. Both arguments are optional. To add a local project folder, pass its path to `professor profile` or add a row to `sources/local-projects.md`.
