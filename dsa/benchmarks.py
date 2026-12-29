"""F7: Performance benchmarking engine for sample sizes 50, 100, and 500.

Measures execution time, comparisons, swaps/shifts, and hash collisions, and
presents them alongside theoretical time and space complexity.
"""

from __future__ import annotations

import random
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List

from .hash_table import HashTable
from .search import hash_lookup_by_id, hash_lookup_by_name, linear_search_items
from .sorting import bubble_sort, insertion_sort

SAMPLE_CATEGORIES = [
    "ID Cards",
    "Electronics",
    "Water Bottles",
    "Books & Notes",
    "Keys",
    "Accessories",
    "Bags & Pouches",
    "Sports Gear",
]

SAMPLE_LOCATIONS = [
    "Central Library",
    "Lecture Hall Complex",
    "Main Canteen",
    "Computer Lab 2",
    "Hostel Block A",
    "Hostel Block B",
    "Auditorium",
    "Sports Ground",
    "Administration Block",
    "Parking Lot",
]

SAMPLE_NAMES = [
    "Black Water Bottle",
    "Blue Water Bottle",
    "Student ID Card",
    "Wireless Earbuds",
    "USB Flash Drive",
    "Scientific Calculator",
    "Blue Notebook",
    "DSA Textbook",
    "Bike Keychain",
    "Room Key Set",
    "Black Backpack",
    "Spectacles Case",
    "Power Bank",
    "Laptop Charger",
    "Wrist Watch",
    "Umbrella",
    "Pencil Pouch",
    "Gym Bottle",
    "Lab Coat",
    "Bus Pass Card",
]

COMPLEXITY_REFERENCE: List[Dict[str, str]] = [
    {
        "module": "F1",
        "structure": "Singly Linked List",
        "operation": "Insert (append w/ tail) / Find / Update / Delete",
        "best_time": "O(1) append, O(1) head",
        "avg_time": "O(1) append, O(n) search/edit/del",
        "worst_time": "O(n) search/edit/del",
        "space": "O(n)",
    },
    {
        "module": "F2",
        "structure": "Linear Search",
        "operation": "Search by Name or Category",
        "best_time": "O(1)",
        "avg_time": "O(n)",
        "worst_time": "O(n)",
        "space": "O(1) auxiliary",
    },
    {
        "module": "F2",
        "structure": "Hash Table (Separate Chaining)",
        "operation": "Exact Lookup (ID / Normalized Name)",
        "best_time": "O(1)",
        "avg_time": "O(1 + α)",
        "worst_time": "O(n)",
        "space": "O(m + n)",
    },
    {
        "module": "F3",
        "structure": "Bubble Sort (Early Exit)",
        "operation": "Sort by Name or Date",
        "best_time": "O(n)",
        "avg_time": "O(n²)",
        "worst_time": "O(n²)",
        "space": "O(1) auxiliary",
    },
    {
        "module": "F3",
        "structure": "Insertion Sort",
        "operation": "Sort by Name or Date",
        "best_time": "O(n)",
        "avg_time": "O(n²)",
        "worst_time": "O(n²)",
        "space": "O(1) auxiliary",
    },
    {
        "module": "F4",
        "structure": "Category Hash Table + Rules",
        "operation": "Find Potential Matches",
        "best_time": "O(1)",
        "avg_time": "O(1 + k)",
        "worst_time": "O(n)",
        "space": "O(m + f)",
    },
    {
        "module": "F5",
        "structure": "FIFO Queue (Linked Nodes)",
        "operation": "Enqueue / Dequeue / Peek",
        "best_time": "O(1)",
        "avg_time": "O(1)",
        "worst_time": "O(1)",
        "space": "O(n)",
    },
    {
        "module": "F6",
        "structure": "LIFO Stack (Linked Nodes)",
        "operation": "Push / Pop / Peek (Undo Delete)",
        "best_time": "O(1)",
        "avg_time": "O(1)",
        "worst_time": "O(1)",
        "space": "O(n)",
    },
]


def generate_synthetic_records(count: int, seed: int = 42) -> List[Dict[str, Any]]:
    """Generate deterministic synthetic campus records for repeatable benchmarks."""
    rng = random.Random(seed)
    base_date = datetime(2026, 10, 1)
    records: List[Dict[str, Any]] = []

    for i in range(1, count + 1):
        name = rng.choice(SAMPLE_NAMES)
        category = rng.choice(SAMPLE_CATEGORIES)
        location = rng.choice(SAMPLE_LOCATIONS)
        days_offset = rng.randint(0, 80)
        date_str = (base_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
        report_type = "found" if i % 2 == 0 else "lost"
        records.append(
            {
                "id": f"SYN-{i:04d}",
                "item_name": name,
                "category": category,
                "description": f"Synthetic {name.lower()} observed near {location}.",
                "location": location,
                "date": date_str,
                "report_type": report_type,
                "status": "active",
            }
        )
    return records


def _benchmark_single_size(size: int, seed: int = 42) -> Dict[str, Any]:
    records = generate_synthetic_records(size, seed=seed)

    # Build hash tables with a modest prime capacity relative to size so load factor ~ 1.0–1.6
    # Wait: use fixed capacity 31 for n=50, 61 for n=100, 307 for n=500 to show realistic chaining.
    capacity_map = {50: 31, 100: 61, 500: 307}
    cap = capacity_map.get(size, max(31, int(size * 0.6)))
    id_table = HashTable(capacity=cap)
    name_table = HashTable(capacity=cap)

    build_start_ns = time.perf_counter_ns()
    for rec in records:
        id_table.insert(rec["id"], rec)
        name_table.insert(rec["item_name"], rec)
    build_ms = (time.perf_counter_ns() - build_start_ns) / 1_000_000.0

    # Target keys: last item (worst-case for linear search), duplicate name, and missing key.
    target_id_hit = records[-1]["id"]
    target_id_miss = "SYN-9999"
    target_name_hit = records[-1]["item_name"]
    target_name_miss = "NonExistent Platinum Drone"

    # Repeat search operations for stable sub-millisecond timing.
    search_reps = 50
    lin_hit_ns = 0
    lin_hit_cmp = 0
    for _ in range(search_reps):
        res = linear_search_items(records, target_name_hit, field="name")
        lin_hit_ns += res["elapsed_ns"]
        lin_hit_cmp = res["comparisons"]

    lin_miss_ns = 0
    lin_miss_cmp = 0
    for _ in range(search_reps):
        res = linear_search_items(records, target_name_miss, field="name")
        lin_miss_ns += res["elapsed_ns"]
        lin_miss_cmp = res["comparisons"]

    hash_id_hit_ns = 0
    hash_id_hit_cmp = 0
    for _ in range(search_reps):
        res = hash_lookup_by_id(id_table, target_id_hit)
        hash_id_hit_ns += res["elapsed_ns"]
        hash_id_hit_cmp = res["comparisons"]

    hash_id_miss_ns = 0
    hash_id_miss_cmp = 0
    for _ in range(search_reps):
        res = hash_lookup_by_id(id_table, target_id_miss)
        hash_id_miss_ns += res["elapsed_ns"]
        hash_id_miss_cmp = res["comparisons"]

    hash_name_hit_ns = 0
    hash_name_hit_cmp = 0
    hash_name_hit_cnt = 0
    for _ in range(search_reps):
        res = hash_lookup_by_name(name_table, target_name_hit)
        hash_name_hit_ns += res["elapsed_ns"]
        hash_name_hit_cmp = res["comparisons"]
        hash_name_hit_cnt = res["count"]

    # Sort benchmarks (average over multiple runs; fewer runs at n=500 so UI stays snappy)
    sort_reps = 5 if size <= 100 else 2
    bubble_name_ns = 0
    bubble_name_cmp = 0
    bubble_name_swaps = 0
    for _ in range(sort_reps):
        b = bubble_sort(records, sort_by="name", order="asc")
        bubble_name_ns += b["elapsed_ns"]
        bubble_name_cmp = b["comparisons"]
        bubble_name_swaps = b["swaps"]

    ins_name_ns = 0
    ins_name_cmp = 0
    ins_name_shifts = 0
    for _ in range(sort_reps):
        ins = insertion_sort(records, sort_by="name", order="asc")
        ins_name_ns += ins["elapsed_ns"]
        ins_name_cmp = ins["comparisons"]
        ins_name_shifts = ins["shifts"]

    bubble_date_ns = 0
    bubble_date_cmp = 0
    bubble_date_swaps = 0
    for _ in range(sort_reps):
        b = bubble_sort(records, sort_by="date", order="asc")
        bubble_date_ns += b["elapsed_ns"]
        bubble_date_cmp = b["comparisons"]
        bubble_date_swaps = b["swaps"]

    ins_date_ns = 0
    ins_date_cmp = 0
    ins_date_shifts = 0
    for _ in range(sort_reps):
        ins = insertion_sort(records, sort_by="date", order="asc")
        ins_date_ns += ins["elapsed_ns"]
        ins_date_cmp = ins["comparisons"]
        ins_date_shifts = ins["shifts"]

    id_stats = id_table.get_stats()
    name_stats = name_table.get_stats()

    return {
        "size": size,
        "hash_capacity": cap,
        "hash_build_ms": round(build_ms, 4),
        "id_table_collisions": id_stats["collision_count"],
        "id_table_load_factor": id_stats["load_factor"],
        "name_table_collisions": name_stats["collision_count"],
        "name_table_load_factor": name_stats["load_factor"],
        "search": {
            "linear_hit": {
                "avg_us": round((lin_hit_ns / search_reps) / 1000.0, 2),
                "avg_ms": round((lin_hit_ns / search_reps) / 1_000_000.0, 5),
                "comparisons": lin_hit_cmp,
                "complexity": "O(n)",
            },
            "linear_miss": {
                "avg_us": round((lin_miss_ns / search_reps) / 1000.0, 2),
                "avg_ms": round((lin_miss_ns / search_reps) / 1_000_000.0, 5),
                "comparisons": lin_miss_cmp,
                "complexity": "O(n)",
            },
            "hash_id_hit": {
                "avg_us": round((hash_id_hit_ns / search_reps) / 1000.0, 2),
                "avg_ms": round((hash_id_hit_ns / search_reps) / 1_000_000.0, 5),
                "comparisons": hash_id_hit_cmp,
                "complexity": "O(1) avg",
            },
            "hash_id_miss": {
                "avg_us": round((hash_id_miss_ns / search_reps) / 1000.0, 2),
                "avg_ms": round((hash_id_miss_ns / search_reps) / 1_000_000.0, 5),
                "comparisons": hash_id_miss_cmp,
                "complexity": "O(1) avg",
            },
            "hash_name_hit": {
                "avg_us": round((hash_name_hit_ns / search_reps) / 1000.0, 2),
                "avg_ms": round((hash_name_hit_ns / search_reps) / 1_000_000.0, 5),
                "comparisons": hash_name_hit_cmp,
                "matches_found": hash_name_hit_cnt,
                "complexity": "O(1) avg",
            },
        },
        "sort": {
            "bubble_name": {
                "avg_ms": round((bubble_name_ns / sort_reps) / 1_000_000.0, 4),
                "comparisons": bubble_name_cmp,
                "swaps": bubble_name_swaps,
                "complexity": "O(n²)",
            },
            "insertion_name": {
                "avg_ms": round((ins_name_ns / sort_reps) / 1_000_000.0, 4),
                "comparisons": ins_name_cmp,
                "shifts": ins_name_shifts,
                "complexity": "O(n²)",
            },
            "bubble_date": {
                "avg_ms": round((bubble_date_ns / sort_reps) / 1_000_000.0, 4),
                "comparisons": bubble_date_cmp,
                "swaps": bubble_date_swaps,
                "complexity": "O(n²)",
            },
            "insertion_date": {
                "avg_ms": round((ins_date_ns / sort_reps) / 1_000_000.0, 4),
                "comparisons": ins_date_cmp,
                "shifts": ins_date_shifts,
                "complexity": "O(n²)",
            },
        },
    }


def run_benchmark_suite(sizes: List[int] | None = None, seed: int = 42) -> Dict[str, Any]:
    """Run benchmarks across the required sample sizes (default: 50, 100, 500)."""
    target_sizes = sizes or [50, 100, 500]
    results = [_benchmark_single_size(s, seed=seed) for s in target_sizes]
    return {
        "sizes": target_sizes,
        "seed": seed,
        "results": results,
        "complexity_reference": COMPLEXITY_REFERENCE,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
