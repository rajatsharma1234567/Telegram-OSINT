"""Small SQLite persistence layer. Only tasks and keyword-match metadata are stored."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from collections.abc import Iterator


def _connect(database_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    return connection


@contextmanager
def _database(database_path: Path) -> Iterator[sqlite3.Connection]:
    connection = _connect(database_path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(database_path: Path) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with _database(database_path) as db:
        db.execute("PRAGMA journal_mode = WAL")
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                chat_id INTEGER NOT NULL UNIQUE,
                keywords_json TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY,
                task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
                chat_id INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alert_keywords (
                alert_id INTEGER NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
                keyword TEXT NOT NULL,
                PRIMARY KEY (alert_id, keyword)
            );
            CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON alerts(created_at);
            CREATE INDEX IF NOT EXISTS idx_alerts_task_id ON alerts(task_id);
            """
        )


def save_task(database_path: Path, chat_id: int, keywords: list[str], operator_id: int) -> int:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _database(database_path) as db:
        db.execute(
            """INSERT INTO tasks(chat_id, keywords_json, created_by, created_at, enabled)
               VALUES (?, ?, ?, ?, 1)
               ON CONFLICT(chat_id) DO UPDATE SET
                 keywords_json=excluded.keywords_json,
                 created_by=excluded.created_by,
                 created_at=excluded.created_at,
                 enabled=1""",
            (chat_id, json.dumps(keywords, ensure_ascii=False), operator_id, now),
        )
        row = db.execute("SELECT id FROM tasks WHERE chat_id = ?", (chat_id,)).fetchone()
        return int(row["id"])


def list_tasks(database_path: Path) -> list[dict[str, Any]]:
    with _database(database_path) as db:
        rows = db.execute(
            "SELECT id, chat_id, keywords_json, created_at, enabled FROM tasks ORDER BY id"
        ).fetchall()
    return [
        {
            "id": int(row["id"]),
            "chat_id": int(row["chat_id"]),
            "keywords": json.loads(row["keywords_json"]),
            "created_at": row["created_at"],
            "enabled": bool(row["enabled"]),
        }
        for row in rows
    ]


def tasks_for_chat(database_path: Path, chat_id: int) -> list[dict[str, Any]]:
    with _database(database_path) as db:
        rows = db.execute(
            "SELECT id, keywords_json FROM tasks WHERE chat_id = ? AND enabled = 1", (chat_id,)
        ).fetchall()
    return [
        {"id": int(row["id"]), "keywords": json.loads(row["keywords_json"])}
        for row in rows
    ]


def delete_task(database_path: Path, task_id: int) -> bool:
    with _database(database_path) as db:
        cursor = db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0


def set_task_enabled(database_path: Path, task_id: int, enabled: bool) -> bool:
    with _database(database_path) as db:
        cursor = db.execute(
            "UPDATE tasks SET enabled = ? WHERE id = ?", (int(enabled), task_id)
        )
        return cursor.rowcount > 0


def record_alert(
    database_path: Path, task_id: int, chat_id: int, keywords: list[str], retention_days: int
) -> None:
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=retention_days)).isoformat(timespec="seconds")
    with _database(database_path) as db:
        cursor = db.execute(
            "INSERT INTO alerts(task_id, chat_id, created_at) VALUES (?, ?, ?)",
            (task_id, chat_id, now.isoformat(timespec="seconds")),
        )
        db.executemany(
            "INSERT INTO alert_keywords(alert_id, keyword) VALUES (?, ?)",
            [(cursor.lastrowid, keyword) for keyword in keywords],
        )
        db.execute("DELETE FROM alerts WHERE created_at < ?", (cutoff,))


def purge_expired(database_path: Path, retention_days: int) -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat(timespec="seconds")
    with _database(database_path) as db:
        cursor = db.execute("DELETE FROM alerts WHERE created_at < ?", (cutoff,))
        return cursor.rowcount


def report_summary(database_path: Path, retention_days: int) -> list[dict[str, Any]]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat(timespec="seconds")
    with _database(database_path) as db:
        rows = db.execute(
            """SELECT a.chat_id, k.keyword, COUNT(*) AS matches, MAX(a.created_at) AS latest
               FROM alerts AS a
               JOIN alert_keywords AS k ON k.alert_id = a.id
               WHERE a.created_at >= ?
               GROUP BY a.chat_id, k.keyword
               ORDER BY a.chat_id, matches DESC, k.keyword""",
            (cutoff,),
        ).fetchall()
    return [dict(row) for row in rows]


def database_status(database_path: Path, retention_days: int) -> dict[str, int | str]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=retention_days)).isoformat(timespec="seconds")
    with _database(database_path) as db:
        integrity = str(db.execute("PRAGMA quick_check").fetchone()[0])
        tasks = db.execute(
            "SELECT COUNT(*) AS total, SUM(enabled) AS active FROM tasks"
        ).fetchone()
        groups = db.execute(
            "SELECT COUNT(DISTINCT chat_id) FROM tasks WHERE enabled = 1"
        ).fetchone()[0]
        alerts = db.execute(
            "SELECT COUNT(*) FROM alerts WHERE created_at >= ?", (cutoff,)
        ).fetchone()[0]
    active = int(tasks["active"] or 0)
    total = int(tasks["total"])
    return {
        "database": integrity,
        "active_rules": active,
        "paused_rules": total - active,
        "monitored_groups": int(groups),
        "retained_alerts": int(alerts),
    }
