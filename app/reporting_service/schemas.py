"""
Pydantic schemas for Reporting Service.
"""
from pydantic import BaseModel


class EmployeeProductivityItem(BaseModel):
    user_id: str
    name: str
    email: str
    total_tasks: int
    completed_tasks: int
    in_progress_tasks: int
    pending_tasks: int
    completion_rate: float       # percentage


class TeamPerformanceItem(BaseModel):
    project_id: str
    project_name: str
    total_tasks: int
    completed_tasks: int
    overdue_tasks: int
    completion_rate: float


class ProjectStatusItem(BaseModel):
    project_id: str
    project_name: str
    status: str
    owner_id: str
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    completion_percentage: float


class TaskDistributionItem(BaseModel):
    priority: str
    count: int
    percentage: float


class ProductivityReportResponse(BaseModel):
    report_type: str = "employee_productivity"
    generated_at: str
    total_employees: int
    data: list[EmployeeProductivityItem]


class TeamPerformanceReportResponse(BaseModel):
    report_type: str = "team_performance"
    generated_at: str
    total_projects: int
    data: list[TeamPerformanceItem]


class ProjectStatusReportResponse(BaseModel):
    report_type: str = "project_status"
    generated_at: str
    data: list[ProjectStatusItem]


class TaskDistributionReportResponse(BaseModel):
    report_type: str = "task_distribution"
    generated_at: str
    total_tasks: int
    by_priority: list[TaskDistributionItem]
    by_status: list[dict]
