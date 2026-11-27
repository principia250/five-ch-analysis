from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from five_ch_analysis.config import DB_PATH

JST = ZoneInfo("Asia/Tokyo")

SCHEMA = """
CREATE TABLE IF NOT EXISTS threads (
    thread_id TEXT PRIMARY KEY,
    title TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS posts (
    thread_id TEXT NOT NULL,
    res_no INTEGER NOT NULL,
    posted_at TEXT NOT NULL,
    posted_date TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY (thread_id, res_no)
);

CREATE TABLE IF NOT EXISTS scrape_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    days INTEGER NOT NULL,
    period_start TEXT NOT NULL,
    period_end TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scrape_run_daily (
    run_id INTEGER NOT NULL REFERENCES scrape_runs(run_id),
    posted_date TEXT NOT NULL,
    thread_count INTEGER NOT NULL,
    post_count INTEGER NOT NULL,
    PRIMARY KEY (run_id, posted_date)
);

CREATE TABLE IF NOT EXISTS analysis_config (
    config_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    sudachi_mode TEXT NOT NULL,
    dict_revision TEXT NOT NULL,
    normalize_revision TEXT NOT NULL,
    stop_revision TEXT NOT NULL DEFAULT 'empty',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS words (
    word_id INTEGER PRIMARY KEY AUTOINCREMENT,
    term TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS daily_word_counts (
    word_id INTEGER NOT NULL REFERENCES words(word_id),
    posted_date TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (word_id, posted_date)
);
"""


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _migrate_schema(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(analysis_config)")}
    if cols and "stop_revision" not in cols:
        conn.execute(
            "ALTER TABLE analysis_config ADD COLUMN stop_revision TEXT NOT NULL DEFAULT 'empty'"
        )


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    _migrate_schema(conn)
    conn.commit()


@dataclass
class RunContext:
    run_id: int
    period_start: str
    period_end: str


def start_scrape_run(conn: sqlite3.Connection, days: int, period_start: str, period_end: str) -> RunContext:
    started_at = datetime.now(JST).isoformat()
    cur = conn.execute(
        """
        INSERT INTO scrape_runs (started_at, days, period_start, period_end)
        VALUES (?, ?, ?, ?)
        """,
        (started_at, days, period_start, period_end),
    )
    conn.commit()
    return RunContext(run_id=cur.lastrowid, period_start=period_start, period_end=period_end)


def upsert_thread(conn: sqlite3.Connection, thread_id: str, title: str) -> None:
    conn.execute(
        """
        INSERT INTO threads (thread_id, title) VALUES (?, ?)
        ON CONFLICT(thread_id) DO UPDATE SET title = excluded.title
        """,
        (thread_id, title),
    )


def upsert_post(
    conn: sqlite3.Connection,
    thread_id: str,
    res_no: int,
    posted_at: str,
    posted_date: str,
    body: str,
) -> None:
    conn.execute(
        """
        INSERT INTO posts (thread_id, res_no, posted_at, posted_date, body)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(thread_id, res_no) DO UPDATE SET
            posted_at = excluded.posted_at,
            posted_date = excluded.posted_date,
            body = excluded.body
        """,
        (thread_id, res_no, posted_at, posted_date, body),
    )


def finish_scrape_run_daily(conn: sqlite3.Connection, run_id: int, run_date_stats: dict[str, dict[str, int]]) -> None:
    for posted_date, stats in sorted(run_date_stats.items()):
        conn.execute(
            """
            INSERT INTO scrape_run_daily (run_id, posted_date, thread_count, post_count)
            VALUES (?, ?, ?, ?)
            """,
            (run_id, posted_date, stats["thread_count"], stats["post_count"]),
        )
    conn.commit()


def clear_word_aggregates(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM daily_word_counts")
    conn.execute("DELETE FROM words")
    conn.commit()


def ensure_analysis_config(
    conn: sqlite3.Connection,
    sudachi_mode: str,
    dict_revision: str,
    normalize_revision: str,
    stop_revision: str,
) -> int:
    created_at = datetime.now(JST).isoformat()
    cur = conn.execute(
        """
        INSERT INTO analysis_config (
            created_at, sudachi_mode, dict_revision, normalize_revision, stop_revision, notes
        )
        VALUES (?, ?, ?, ?, ?, '')
        """,
        (created_at, sudachi_mode, dict_revision, normalize_revision, stop_revision),
    )
    conn.commit()
    return cur.lastrowid


def get_or_create_word_id(conn: sqlite3.Connection, term: str) -> int:
    conn.execute("INSERT OR IGNORE INTO words (term) VALUES (?)", (term,))
    row = conn.execute("SELECT word_id FROM words WHERE term = ?", (term,)).fetchone()
    assert row is not None
    return int(row["word_id"])


def upsert_daily_word_count(conn: sqlite3.Connection, word_id: int, posted_date: str, delta: int) -> None:
    conn.execute(
        """
        INSERT INTO daily_word_counts (word_id, posted_date, count)
        VALUES (?, ?, ?)
        ON CONFLICT(word_id, posted_date) DO UPDATE SET count = count + excluded.count
        """,
        (word_id, posted_date, delta),
    )