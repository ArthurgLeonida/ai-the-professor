"""Check the public file boundary without opening any learner files."""

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_STUDY_FILES = {"learner/README.md", "learner/profile.template.md", "papers/README.md"}


def git_paths(*args, paths=()):
    output = subprocess.run(
        ["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE,
        input=b"".join(path.encode("utf-8") + b"\0" for path in paths),
    ).stdout
    return {path.decode("utf-8", "surrogateescape") for path in output.split(b"\0") if path}


@unittest.skipUnless((ROOT / ".git").exists() and shutil.which("git"), "requires a Git checkout")
class PrivacyTests(unittest.TestCase):
    def test_study_and_local_files_are_ignored(self):
        private = {
            "learner/profile.md", "learner/background.md", "learner/sources/courses.txt",
            "papers/demo/source/paper.pdf", "papers/demo/progress.json",
            "papers/demo/lessons/overview.md", "papers/demo/backups/demo.zip",
            ".claude/settings.local.json", "CLAUDE.local.md", ".codex/auth.json",
            ".codex/config.toml", ".env", ".env.local", "export.apkg", "copy.pdf",
            "key.pem", "backup.zip",
        }
        public = PUBLIC_STUDY_FILES | {
            ".claude/settings.json", ".claude/skills/learn/SKILL.md",
            ".agents/skills/professor/SKILL.md", ".codex/agents/paper-reader.toml",
            ".codex/agents/background-reader.toml",
        }
        ignored = git_paths("check-ignore", "--no-index", "-z", "--stdin", paths=private | public)
        self.assertEqual(ignored, private)

    def test_index_excludes_personal_files(self):
        # Check the index even if someone bypasses the ignore rules with git add -f.
        # Avoid printing private paths in CI logs or depending on user-level excludes.
        tracked = git_paths("ls-files", "--cached", "-z")
        extra = {p for p in tracked if p.lower().startswith(("papers/", "learner/"))}
        if extra - PUBLIC_STUDY_FILES:
            self.fail("Private study files are tracked. Review git ls-files -- learner/ papers/ locally.")
        if git_paths("ls-files", "--cached", "--ignored", "--exclude-from=.gitignore", "-z"):
            self.fail("Tracked files match .gitignore. Review git ls-files -ci --exclude-from=.gitignore locally.")
