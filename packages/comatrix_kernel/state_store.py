"""Durable SQLite WAL State Store for AuditLedger, HitlQueue & ProductionCutoverOrchestrator (Layer 1)."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
from typing import Any

from comatrix_contracts import canonical_json, sha256_canonical

from .governance import AuditEntry, AuditLedger


class DurableStateStore:
    """SQLite WAL persistence backing hash-chained audit logs, HITL halts & pod cutover stamps."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        if self.db_path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL;")
            self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS audit_entries (
                seq INTEGER PRIMARY KEY,
                timestamp_utc TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                payload_sha256 TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                entry_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS kv_state (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS cutover_pods (
                pod_id TEXT PRIMARY KEY,
                state_json TEXT NOT NULL
            );
            """
        )
        self._conn.commit()

    def ping_writable(self) -> bool:
        try:
            self._conn.execute(
                "INSERT OR REPLACE INTO kv_state (key, value_json) VALUES (?, ?)",
                ("_readyz_probe", json.dumps({"ts": datetime.now(timezone.utc).isoformat()})),
            )
            self._conn.commit()
            return True
        except sqlite3.Error:
            return False

    def load_audit_entries(self) -> list[AuditEntry]:
        cur = self._conn.execute(
            "SELECT seq, timestamp_utc, actor, action, payload_sha256, prev_hash, entry_hash "
            "FROM audit_entries ORDER BY seq ASC"
        )
        return [AuditEntry(*row) for row in cur.fetchall()]

    def insert_audit_entry(self, entry: AuditEntry) -> None:
        self._conn.execute(
            "INSERT INTO audit_entries (seq, timestamp_utc, actor, action, payload_sha256, prev_hash, entry_hash) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                entry.seq,
                entry.timestamp_utc,
                entry.actor,
                entry.action,
                entry.payload_sha256,
                entry.prev_hash,
                entry.entry_hash,
            ),
        )
        self._conn.commit()

    def save_pod(self, pod_id: str, state: dict[str, Any]) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO cutover_pods (pod_id, state_json) VALUES (?, ?)",
            (pod_id, json.dumps(state, sort_keys=True)),
        )
        self._conn.commit()

    def load_pods(self) -> dict[str, dict[str, Any]]:
        cur = self._conn.execute("SELECT pod_id, state_json FROM cutover_pods")
        return {r[0]: json.loads(r[1]) for r in cur.fetchall()}

    def save_kv(self, key: str, value: dict[str, Any]) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO kv_state (key, value_json) VALUES (?, ?)",
            (key, json.dumps(value, sort_keys=True)),
        )
        self._conn.commit()

    def load_kv(self, key: str) -> dict[str, Any] | None:
        cur = self._conn.execute("SELECT value_json FROM kv_state WHERE key = ?", (key,))
        row = cur.fetchone()
        return json.loads(row[0]) if row else None

    def backup_atomic(self, dest_path: str | Path) -> dict[str, Any]:
        """Create an atomic online SQLite backup with SHA-256 sidecar digest."""
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dst_conn = sqlite3.connect(str(dest))
        try:
            self._conn.backup(dst_conn)
        finally:
            dst_conn.close()
        digest = hashlib.sha256(dest.read_bytes()).hexdigest()
        sidecar = dest.with_suffix(dest.suffix + ".sha256")
        sidecar.write_text(f"{digest}  {dest.name}\n", encoding="utf-8")
        return {"backup_path": str(dest), "sha256": digest, "sidecar": str(sidecar)}

    def close(self) -> None:
        self._conn.close()


class PersistentAuditLedger(AuditLedger):
    """Drop-in AuditLedger backed by DurableStateStore so hash chains survive restarts."""

    def __init__(self, store: DurableStateStore, hmac_secret: str = "dev-comatrix-ledger-secret") -> None:
        super().__init__(hmac_secret=hmac_secret)
        self._store = store
        self._entries = self._store.load_audit_entries()

    def append(self, actor: str, action: str, payload: dict[str, Any]) -> AuditEntry:
        entry = super().append(actor, action, payload)
        self._store.insert_audit_entry(entry)
        return entry

    def export_signed(self) -> dict[str, Any]:
        records = [asdict(e) for e in self._entries]
        sig = hmac.new(
            self._hmac_secret.encode("utf-8"),
            canonical_json(records).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return {"count": len(records), "chain_valid": self.verify_chain(), "hmac_sha256": sig, "entries": records}
