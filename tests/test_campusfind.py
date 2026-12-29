"""Comprehensive automated test suite for CampusFind (F1–F7 + Flask API).

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import tempfile
import unittest

from app import create_app
from data.seed_data import SEED_ITEMS
from dsa.benchmarks import run_benchmark_suite
from dsa.hash_table import HashTable
from dsa.linked_list import ItemLinkedList
from dsa.matching import CategoryMatcher
from dsa.queue import ClaimQueue
from dsa.search import hash_lookup_by_id, hash_lookup_by_name, linear_search_items
from dsa.sorting import bubble_sort, compare_sorts, insertion_sort
from dsa.stack import UndoStack


class TestCoreDSAModules(unittest.TestCase):
    """Unit tests verifying from-scratch data structures and edge cases."""

    def test_f1_linked_list_crud_and_edge_cases(self):
        ll = ItemLinkedList()
        self.assertTrue(ll.is_empty())
        self.assertEqual(len(ll), 0)

        # Delete from empty list
        deleted, cmp_cnt = ll.delete_by_id("CF-9999")
        self.assertIsNone(deleted)
        self.assertEqual(cmp_cnt, 0)

        # Append 3 items
        ll.append({"id": "CF-1", "item_name": "Wallet", "report_type": "lost"})
        ll.append({"id": "CF-2", "item_name": "Bottle", "report_type": "found"})
        ll.append({"id": "CF-3", "item_name": "Keys", "report_type": "lost"})
        self.assertEqual(len(ll), 3)

        # Find & Update middle
        rec, cmp_cnt = ll.find_by_id("CF-2")
        self.assertEqual(rec["item_name"], "Bottle")
        self.assertEqual(cmp_cnt, 2)
        updated, _ = ll.update_by_id("CF-2", {"item_name": "Steel Bottle"})
        self.assertEqual(updated["item_name"], "Steel Bottle")

        # Delete head, tail, then last remaining node
        d1, _ = ll.delete_by_id("CF-1")
        self.assertEqual(d1["id"], "CF-1")
        self.assertEqual(ll.head.data["id"], "CF-2")

        d3, _ = ll.delete_by_id("CF-3")
        self.assertEqual(d3["id"], "CF-3")
        self.assertEqual(ll.tail.data["id"], "CF-2")

        d2, _ = ll.delete_by_id("CF-2")
        self.assertEqual(d2["id"], "CF-2")
        self.assertTrue(ll.is_empty())
        self.assertIsNone(ll.head)
        self.assertIsNone(ll.tail)

    def test_f2_hash_table_collisions_duplicates_and_missing_keys(self):
        # Tiny capacity forces collisions with separate chaining!
        ht = HashTable(capacity=3)
        ht.insert("CF-1001", {"id": "CF-1001", "item_name": "Black Water Bottle"})
        ht.insert("CF-1002", {"id": "CF-1002", "item_name": "Black Water Bottle"})
        ht.insert("CF-1003", {"id": "CF-1003", "item_name": "Student ID Card"})
        ht.insert("CF-1004", {"id": "CF-1004", "item_name": "Wireless Earbuds"})

        stats = ht.get_stats()
        self.assertGreater(stats["collision_count"], 0)
        self.assertEqual(stats["num_keys"], 4)

        # Duplicate keys stored under normalized name table
        name_ht = HashTable(capacity=5)
        name_ht.insert("  Black   Water Bottle ", {"id": "CF-1001", "item_name": "Black Water Bottle"})
        name_ht.insert("black water bottle", {"id": "CF-1002", "item_name": "Black Water Bottle"})
        dup_res = hash_lookup_by_name(name_ht, "BLACK WATER BOTTLE")
        self.assertTrue(dup_res["found"])
        self.assertEqual(dup_res["count"], 2)

        # Missing key
        miss_res = hash_lookup_by_id(ht, "CF-MISSING")
        self.assertFalse(miss_res["found"])
        self.assertEqual(miss_res["count"], 0)

        # Removal of one duplicate leaves the other intact
        removed = name_ht.remove_value("black water bottle", lambda r: r["id"] == "CF-1001")
        self.assertTrue(removed)
        after = hash_lookup_by_name(name_ht, "black water bottle")
        self.assertEqual(after["count"], 1)
        self.assertEqual(after["values"][0]["id"], "CF-1002")

    def test_f2_linear_search_hit_duplicate_and_miss(self):
        hit = linear_search_items(SEED_ITEMS, "Black Water Bottle", field="name")
        self.assertTrue(hit["found"])
        self.assertGreaterEqual(hit["count"], 3)
        self.assertEqual(hit["comparisons"], len(SEED_ITEMS))

        cat_hit = linear_search_items(SEED_ITEMS, "Electronics", field="category")
        self.assertTrue(cat_hit["found"])
        self.assertGreaterEqual(cat_hit["count"], 5)

        miss = linear_search_items(SEED_ITEMS, "Quantum Hoverboard", field="name")
        self.assertFalse(miss["found"])
        self.assertEqual(miss["count"], 0)

    def test_f3_sorting_bubble_and_insertion_match(self):
        for field in ("name", "date"):
            for order in ("asc", "desc"):
                cmp = compare_sorts(SEED_ITEMS, sort_by=field, order=order)
                self.assertTrue(cmp["results_match"])
                self.assertEqual(cmp["input_size"], len(SEED_ITEMS))

        # Already sorted best-case early exit check
        already_sorted = [
            {"id": "1", "item_name": "Alpha", "date": "2026-01-01"},
            {"id": "2", "item_name": "Beta", "date": "2026-01-02"},
            {"id": "3", "item_name": "Gamma", "date": "2026-01-03"},
        ]
        b = bubble_sort(already_sorted, sort_by="name", order="asc")
        ins = insertion_sort(already_sorted, sort_by="name", order="asc")
        self.assertEqual(b["passes"], 1)
        self.assertEqual(b["swaps"], 0)
        self.assertEqual(ins["shifts"], 0)

    def test_f4_category_matcher_match_and_no_match(self):
        matcher = CategoryMatcher(capacity=11)
        for item in SEED_ITEMS:
            matcher.index_found_item(item)

        # Known matched pair: CF-1001 lost Black Water Bottle -> CF-1002 found Black Water Bottle
        lost_bottle = next(i for i in SEED_ITEMS if i["id"] == "CF-1001")
        res = matcher.find_matches(lost_bottle)
        self.assertGreaterEqual(res["match_count"], 1)
        self.assertEqual(res["matches"][0]["item"]["id"], "CF-1002")
        self.assertIn("NOT proof of ownership", res["disclaimer"])
        self.assertGreaterEqual(len(res["matches"][0]["reasons"]), 3)

        # Deliberate no-match case: CF-1058 Acoustic Guitar Capo (Musical Gear)
        no_match_item = next(i for i in SEED_ITEMS if i["id"] == "CF-1058")
        no_res = matcher.find_matches(no_match_item)
        self.assertEqual(no_res["match_count"], 0)
        self.assertEqual(no_res["matches"], [])

    def test_f5_queue_fifo_and_empty(self):
        q = ClaimQueue()
        self.assertTrue(q.is_empty())
        self.assertIsNone(q.peek())
        self.assertIsNone(q.dequeue())

        q.enqueue({"claim_id": "CLM-1"})
        q.enqueue({"claim_id": "CLM-2"})
        q.enqueue({"claim_id": "CLM-3"})
        self.assertEqual(q.size(), 3)
        self.assertEqual(q.peek()["claim_id"], "CLM-1")

        self.assertEqual(q.dequeue()["claim_id"], "CLM-1")
        self.assertEqual(q.dequeue()["claim_id"], "CLM-2")
        self.assertEqual(q.dequeue()["claim_id"], "CLM-3")
        self.assertTrue(q.is_empty())
        self.assertIsNone(q.dequeue())

    def test_f6_stack_lifo_and_empty(self):
        s = UndoStack()
        self.assertTrue(s.is_empty())
        self.assertIsNone(s.peek())
        self.assertIsNone(s.pop())

        s.push({"id": "CF-1"})
        s.push({"id": "CF-2"})
        s.push({"id": "CF-3"})
        self.assertEqual(s.size(), 3)
        self.assertEqual(s.peek()["id"], "CF-3")

        self.assertEqual(s.pop()["id"], "CF-3")
        self.assertEqual(s.pop()["id"], "CF-2")
        self.assertEqual(s.pop()["id"], "CF-1")
        self.assertTrue(s.is_empty())
        self.assertIsNone(s.pop())

    def test_f7_benchmarks_50_100_500(self):
        bench = run_benchmark_suite(sizes=[50, 100, 500], seed=42)
        self.assertEqual(bench["sizes"], [50, 100, 500])
        self.assertEqual(len(bench["results"]), 3)
        for row in bench["results"]:
            self.assertEqual(row["search"]["linear_miss"]["comparisons"], row["size"])
            self.assertGreater(row["sort"]["bubble_name"]["comparisons"], 0)
            self.assertGreater(row["sort"]["insertion_name"]["comparisons"], 0)


class TestFlaskAppEndToEnd(unittest.TestCase):
    """Integration tests covering all routes, CRUD, undo, privacy, and claims."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_campusfind.db")
        self.app = create_app(
            {
                "TESTING": True,
                "DB_PATH": self.db_path,
                "SECRET_KEY": "test-secret-key-not-for-prod",
                "REVIEWER_PASSWORD": "test-reviewer-passcode",
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_all_pages_render_ok(self):
        for route in ("/", "/items", "/search", "/sort", "/matches", "/claims", "/performance", "/health"):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, f"Route {route} failed")

    def test_seed_count_at_least_50(self):
        resp = self.client.get("/api/items")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertGreaterEqual(data["count"], 50)

    def test_crud_delete_and_undo_restores_all_indexes(self):
        # Undo on empty stack handled cleanly
        empty_undo = self.client.post("/api/undo").get_json()
        self.assertFalse(empty_undo["ok"])
        self.assertTrue(empty_undo["empty"])

        # Add a found item
        add_resp = self.client.post(
            "/api/items",
            json={
                "item_name": "Orange Flask Demo",
                "category": "Water Bottles",
                "description": "Unique matte orange flask for undo test.",
                "location": "Auditorium",
                "date": "2026-12-26",
                "report_type": "found",
                "reporter_alias": "Test-User",
            },
        )
        self.assertEqual(add_resp.status_code, 201)
        new_id = add_resp.get_json()["item"]["id"]

        # Edit item
        edit_resp = self.client.put(f"/api/items/{new_id}", json={"location": "Central Library"})
        self.assertEqual(edit_resp.status_code, 200)
        self.assertEqual(edit_resp.get_json()["item"]["location"], "Central Library")

        # Delete item (pushes to undo stack & removes from hash table)
        del_resp = self.client.delete(f"/api/items/{new_id}")
        self.assertEqual(del_resp.status_code, 200)
        lookup_gone = self.client.get(f"/api/search?mode=hash_id&q={new_id}").get_json()["result"]
        self.assertFalse(lookup_gone["found"])

        # Undo restore (pops LIFO & re-indexes ID, Name, Category)
        undo_resp = self.client.post("/api/undo").get_json()
        self.assertTrue(undo_resp["ok"])
        self.assertEqual(undo_resp["restored"]["id"], new_id)

        # Verify restored in ID hash table AND Name hash table AND Linked List
        lookup_back = self.client.get(f"/api/search?mode=hash_id&q={new_id}").get_json()["result"]
        self.assertTrue(lookup_back["found"])
        name_back = self.client.get("/api/search?mode=hash_name&q=orange flask demo").get_json()["result"]
        self.assertTrue(name_back["found"])

    def test_claim_privacy_and_fifo_approval(self):
        # Unauthenticated public view MUST hide proof_note
        pub = self.client.get("/api/claims").get_json()["claims"]
        self.assertGreaterEqual(pub["queue_size"], 5)
        self.assertIn("Hidden", pub["pending"][0]["proof_note"])

        # Unauthenticated approve MUST return 403
        blocked = self.client.post("/api/claims/process", json={"decision": "approved"})
        self.assertEqual(blocked.status_code, 403)

        # Wrong password MUST return 401
        bad_login = self.client.post("/api/reviewer/login", json={"password": "wrong"})
        self.assertEqual(bad_login.status_code, 401)

        # Valid login unlocks private proof notes
        good_login = self.client.post("/api/reviewer/login", json={"password": "test-reviewer-passcode"})
        self.assertEqual(good_login.status_code, 200)
        priv = self.client.get("/api/claims").get_json()["claims"]
        self.assertNotIn("Hidden", priv["pending"][0]["proof_note"])
        first_claim_id = priv["pending"][0]["claim_id"]
        second_claim_id = priv["pending"][1]["claim_id"]
        item_id = priv["pending"][0]["item_id"]

        # Approve first claim (CLM-2001 on CF-1002) -> marks CF-1002 returned
        proc1 = self.client.post(
            "/api/claims/process",
            json={"decision": "approved", "reviewer_note": "Verified scratch mark"},
        ).get_json()
        self.assertTrue(proc1["ok"])
        self.assertEqual(proc1["claim"]["claim_id"], first_claim_id)
        self.assertEqual(proc1["claim"]["status"], "approved")

        item_after = self.client.get(f"/api/items/{item_id}").get_json()["item"]
        self.assertEqual(item_after["status"], "returned")

        # Attempting to approve second claim on SAME already-returned item auto-rejects cleanly
        proc2 = self.client.post(
            "/api/claims/process",
            json={"decision": "approved", "reviewer_note": "Checking second claim"},
        ).get_json()
        self.assertEqual(proc2["claim"]["claim_id"], second_claim_id)
        self.assertEqual(proc2["claim"]["status"], "rejected")
        self.assertIn("already returned", proc2["claim"]["reviewer_note"])


if __name__ == "__main__":
    unittest.main()
