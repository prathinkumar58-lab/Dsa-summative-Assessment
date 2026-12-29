"""SQLite persistence layer for CampusFind.

Important: SQLite is ONLY used for durable storage across server restarts.
All core DSA operations (active record traversal, searching, sorting,
category matching, FIFO claims, LIFO undo) execute in our custom from-scratch
DSA modules in the `dsa/` package.
"""

from __future__ import annotations

from contextlib import contextmanager
import json
import os
import sqlite3
from typing import Any, Dict, Iterator, List, Optional


class Database:
    """Thin SQLite wrapper storing items, claims, and undo stack snapshots."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        parent = os.path.dirname(os.path.abspath(db_path))
        if parent and not os.path.exists(parent):
            os.makedirs(parent, exist_ok=True)
        self.init_schema()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY,
                    item_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL,
                    date TEXT NOT NULL,
                    report_type TEXT NOT NULL CHECK(report_type IN ('lost', 'found')),
                    status TEXT NOT NULL DEFAULT 'active',
                    reporter_alias TEXT NOT NULL DEFAULT 'Campus User',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS claims (
                    claim_id TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    claimant_alias TEXT NOT NULL,
                    proof_note TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending', 'approved', 'rejected')),
                    reviewer_note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS deleted_stack (
                    stack_seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    deleted_at TEXT NOT NULL
                );
                """
            )
            conn.commit()

    def count_items(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM items").fetchone()
            return int(row["cnt"]) if row else 0

    def fetch_all_items(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM items ORDER BY rowid ASC").fetchall()
            return [dict(r) for r in rows]

    def insert_item(self, record: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO items
                    (id, item_name, category, description, location, date,
                     report_type, status, reporter_alias, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["item_name"],
                    record["category"],
                    record.get("description", ""),
                    record["location"],
                    record["date"],
                    record["report_type"],
                    record.get("status", "active"),
                    record.get("reporter_alias", "Campus User"),
                    record["created_at"],
                ),
            )
            conn.commit()

    def update_item(self, item_id: str, record: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE items
                SET item_name = ?, category = ?, description = ?, location = ?,
                    date = ?, report_type = ?, status = ?, reporter_alias = ?
                WHERE id = ?
                """,
                (
                    record["item_name"],
                    record["category"],
                    record.get("description", ""),
                    record["location"],
                    record["date"],
                    record["report_type"],
                    record["status"],
                    record.get("reporter_alias", "Campus User"),
                    item_id,
                ),
            )
            conn.commit()

    def delete_item(self, item_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
            conn.commit()

    # --- Claims persistence ---
    def fetch_pending_claims(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM claims WHERE status = 'pending' ORDER BY rowid ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def fetch_processed_claims(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM claims WHERE status != 'pending' ORDER BY reviewed_at DESC, rowid DESC"
            ).fetchall()
            return [dict(r) for r in rows]

    def fetch_all_claims(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM claims ORDER BY rowid ASC").fetchall()
            return [dict(r) for r in rows]

    def insert_claim(self, claim: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO claims
                    (claim_id, item_id, item_name, claimant_alias, proof_note,
                     status, reviewer_note, created_at, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    claim["claim_id"],
                    claim["item_id"],
                    claim["item_name"],
                    claim["claimant_alias"],
                    claim["proof_note"],
                    claim["status"],
                    claim.get("reviewer_note", ""),
                    claim["created_at"],
                    claim.get("reviewed_at"),
                ),
            )
            conn.commit()

    def update_claim_status(
        self, claim_id: str, status: str, reviewer_note: str, reviewed_at: str
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE claims
                SET status = ?, reviewer_note = ?, reviewed_at = ?
                WHERE claim_id = ?
                """,
                (status, reviewer_note, reviewed_at, claim_id),
            )
            conn.commit()

    # --- Undo Stack persistence ---
    def push_deleted_snapshot(self, record: Dict[str, Any], deleted_at: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO deleted_stack (item_id, snapshot_json, deleted_at) VALUES (?, ?, ?)",
                (record["id"], json.dumps(record), deleted_at),
            )
            conn.commit()

    def pop_deleted_snapshot(self) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT stack_seq, snapshot_json FROM deleted_stack ORDER BY stack_seq DESC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            conn.execute("DELETE FROM deleted_stack WHERE stack_seq = ?", (row["stack_seq"],))
            conn.commit()
            return json.loads(row["snapshot_json"])

    def fetch_deleted_stack_bottom_to_top(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT snapshot_json, deleted_at FROM deleted_stack ORDER BY stack_seq ASC"
            ).fetchall()
            items: List[Dict[str, Any]] = []
            for r in rows:
                data = json.loads(r["snapshot_json"])
                data["deleted_at"] = r["deleted_at"]
                items.append(data)
            return items

    def clear_all(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                DELETE FROM items;
                DELETE FROM claims;
                DELETE FROM deleted_stack;
                """
            )
            conn.commit()
