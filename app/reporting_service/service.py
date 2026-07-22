"""
Reporting Service — generates productivity, team performance, and project status reports.
Uses SQLAlchemy aggregate queries against Supabase PostgreSQL.
"""
from datetime import datetime, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.constants import TaskPriority, TaskStatus
from app.project_management.models import Project
from app.reporting_service.schemas import (
    EmployeeProductivityItem,
    ProductivityReportResponse,
    ProjectStatusItem,
    ProjectStatusReportResponse,
    TaskDistributionItem,
    TaskDistributionReportResponse,
    TeamPerformanceItem,
    TeamPerformanceReportResponse,
)
from app.task_management.models import Task
from app.user_management.models import User


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReportingService:
    """Generates all business intelligence reports."""

    async def employee_productivity_report(
        self, db: AsyncSession, project_id: str | None = None
    ) -> ProductivityReportResponse:
        """
        Per-employee task completion statistics.
        Optionally filtered by project.
        """
        # Subquery: task counts per user
        total_q = (
            select(Task.assigned_to, func.count(Task.task_id).label("total_tasks"))
            .where(Task.assigned_to.isnot(None))
        )
        completed_q = (
            select(Task.assigned_to, func.count(Task.task_id).label("completed_tasks"))
            .where(Task.assigned_to.isnot(None), Task.status == TaskStatus.COMPLETED)
        )
        in_progress_q = (
            select(Task.assigned_to, func.count(Task.task_id).label("in_progress_tasks"))
            .where(Task.assigned_to.isnot(None), Task.status == TaskStatus.IN_PROGRESS)
        )
        pending_q = (
            select(Task.assigned_to, func.count(Task.task_id).label("pending_tasks"))
            .where(Task.assigned_to.isnot(None), Task.status == TaskStatus.PENDING)
        )

        if project_id:
            for q in [total_q, completed_q, in_progress_q, pending_q]:
                q = q.where(Task.project_id == project_id)

        # Execute all queries
        total_result = dict((await db.execute(total_q)).all())
        completed_result = dict((await db.execute(completed_q)).all())
        in_progress_result = dict((await db.execute(in_progress_q)).all())
        pending_result = dict((await db.execute(pending_q)).all())

        users = list((await db.execute(select(User).where(User.is_active == True))).scalars().all())

        data = []
        for user in users:
            uid = user.user_id
            total = total_result.get(uid, 0)
            completed = completed_result.get(uid, 0)
            in_prog = in_progress_result.get(uid, 0)
            pending = pending_result.get(uid, 0)
            rate = round((completed / total * 100) if total > 0 else 0.0, 2)

            data.append(EmployeeProductivityItem(
                user_id=str(uid),
                name=user.name,
                email=user.email,
                total_tasks=total,
                completed_tasks=completed,
                in_progress_tasks=in_prog,
                pending_tasks=pending,
                completion_rate=rate,
            ))

        # Sort by completion rate descending
        data.sort(key=lambda x: x.completion_rate, reverse=True)

        return ProductivityReportResponse(
            generated_at=_now_iso(),
            total_employees=len(data),
            data=data,
        )

    async def team_performance_report(self, db: AsyncSession) -> TeamPerformanceReportResponse:
        """Per-project task completion and overdue statistics."""
        from datetime import date

        today = date.today()
        projects = list((await db.execute(select(Project))).scalars().all())
        data = []

        for project in projects:
            pid = project.project_id

            total = (await db.execute(
                select(func.count()).select_from(Task).where(Task.project_id == pid)
            )).scalar_one()

            completed = (await db.execute(
                select(func.count()).select_from(Task).where(
                    Task.project_id == pid, Task.status == TaskStatus.COMPLETED
                )
            )).scalar_one()

            overdue = (await db.execute(
                select(func.count()).select_from(Task).where(
                    Task.project_id == pid,
                    Task.due_date < today,
                    Task.status.notin_([TaskStatus.COMPLETED, TaskStatus.CANCELLED]),
                )
            )).scalar_one()

            data.append(TeamPerformanceItem(
                project_id=str(pid),
                project_name=project.project_name,
                total_tasks=total,
                completed_tasks=completed,
                overdue_tasks=overdue,
                completion_rate=round((completed / total * 100) if total > 0 else 0.0, 2),
            ))

        return TeamPerformanceReportResponse(
            generated_at=_now_iso(),
            total_projects=len(data),
            data=data,
        )

    async def project_status_report(self, db: AsyncSession) -> ProjectStatusReportResponse:
        """High-level project completion overview."""
        projects = list((await db.execute(select(Project))).scalars().all())
        data = []

        for project in projects:
            pid = project.project_id
            total = (await db.execute(
                select(func.count()).select_from(Task).where(Task.project_id == pid)
            )).scalar_one()
            completed = (await db.execute(
                select(func.count()).select_from(Task).where(
                    Task.project_id == pid, Task.status == TaskStatus.COMPLETED
                )
            )).scalar_one()
            pending = (await db.execute(
                select(func.count()).select_from(Task).where(
                    Task.project_id == pid, Task.status == TaskStatus.PENDING
                )
            )).scalar_one()
            in_prog = (await db.execute(
                select(func.count()).select_from(Task).where(
                    Task.project_id == pid, Task.status == TaskStatus.IN_PROGRESS
                )
            )).scalar_one()

            data.append(ProjectStatusItem(
                project_id=str(pid),
                project_name=project.project_name,
                status=project.status,
                owner_id=str(project.owner_id),
                total_tasks=total,
                completed_tasks=completed,
                pending_tasks=pending,
                in_progress_tasks=in_prog,
                completion_percentage=round((completed / total * 100) if total > 0 else 0.0, 2),
            ))

        return ProjectStatusReportResponse(
            generated_at=_now_iso(),
            data=data,
        )

    async def task_distribution_report(self, db: AsyncSession) -> TaskDistributionReportResponse:
        """Task count breakdown by priority and status."""
        total = (await db.execute(select(func.count()).select_from(Task))).scalar_one()

        # By priority
        priority_rows = (await db.execute(
            select(Task.priority, func.count(Task.task_id))
            .group_by(Task.priority)
        )).all()

        by_priority = [
            TaskDistributionItem(
                priority=p,
                count=c,
                percentage=round((c / total * 100) if total > 0 else 0.0, 2),
            )
            for p, c in priority_rows
        ]

        # By status
        status_rows = (await db.execute(
            select(Task.status, func.count(Task.task_id))
            .group_by(Task.status)
        )).all()

        by_status = [
            {
                "status": s,
                "count": c,
                "percentage": round((c / total * 100) if total > 0 else 0.0, 2),
            }
            for s, c in status_rows
        ]

        return TaskDistributionReportResponse(
            generated_at=_now_iso(),
            total_tasks=total,
            by_priority=by_priority,
            by_status=by_status,
        )
