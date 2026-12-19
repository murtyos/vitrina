import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    created_at INTEGER NOT NULL,
    extra_packs INTEGER NOT NULL DEFAULT 0,
    extra_videos INTEGER NOT NULL DEFAULT 0,
    pending_product TEXT,
    source TEXT,
    lang TEXT
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product TEXT NOT NULL,
    amount INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at INTEGER NOT NULL,
    decided_at INTEGER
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
        self._add_columns(
            "users",
            extra_videos="INTEGER NOT NULL DEFAULT 0",
            pending_product="TEXT",
            source="TEXT",
            lang="TEXT",
            channel_id="INTEGER",
        )
        self._add_columns("jobs", post_media="TEXT", post_text="TEXT")
        self._add_columns("payments", currency="TEXT NOT NULL DEFAULT 'UZS'", charge_id="TEXT")
        self.conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS payments_charge ON payments(charge_id)")
        self.conn.commit()

    def _add_columns(self, table: str, **columns: str) -> None:
        existing = {r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")}
        for col, ddl in columns.items():
            if col not in existing:
                self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")

    def touch_user(
        self, user_id: int, username: str | None, first_name: str | None, source: str | None = None
    ) -> None:
        self.conn.execute(
            "INSERT INTO users (id, username, first_name, created_at, source) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET username = excluded.username, first_name = excluded.first_name",
            (user_id, username, first_name, int(time.time()), source),
        )
        self.conn.commit()

    def lang(self, user_id: int) -> str | None:
        row = self.conn.execute("SELECT lang FROM users WHERE id = ?", (user_id,)).fetchone()
        return row[0] if row else None

    def set_lang(self, user_id: int, lang: str) -> None:
        self.conn.execute("UPDATE users SET lang = ? WHERE id = ?", (lang, user_id))
        self.conn.commit()

    def reset(self, user_id: int) -> None:
        self.conn.execute(
            "UPDATE users SET lang = NULL, pending_product = NULL, channel_id = NULL WHERE id = ?", (user_id,)
        )
        self.conn.commit()

    def channel(self, user_id: int) -> int | None:
        row = self.conn.execute("SELECT channel_id FROM users WHERE id = ?", (user_id,)).fetchone()
        return row[0] if row else None

    def set_channel(self, user_id: int, channel_id: int) -> None:
        self.conn.execute("UPDATE users SET channel_id = ? WHERE id = ?", (channel_id, user_id))
        self.conn.commit()

    def save_post(self, job_id: int, media: list[str], text: str) -> None:
        self.conn.execute(
            "UPDATE jobs SET post_media = ?, post_text = ? WHERE id = ?", (json.dumps(media), text, job_id)
        )
        self.conn.commit()

    def count_jobs(self, user_id: int, kind: str) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE user_id = ? AND kind = ? AND status = 'done'", (user_id, kind)
        ).fetchone()
        return row[0]

    def credits(self, user_id: int) -> tuple[int, int]:
        row = self.conn.execute("SELECT extra_packs, extra_videos FROM users WHERE id = ?", (user_id,)).fetchone()
        return (row[0], row[1]) if row else (0, 0)

    def add_credits(self, user_id: int, packs: int = 0, videos: int = 0) -> None:
        self.conn.execute(
            "UPDATE users SET extra_packs = extra_packs + ?, extra_videos = extra_videos + ? WHERE id = ?",
            (packs, videos, user_id),
        )
        self.conn.commit()

    def set_pending(self, user_id: int, product: str | None) -> None:
        self.conn.execute("UPDATE users SET pending_product = ? WHERE id = ?", (product, user_id))
        self.conn.commit()

    def pending(self, user_id: int) -> str | None:
        row = self.conn.execute("SELECT pending_product FROM users WHERE id = ?", (user_id,)).fetchone()
        return row[0] if row else None

    def add_payment(self, user_id: int, product: str, amount: int) -> int:
        cur = self.conn.execute(
            "INSERT INTO payments (user_id, product, amount, created_at) VALUES (?, ?, ?, ?)",
            (user_id, product, amount, int(time.time())),
        )
        self.conn.commit()
        return cur.lastrowid

    def decide_payment(self, payment_id: int, approve: bool) -> sqlite3.Row | None:
        """Mark a pending payment; returns it only if this call changed it (no double crediting)."""
        cur = self.conn.execute(
            "UPDATE payments SET status = ?, decided_at = ? WHERE id = ? AND status = 'pending'",
            ("confirmed" if approve else "rejected", int(time.time()), payment_id),
        )
        self.conn.commit()
        if cur.rowcount == 0:
            return None
        return self.conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()

    def add_star_payment(self, user_id: int, product: str, stars: int, charge_id: str) -> int | None:
        """Record a paid Stars invoice; returns None if this charge was already recorded."""
        now = int(time.time())
        try:
            cur = self.conn.execute(
                "INSERT INTO payments (user_id, product, amount, status, created_at, decided_at, currency, charge_id) "
                "VALUES (?, ?, ?, 'confirmed', ?, ?, 'XTR', ?)",
                (user_id, product, stars, now, now, charge_id),
            )
        except sqlite3.IntegrityError:
            return None
        self.conn.commit()
        return cur.lastrowid

    def refund(self, payment_id: int) -> sqlite3.Row | None:
        """Mark a confirmed Stars payment refunded; returns it only if this call changed it."""
        cur = self.conn.execute(
            "UPDATE payments SET status = 'refunded' WHERE id = ? AND status = 'confirmed' AND currency = 'XTR'",
            (payment_id,),
        )
        self.conn.commit()
        if cur.rowcount == 0:
            return None
        return self.conn.execute("SELECT * FROM payments WHERE id = ?", (payment_id,)).fetchone()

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
            "paid": q("SELECT COUNT(*) FROM payments WHERE status = 'confirmed'"),
            "payers": q("SELECT COUNT(DISTINCT user_id) FROM payments WHERE status = 'confirmed'"),
            "revenue": q(
                "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status = 'confirmed' AND currency = 'UZS'"
            ),
            "stars": q("SELECT COALESCE(SUM(amount), 0) FROM payments WHERE status = 'confirmed' AND currency = 'XTR'"),
            "pending": q("SELECT COUNT(*) FROM payments WHERE status = 'pending'"),
            "from_site": q("SELECT COUNT(*) FROM users WHERE source = 'site'"),
        }
