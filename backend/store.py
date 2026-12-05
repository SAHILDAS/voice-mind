"""SQLite-backed audio, job and result persistence."""
import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

ROOT = Path(os.environ.get("VOICEMIND_DATA", "data")).resolve()


@contextmanager
def database():
    with closing(sqlite3.connect(ROOT / "voicemind.sqlite3", timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        yield db


def initialize():
    ROOT.mkdir(parents=True, exist_ok=True)
    with database() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS audio (
          id TEXT PRIMARY KEY, parent_id TEXT REFERENCES audio(id) ON DELETE CASCADE,
          title TEXT NOT NULL, metadata TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS jobs (
          id TEXT PRIMARY KEY, audio_id TEXT REFERENCES audio(id) ON DELETE CASCADE,
          operation TEXT NOT NULL, status TEXT NOT NULL, result TEXT, error TEXT,
          created TEXT NOT NULL, elapsed_ms INTEGER
        );
        CREATE INDEX IF NOT EXISTS jobs_created ON jobs(created);
        UPDATE jobs SET status='failed', error='The server restarted during processing.'
          WHERE status IN ('queued', 'running');
        """)


def unpack(row):
    if row is None:
        return None
    result = dict(row)
    for key in ("metadata", "result"):
        if result.get(key):
            result[key] = json.loads(result[key])
    return result
