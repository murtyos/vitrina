import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    created_at INTEGER NOT NULL,
    extra_packs INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    source_url TEXT,
    result_url TEXT,
    error TEXT,
    created_at INTEGER NOT NULL
);
"""


class DB:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def touch_user(self, user_id: int, username: str | None, first_name: str | None) -> None:
        self.conn.execute(
            "INSERT INTO users (id, username, first_name, created_at) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET username = excluded.username, first_name = excluded.first_name",
            (user_id, username, first_name, int(time.time())),
        )
        self.conn.commit()

    def count_jobs(self, user_id: int, kind: str) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE user_id = ? AND kind = ? AND status = 'done'", (user_id, kind)
        ).fetchone()
        return row[0]

    def extra_packs(self, user_id: int) -> int:
        row = self.conn.execute("SELECT extra_packs FROM users WHERE id = ?", (user_id,)).fetchone()
        return row[0] if row else 0

    def add_packs(self, user_id: int, n: int) -> None:
        self.conn.execute("UPDATE users SET extra_packs = extra_packs + ? WHERE id = ?", (n, user_id))
        self.conn.commit()

    def start_job(self, user_id: int, kind: str, source_url: str | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO jobs (user_id, kind, status, source_url, created_at) VALUES (?, ?, 'running', ?, ?)",
            (user_id, kind, source_url, int(time.time())),
        )
        self.conn.commit()
        return cur.lastrowid

    def finish_job(self, job_id: int, result_url: str | None = None, error: str | None = None) -> None:
        self.conn.execute(
            "UPDATE jobs SET status = ?, result_url = ?, error = ? WHERE id = ?",
            ("failed" if error else "done", result_url, error, job_id),
        )
        self.conn.commit()

    def job(self, job_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()

    def stats(self) -> dict[str, int]:
        q = lambda sql: self.conn.execute(sql).fetchone()[0]  # noqa: E731
        return {
            "users": q("SELECT COUNT(*) FROM users"),
            "users_24h": q(f"SELECT COUNT(*) FROM users WHERE created_at > {int(time.time()) - 86400}"),
            "packs": q("SELECT COUNT(*) FROM jobs WHERE kind = 'pack' AND status = 'done'"),
            "videos": q("SELECT COUNT(*) FROM jobs WHERE kind = 'video' AND status = 'done'"),
            "failed": q("SELECT COUNT(*) FROM jobs WHERE status = 'failed'"),
            "active_users": q("SELECT COUNT(DISTINCT user_id) FROM jobs WHERE status = 'done'"),
        }
