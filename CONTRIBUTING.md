# Contributing to AI the Professor

You can help by reporting a confusing lesson, improving a workflow, fixing the tools or testing the same task in both clients. Use a fictional paper and invented learner data in examples, tests and screenshots.

## Working on a change

1. Fork the repository, clone your fork and create a branch with `git switch -c my-change`. Run commands from the repository root with Git and Python 3.9 or newer.
2. Read [AGENTS.md](AGENTS.md). Put shared behavior in [tutor/workflows/](tutor/workflows/) and keep client adapters small. Explain teaching changes in [tutor/research.md](tutor/research.md). Preserve existing study files when changing a format.
3. Add a test for a behavior change. Use temporary papers and mock AnkiConnect. The core suite needs only the Python standard library and Git. The PDF fallback test runs when PyMuPDF is installed.
4. Stage the specific files you intend to share. Before committing, run the checks below and read the staged diff locally.

```sh
python -m unittest discover -s tests -v
git status --short
git diff --cached --check
git diff --cached
```

Open a pull request describing the problem, your change and what you tested. If you tried a workflow in Claude Code or Codex, include which client you used. For a bug report, include the OS, Python version, steps to reproduce, expected result and actual result.

## Protect your study data

- Keep papers, profiles, transcripts, checkpoints, Anki data and backups out of commits, reports and screenshots. Check the three public documentation and template files in `learner/` and `papers/` for personal edits.
- The privacy tests check paths and Git ignore rules. Read the diff for personal information and secrets inside shared files. A check on GitHub runs after a push, so run it locally first.
- To unstage a new private file while keeping it on disk, use `git restore --staged -- "path/to/file"`. If a credential was published, revoke or rotate it promptly. Removing a file from the latest commit leaves earlier copies in history. See [GitHub's guide to removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository).
- A commit records an email address. To keep your inbox address private, choose your [GitHub-provided noreply address](https://docs.github.com/en/account-and-profile/how-tos/email-preferences/setting-your-commit-email-address) before committing.

## License

Submit work you have permission to share under the project's [MIT License](LICENSE). Keep third-party papers, course materials and proprietary examples out of the repository.
