"""
Workflow Router — /api/tasks/{id}/status and /api/tasks/{id}/history endpoints.
"""
import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.common.dependencies import CurrentUser, DBSession
from app.task_management.schemas import TaskResponse
from app.workflow_engine.service import WorkflowService
from app.workflow_engine.transitions import describe_transitions

router = APIRouter(prefix="/api/tasks", tags=["Workflow"])
workflow_service = WorkflowService()


class StatusTransitionRequest(BaseModel):
    status: str
    comment: str | None = None


@router.put(
    "/{task_id}/status",
    response_model=TaskResponse,
    summary="Transition a task to a new workflow status",
)
async def update_task_status(
    task_id: uuid.UUID,
    payload: StatusTransitionRequest,
    db: DBSession,
    current_user: CurrentUser,
) -> TaskResponse:
    """
    Validate and apply a workflow status transition.
    
    Allowed transitions:
    - pending → in_progress, cancelled
    - in_progress → review, pending, cancelled
    - review → completed, in_progress, cancelled
    - completed / cancelled → (terminal, no transitions)
    """
    return await workflow_service.transition_status(
        db, task_id, payload.status, current_user
    )


@router.get(
    "/{task_id}/history",
    summary="Get the full transition history of a task",
)
async def get_task_history(
    task_id: uuid.UUID,
    db: DBSession,
    current_user: CurrentUser,
) -> dict:
    """
    Returns both persisted DB history and in-memory Stack history,
    along with allowed next transitions from the current status.
    """
    return await workflow_service.get_task_history(db, task_id, current_user)


@router.get(
    "/workflow/transitions",
    summary="Get all valid workflow state transitions",
    tags=["Workflow"],
)
async def get_transition_table() -> dict:
    """Return the complete workflow state machine transition table."""
    return {
        "transitions": describe_transitions(),
        "description": "Keys are current statuses; values are allowed next statuses.",
    }
