"""Immutable SQLite WAL Experiment DAG Store (Layer 1)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from typing import Any


class ExperimentDAGStore:
    """Append-only SQLite WAL DAG recording every accepted and critic-rejected genome."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=False)
        if self._db_path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS experiment_nodes (
                genome_sha256 TEXT PRIMARY KEY,
                parent_sha256 TEXT,
                genome_id TEXT NOT NULL,
                workload TEXT NOT NULL,
                status TEXT NOT NULL,
                evidence_label TEXT NOT NULL,
                receipt_json TEXT NOT NULL,
                created_at_utc TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def record(
        self,
        *,
        genome_sha256: str,
        genome_id: str,
        workload: str,
        status: str,
        evidence_label: str,
        receipt: dict[str, Any],
        parent_sha256: str | None = None,
    ) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        self._conn.execute(
            """
            INSERT OR IGNORE INTO experiment_nodes (
                genome_sha256, parent_sha256, genome_id, workload,
                status, evidence_label, receipt_json, created_at_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                genome_sha256,
                parent_sha256,
                genome_id,
                workload,
                status,
                evidence_label,
                json.dumps(receipt, sort_keys=True),
                ts,
            ),
        )
        self._conn.commit()

    def list_nodes(self) -> list[dict[str, Any]]:
        cur = self._conn.execute(
            "SELECT genome_sha256, parent_sha256, genome_id, workload, status, evidence_label, receipt_json, created_at_utc "
            "FROM experiment_nodes ORDER BY rowid ASC"
        )
        rows = []
        for r in cur.fetchall():
            rows.append(
                {
                    "genome_sha256": r[0],
                    "parent_sha256": r[1],
                    "genome_id": r[2],
                    "workload": r[3],
                    "status": r[4],
                    "evidence_label": r[5],
                    "receipt": json.loads(r[6]),
                    "created_at_utc": r[7],
                }
            )
        return rows

    def close(self) -> None:
        self._conn.close()
