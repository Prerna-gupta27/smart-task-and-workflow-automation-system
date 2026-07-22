"""
Data Structure: Stack (LIFO)

Used to maintain task activity history and support rollback operations.

Use cases:
  - Task status changes (undo last state)
  - Task updates audit trail
  - Activity tracking per task session
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Generic, TypeVar

T = TypeVar("T")


@dataclass
class StackEntry:
    """A single entry in the task history stack."""
    data: Any
    timestamp: datetime = field(default_factory=datetime.utcnow)
    operation: str = "update"       # e.g. 'status_change', 'assignment', 'edit'


class TaskHistoryStack(Generic[T]):
    """
    LIFO stack implemented with a Python list.

    Time Complexity:
      push:   O(1) amortised
      pop:    O(1)
      peek:   O(1)
      size:   O(1)
    """

    def __init__(self, max_size: int = 50) -> None:
        self._stack: list[T] = []
        self.max_size = max_size

    def push(self, item: T) -> None:
        """Push an item onto the top of the stack.
        
        If max_size is reached, the oldest (bottom) item is discarded
        to prevent unbounded memory growth.
        """
        if len(self._stack) >= self.max_size:
            self._stack.pop(0)  # remove oldest
        self._stack.append(item)

    def pop(self) -> T:
        """Remove and return the top item."""
        if self.is_empty():
            raise IndexError("pop from empty stack")
        return self._stack.pop()

    def peek(self) -> T:
        """Return the top item without removing it."""
        if self.is_empty():
            raise IndexError("peek from empty stack")
        return self._stack[-1]

    def is_empty(self) -> bool:
        """Return True if the stack has no items."""
        return len(self._stack) == 0

    def size(self) -> int:
        """Return the number of items on the stack."""
        return len(self._stack)

    def history(self) -> list[T]:
        """Return all items newest-first (non-destructive)."""
        return list(reversed(self._stack))

    def clear(self) -> None:
        """Remove all items."""
        self._stack.clear()

    def __repr__(self) -> str:
        return f"TaskHistoryStack(size={self.size()}, max={self.max_size})"


# ─── Per-task in-memory stacks (keyed by task_id string) ──────────────────────
# In a multi-worker environment persist these to Redis instead.
_task_stacks: dict[str, TaskHistoryStack] = {}


def get_task_stack(task_id: str) -> TaskHistoryStack:
    """Return (or create) the history stack for a given task."""
    if task_id not in _task_stacks:
        _task_stacks[task_id] = TaskHistoryStack()
    return _task_stacks[task_id]
