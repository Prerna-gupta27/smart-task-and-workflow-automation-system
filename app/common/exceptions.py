"""
Centralized exception classes and FastAPI exception handlers.
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


# ─── Base Application Exception ────────────────────────────────────────────────
class STWASException(Exception):
    """Base exception for all STWAS errors."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "INTERNAL_ERROR",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


# ─── Auth Exceptions ───────────────────────────────────────────────────────────
class UnauthorizedException(STWASException):
    def __init__(self, message: str = "Not authenticated") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED")


class ForbiddenException(STWASException):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "FORBIDDEN")


class InvalidTokenException(STWASException):
    def __init__(self, message: str = "Invalid or expired token") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "INVALID_TOKEN")


# ─── Resource Exceptions ───────────────────────────────────────────────────────
class NotFoundException(STWASException):
    def __init__(self, resource: str = "Resource", resource_id: str | None = None) -> None:
        msg = f"{resource} not found"
        if resource_id:
            msg = f"{resource} with id '{resource_id}' not found"
        super().__init__(msg, status.HTTP_404_NOT_FOUND, "NOT_FOUND")


class AlreadyExistsException(STWASException):
    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "ALREADY_EXISTS")


# ─── Validation & Business Logic ──────────────────────────────────────────────
class ValidationException(STWASException):
    def __init__(self, message: str = "Validation failed") -> None:
        super().__init__(message, status.HTTP_422_UNPROCESSABLE_ENTITY, "VALIDATION_ERROR")


class InvalidWorkflowTransitionException(STWASException):
    def __init__(self, from_status: str, to_status: str) -> None:
        msg = f"Invalid transition from '{from_status}' to '{to_status}'"
        super().__init__(msg, status.HTTP_400_BAD_REQUEST, "INVALID_TRANSITION")


class DatabaseException(STWASException):
    def __init__(self, message: str = "Database error occurred") -> None:
        super().__init__(message, status.HTTP_500_INTERNAL_SERVER_ERROR, "DATABASE_ERROR")


# ─── FastAPI Exception Handlers ────────────────────────────────────────────────
def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the FastAPI app."""

    @app.exception_handler(STWASException)
    async def stwas_exception_handler(request: Request, exc: STWASException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "error_code": exc.error_code,
                "message": exc.message,
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. Please try again later.",
            },
        )
