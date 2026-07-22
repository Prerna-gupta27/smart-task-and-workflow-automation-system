"""
Reporting Router — /api/reports endpoints (Admin/Manager only).
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.common.dependencies import CurrentUser, DBSession, require_manager_or_admin
from app.reporting_service.schemas import (
    ProductivityReportResponse,
    ProjectStatusReportResponse,
    TaskDistributionReportResponse,
    TeamPerformanceReportResponse,
)
from app.reporting_service.service import ReportingService

router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
    dependencies=[Depends(require_manager_or_admin())],
)
report_service = ReportingService()


@router.get(
    "/productivity",
    response_model=ProductivityReportResponse,
    summary="Employee productivity report",
)
async def productivity_report(
    db: DBSession,
    current_user: CurrentUser,
    project_id: Optional[uuid.UUID] = Query(default=None, description="Filter by project"),
) -> ProductivityReportResponse:
    """
    Per-employee task completion rates and workload distribution.
    Optionally filtered to a specific project.
    """
    return await report_service.employee_productivity_report(
        db, str(project_id) if project_id else None
    )


@router.get(
    "/team-performance",
    response_model=TeamPerformanceReportResponse,
    summary="Team performance report by project",
)
async def team_performance_report(
    db: DBSession,
    current_user: CurrentUser,
) -> TeamPerformanceReportResponse:
    """Completion rates and overdue task counts per project."""
    return await report_service.team_performance_report(db)


@router.get(
    "/project-status",
    response_model=ProjectStatusReportResponse,
    summary="Project status and completion overview",
)
async def project_status_report(
    db: DBSession,
    current_user: CurrentUser,
) -> ProjectStatusReportResponse:
    """High-level view of all projects with task completion percentages."""
    return await report_service.project_status_report(db)


@router.get(
    "/task-distribution",
    response_model=TaskDistributionReportResponse,
    summary="Task distribution by priority and status",
)
async def task_distribution_report(
    db: DBSession,
    current_user: CurrentUser,
) -> TaskDistributionReportResponse:
    """Breakdown of tasks across priority levels and status categories."""
    return await report_service.task_distribution_report(db)
