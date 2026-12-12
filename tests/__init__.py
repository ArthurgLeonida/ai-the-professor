"""Disposable synthetic papers with permissions inherited from the workspace."""

import shutil
import uuid
from pathlib import Path


def paper_root(test):
    # On managed Windows, tempfile's private ACL can exclude the sandbox token.
    base = Path(__file__).resolve().parent
    root = base / (".test-papers-" + uuid.uuid4().hex)
    root.mkdir()

    def cleanup():
        if root.resolve().parent != base or root.is_symlink():
            raise RuntimeError(f"unexpected test path: {root}")
        shutil.rmtree(root)

    test.addCleanup(cleanup)
    return root
