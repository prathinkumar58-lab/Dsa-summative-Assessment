"""F5: FIFO Queue for processing pending item claims from scratch.

Implemented using linked nodes with front and rear pointers (O(1) enqueue/dequeue).
"""

from __future__ import annotations

from typing import Any, Dict, Iterator, List, Optional


class QueueNode:
    """Single node in the FIFO claim queue."""

    def __init__(self, data: Dict[str, Any], next_node: Optional[QueueNode] = None) -> None:
        self.data: Dict[str, Any] = dict(data)
        self.next: Optional[QueueNode] = next_node


class ClaimQueue:
    """First-In, First-Out (FIFO) Queue for pending claim verification.

    Time Complexity:
        - enqueue: O(1)
        - dequeue: O(1)
        - peek: O(1)
        - to_list: O(n)
    Space Complexity: O(n)
    """

    def __init__(self) -> None:
        self.front: Optional[QueueNode] = None
        self.rear: Optional[QueueNode] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        current = self.front
        while current is not None:
            yield dict(current.data)
            current = current.next

    def is_empty(self) -> bool:
        return self.front is None

    def size(self) -> int:
        return self._size

    def clear(self) -> None:
        self.front = None
        self.rear = None
        self._size = 0

    def enqueue(self, claim: Dict[str, Any]) -> Dict[str, Any]:
        """Add a claim request to the rear of the queue in O(1) time."""
        node = QueueNode(claim)
        if self.rear is None:
            self.front = node
            self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self._size += 1
        return dict(node.data)

    def dequeue(self) -> Optional[Dict[str, Any]]:
        """Remove and return the oldest (front) claim in O(1) time."""
        if self.front is None:
            return None
        node = self.front
        self.front = node.next
        if self.front is None:
            self.rear = None
        node.next = None
        self._size -= 1
        return dict(node.data)

    def peek(self) -> Optional[Dict[str, Any]]:
        """Return the front claim without removing it."""
        if self.front is None:
            return None
        return dict(self.front.data)

    def to_list(self) -> List[Dict[str, Any]]:
        """Return all queued claims from front (next to review) to rear."""
        result: List[Dict[str, Any]] = []
        current = self.front
        position = 1
        while current is not None:
            entry = dict(current.data)
            entry["queue_position"] = position
            result.append(entry)
            current = current.next
            position += 1
        return result
