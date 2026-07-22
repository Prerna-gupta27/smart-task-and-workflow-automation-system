"""
Project Router — /api/projects endpoints.
"""
import uuid

from fastapi import APIRouter, Depends, Query, status

from app.common.dependencies import CurrentUser, DBSession, require_manager_or_admin
from app.project_management.schemas import (
    AddMemberRequest,
    CreateProjectRequest,
    ProjectListResponse,
    ProjectResponse,
    UpdateProjectRequest,
)
from app.project_management.service import ProjectService

router = APIRouter(prefix="/api/projects", tags=["Projects"])
project_service = ProjectService()


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
    dependencies=[Depends(require_manager_or_admin())],
)
async def create_project(
    payload: CreateProjectRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    return await project_service.create_project(db, payload, current_user)


@router.get(
    "",
    response_model=ProjectListResponse,
    summary="List all projects",
)
async def list_projects(
    db: DBSession,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
) -> ProjectListResponse:
    result = await project_service.list_projects(db, page, page_size, status_filter, current_user)
    return ProjectListResponse(**result)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project details",
)
async def get_project(
    project_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    return await project_service.get_project(db, project_id, current_user)


@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update a project",
)
async def update_project(
    project_id: uuid.UUID,
    payload: UpdateProjectRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    return await project_service.update_project(db, project_id, payload, current_user)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_200_OK,
    summary="Archive a project",
)
async def archive_project(
    project_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    return await project_service.archive_project(db, project_id, current_user)


@router.post(
    "/{project_id}/members",
    status_code=status.HTTP_200_OK,
    summary="Add a member to a project",
)
async def add_member(
    project_id: uuid.UUID,
    payload: AddMemberRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    return await project_service.add_member(db, project_id, payload, current_user)


@router.delete(
    "/{project_id}/members/{user_id}",
    status_code=status.HTTP_200_OK,
    summary="Remove a member from a project",
)
async def remove_member(
    project_id: uuid.UUID,
    user_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    return await project_service.remove_member(db, project_id, user_id, current_user)


@router.get(
    "/{project_id}/dependencies",
    summary="Get task dependency graph for a project",
)
async def get_dependency_graph(
    project_id: uuid.UUID,
    current_user: CurrentUser,
) -> dict:
    return project_service.get_dependency_graph(str(project_id))


@router.post(
    "/{project_id}/dependencies",
    summary="Add a task dependency (prerequisite → dependent)",
    dependencies=[Depends(require_manager_or_admin())],
)
async def add_dependency(
    project_id: uuid.UUID,
    prerequisite_task_id: str,
    dependent_task_id: str,
    current_user: CurrentUser,
) -> dict:
    return project_service.add_task_dependency(str(project_id), prerequisite_task_id, dependent_task_id)
