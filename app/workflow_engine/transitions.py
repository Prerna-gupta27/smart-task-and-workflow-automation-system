"""
Workflow Engine — Valid state transitions for the task state machine.

State Machine:
  PENDING → IN_PROGRESS → REVIEW → COMPLETED
  PENDING → CANCELLED
  IN_PROGRESS → PENDING  (rollback)
  REVIEW → IN_PROGRESS  (rejected, sent back for rework)
  * → CANCELLED         (any non-completed task can be cancelled)

Transition table is defined as:
  {current_status: [allowed_next_statuses]}
"""
from app.common.constants import TaskStatus

# Allowed transitions: status → set of reachable statuses
VALID_TRANSITIONS: dict[str, set[str]] = {
    TaskStatus.PENDING: {
        TaskStatus.IN_PROGRESS,
        TaskStatus.CANCELLED,
    },
    TaskStatus.IN_PROGRESS: {
        TaskStatus.REVIEW,
        TaskStatus.PENDING,       # rollback to pending
        TaskStatus.CANCELLED,
    },
    TaskStatus.REVIEW: {
        TaskStatus.COMPLETED,
        TaskStatus.IN_PROGRESS,   # sent back for rework
        TaskStatus.CANCELLED,
    },
    TaskStatus.COMPLETED: set(),  # terminal state — no further transitions
    TaskStatus.CANCELLED: set(),  # terminal state
}


def is_valid_transition(from_status: str, to_status: str) -> bool:
    """Return True if transitioning from_status → to_status is permitted."""
    return to_status in VALID_TRANSITIONS.get(from_status, set())


def get_allowed_transitions(from_status: str) -> list[str]:
    """Return the list of statuses reachable from from_status."""
    return list(VALID_TRANSITIONS.get(from_status, set()))


def describe_transitions() -> dict[str, list[str]]:
    """Return the full transition table as a serializable dict."""
    return {k: list(v) for k, v in VALID_TRANSITIONS.items()}
