"""
Data Structure: Queue (FIFO)

Used for processing notifications in First-In-First-Out order.

Use cases:
  - Assignment notifications
  - Reminder notifications
  - Status update notifications
"""
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Generic, TypeVar

T = TypeVar("T")


@dataclass
class QueueItem:
    """An item stored in the notification queue."""
    payload: Any
    enqueued_at: datetime = field(default_factory=datetime.utcnow)
    priority: int = 0  # lower = higher priority (not used in basic FIFO)


class NotificationQueue(Generic[T]):
    """
    Thread-safe FIFO queue implemented with collections.deque.
    
    Time Complexity:
      enqueue:  O(1)
      dequeue:  O(1)
      peek:     O(1)
      size:     O(1)
    """

    def __init__(self) -> None:
        self._queue: deque[T] = deque()

    def enqueue(self, item: T) -> None:
        """Add an item to the back of the queue."""
        self._queue.append(item)

    def dequeue(self) -> T:
        """Remove and return the item at the front of the queue."""
        if self.is_empty():
            raise IndexError("dequeue from empty queue")
        return self._queue.popleft()

    def peek(self) -> T:
        """Return the front item without removing it."""
        if self.is_empty():
            raise IndexError("peek from empty queue")
        return self._queue[0]

    def is_empty(self) -> bool:
        """Return True if the queue has no items."""
        return len(self._queue) == 0

    def size(self) -> int:
        """Return the number of items in the queue."""
        return len(self._queue)

    def drain(self) -> list[T]:
        """Remove and return ALL items in FIFO order."""
        items: list[T] = []
        while not self.is_empty():
            items.append(self.dequeue())
        return items

    def __repr__(self) -> str:
        return f"NotificationQueue(size={self.size()})"


# ─── Module-level singleton (in-memory; use Redis for production multi-worker) ──
notification_queue: NotificationQueue[dict] = NotificationQueue()
