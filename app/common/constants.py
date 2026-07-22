"""
Application-wide constants.
"""
from enum import Enum


# ─── User Roles ────────────────────────────────────────────────────────────────
class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"


# ─── Project Status ────────────────────────────────────────────────────────────
class ProjectStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


# ─── Project Member Role ───────────────────────────────────────────────────────
class ProjectMemberRole(str, Enum):
    MANAGER = "manager"
    MEMBER = "member"


# ─── Task Priority ─────────────────────────────────────────────────────────────
class TaskPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# Priority numeric weights (lower = higher priority) used by the heap
PRIORITY_WEIGHTS: dict[str, int] = {
    TaskPriority.CRITICAL: 0,
    TaskPriority.HIGH: 1,
    TaskPriority.MEDIUM: 2,
    TaskPriority.LOW: 3,
}


# ─── Task Status ───────────────────────────────────────────────────────────────
class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


# ─── Notification Types ────────────────────────────────────────────────────────
class NotificationType(str, Enum):
    ASSIGNMENT = "assignment"
    REMINDER = "reminder"
    STATUS_UPDATE = "status_update"
    GENERAL = "general"


# ─── Notification Status ───────────────────────────────────────────────────────
class NotificationStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


# ─── Cache Keys ────────────────────────────────────────────────────────────────
CACHE_KEY_USER = "user:{user_id}"
CACHE_KEY_PROJECT = "project:{project_id}"
CACHE_KEY_PROJECTS_LIST = "projects:list:{page}:{page_size}"
CACHE_KEY_TASKS_LIST = "tasks:list:{project_id}:{page}:{page_size}"
