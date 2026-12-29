"""Generate benchmark results JSON and matplotlib PNG charts for the report."""

from __future__ import annotations

import json
import os
import sys

# Ensure project root is on sys.path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from dsa.benchmarks import run_benchmark_suite


def main() -> None:
    docs_dir = os.path.join(ROOT, "docs")
    charts_dir = os.path.join(docs_dir, "charts")
    os.makedirs(charts_dir, exist_ok=True)

    suite = run_benchmark_suite(sizes=[50, 100, 500], seed=42)
    out_json = os.path.join(docs_dir, "benchmark_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(suite, f, indent=2)

    rows = suite["results"]
    sizes = [f"n = {r['size']}" for r in rows]
    x = np.arange(len(sizes))
    w = 0.25

    # Chart 1: Search Time (µs)
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=160)
    ax.bar(x - w, [r["search"]["linear_miss"]["avg_us"] for r in rows], w, label="Linear Search (Miss)", color="#dc2626")
    ax.bar(x, [r["search"]["linear_hit"]["avg_us"] for r in rows], w, label="Linear Search (Hit)", color="#f59e0b")
    ax.bar(x + w, [r["search"]["hash_id_hit"]["avg_us"] for r in rows], w, label="Hash Table Lookup (ID Hit)", color="#059669")
    ax.set_xticks(x)
    ax.set_xticklabels(sizes, fontweight="bold")
    ax.set_ylabel("Avg Time (µs)")
    ax.set_title("Search Execution Time: Linear Search O(n) vs Hash Lookup O(1) avg", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(charts_dir, "search_time.png"))
    plt.close(fig)

    # Chart 2: Search Comparisons
    fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=160)
    ax.bar(x - w, [r["search"]["linear_miss"]["comparisons"] for r in rows], w, label="Linear Search (Miss)", color="#dc2626")
    ax.bar(x, [r["search"]["hash_id_hit"]["comparisons"] for r in rows], w, label="Hash ID (Hit)", color="#059669")
    ax.bar(x + w, [r["search"]["hash_id_miss"]["comparisons"] for r in rows], w, label="Hash ID (Miss)", color="#4338ca")
    ax.set_xticks(x)
    ax.set_xticklabels(sizes, fontweight="bold")
    ax.set_ylabel("Comparisons / Probes")
    ax.set_title("Search Comparisons Across Input Sizes (n = 50, 100, 500)", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(charts_dir, "search_comparisons.png"))
    plt.close(fig)

    # Chart 3: Sorting Time (ms) & Comparisons side-by-side
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.1), dpi=160)
    sw = 0.34
    ax1.bar(x - sw / 2, [r["sort"]["bubble_name"]["avg_ms"] for r in rows], sw, label="Bubble Sort", color="#4338ca")
    ax1.bar(x + sw / 2, [r["sort"]["insertion_name"]["avg_ms"] for r in rows], sw, label="Insertion Sort", color="#059669")
    ax1.set_xticks(x)
    ax1.set_xticklabels(sizes, fontweight="bold")
    ax1.set_ylabel("Avg Time (ms)")
    ax1.set_title("Sorting Runtime (Name)", fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.45)
    ax1.legend(frameon=False)

    ax2.bar(x - sw / 2, [r["sort"]["bubble_name"]["comparisons"] for r in rows], sw, label="Bubble Sort", color="#4338ca")
    ax2.bar(x + sw / 2, [r["sort"]["insertion_name"]["comparisons"] for r in rows], sw, label="Insertion Sort", color="#059669")
    ax2.set_xticks(x)
    ax2.set_xticklabels(sizes, fontweight="bold")
    ax2.set_ylabel("Comparisons")
    ax2.set_title("Sorting Comparisons (Name)", fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    ax2.legend(frameon=False)

    fig.suptitle("Bubble Sort vs Insertion Sort — Identical Synthetic Inputs", fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(charts_dir, "sort_comparison.png"))
    plt.close(fig)

    print("Benchmark JSON written to:", out_json)
    print("Charts written to:", charts_dir)
    for r in rows:
        print(
            f"n={r['size']}: "
            f"lin_miss={r['search']['linear_miss']['avg_us']}us ({r['search']['linear_miss']['comparisons']} cmp), "
            f"hash_id_hit={r['search']['hash_id_hit']['avg_us']}us ({r['search']['hash_id_hit']['comparisons']} cmp), "
            f"bubble_name={r['sort']['bubble_name']['avg_ms']}ms ({r['sort']['bubble_name']['comparisons']} cmp, {r['sort']['bubble_name']['swaps']} swaps), "
            f"ins_name={r['sort']['insertion_name']['avg_ms']}ms ({r['sort']['insertion_name']['comparisons']} cmp, {r['sort']['insertion_name']['shifts']} shifts)"
        )


if __name__ == "__main__":
    main()
