"""
Project Repository — all database operations for projects and project_members.
"""
import uuid

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.project_management.models import Project, ProjectMember


class ProjectRepository:
    """Data access layer for the projects and project_members tables."""

    async def create(
        self, db: AsyncSession, project_name: str, description: str | None, owner_id: uuid.UUID
    ) -> Project:
        project = Project(
            project_name=project_name,
            description=description,
            owner_id=owner_id,
        )
        db.add(project)
        await db.flush()
        await db.refresh(project)
        return project

    async def get_by_id(self, db: AsyncSession, project_id: uuid.UUID) -> Project | None:
        result = await db.execute(
            select(Project).where(Project.project_id == project_id)
        )
        return result.scalar_one_or_none()

    async def list_projects(
        self,
        db: AsyncSession,
        offset: int = 0,
        limit: int = 20,
        status: str | None = None,
        owner_id: uuid.UUID | None = None,
    ) -> tuple[list[Project], int]:
        query = select(Project)
        count_query = select(func.count()).select_from(Project)

        filters = []
        if status:
            filters.append(Project.status == status)
        if owner_id:
            filters.append(Project.owner_id == owner_id)

        if filters:
            query = query.where(and_(*filters))
            count_query = count_query.where(and_(*filters))

        total = (await db.execute(count_query)).scalar_one()
        query = query.offset(offset).limit(limit).order_by(Project.created_at.desc())
        projects = list((await db.execute(query)).scalars().all())
        return projects, total

    async def update(self, db: AsyncSession, project: Project, **kwargs) -> Project:
        for key, value in kwargs.items():
            if value is not None and hasattr(project, key):
                setattr(project, key, value)
        await db.flush()
        await db.refresh(project)
        return project

    async def delete(self, db: AsyncSession, project: Project) -> None:
        await db.delete(project)
        await db.flush()

    # ─── Member Operations ─────────────────────────────────────────────────────
    async def add_member(
        self, db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID, role: str
    ) -> ProjectMember:
        member = ProjectMember(project_id=project_id, user_id=user_id, role=role)
        db.add(member)
        await db.flush()
        await db.refresh(member)
        return member

    async def get_member(
        self, db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID
    ) -> ProjectMember | None:
        result = await db.execute(
            select(ProjectMember).where(
                and_(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def remove_member(self, db: AsyncSession, member: ProjectMember) -> None:
        await db.delete(member)
        await db.flush()

    async def is_member(
        self, db: AsyncSession, project_id: uuid.UUID, user_id: uuid.UUID
    ) -> bool:
        member = await self.get_member(db, project_id, user_id)
        return member is not None
