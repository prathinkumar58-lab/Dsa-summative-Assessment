"""F6: LIFO Stack for undoing recently deleted item records from scratch.

Implemented using linked nodes with a top pointer (O(1) push/pop).
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional


class StackNode:
    """Single node in the LIFO undo stack."""

    def __init__(self, data: Dict[str, Any], next_node: Optional[StackNode] = None) -> None:
        self.data: Dict[str, Any] = dict(data)
        self.next: Optional[StackNode] = next_node


class UndoStack:
    """Last-In, First-Out (LIFO) Stack storing deleted item snapshots.

    Time Complexity:
        - push: O(1)
        - pop: O(1)
        - peek: O(1)
        - to_list: O(n)
    Space Complexity: O(n)
    """

    def __init__(self) -> None:
        self.top: Optional[StackNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        current = self.top
        while current is not None:
            yield dict(current.data)
            current = current.next

    def is_empty(self) -> bool:
        return self.top is None

    def size(self) -> int:
        return self._size

    def clear(self) -> None:
        self.top = None
        self._size = 0

    def push(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """Push a deleted record snapshot onto the top of the stack in O(1) time."""
        node = StackNode(record, next_node=self.top)
        self.top = node
        self._size += 1
        return dict(node.data)

    def pop(self) -> Optional[Dict[str, Any]]:
        """Pop and return the most recently deleted record in O(1) time."""
        if self.top is None:
            return None
        node = self.top
        self.top = node.next
        node.next = None
        self._size -= 1
        return dict(node.data)

    def peek(self) -> Optional[Dict[str, Any]]:
        """Inspect the most recently deleted record without removing it."""
        if self.top is None:
            return None
        return dict(self.top.data)

    def to_list(self) -> List[Dict[str, Any]]:
        """Return deleted records ordered from top (most recent) to bottom."""
        result: List[Dict[str, Any]] = []
        current = self.top
        depth = 1
        while current is not None:
            entry = dict(current.data)
            entry["stack_position"] = depth
            result.append(entry)
            current = current.next
            depth += 1
        return result
