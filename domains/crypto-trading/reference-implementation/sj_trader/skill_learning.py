"""Persistent local learning progress for the read-only SJ Trader skill library.

Learner progress is separate from skill maturity: reading a draft skill never
promotes it to reviewed/validated/stable and never grants trading authority.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from datetime import datetime, timezone


class SkillLearningError(ValueError):
    pass


class SkillLearningStore:
    def __init__(self, database: str | Path):
        self.database = str(database)
        self._connection = sqlite3.connect(self.database)
        self._connection.execute("PRAGMA foreign_keys=ON")
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS skill_learning (
                skill_name TEXT PRIMARY KEY,
                state TEXT NOT NULL CHECK(state IN ('not_started','in_progress','studied')),
                last_opened_at TEXT,
                studied_at TEXT,
                notes TEXT NOT NULL DEFAULT ''
            )
        """)
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()

    def touch(self, skill_name: str) -> None:
        self._validate_name(skill_name)
        now = datetime.now(timezone.utc).isoformat()
        self._connection.execute("""
            INSERT INTO skill_learning(skill_name,state,last_opened_at)
            VALUES(?, 'in_progress', ?)
            ON CONFLICT(skill_name) DO UPDATE SET
                last_opened_at=excluded.last_opened_at,
                state=CASE WHEN skill_learning.state='studied'
                           THEN 'studied' ELSE 'in_progress' END
        """, (skill_name, now))
        self._connection.commit()

    def mark_studied(self, skill_name: str) -> None:
        self._validate_name(skill_name)
        now = datetime.now(timezone.utc).isoformat()
        self._connection.execute("""
            INSERT INTO skill_learning(skill_name,state,last_opened_at,studied_at)
            VALUES(?, 'studied', ?, ?)
            ON CONFLICT(skill_name) DO UPDATE SET
                state='studied', last_opened_at=excluded.last_opened_at,
                studied_at=excluded.studied_at
        """, (skill_name, now, now))
        self._connection.commit()

    def state(self, skill_name: str) -> str:
        self._validate_name(skill_name)
        row = self._connection.execute(
            "SELECT state FROM skill_learning WHERE skill_name=?", (skill_name,)
        ).fetchone()
        return row[0] if row else "not_started"

    def summary(self) -> dict[str, int]:
        rows = self._connection.execute(
            "SELECT state, COUNT(*) FROM skill_learning GROUP BY state"
        ).fetchall()
        counts = {"not_started": 0, "in_progress": 0, "studied": 0}
        counts.update({state: count for state, count in rows})
        return counts

    @staticmethod
    def _validate_name(name: str) -> None:
        if not isinstance(name, str) or not name or len(name) > 120:
            raise SkillLearningError("skill_name must be a non-empty string")

