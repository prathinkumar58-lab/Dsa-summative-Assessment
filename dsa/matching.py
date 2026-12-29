"""F4: Rule-based potential item matching powered by a category Hash Table."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .hash_table import HashTable, normalize_key
from .sorting import insertion_sort

STOP_WORDS = {"a", "an", "the", "with", "and", "of", "in", "on", "my", "for", "color"}
DISCLAIMER = (
    "A match suggestion is NOT proof of ownership. "
    "All claims must be verified privately by a campus reviewer."
)


def _tokenize(text: str) -> List[str]:
    """Extract unique normalized content tokens without Python set magic."""
    raw_tokens = normalize_key(text).replace("-", " ").replace("/", " ").replace(",", " ").split()
    tokens: List[str] = []
    for tok in raw_tokens:
        clean = tok.strip(".,:;()[]\"'")
        if clean and clean not in STOP_WORDS and clean not in tokens:
            tokens.append(clean)
    return tokens


def _levenshtein_distance(a: str, b: str) -> int:
    """Compute edit distance between two strings using classic DP."""
    if a == b:
        return 0
    if len(a) == 0:
        return len(b)
    if len(b) == 0:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def compute_name_similarity(name_a: str, name_b: str) -> Tuple[float, str]:
    """Return (similarity_0_to_1, explanation_label) comparing two item names."""
    norm_a = normalize_key(name_a)
    norm_b = normalize_key(name_b)
    if not norm_a or not norm_b:
        return 0.0, ""
    if norm_a == norm_b:
        return 1.0, "exact name match"

    if norm_a in norm_b or norm_b in norm_a:
        shorter = min(len(norm_a), len(norm_b))
        longer = max(len(norm_a), len(norm_b))
        ratio = round(max(0.75, shorter / longer), 2)
        return ratio, "substring name match"

    toks_a = _tokenize(norm_a)
    toks_b = _tokenize(norm_b)
    shared = [t for t in toks_a if t in toks_b]
    union_count = len(toks_a) + len(toks_b) - len(shared)
    jaccard = (len(shared) / union_count) if union_count > 0 else 0.0

    max_len = max(len(norm_a), len(norm_b))
    edit_ratio = 1.0 - (_levenshtein_distance(norm_a, norm_b) / max_len)

    best = max(jaccard, edit_ratio * 0.9)
    if shared:
        return round(best, 2), f"shared keywords: {', '.join(shared)}"
    if edit_ratio >= 0.65:
        return round(best, 2), "similar spelling"
    return round(best, 2), ""


def _parse_date(date_str: str) -> Optional[datetime]:
    try:
        return datetime.strptime(str(date_str).strip(), "%Y-%m-%d")
    except ValueError:
        return None


class CategoryMatcher:
    """Indexes active FOUND items by category using a custom HashTable."""

    def __init__(self, capacity: int = 11) -> None:
        self.category_table = HashTable(capacity=capacity)

    def clear(self) -> None:
        self.category_table.clear()

    def index_found_item(self, record: Dict[str, Any]) -> None:
        if normalize_key(record.get("report_type", "")) == "found" and normalize_key(record.get("status", "active")) == "active":
            self.category_table.insert(record.get("category", "Other"), dict(record))

    def remove_found_item(self, item_id: str, category: str) -> bool:
        target = str(item_id).strip().upper()
        return self.category_table.remove_value(
            category,
            lambda rec: str(rec.get("id", "")).strip().upper() == target,
        )

    def find_matches(self, lost_item: Dict[str, Any], min_score: int = 35) -> Dict[str, Any]:
        """Find potential found-item matches for a lost item record."""
        category = lost_item.get("category", "")
        bucket_lookup = self.category_table.get(category)
        candidates: List[Dict[str, Any]] = bucket_lookup["values"]

        lost_name = lost_item.get("item_name", "")
        lost_loc = normalize_key(lost_item.get("location", ""))
        lost_loc_tokens = _tokenize(lost_loc)
        lost_desc_tokens = _tokenize(lost_item.get("description", ""))
        lost_date = _parse_date(lost_item.get("date", ""))

        scored: List[Dict[str, Any]] = []
        for candidate in candidates:
            if normalize_key(candidate.get("status", "active")) != "active":
                continue

            score = 0
            reasons: List[str] = [f"Same category ({candidate.get('category')})"]
            score += 20  # Category bucket match base points

            # Rule 1: Item name similarity (up to 45 points)
            name_sim, name_reason = compute_name_similarity(lost_name, candidate.get("item_name", ""))
            if name_sim >= 0.35:
                pts = int(round(name_sim * 45))
                score += pts
                pct = int(round(name_sim * 100))
                reasons.append(f"Name similarity {pct}% ({name_reason})")

            # Rule 2: Location match / overlap (up to 20 points)
            cand_loc = normalize_key(candidate.get("location", ""))
            cand_loc_tokens = _tokenize(cand_loc)
            if lost_loc and cand_loc:
                if lost_loc == cand_loc:
                    score += 20
                    reasons.append(f"Exact location match ({candidate.get('location')})")
                elif lost_loc in cand_loc or cand_loc in lost_loc:
                    score += 15
                    reasons.append(f"Nearby/similar location ({candidate.get('location')})")
                else:
                    shared_loc = [t for t in lost_loc_tokens if t in cand_loc_tokens]
                    if shared_loc:
                        score += 10
                        reasons.append(f"Shared location area ({', '.join(shared_loc)})")

            # Rule 3: Date proximity (up to 15 points)
            cand_date = _parse_date(candidate.get("date", ""))
            if lost_date and cand_date:
                delta_days = (cand_date - lost_date).days
                if 0 <= delta_days <= 3:
                    score += 15
                    day_lbl = "same day" if delta_days == 0 else f"{delta_days} day(s) after lost"
                    reasons.append(f"Close date ({day_lbl})")
                elif 4 <= delta_days <= 10:
                    score += 10
                    reasons.append(f"Found {delta_days} days after lost date")
                elif -2 <= delta_days < 0:
                    score += 8
                    reasons.append(f"Found {abs(delta_days)} day(s) before reported date")

            # Rule 4: Bonus description token overlap (up to 10 points, capped at 100 total)
            cand_desc_tokens = _tokenize(candidate.get("description", ""))
            shared_desc = [t for t in lost_desc_tokens if t in cand_desc_tokens]
            if shared_desc:
                score += min(10, len(shared_desc) * 3)
                reasons.append(f"Description overlap ({', '.join(shared_desc[:4])})")

            score = min(100, score)
            # Require meaningful evidence beyond category alone.
            if score >= min_score and len(reasons) >= 2:
                scored.append(
                    {
                        "score": score,
                        "reasons": reasons,
                        "item": dict(candidate),
                    }
                )

        sorted_res = insertion_sort(scored, sort_by="score", order="desc")
        return {
            "lost_item": dict(lost_item),
            "category_bucket_index": bucket_lookup["bucket_index"],
            "bucket_comparisons": bucket_lookup["comparisons"],
            "candidates_scanned": len(candidates),
            "match_count": len(sorted_res["items"]),
            "matches": sorted_res["items"],
            "elapsed_us": bucket_lookup["elapsed_us"],
            "disclaimer": DISCLAIMER,
            "time_complexity": "O(1) avg bucket lookup + O(k) candidate scan",
            "space_complexity": "O(m + f) where f = active found items",
        }
