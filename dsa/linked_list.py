"""F1: Singly Linked List for managing active lost and found item records.

Implemented from scratch with explicit Node pointers (head, tail, next).
No Python list is used as the backing store.
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional, Tuple


class ListNode:
    """Single node in the singly linked list holding one item record."""

    def __init__(self, data: Dict[str, Any], next_node: Optional[ListNode] = None) -> None:
        self.data: Dict[str, Any] = dict(data)
        self.next: Optional[ListNode] = next_node


class ItemLinkedList:
    """Singly linked list managing active CampusFind records.

    Time Complexity:
        - append (with tail pointer): O(1)
        - prepend: O(1)
        - find_by_id: O(n)
        - update_by_id: O(n)
        - delete_by_id: O(n)
        - to_list / traverse: O(n)
    Space Complexity: O(n)
    """

    def __init__(self) -> None:
        self.head: Optional[ListNode] = None
        self.tail: Optional[ListNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        current = self.head
        while current is not None:
            yield dict(current.data)
            current = current.next

    def is_empty(self) -> bool:
        return self.head is None

    def clear(self) -> None:
        self.head = None
        self.tail = None
        self._size = 0

    def append(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a new record at the tail in O(1) time."""
        node = ListNode(record)
        if self.tail is None:
            self.head = node
            self.tail = node
        else:
            self.tail.next = node
            self.tail = node
        self._size += 1
        return dict(node.data)

    def prepend(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a new record at the head in O(1) time."""
        node = ListNode(record, next_node=self.head)
        self.head = node
        if self.tail is None:
            self.tail = node
        self._size += 1
        return dict(node.data)

    def find_by_id(self, item_id: str) -> Tuple[Optional[Dict[str, Any]], int]:
        """Traverse from head to locate an item by ID. Returns (record, comparisons)."""
        target = str(item_id).strip().upper()
        current = self.head
        comparisons = 0
        while current is not None:
            comparisons += 1
            if str(current.data.get("id", "")).strip().upper() == target:
                return dict(current.data), comparisons
            current = current.next
        return None, comparisons

    def update_by_id(self, item_id: str, updates: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], int]:
        """Update fields on an existing node in place. Returns (updated_record, comparisons)."""
        target = str(item_id).strip().upper()
        current = self.head
        comparisons = 0
        while current is not None:
            comparisons += 1
            if str(current.data.get("id", "")).strip().upper() == target:
                for key, value in updates.items():
                    if key != "id":
                        current.data[key] = value
                return dict(current.data), comparisons
            current = current.next
        return None, comparisons

    def delete_by_id(self, item_id: str) -> Tuple[Optional[Dict[str, Any]], int]:
        """Unlink and return the node matching item_id. Returns (deleted_record, comparisons)."""
        target = str(item_id).strip().upper()
        prev: Optional[ListNode] = None
        current = self.head
        comparisons = 0

        while current is not None:
            comparisons += 1
            if str(current.data.get("id", "")).strip().upper() == target:
                if prev is None:
                    self.head = current.next
                else:
                    prev.next = current.next
                if current is self.tail:
                    self.tail = prev
                current.next = None
                self._size -= 1
                return dict(current.data), comparisons
            prev = current
            current = current.next

        return None, comparisons

    def to_list(self) -> List[Dict[str, Any]]:
        """Return a snapshot list of all records from head to tail."""
        result: List[Dict[str, Any]] = []
        current = self.head
        while current is not None:
            result.append(dict(current.data))
            current = current.next
        return result

    def preview_chain(self, limit: int = 8) -> List[Dict[str, Any]]:
        """Return head-to-tail node preview for UI visualization."""
        nodes: List[Dict[str, Any]] = []
        current = self.head
        index = 0
        while current is not None and index < limit:
            nodes.append(
                {
                    "index": index,
                    "id": current.data.get("id"),
                    "item_name": current.data.get("item_name"),
                    "report_type": current.data.get("report_type"),
                    "next_id": current.next.data.get("id") if current.next else None,
                }
            )
            current = current.next
            index += 1
        return nodes
