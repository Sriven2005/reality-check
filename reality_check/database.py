from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = 1


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Small SQLite ledger with additive, non-destructive initialization."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        return conn

    @contextmanager
    def connection(self):
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            current = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if current > SCHEMA_VERSION:
                raise RuntimeError(f"Database schema {current} is newer than this app supports")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS decisions (
                    id TEXT PRIMARY KEY,
                    submission_key TEXT NOT NULL UNIQUE,
                    demo_key TEXT UNIQUE,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    decision_date TEXT NOT NULL,
                    reasoning TEXT NOT NULL,
                    assumptions TEXT NOT NULL,
                    expected_outcome TEXT NOT NULL,
                    expected_metric TEXT NOT NULL,
                    expected_value REAL NOT NULL,
                    expected_direction TEXT NOT NULL DEFAULT 'higher',
                    status TEXT NOT NULL DEFAULT 'monitoring',
                    memory_sync_status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS outcomes (
                    id TEXT PRIMARY KEY,
                    decision_id TEXT NOT NULL UNIQUE REFERENCES decisions(id) ON DELETE RESTRICT,
                    actual_outcome TEXT NOT NULL,
                    actual_metric TEXT NOT NULL,
                    actual_value REAL NOT NULL,
                    root_cause TEXT NOT NULL,
                    lessons_learned TEXT NOT NULL,
                    recorded_at TEXT NOT NULL,
                    memory_sync_status TEXT NOT NULL DEFAULT 'pending'
                );
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    decision_id TEXT REFERENCES decisions(id) ON DELETE SET NULL,
                    proposal_title TEXT NOT NULL,
                    analysis_text TEXT NOT NULL,
                    historical_evidence TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    analysis_mode TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memory_events (
                    id TEXT PRIMARY KEY,
                    decision_id TEXT REFERENCES decisions(id) ON DELETE CASCADE,
                    outcome_id TEXT REFERENCES outcomes(id) ON DELETE CASCADE,
                    event_type TEXT NOT NULL,
                    document_id TEXT NOT NULL UNIQUE,
                    content TEXT NOT NULL,
                    sync_status TEXT NOT NULL DEFAULT 'pending',
                    error_type TEXT,
                    created_at TEXT NOT NULL,
                    synced_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_decisions_date ON decisions(decision_date DESC);
                CREATE INDEX IF NOT EXISTS idx_memory_events_status ON memory_events(sync_status, created_at);
                """
            )
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def create_decision(self, data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        now = utc_now()
        try:
            with self.connection() as conn:
                conn.execute(
                    """INSERT INTO decisions
                    (id, submission_key, demo_key, title, description, category, decision_date,
                     reasoning, assumptions, expected_outcome, expected_metric, expected_value,
                     expected_direction, status, memory_sync_status, created_at, updated_at)
                    VALUES (:id, :submission_key, :demo_key, :title, :description, :category,
                     :decision_date, :reasoning, :assumptions, :expected_outcome, :expected_metric,
                     :expected_value, :expected_direction, 'monitoring', 'pending', :now, :now)""",
                    {**data, "assumptions": json.dumps(data["assumptions"], ensure_ascii=False), "now": now},
                )
            return self.get_decision(data["id"]), True
        except sqlite3.IntegrityError:
            existing = self.get_decision_by_key(data.get("submission_key"), data.get("demo_key"))
            if existing:
                return existing, False
            raise

    def get_decision_by_key(self, submission_key: str | None, demo_key: str | None = None) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM decisions WHERE submission_key = ? OR (? IS NOT NULL AND demo_key = ?)",
                (submission_key, demo_key, demo_key),
            ).fetchone()
        return self._decode_decision(row)

    def get_decision(self, decision_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
        return self._decode_decision(row)

    @staticmethod
    def _decode_decision(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if not row:
            return None
        value = dict(row)
        value["assumptions"] = json.loads(value["assumptions"])
        return value

    def list_decisions(self, search: str = "", category: str = "All", status: str = "All") -> list[dict[str, Any]]:
        query = """SELECT d.*, o.actual_outcome, o.actual_metric, o.actual_value,
                   o.root_cause, o.lessons_learned, o.recorded_at
                   FROM decisions d LEFT JOIN outcomes o ON o.decision_id=d.id WHERE 1=1"""
        params: list[Any] = []
        if search.strip():
            query += " AND (d.title LIKE ? OR d.description LIKE ? OR d.reasoning LIKE ? OR d.assumptions LIKE ?)"
            params.extend([f"%{search.strip()}%"] * 4)
        if category != "All":
            query += " AND d.category = ?"
            params.append(category)
        if status != "All":
            query += " AND d.status = ?"
            params.append(status)
        query += " ORDER BY d.decision_date DESC, d.created_at DESC"
        with self.connection() as conn:
            rows = conn.execute(query, params).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["assumptions"] = json.loads(item["assumptions"])
            result.append(item)
        return result

    def create_outcome(self, data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
        now = utc_now()
        try:
            with self.connection() as conn:
                conn.execute(
                    """INSERT INTO outcomes
                    (id, decision_id, actual_outcome, actual_metric, actual_value, root_cause,
                     lessons_learned, recorded_at, memory_sync_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')""",
                    (data["id"], data["decision_id"], data["actual_outcome"], data["actual_metric"],
                     data["actual_value"], data["root_cause"], data["lessons_learned"], now),
                )
                conn.execute(
                    "UPDATE decisions SET status='outcome_recorded', updated_at=? WHERE id=?",
                    (now, data["decision_id"]),
                )
            return self.get_outcome_for_decision(data["decision_id"]), True
        except sqlite3.IntegrityError:
            existing = self.get_outcome_for_decision(data["decision_id"])
            if existing:
                return existing, False
            raise

    def get_outcome_for_decision(self, decision_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute("SELECT * FROM outcomes WHERE decision_id=?", (decision_id,)).fetchone()
        return dict(row) if row else None

    def dashboard(self) -> dict[str, Any]:
        decisions = self.list_decisions()
        outcomes = [row for row in decisions if row["actual_value"] is not None]
        comparable = [
            row for row in outcomes
            if row["expected_metric"].strip().casefold() == row["actual_metric"].strip().casefold()
        ]
        failures = [
            row for row in comparable
            if (row["expected_direction"] == "higher" and row["actual_value"] < row["expected_value"])
            or (row["expected_direction"] == "lower" and row["actual_value"] > row["expected_value"])
        ]
        successes = [row for row in comparable if row not in failures]
        lessons = [row for row in outcomes if row.get("lessons_learned")]
        activity = []
        for row in decisions:
            activity.append({
                "timestamp": row["created_at"], "decision": row["title"],
                "event": "Decision recorded", "category": row["category"], "priority": 0,
            })
            if row["actual_value"] is not None:
                activity.append({
                    "timestamp": row["recorded_at"], "decision": row["title"],
                    "event": "Outcome recorded", "category": row["category"], "priority": 1,
                })
        activity.sort(key=lambda item: (item["timestamp"], item["priority"]), reverse=True)
        return {
            "total": len(decisions),
            "with_outcome": len(outcomes),
            "awaiting": len(decisions) - len(outcomes),
            "successes": len(successes),
            "failures": len(failures),
            "not_comparable": len(outcomes) - len(comparable),
            "recent": decisions[:6],
            "recent_activity": activity[:8],
            "successes_list": successes,
            "failures_list": failures,
            "lessons": lessons[-6:][::-1],
        }

    def save_analysis(
        self,
        *,
        decision_id: str | None,
        proposal_title: str,
        analysis_text: str,
        historical_evidence: list[str],
        risk_level: str,
        analysis_mode: str,
    ) -> str:
        import uuid
        analysis_id = str(uuid.uuid4())
        with self.connection() as conn:
            conn.execute(
                """INSERT INTO analyses
                (id, decision_id, proposal_title, analysis_text, historical_evidence, risk_level, analysis_mode, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (analysis_id, decision_id, proposal_title, analysis_text,
                 json.dumps(historical_evidence, ensure_ascii=False), risk_level, analysis_mode, utc_now()),
            )
        return analysis_id

    def add_memory_event(self, event: dict[str, Any]) -> None:
        with self.connection() as conn:
            conn.execute(
                """INSERT OR IGNORE INTO memory_events
                (id, decision_id, outcome_id, event_type, document_id, content, sync_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (event["id"], event.get("decision_id"), event.get("outcome_id"), event["event_type"],
                 event["document_id"], event["content"], utc_now()),
            )

    def set_memory_event_status(self, document_id: str, status: str, error_type: str | None = None) -> None:
        now = utc_now()
        with self.connection() as conn:
            event = conn.execute("SELECT decision_id, outcome_id FROM memory_events WHERE document_id=?", (document_id,)).fetchone()
            conn.execute(
                "UPDATE memory_events SET sync_status=?, error_type=?, synced_at=? WHERE document_id=?",
                (status, error_type, now if status == "synced" else None, document_id),
            )
            if event and event["decision_id"]:
                conn.execute("UPDATE decisions SET memory_sync_status=?, updated_at=? WHERE id=?", (status, now, event["decision_id"]))
            if event and event["outcome_id"]:
                conn.execute("UPDATE outcomes SET memory_sync_status=? WHERE id=?", (status, event["outcome_id"]))

    def pending_memory_events(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM memory_events WHERE sync_status != 'synced' ORDER BY created_at").fetchall()
        return [dict(row) for row in rows]

    def reset_demo_records(self) -> int:
        """Delete only synthetic demo ledger rows; Hindsight's persistent bank is untouched."""
        with self.connection() as conn:
            ids = [row[0] for row in conn.execute("SELECT id FROM decisions WHERE demo_key IS NOT NULL")]
            if not ids:
                return 0
            marks = ",".join("?" for _ in ids)
            conn.execute(f"DELETE FROM memory_events WHERE decision_id IN ({marks})", ids)
            conn.execute(f"DELETE FROM outcomes WHERE decision_id IN ({marks})", ids)
            conn.execute(f"DELETE FROM decisions WHERE id IN ({marks})", ids)
            return len(ids)

