"""
Workflow Service — validates and executes task state transitions.
Uses Stack (task history) and Queue (status-update notifications).
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import NotificationType
from app.common.data_structures.queue import notification_queue
from app.common.data_structures.stack import get_task_stack
from app.common.exceptions import (
    ForbiddenException,
    InvalidWorkflowTransitionException,
    NotFoundException,
)
from app.common.constants import UserRole
from app.task_management.repository import TaskRepository
from app.task_management.schemas import TaskHistoryResponse, TaskResponse
from app.workflow_engine.transitions import get_allowed_transitions, is_valid_transition

task_repo = TaskRepository()


class WorkflowService:
    """Validates and applies task workflow transitions."""

    async def transition_status(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        new_status: str,
        current_user,
    ) -> TaskResponse:
        """
        Transition a task to a new status.

        Rules:
        - Validates transition against the state machine
        - Records history in DB (TaskHistory) and in-memory Stack
        - Enqueues a status-update notification in the Queue
        """
        task = await task_repo.get_by_id(db, task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))

        # Access control: assignee, manager, or admin can transition
        is_assignee = task.assigned_to and str(task.assigned_to) == str(current_user.user_id)
        if not is_assignee and current_user.role not in (UserRole.ADMIN, UserRole.MANAGER):
            raise ForbiddenException(
                "Only the task assignee, manager, or admin can change task status"
            )

        # Validate transition
        if not is_valid_transition(task.status, new_status):
            raise InvalidWorkflowTransitionException(task.status, new_status)

        old_status = task.status

        # Update task status in DB
        updated_task = await task_repo.update(db, task, status=new_status)

        # Record in DB task_history table
        await task_repo.record_history(
            db,
            task_id=task_id,
            old_status=old_status,
            new_status=new_status,
            changed_by=current_user.user_id,
        )

        # Push to in-memory Stack (per-task history)
        stack = get_task_stack(str(task_id))
        stack.push({
            "action": "status_transition",
            "old_status": old_status,
            "new_status": new_status,
            "by": str(current_user.user_id),
        })

        # Enqueue status-update notification for assignee
        if task.assigned_to:
            notification_queue.enqueue({
                "type": NotificationType.STATUS_UPDATE,
                "user_id": str(task.assigned_to),
                "message": (
                    f"Task '{task.title}' status changed: "
                    f"{old_status} → {new_status}"
                ),
                "task_id": str(task_id),
            })

        return TaskResponse.model_validate(updated_task)

    async def get_task_history(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        current_user,
    ) -> dict:
        """
        Return task history from both:
        - DB (persisted TaskHistory records)
        - In-memory Stack (recent activity, newest first)
        """
        task = await task_repo.get_by_id(db, task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))

        db_history = await task_repo.get_history(db, task_id)

        # In-memory stack (most recent ops in current server session)
        stack = get_task_stack(str(task_id))
        in_memory = stack.history()

        return {
            "task_id": str(task_id),
            "current_status": task.status,
            "allowed_transitions": get_allowed_transitions(task.status),
            "db_history": [TaskHistoryResponse.model_validate(h) for h in db_history],
            "in_memory_stack": in_memory,
        }
