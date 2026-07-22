"""
Tests for Workflow Engine — state transition validation.
"""
import pytest

from app.workflow_engine.transitions import (
    describe_transitions,
    get_allowed_transitions,
    is_valid_transition,
)
from app.common.constants import TaskStatus


class TestWorkflowTransitions:
    def test_pending_to_in_progress_valid(self):
        assert is_valid_transition(TaskStatus.PENDING, TaskStatus.IN_PROGRESS)

    def test_pending_to_completed_invalid(self):
        assert not is_valid_transition(TaskStatus.PENDING, TaskStatus.COMPLETED)

    def test_in_progress_to_review_valid(self):
        assert is_valid_transition(TaskStatus.IN_PROGRESS, TaskStatus.REVIEW)

    def test_in_progress_to_pending_rollback_valid(self):
        assert is_valid_transition(TaskStatus.IN_PROGRESS, TaskStatus.PENDING)

    def test_review_to_completed_valid(self):
        assert is_valid_transition(TaskStatus.REVIEW, TaskStatus.COMPLETED)

    def test_review_to_in_progress_rework_valid(self):
        assert is_valid_transition(TaskStatus.REVIEW, TaskStatus.IN_PROGRESS)

    def test_completed_is_terminal(self):
        allowed = get_allowed_transitions(TaskStatus.COMPLETED)
        assert len(allowed) == 0

    def test_cancelled_is_terminal(self):
        allowed = get_allowed_transitions(TaskStatus.CANCELLED)
        assert len(allowed) == 0

    def test_any_non_terminal_can_be_cancelled(self):
        assert is_valid_transition(TaskStatus.PENDING, TaskStatus.CANCELLED)
        assert is_valid_transition(TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED)
        assert is_valid_transition(TaskStatus.REVIEW, TaskStatus.CANCELLED)

    def test_describe_transitions_returns_all_states(self):
        table = describe_transitions()
        for status in [TaskStatus.PENDING, TaskStatus.IN_PROGRESS, TaskStatus.REVIEW,
                       TaskStatus.COMPLETED, TaskStatus.CANCELLED]:
            assert status in table

    def test_get_allowed_from_pending(self):
        allowed = get_allowed_transitions(TaskStatus.PENDING)
        assert TaskStatus.IN_PROGRESS in allowed
        assert TaskStatus.CANCELLED in allowed
        assert TaskStatus.COMPLETED not in allowed
