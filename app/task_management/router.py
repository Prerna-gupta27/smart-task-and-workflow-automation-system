"""
Task Router — /api/tasks endpoints.
"""
import uuid

from fastapi import APIRouter, Query, status

from app.common.dependencies import CurrentUser, DBSession
from app.task_management.schemas import (
    CreateTaskRequest,
    TaskListResponse,
    TaskResponse,
    UpdateTaskRequest,
)
from app.task_management.service import TaskService

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])
task_service = TaskService()


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
)
async def create_task(
    payload: CreateTaskRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> TaskResponse:
    """Create a task and add it to the Priority Queue + assign notification queue."""
    return await task_service.create_task(db, payload, current_user)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List tasks with optional filters",
)
async def list_tasks(
    db: DBSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    project_id: uuid.UUID | None = Query(default=None),
    assigned_to: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
) -> TaskListResponse:
    result = await task_service.list_tasks(
        db, page, page_size, project_id, assigned_to, status_filter, priority, current_user
    )
    return TaskListResponse(**result)


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get a task by ID",
)
async def get_task(
    task_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> TaskResponse:
    return await task_service.get_task(db, task_id, current_user)


@router.put(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update a task",
)
async def update_task(
    task_id: uuid.UUID,
    payload: UpdateTaskRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> TaskResponse:
    return await task_service.update_task(db, task_id, payload, current_user)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a task",
)
async def delete_task(
    task_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    return await task_service.delete_task(db, task_id, current_user)
