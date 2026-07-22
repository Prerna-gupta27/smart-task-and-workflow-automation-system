"""
Pydantic schemas for Project Management.
"""
import uuid
from datetime import datetime

from pydantic import BaseModel

from app.common.constants import ProjectMemberRole, ProjectStatus


# ─── Request Schemas ───────────────────────────────────────────────────────────
class CreateProjectRequest(BaseModel):
    project_name: str
    description: str | None = None


class UpdateProjectRequest(BaseModel):
    project_name: str | None = None
    description: str | None = None
    status: ProjectStatus | None = None


class AddMemberRequest(BaseModel):
    user_id: uuid.UUID
    role: ProjectMemberRole = ProjectMemberRole.MEMBER


# ─── Response Schemas ──────────────────────────────────────────────────────────
class ProjectMemberResponse(BaseModel):
    model_config = {"from_attributes": True}

    member_id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    role: ProjectMemberRole


class ProjectResponse(BaseModel):
    model_config = {"from_attributes": True}

    project_id: uuid.UUID
    project_name: str
    description: str | None
    owner_id: uuid.UUID
    status: ProjectStatus
    created_at: datetime
    members: list[ProjectMemberResponse] = []


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
