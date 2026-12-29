"""CampusFind core Data Structures & Algorithms package.

All structures and algorithms in this package are implemented from scratch
without relying on Python built-in dict/set/sort/deque for the assessed logic.
"""

from .linked_list import ItemLinkedList, ListNode
from .hash_table import HashTable, ChainNode, normalize_key
from .queue import ClaimQueue, QueueNode
from .stack import UndoStack, StackNode
from .search import linear_search_items, hash_lookup_by_id, hash_lookup_by_name
from .sorting import bubble_sort, insertion_sort, compare_sorts
from .matching import CategoryMatcher, compute_name_similarity

__all__ = [
    "ItemLinkedList",
    "ListNode",
    "HashTable",
    "ChainNode",
    "normalize_key",
    "ClaimQueue",
    "QueueNode",
    "UndoStack",
    "StackNode",
    "linear_search_items",
    "hash_lookup_by_id",
    "hash_lookup_by_name",
    "bubble_sort",
    "insertion_sort",
    "compare_sorts",
    "CategoryMatcher",
    "compute_name_similarity",
]
