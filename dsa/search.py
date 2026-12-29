"""F2: Searching algorithms — Linear Search and Hash Table Exact Lookup."""

from __future__ import annotations

import time
from typing import Any, Dict, List

from .hash_table import HashTable, normalize_key


def linear_search_items(
    records: List[Dict[str, Any]],
    query: str,
    field: str = "all",
    report_type: str = "",
) -> Dict[str, Any]:
    """Scan records sequentially by name, category, or both.

    Time Complexity: O(n) in average and worst case.
    Space Complexity: O(k) where k is the number of matching results.
    """
    start_ns = time.perf_counter_ns()
    needle = normalize_key(query)
    type_filter = normalize_key(report_type)
    matches: List[Dict[str, Any]] = []
    comparisons = 0

    for record in records:
        if type_filter in ("lost", "found"):
            comparisons += 1
            if normalize_key(record.get("report_type", "")) != type_filter:
                continue

        if needle == "":
            matches.append(dict(record))
            continue

        item_name = normalize_key(record.get("item_name", ""))
        category = normalize_key(record.get("category", ""))

        matched = False
        if field == "name":
            comparisons += 1
            matched = needle in item_name
        elif field == "category":
            comparisons += 1
            matched = needle == category or needle in category
        else:
            comparisons += 1
            if needle in item_name:
                matched = True
            else:
                comparisons += 1
                matched = needle in category

        if matched:
            matches.append(dict(record))

    elapsed_ns = time.perf_counter_ns() - start_ns
    return {
        "algorithm": "Linear Search",
        "field": field,
        "query": query,
        "input_size": len(records),
        "found": len(matches) > 0,
        "count": len(matches),
        "results": matches,
        "comparisons": comparisons,
        "elapsed_ns": elapsed_ns,
        "elapsed_us": round(elapsed_ns / 1000.0, 3),
        "elapsed_ms": round(elapsed_ns / 1_000_000.0, 6),
        "time_complexity": "O(n)",
        "space_complexity": "O(1) auxiliary",
    }


def hash_lookup_by_id(id_table: HashTable, item_id: str) -> Dict[str, Any]:
    """Exact lookup by item ID using the custom separate-chaining HashTable."""
    lookup = id_table.get(item_id)
    lookup.update(
        {
            "algorithm": "Hash Table Lookup (ID)",
            "field": "id",
            "query": item_id,
            "count": len(lookup["values"]),
            "results": lookup["values"],
            "time_complexity": "O(1) avg / O(n) worst",
            "space_complexity": "O(m + n)",
        }
    )
    return lookup


def hash_lookup_by_name(name_table: HashTable, item_name: str) -> Dict[str, Any]:
    """Exact lookup by normalized item name using the custom HashTable.

    Preserves and returns all duplicate records sharing the same normalized name.
    """
    lookup = name_table.get(item_name)
    lookup.update(
        {
            "algorithm": "Hash Table Lookup (Normalized Name)",
            "field": "normalized_name",
            "query": item_name,
            "count": len(lookup["values"]),
            "results": lookup["values"],
            "time_complexity": "O(1) avg / O(n) worst",
            "space_complexity": "O(m + n)",
        }
    )
    return lookup
