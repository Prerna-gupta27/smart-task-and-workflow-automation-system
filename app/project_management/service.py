"""
Project Service — business logic for project management.
"""
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import ProjectStatus, UserRole
from app.common.data_structures.graph import get_project_graph
from app.common.exceptions import AlreadyExistsException, ForbiddenException, NotFoundException
from app.project_management.repository import ProjectRepository
from app.project_management.schemas import (
    AddMemberRequest,
    CreateProjectRequest,
    ProjectResponse,
    UpdateProjectRequest,
)
from app.user_management.repository import UserRepository

project_repo = ProjectRepository()
user_repo = UserRepository()


class ProjectService:
    """Business logic for project management."""

    async def create_project(
        self, db: AsyncSession, payload: CreateProjectRequest, current_user
    ) -> ProjectResponse:
        project = await project_repo.create(
            db, payload.project_name, payload.description, current_user.user_id
        )
        # Initialize a dependency graph for this project
        get_project_graph(str(project.project_id))
        return ProjectResponse.model_validate(project)

    async def get_project(
        self, db: AsyncSession, project_id: uuid.UUID, current_user
    ) -> ProjectResponse:
        project = await project_repo.get_by_id(db, project_id)
        if not project:
            raise NotFoundException("Project", str(project_id))

        # Access check: must be member, owner, or admin/manager
        is_member = await project_repo.is_member(db, project_id, current_user.user_id)
        if (
            str(project.owner_id) != str(current_user.user_id)
            and not is_member
            and current_user.role not in (UserRole.ADMIN, UserRole.MANAGER)
        ):
            raise ForbiddenException("You are not a member of this project")

        return ProjectResponse.model_validate(project)

    async def list_projects(
        self,
        db: AsyncSession,
        page: int,
        page_size: int,
        status: str | None,
        current_user,
    ) -> dict:
        offset = (page - 1) * page_size
        # Admins/managers see all projects; employees only see their own
        owner_id = None if current_user.role in (UserRole.ADMIN, UserRole.MANAGER) else current_user.user_id
        projects, total = await project_repo.list_projects(db, offset, page_size, status, owner_id)
        total_pages = max(1, (total + page_size - 1) // page_size)
        return {
            "items": [ProjectResponse.model_validate(p) for p in projects],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1,
        }

    async def update_project(
        self,
        db: AsyncSession,
        project_id: uuid.UUID,
        payload: UpdateProjectRequest,
        current_user,
    ) -> ProjectResponse:
        project = await project_repo.get_by_id(db, project_id)
        if not project:
            raise NotFoundException("Project", str(project_id))

        if str(project.owner_id) != str(current_user.user_id) and current_user.role != UserRole.ADMIN:
            raise ForbiddenException("Only the project owner or admin can update this project")

        updated = await project_repo.update(
            db, project,
            project_name=payload.project_name,
            description=payload.description,
            status=payload.status,
        )
        return ProjectResponse.model_validate(updated)

    async def archive_project(
        self, db: AsyncSession, project_id: uuid.UUID, current_user
    ) -> ProjectResponse:
        project = await project_repo.get_by_id(db, project_id)
        if not project:
            raise NotFoundException("Project", str(project_id))

        if str(project.owner_id) != str(current_user.user_id) and current_user.role != UserRole.ADMIN:
            raise ForbiddenException("Only the project owner or admin can archive this project")

        updated = await project_repo.update(db, project, status=ProjectStatus.ARCHIVED)
        return ProjectResponse.model_validate(updated)

    async def add_member(
        self,
        db: AsyncSession,
        project_id: uuid.UUID,
        payload: AddMemberRequest,
        current_user,
    ) -> dict:
        project = await project_repo.get_by_id(db, project_id)
        if not project:
            raise NotFoundException("Project", str(project_id))

        if str(project.owner_id) != str(current_user.user_id) and current_user.role not in (
            UserRole.ADMIN, UserRole.MANAGER
        ):
            raise ForbiddenException("Only the project owner or admin/manager can add members")

        target_user = await user_repo.get_by_id(db, payload.user_id)
        if not target_user:
            raise NotFoundException("User", str(payload.user_id))

        existing = await project_repo.get_member(db, project_id, payload.user_id)
        if existing:
            raise AlreadyExistsException("User is already a member of this project")

        member = await project_repo.add_member(db, project_id, payload.user_id, payload.role)
        return {"success": True, "message": f"User added to project as {payload.role}"}

    async def remove_member(
        self, db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID, current_user
    ) -> dict:
        project = await project_repo.get_by_id(db, project_id)
        if not project:
            raise NotFoundException("Project", str(project_id))

        if str(project.owner_id) != str(current_user.user_id) and current_user.role != UserRole.ADMIN:
            raise ForbiddenException("Only the project owner or admin can remove members")

        member = await project_repo.get_member(db, project_id, user_id)
        if not member:
            raise NotFoundException("Project member")

        await project_repo.remove_member(db, member)
        return {"success": True, "message": "Member removed from project"}

    # ─── Dependency Graph API ──────────────────────────────────────────────────
    def add_task_dependency(
        self, project_id: str, prerequisite_task_id: str, dependent_task_id: str
    ) -> dict:
        graph = get_project_graph(project_id)
        graph.add_dependency(prerequisite_task_id, dependent_task_id)
        return {"success": True, "graph": graph.to_dict()}

    def get_dependency_graph(self, project_id: str) -> dict:
        graph = get_project_graph(project_id)
        return {
            "project_id": project_id,
            "nodes": graph.nodes(),
            "edges": graph.to_dict(),
            "execution_order": graph.topological_sort() if not graph.has_cycle() else [],
        }
