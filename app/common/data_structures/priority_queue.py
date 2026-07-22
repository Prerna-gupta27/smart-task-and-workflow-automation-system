"""
Data Structure: Priority Queue (Min-Heap)

Used to prioritize tasks based on urgency so the most critical tasks
are always processed / surfaced first.

Priority Levels:
  Critical → weight 0  (highest priority)
  High     → weight 1
  Medium   → weight 2
  Low      → weight 3  (lowest priority)
"""
import heapq
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from app.common.constants import PRIORITY_WEIGHTS, TaskPriority


@dataclass(order=True)
class PriorityTask:
    """
    Heap node wrapping a task for priority ordering.

    Ordering: (priority_weight, due_date_ordinal, task_id)
    This ensures ties on priority are broken by due date (earlier = more urgent),
    then by task_id for stability.
    """
    priority_weight: int
    due_date_ordinal: int               # datetime.toordinal()
    task_id: str
    payload: Any = field(compare=False)  # original task data dict


class TaskPriorityQueue:
    """
    Min-heap based priority queue for tasks.

    Time Complexity:
      push_task:              O(log n)
      pop_highest_priority:   O(log n)
      peek:                   O(1)
      size:                   O(1)
    """

    def __init__(self) -> None:
        self._heap: list[PriorityTask] = []

    def push_task(
        self,
        task_id: str,
        priority: TaskPriority | str,
        due_date: datetime | None,
        payload: Any = None,
    ) -> None:
        """Insert a task into the priority queue."""
        weight = PRIORITY_WEIGHTS.get(priority, PRIORITY_WEIGHTS[TaskPriority.LOW])
        # Tasks without a due date get lowest urgency ordinal
        due_ordinal = due_date.toordinal() if due_date else 9_999_999
        node = PriorityTask(
            priority_weight=weight,
            due_date_ordinal=due_ordinal,
            task_id=task_id,
            payload=payload,
        )
        heapq.heappush(self._heap, node)

    def pop_highest_priority(self) -> PriorityTask:
        """Remove and return the highest-priority task."""
        if self.is_empty():
            raise IndexError("pop from empty priority queue")
        return heapq.heappop(self._heap)

    def peek(self) -> PriorityTask:
        """Return the highest-priority task without removing it."""
        if self.is_empty():
            raise IndexError("peek from empty priority queue")
        return self._heap[0]

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def size(self) -> int:
        return len(self._heap)

    def pop_all_sorted(self) -> list[PriorityTask]:
        """Drain all tasks in priority order (destructive)."""
        result: list[PriorityTask] = []
        while not self.is_empty():
            result.append(self.pop_highest_priority())
        return result

    def __repr__(self) -> str:
        return f"TaskPriorityQueue(size={self.size()})"


# ─── Module-level singleton ────────────────────────────────────────────────────
task_priority_queue = TaskPriorityQueue()
