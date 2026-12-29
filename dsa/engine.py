"""Unified CampusFind DSA Engine synchronizing all custom structures & SQLite."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from data.database import Database
from data.seed_data import CATEGORIES, SEED_CLAIMS, SEED_ITEMS

from .hash_table import HashTable, normalize_key
from .linked_list import ItemLinkedList
from .matching import CategoryMatcher
from .queue import ClaimQueue
from .search import hash_lookup_by_id, hash_lookup_by_name, linear_search_items
from .sorting import compare_sorts
from .stack import UndoStack


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def mask_alias(alias: str) -> str:
    """Mask claimant alias for public display to protect privacy."""
    clean = str(alias or "User").strip()
    if len(clean) <= 3:
        return clean[0] + "**"
    return clean[:2] + "***" + clean[-1]


class CampusFindEngine:
    """Coordinates SQLite persistence with every from-scratch DSA structure."""

    def __init__(self, db_path: str, auto_seed: bool = True) -> None:
        self.db = Database(db_path)

        # Core from-scratch DSA structures
        self.items_list = ItemLinkedList()            # F1
        self.id_table = HashTable(capacity=31)        # F2 (exact ID lookup)
        self.name_table = HashTable(capacity=31)      # F2 (normalized name + duplicates)
        self.matcher = CategoryMatcher(capacity=11)   # F4 (found items by category)
        self.claim_queue = ClaimQueue()               # F5 (FIFO claim verification)
        self.undo_stack = UndoStack()                 # F6 (LIFO undo deleted records)

        if auto_seed and self.db.count_items() == 0:
            self.seed_defaults()
        else:
            self.rebuild_from_db()

    def seed_defaults(self) -> None:
        """Load 60 synthetic campus records and 5 FIFO pending claims."""
        self.db.clear_all()
        now = _now_str()
        for item in SEED_ITEMS:
            rec = dict(item)
            rec.setdefault("created_at", now)
            self.db.insert_item(rec)
        for claim in SEED_CLAIMS:
            self.db.insert_claim(dict(claim))
        self.rebuild_from_db()

    def rebuild_from_db(self) -> None:
        """Rebuild all in-memory DSA structures from SQLite."""
        self.items_list.clear()
        self.id_table.clear()
        self.name_table.clear()
        self.matcher.clear()
        self.claim_queue.clear()
        self.undo_stack.clear()

        for rec in self.db.fetch_all_items():
            self.items_list.append(rec)
            self.id_table.insert(rec["id"], rec)
            self.name_table.insert(rec["item_name"], rec)
            self.matcher.index_found_item(rec)

        for claim in self.db.fetch_pending_claims():
            self.claim_queue.enqueue(claim)

        for snapshot in self.db.fetch_deleted_stack_bottom_to_top():
            self.undo_stack.push(snapshot)

    def _generate_next_id(self, prefix: str, existing_ids: List[str], start: int) -> str:
        max_num = start - 1
        for raw in existing_ids:
            text = str(raw).upper()
            if text.startswith(prefix + "-"):
                suffix = text.split("-", 1)[1]
                if suffix.isdigit():
                    val = int(suffix)
                    if val > max_num:
                        max_num = val
        return f"{prefix}-{max_num + 1}"

    def _next_item_id(self) -> str:
        active_ids = [r["id"] for r in self.items_list.to_list()]
        deleted_ids = [r["id"] for r in self.undo_stack.to_list()]
        return self._generate_next_id("CF", active_ids + deleted_ids, start=1001)

    def _next_claim_id(self) -> str:
        all_ids = [c["claim_id"] for c in self.db.fetch_all_claims()]
        return self._generate_next_id("CLM", all_ids, start=2001)

    # --- Dashboard summary ---
    def get_dashboard_stats(self) -> Dict[str, Any]:
        records = self.items_list.to_list()
        lost_count = 0
        found_count = 0
        returned_count = 0
        active_found_count = 0
        for r in records:
            rtype = normalize_key(r.get("report_type"))
            status = normalize_key(r.get("status"))
            if status == "returned":
                returned_count += 1
            if rtype == "lost":
                lost_count += 1
            elif rtype == "found":
                found_count += 1
                if status == "active":
                    active_found_count += 1

        id_stats = self.id_table.get_stats()
        name_stats = self.name_table.get_stats()
        cat_stats = self.matcher.category_table.get_stats()

        return {
            "total_records": len(records),
            "lost_count": lost_count,
            "found_count": found_count,
            "active_found_count": active_found_count,
            "returned_count": returned_count,
            "pending_claims": self.claim_queue.size(),
            "undo_stack_size": self.undo_stack.size(),
            "id_collisions": id_stats["collision_count"],
            "id_load_factor": id_stats["load_factor"],
            "name_collisions": name_stats["collision_count"],
            "category_buckets_used": cat_stats["occupied_buckets"],
            "linked_list_preview": self.items_list.preview_chain(limit=6),
            "categories": CATEGORIES,
        }

    # --- F1: Linked List CRUD ---
    def list_items(self) -> List[Dict[str, Any]]:
        return self.items_list.to_list()

    def get_item(self, item_id: str) -> Tuple[Optional[Dict[str, Any]], int]:
        return self.items_list.find_by_id(item_id)

    def add_item(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        record = {
            "id": self._next_item_id(),
            "item_name": str(payload.get("item_name", "")).strip(),
            "category": str(payload.get("category", "Other")).strip(),
            "description": str(payload.get("description", "")).strip(),
            "location": str(payload.get("location", "")).strip(),
            "date": str(payload.get("date", "")).strip(),
            "report_type": normalize_key(payload.get("report_type", "lost")),
            "status": "active",
            "reporter_alias": str(payload.get("reporter_alias", "Campus User")).strip() or "Campus User",
            "created_at": _now_str(),
        }
        self.db.insert_item(record)
        self.items_list.append(record)
        self.id_table.insert(record["id"], record)
        self.name_table.insert(record["item_name"], record)
        self.matcher.index_found_item(record)
        return record

    def edit_item(self, item_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        old_record, _ = self.items_list.find_by_id(item_id)
        if old_record is None:
            return None

        allowed = {
            "item_name": str(updates.get("item_name", old_record["item_name"])).strip(),
            "category": str(updates.get("category", old_record["category"])).strip(),
            "description": str(updates.get("description", old_record["description"])).strip(),
            "location": str(updates.get("location", old_record["location"])).strip(),
            "date": str(updates.get("date", old_record["date"])).strip(),
            "report_type": normalize_key(updates.get("report_type", old_record["report_type"])),
            "status": normalize_key(updates.get("status", old_record["status"])),
            "reporter_alias": str(updates.get("reporter_alias", old_record["reporter_alias"])).strip() or "Campus User",
        }

        updated, _ = self.items_list.update_by_id(item_id, allowed)
        if updated is None:
            return None

        self.db.update_item(updated["id"], updated)
        # Keep all hash indexes synchronized (remove old entries, insert updated ones).
        self._remove_from_indexes(old_record)
        self._add_to_indexes(updated)
        return updated

    def delete_item(self, item_id: str) -> Optional[Dict[str, Any]]:
        deleted, comparisons = self.items_list.delete_by_id(item_id)
        if deleted is None:
            return None

        deleted_at = _now_str()
        self.db.delete_item(deleted["id"])
        self._remove_from_indexes(deleted)

        snapshot = dict(deleted)
        snapshot["deleted_at"] = deleted_at
        self.db.push_deleted_snapshot(deleted, deleted_at)
        self.undo_stack.push(snapshot)
        snapshot["linked_list_comparisons"] = comparisons
        return snapshot

    # --- F6: Undo Stack ---
    def undo_last_delete(self) -> Optional[Dict[str, Any]]:
        restored = self.undo_stack.pop()
        if restored is None:
            return None

        self.db.pop_deleted_snapshot()
        restored.pop("deleted_at", None)
        restored.pop("stack_position", None)

        self.db.insert_item(restored)
        self.items_list.append(restored)
        self._add_to_indexes(restored)
        return restored

    def get_undo_stack(self) -> List[Dict[str, Any]]:
        return self.undo_stack.to_list()

    def _add_to_indexes(self, record: Dict[str, Any]) -> None:
        self.id_table.insert(record["id"], record)
        self.name_table.insert(record["item_name"], record)
        self.matcher.index_found_item(record)

    def _remove_from_indexes(self, record: Dict[str, Any]) -> None:
        target_id = str(record["id"]).strip().upper()
        self.id_table.remove_value(record["id"], lambda r: str(r.get("id", "")).strip().upper() == target_id)
        self.name_table.remove_value(record["item_name"], lambda r: str(r.get("id", "")).strip().upper() == target_id)
        if normalize_key(record.get("report_type", "")) == "found":
            self.matcher.remove_found_item(record["id"], record["category"])

    # --- F2: Search ---
    def search_linear(self, query: str, field: str = "all", report_type: str = "") -> Dict[str, Any]:
        return linear_search_items(self.items_list.to_list(), query, field=field, report_type=report_type)

    def search_hash_id(self, item_id: str) -> Dict[str, Any]:
        return hash_lookup_by_id(self.id_table, item_id)

    def search_hash_name(self, item_name: str) -> Dict[str, Any]:
        return hash_lookup_by_name(self.name_table, item_name)

    def get_hash_stats(self) -> Dict[str, Any]:
        return {
            "id_table": self.id_table.get_stats(),
            "name_table": self.name_table.get_stats(),
            "category_table": self.matcher.category_table.get_stats(),
        }

    # --- F3: Sort ---
    def compare_sorting(self, sort_by: str = "name", order: str = "asc", report_type: str = "") -> Dict[str, Any]:
        records = self.items_list.to_list()
        if normalize_key(report_type) in ("lost", "found"):
            records = [r for r in records if normalize_key(r.get("report_type")) == normalize_key(report_type)]
        return compare_sorts(records, sort_by=sort_by, order=order)

    # --- F4: Matches ---
    def find_matches_for_item(self, item_id: str, min_score: int = 35) -> Optional[Dict[str, Any]]:
        item, _ = self.items_list.find_by_id(item_id)
        if item is None:
            return None
        return self.matcher.find_matches(item, min_score=min_score)

    def find_matches_for_draft(self, draft: Dict[str, Any], min_score: int = 35) -> Dict[str, Any]:
        return self.matcher.find_matches(draft, min_score=min_score)

    def list_lost_items(self) -> List[Dict[str, Any]]:
        return [r for r in self.items_list.to_list() if normalize_key(r.get("report_type")) == "lost"]

    def list_found_items(self, active_only: bool = False) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for r in self.items_list.to_list():
            if normalize_key(r.get("report_type")) == "found":
                if not active_only or normalize_key(r.get("status")) == "active":
                    out.append(r)
        return out

    # --- F5: Claims FIFO Queue ---
    def submit_claim(self, item_id: str, claimant_alias: str, proof_note: str) -> Tuple[Optional[Dict[str, Any]], str]:
        item, _ = self.items_list.find_by_id(item_id)
        if item is None:
            return None, "Item ID not found."
        if normalize_key(item.get("report_type")) != "found":
            return None, "Claims can only be submitted for FOUND items."
        if normalize_key(item.get("status")) != "active":
            return None, f"This item cannot be claimed (current status: {item.get('status')})."

        claim = {
            "claim_id": self._next_claim_id(),
            "item_id": item["id"],
            "item_name": item["item_name"],
            "claimant_alias": claimant_alias.strip(),
            "proof_note": proof_note.strip(),
            "status": "pending",
            "reviewer_note": "",
            "created_at": _now_str(),
            "reviewed_at": None,
        }
        self.db.insert_claim(claim)
        self.claim_queue.enqueue(claim)
        return claim, ""

    def process_next_claim(self, decision: str, reviewer_note: str = "") -> Tuple[Optional[Dict[str, Any]], str]:
        """Dequeue the front (FIFO) pending claim and approve or reject it."""
        dec = normalize_key(decision)
        if dec not in ("approved", "rejected"):
            return None, "Decision must be 'approved' or 'rejected'."

        claim = self.claim_queue.dequeue()
        if claim is None:
            return None, "Claim queue is empty — no pending claims to process."

        reviewed_at = _now_str()
        final_note = reviewer_note.strip()
        item, _ = self.items_list.find_by_id(claim["item_id"])

        if dec == "approved":
            if item is None:
                dec = "rejected"
                final_note = (final_note + " [Auto-rejected: item was deleted.]").strip()
            elif normalize_key(item.get("status")) == "returned":
                dec = "rejected"
                final_note = (final_note + " [Auto-rejected: item already returned to an earlier claim.]").strip()
            else:
                self.edit_item(item["id"], {"status": "returned"})

        self.db.update_claim_status(claim["claim_id"], dec, final_note, reviewed_at)
        claim["status"] = dec
        claim["reviewer_note"] = final_note
        claim["reviewed_at"] = reviewed_at
        return claim, ""

    def get_claims_view(self, is_reviewer: bool) -> Dict[str, Any]:
        pending_raw = self.claim_queue.to_list()
        processed_raw = self.db.fetch_processed_claims()

        def sanitize(entry: Dict[str, Any]) -> Dict[str, Any]:
            if is_reviewer:
                return dict(entry)
            return {
                "claim_id": entry["claim_id"],
                "item_id": entry["item_id"],
                "item_name": entry["item_name"],
                "claimant_alias": mask_alias(entry.get("claimant_alias", "")),
                "proof_note": "Hidden (reviewer verification required)",
                "status": entry["status"],
                "reviewer_note": "Verified privately" if entry.get("status") != "pending" else "",
                "created_at": entry["created_at"],
                "reviewed_at": entry.get("reviewed_at"),
                "queue_position": entry.get("queue_position"),
            }

        pending = [sanitize(c) for c in pending_raw]
        processed = [sanitize(c) for c in processed_raw]
        return {
            "pending": pending,
            "processed": processed,
            "next_in_queue": pending[0] if pending else None,
            "queue_size": len(pending),
        }
