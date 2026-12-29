"""F3: Sorting algorithms — Bubble Sort and Insertion Sort from scratch.

No Python built-in sort() or sorted() is used.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

from .hash_table import normalize_key


def _sort_key(record: Dict[str, Any], sort_by: str) -> Tuple[str, str]:
    """Build a deterministic comparison key tuple."""
    if sort_by == "date":
        return (str(record.get("date", "")), str(record.get("id", "")))
    if sort_by == "score":
        # Negative numeric string not ideal; numeric handled separately below.
        return (str(record.get("match_score", 0)).zfill(6), str(record.get("id", "")))
    return (normalize_key(record.get("item_name", "")), str(record.get("id", "")))


def _should_swap(a: Dict[str, Any], b: Dict[str, Any], sort_by: str, descending: bool) -> bool:
    if sort_by == "score":
        val_a = (float(a.get("score", 0)), str(a.get("item", {}).get("id", "")))
        val_b = (float(b.get("score", 0)), str(b.get("item", {}).get("id", "")))
        return val_a < val_b if descending else val_a > val_b

    ka = _sort_key(a, sort_by)
    kb = _sort_key(b, sort_by)
    return ka < kb if descending else ka > kb


def bubble_sort(
    records: List[Dict[str, Any]],
    sort_by: str = "name",
    order: str = "asc",
) -> Dict[str, Any]:
    """Bubble Sort with early-exit optimization.

    Time Complexity: O(n) best (already sorted), O(n^2) average/worst.
    Space Complexity: O(1) auxiliary (O(n) for copied output list).
    """
    items = [dict(r) for r in records]
    n = len(items)
    descending = normalize_key(order) == "desc"
    comparisons = 0
    swaps = 0
    passes = 0

    start_ns = time.perf_counter_ns()
    for i in range(n):
        swapped = False
        passes += 1
        for j in range(0, n - i - 1):
            comparisons += 1
            if _should_swap(items[j], items[j + 1], sort_by, descending):
                items[j], items[j + 1] = items[j + 1], items[j]
                swaps += 1
                swapped = True
        if not swapped:
            break
    elapsed_ns = time.perf_counter_ns() - start_ns

    return {
        "algorithm": "Bubble Sort",
        "sort_by": sort_by,
        "order": "desc" if descending else "asc",
        "input_size": n,
        "comparisons": comparisons,
        "swaps": swaps,
        "passes": passes,
        "elapsed_ns": elapsed_ns,
        "elapsed_us": round(elapsed_ns / 1000.0, 3),
        "elapsed_ms": round(elapsed_ns / 1_000_000.0, 6),
        "best_case": "O(n)",
        "average_case": "O(n²)",
        "worst_case": "O(n²)",
        "space_complexity": "O(1)",
        "stable": True,
        "items": items,
    }


def insertion_sort(
    records: List[Dict[str, Any]],
    sort_by: str = "name",
    order: str = "asc",
) -> Dict[str, Any]:
    """Insertion Sort implemented from scratch.

    Time Complexity: O(n) best (already sorted), O(n^2) average/worst.
    Space Complexity: O(1) auxiliary (O(n) for copied output list).
    """
    items = [dict(r) for r in records]
    n = len(items)
    descending = normalize_key(order) == "desc"
    comparisons = 0
    shifts = 0

    start_ns = time.perf_counter_ns()
    for i in range(1, n):
        key_item = items[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if _should_swap(items[j], key_item, sort_by, descending):
                items[j + 1] = items[j]
                shifts += 1
                j -= 1
            else:
                break
        items[j + 1] = key_item
    elapsed_ns = time.perf_counter_ns() - start_ns

    return {
        "algorithm": "Insertion Sort",
        "sort_by": sort_by,
        "order": "desc" if descending else "asc",
        "input_size": n,
        "comparisons": comparisons,
        "shifts": shifts,
        "swaps": shifts,
        "elapsed_ns": elapsed_ns,
        "elapsed_us": round(elapsed_ns / 1000.0, 3),
        "elapsed_ms": round(elapsed_ns / 1_000_000.0, 6),
        "best_case": "O(n)",
        "average_case": "O(n²)",
        "worst_case": "O(n²)",
        "space_complexity": "O(1)",
        "stable": True,
        "items": items,
    }


def compare_sorts(
    records: List[Dict[str, Any]],
    sort_by: str = "name",
    order: str = "asc",
) -> Dict[str, Any]:
    """Run Bubble Sort and Insertion Sort on the exact same input and compare."""
    bubble_result = bubble_sort(records, sort_by=sort_by, order=order)
    insertion_result = insertion_sort(records, sort_by=sort_by, order=order)

    bubble_ids = [r.get("id") for r in bubble_result["items"]]
    insertion_ids = [r.get("id") for r in insertion_result["items"]]

    return {
        "sort_by": sort_by,
        "order": order,
        "input_size": len(records),
        "results_match": bubble_ids == insertion_ids,
        "bubble_sort": bubble_result,
        "insertion_sort": insertion_result,
        "faster_algorithm": (
            "Insertion Sort"
            if insertion_result["elapsed_ns"] <= bubble_result["elapsed_ns"]
            else "Bubble Sort"
        ),
        "comparison_diff": bubble_result["comparisons"] - insertion_result["comparisons"],
    }
