"""
Task Repository — all database operations for tasks and task_history.
"""
import uuid
from datetime import date

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.task_management.models import Task, TaskHistory


class TaskRepository:
    """Data access layer for the tasks and task_history tables."""

    async def create(
        self,
        db: AsyncSession,
        project_id: uuid.UUID,
        title: str,
        description: str | None,
        priority: str,
        assigned_to: uuid.UUID | None,
        due_date: date | None,
    ) -> Task:
        task = Task(
            project_id=project_id,
            title=title,
            description=description,
            priority=priority,
            assigned_to=assigned_to,
            due_date=due_date,
        )
        db.add(task)
        await db.flush()
        await db.refresh(task)
        return task

    async def get_by_id(self, db: AsyncSession, task_id: uuid.UUID) -> Task | None:
        result = await db.execute(select(Task).where(Task.task_id == task_id))
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 20,
        project_id: uuid.UUID | None = None,
        assigned_to: uuid.UUID | None = None,
        status: str | None = None,
        priority: str | None = None,
    ) -> tuple[list[Task], int]:
        query = select(Task)
        count_query = select(func.count()).select_from(Task)

        filters = []
        if project_id:
            filters.append(Task.project_id == project_id)
        if assigned_to:
            filters.append(Task.assigned_to == assigned_to)
        if status:
            filters.append(Task.status == status)
        if priority:
            filters.append(Task.priority == priority)

        if filters:
            query = query.where(and_(*filters))
            count_query = count_query.where(and_(*filters))

        total = (await db.execute(count_query)).scalar_one()
        query = query.offset(offset).limit(limit).order_by(Task.created_at.desc())
        tasks = list((await db.execute(query)).scalars().all())
        return tasks, total

    async def update(self, db: AsyncSession, task: Task, **kwargs) -> Task:
        for key, value in kwargs.items():
            if value is not None and hasattr(task, key):
                setattr(task, key, value)
        await db.flush()
        await db.refresh(task)
        return task

    async def delete(self, db: AsyncSession, task: Task) -> None:
        await db.delete(task)
        await db.flush()

    # ─── History Operations ────────────────────────────────────────────────────
    async def record_history(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        old_status: str | None,
        new_status: str,
        changed_by: uuid.UUID,
    ) -> TaskHistory:
        history = TaskHistory(
            task_id=task_id,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
        )
        db.add(history)
        await db.flush()
        await db.refresh(history)
        return history

    async def get_history(
        self, db: AsyncSession, task_id: uuid.UUID
    ) -> list[TaskHistory]:
        result = await db.execute(
            select(TaskHistory)
            .where(TaskHistory.task_id == task_id)
            .order_by(TaskHistory.updated_at.desc())
        )
        return list(result.scalars().all())

    async def get_tasks_due_soon(
        self, db: AsyncSession, due_before: date
    ) -> list[Task]:
        """Return tasks due on or before due_before that are not completed/cancelled."""
        result = await db.execute(
            select(Task).where(
                and_(
                    Task.due_date <= due_before,
                    Task.status.notin_(["completed", "cancelled"]),
                    Task.assigned_to.isnot(None),
                )
            )
        )
        return list(result.scalars().all())
