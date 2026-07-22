"""
Pydantic schemas for Task Management.
"""
import uuid
from datetime import date, datetime

from pydantic import BaseModel

from app.common.constants import TaskPriority, TaskStatus


# ─── Request Schemas ───────────────────────────────────────────────────────────
class CreateTaskRequest(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    assigned_to: uuid.UUID | None = None
    due_date: date | None = None


class UpdateTaskRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: TaskPriority | None = None
    assigned_to: uuid.UUID | None = None
    due_date: date | None = None


# ─── Response Schemas ──────────────────────────────────────────────────────────
class TaskHistoryResponse(BaseModel):
    model_config = {"from_attributes": True}

    history_id: uuid.UUID
    task_id: uuid.UUID
    changed_by: uuid.UUID | None
    old_status: TaskStatus | None
    new_status: TaskStatus
    updated_at: datetime


class TaskResponse(BaseModel):
    model_config = {"from_attributes": True}

    task_id: uuid.UUID
    project_id: uuid.UUID
    assigned_to: uuid.UUID | None
    title: str
    description: str | None
    priority: TaskPriority
    status: TaskStatus
    due_date: date | None
    created_at: datetime
    history: list[TaskHistoryResponse] = []


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
