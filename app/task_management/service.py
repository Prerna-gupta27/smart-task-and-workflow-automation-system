"""
Task Service — business logic for task management.
Integrates Priority Queue (heap) and Stack (history) data structures.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import NotificationType, TaskStatus, UserRole
from app.common.data_structures.priority_queue import task_priority_queue
from app.common.data_structures.stack import get_task_stack
from app.common.exceptions import ForbiddenException, NotFoundException
from app.project_management.repository import ProjectRepository
from app.task_management.repository import TaskRepository
from app.task_management.schemas import CreateTaskRequest, TaskResponse, UpdateTaskRequest
from app.user_management.repository import UserRepository

task_repo = TaskRepository()
project_repo = ProjectRepository()
user_repo = UserRepository()


class TaskService:
    """Business logic for task management."""

    async def create_task(
        self, db: AsyncSession, payload: CreateTaskRequest, current_user
    ) -> TaskResponse:
        # Verify project exists and user has access
        project = await project_repo.get_by_id(db, payload.project_id)
        if not project:
            raise NotFoundException("Project", str(payload.project_id))

        if current_user.role not in (UserRole.ADMIN, UserRole.MANAGER):
            is_member = await project_repo.is_member(db, payload.project_id, current_user.user_id)
            if not is_member:
                raise ForbiddenException("You must be a project member to create tasks")

        # Verify assignee if provided
        if payload.assigned_to:
            assignee = await user_repo.get_by_id(db, payload.assigned_to)
            if not assignee:
                raise NotFoundException("Assignee user", str(payload.assigned_to))

        task = await task_repo.create(
            db,
            payload.project_id,
            payload.title,
            payload.description,
            payload.priority,
            payload.assigned_to,
            payload.due_date,
        )

        # Push to Priority Queue (for urgent task processing)
        from datetime import datetime
        due_dt = datetime.combine(payload.due_date, datetime.min.time()) if payload.due_date else None
        task_priority_queue.push_task(
            task_id=str(task.task_id),
            priority=payload.priority,
            due_date=due_dt,
            payload={"title": payload.title, "project_id": str(payload.project_id)},
        )

        # Record initial status in history Stack
        stack = get_task_stack(str(task.task_id))
        stack.push({"status": TaskStatus.PENDING, "action": "created"})

        # Enqueue assignment notification if assigned
        if payload.assigned_to:
            from app.common.data_structures.queue import notification_queue
            notification_queue.enqueue({
                "type": NotificationType.ASSIGNMENT,
                "user_id": str(payload.assigned_to),
                "message": f"You have been assigned task: '{payload.title}'",
                "task_id": str(task.task_id),
            })

        return TaskResponse.model_validate(task)

    async def get_task(
        self, db: AsyncSession, task_id: uuid.UUID, current_user
    ) -> TaskResponse:
        task = await task_repo.get_by_id(db, task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))
        return TaskResponse.model_validate(task)

    async def list_tasks(
        self,
        db: AsyncSession,
        page: int,
        page_size: int,
        project_id: uuid.UUID | None,
        assigned_to: uuid.UUID | None,
        status: str | None,
        priority: str | None,
        current_user,
    ) -> dict:
        offset = (page - 1) * page_size

        # Employees only see their own tasks
        if current_user.role == UserRole.EMPLOYEE:
            assigned_to = current_user.user_id

        tasks, total = await task_repo.list_tasks(
            db, offset, page_size, project_id, assigned_to, status, priority
        )
        total_pages = max(1, (total + page_size - 1) // page_size)
        return {
            "items": [TaskResponse.model_validate(t) for t in tasks],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1,
        }

    async def update_task(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        payload: UpdateTaskRequest,
        current_user,
    ) -> TaskResponse:
        task = await task_repo.get_by_id(db, task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))

        # Assignee can update their own task; managers/admins can update any
        is_assignee = str(task.assigned_to) == str(current_user.user_id)
        if not is_assignee and current_user.role not in (UserRole.ADMIN, UserRole.MANAGER):
            raise ForbiddenException("Only the task assignee or admin/manager can update this task")

        # Push change to Stack history
        stack = get_task_stack(str(task_id))
        stack.push({
            "action": "updated",
            "by": str(current_user.user_id),
            "changes": payload.model_dump(exclude_none=True),
        })

        updated = await task_repo.update(
            db, task,
            title=payload.title,
            description=payload.description,
            priority=payload.priority,
            assigned_to=payload.assigned_to,
            due_date=payload.due_date,
        )
        return TaskResponse.model_validate(updated)

    async def delete_task(
        self, db: AsyncSession, task_id: uuid.UUID, current_user
    ) -> dict:
        task = await task_repo.get_by_id(db, task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))

        if current_user.role not in (UserRole.ADMIN, UserRole.MANAGER):
            raise ForbiddenException("Only admin or manager can delete tasks")

        await task_repo.delete(db, task)
        return {"success": True, "message": "Task deleted successfully"}
