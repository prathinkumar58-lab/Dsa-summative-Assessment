"""F2 & F4: Hash Table implemented from scratch using Separate Chaining.

Uses a fixed-size bucket array of custom linked-list nodes (ChainNode) and a
polynomial rolling hash function. No Python dict is used to store entries.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional


def normalize_key(text: Any) -> str:
    """Normalize a key by trimming, lowercasing, and collapsing internal spaces."""
    if text is None:
        return ""
    parts = str(text).strip().lower().split()
    return " ".join(parts)


class ChainNode:
    """Linked-list node inside a hash table bucket.

    Stores a normalized key alongside a list of associated values so that
    duplicate item names or multiple items in the same category are preserved
    without overwriting earlier records.
    """

    def __init__(self, key: str, value: Any, next_node: Optional[ChainNode] = None) -> None:
        self.key: str = key
        self.values: List[Any] = [value]
        self.next: Optional[ChainNode] = next_node


class HashTable:
    """Separate-chaining hash table supporting multi-value keys.

    Time Complexity:
        - insert / get / remove: O(1) average, O(n) worst-case (all keys collide)
    Space Complexity: O(m + n) where m = bucket capacity, n = stored values
    """

    def __init__(self, capacity: int = 31) -> None:
        if capacity < 1:
            raise ValueError("HashTable capacity must be >= 1")
        self.capacity: int = capacity
        self.buckets: List[Optional[ChainNode]] = [None] * capacity
        self.num_keys: int = 0
        self.num_values: int = 0
        self.collision_count: int = 0

    def _hash(self, raw_key: str) -> int:
        """Polynomial rolling hash mapped into [0, capacity - 1]."""
        key = normalize_key(raw_key)
        hash_val = 0
        prime = 31
        for ch in key:
            hash_val = (hash_val * prime + ord(ch)) % self.capacity
        return hash_val

    def clear(self) -> None:
        self.buckets = [None] * self.capacity
        self.num_keys = 0
        self.num_values = 0
        self.collision_count = 0

    def insert(self, raw_key: str, value: Any) -> Dict[str, Any]:
        """Insert value under normalized raw_key, tracking collisions."""
        key = normalize_key(raw_key)
        index = self._hash(key)
        head = self.buckets[index]

        # Walk the chain to check whether this exact normalized key already exists.
        current = head
        while current is not None:
            if current.key == key:
                current.values.append(value)
                self.num_values += 1
                return {"bucket_index": index, "collision": False, "duplicate_key": True}
            current = current.next

        # New key in this bucket. If bucket already holds another key, it's a collision.
        had_collision = head is not None
        if had_collision:
            self.collision_count += 1

        new_node = ChainNode(key, value, next_node=head)
        self.buckets[index] = new_node
        self.num_keys += 1
        self.num_values += 1
        return {"bucket_index": index, "collision": had_collision, "duplicate_key": False}

    def get(self, raw_key: str) -> Dict[str, Any]:
        """Lookup all values stored for raw_key with detailed instrumentation."""
        start_ns = time.perf_counter_ns()
        key = normalize_key(raw_key)
        index = self._hash(key)

        current = self.buckets[index]
        comparisons = 0
        chain_length = 0
        found_values: List[Any] = []
        found = False

        while current is not None:
            chain_length += 1
            comparisons += 1
            if current.key == key:
                found_values = [dict(v) if isinstance(v, dict) else v for v in current.values]
                found = True
                # Continue counting full chain length only if inspecting; lookup stops here.
                break
            current = current.next

        elapsed_ns = time.perf_counter_ns() - start_ns
        return {
            "found": found,
            "key": key,
            "values": found_values,
            "bucket_index": index,
            "comparisons": comparisons,
            "chain_traversed": chain_length,
            "elapsed_ns": elapsed_ns,
            "elapsed_us": round(elapsed_ns / 1000.0, 3),
            "elapsed_ms": round(elapsed_ns / 1_000_000.0, 6),
        }

    def remove_value(self, raw_key: str, predicate: Callable[[Any], bool]) -> bool:
        """Remove the first value matching predicate(value) under raw_key."""
        key = normalize_key(raw_key)
        index = self._hash(key)
        prev: Optional[ChainNode] = None
        current = self.buckets[index]

        while current is not None:
            if current.key == key:
                for i in range(len(current.values)):
                    if predicate(current.values[i]):
                        del current.values[i]
                        self.num_values -= 1
                        if len(current.values) == 0:
                            if prev is None:
                                self.buckets[index] = current.next
                            else:
                                prev.next = current.next
                            self.num_keys -= 1
                        return True
                return False
            prev = current
            current = current.next

        return False

    def get_stats(self) -> Dict[str, Any]:
        """Expose collision metrics, load factor, and bucket distribution."""
        occupied = 0
        max_chain = 0
        distribution: List[Dict[str, Any]] = []

        for idx in range(self.capacity):
            node = self.buckets[idx]
            keys_in_bucket: List[Dict[str, Any]] = []
            chain_len = 0
            while node is not None:
                chain_len += 1
                keys_in_bucket.append({"key": node.key, "count": len(node.values)})
                node = node.next
            if chain_len > 0:
                occupied += 1
                if chain_len > max_chain:
                    max_chain = chain_len
            distribution.append(
                {
                    "bucket": idx,
                    "chain_length": chain_len,
                    "collision": chain_len > 1,
                    "keys": keys_in_bucket,
                }
            )

        return {
            "capacity": self.capacity,
            "num_keys": self.num_keys,
            "num_values": self.num_values,
            "occupied_buckets": occupied,
            "empty_buckets": self.capacity - occupied,
            "collision_count": self.collision_count,
            "load_factor": round(self.num_keys / self.capacity, 3),
            "max_chain_length": max_chain,
            "buckets": distribution,
        }

    def all_keys(self) -> List[str]:
        """Return all stored normalized keys."""
        keys: List[str] = []
        for idx in range(self.capacity):
            node = self.buckets[idx]
            while node is not None:
                keys.append(node.key)
                node = node.next
        return keys
