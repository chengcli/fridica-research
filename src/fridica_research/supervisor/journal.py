"""Private, crash-safe project checkpoint and bounded external action intents."""
from __future__ import annotations

import fcntl
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path


def fresh(scope):
    return {"scope": scope, "round": 0, "cursor": "", "items": {}, "actions": {}, "board": {},
            "editor": None, "notes": [], "last_wake": None}


class Journal:
    def __init__(self, project, db=None):
        self.db = db
        self.state = fresh(project.scope)
        if db is not None:
            row = db.execute("SELECT body FROM checkpoint WHERE id=1").fetchone()
            if row:
                self.state = json.loads(row[0])
                if self.state["scope"] != project.scope:
                    raise ValueError("Sprint identity, team or destinations changed. Use a new study ID.")

    def save(self):
        if self.db is None:
            return
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO checkpoint VALUES (1,?)", (json.dumps(self.state),))


def _private(folder: Path):
    if folder.is_symlink() or not folder.is_dir() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise ValueError(f"Private state directory must be owned by you and mode 0700: {folder}")


@contextmanager
def journal(project, write=False):
    """Hold one per-sprint writer lease through observation, durable intent and dispatch."""
    directory = project.state_dir
    path = directory / "state.sqlite3"
    if write:
        directory.mkdir(mode=0o700, exist_ok=True)
    if directory.exists():
        _private(directory)
    if path.is_symlink():
        raise ValueError("Refusing symlink for sprint state")
    if not write and not path.exists():
        yield Journal(project)
        return
    lock = None
    db = None
    try:
        if write:
            lock = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("Another sprint operation is running") from exc
            db = sqlite3.connect(path)
            path.chmod(0o600)
            db.execute("CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY, body TEXT NOT NULL)")
        else:
            db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        j = Journal(project, db)
        if not write:
            j.db = None
        yield j
        j.save()
    finally:
        if db is not None:
            db.close()
        if lock is not None:
            os.close(lock)
