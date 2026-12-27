"""
Jan Setu · Error Handling
──────────────────────────
Standardised HTTP error responses and exception handlers.
"""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class JanSetuError(Exception):
    """Base exception for all Jan Setu application errors."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status: int = 500):
        self.message = message
        self.code = code
        self.status = status
        super().__init__(message)


class NotFoundError(JanSetuError):
    def __init__(self, resource: str, resource_id: str = ""):
        super().__init__(f"{resource} not found: {resource_id}", "NOT_FOUND", 404)


class ValidationError(JanSetuError):
    def __init__(self, message: str):
        super().__init__(message, "VALIDATION_ERROR", 422)


class AuthError(JanSetuError):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, "UNAUTHORIZED", 401)


class ConsentRequiredError(JanSetuError):
    def __init__(self, action: str):
        super().__init__(f"Explicit consent required for: {action}", "CONSENT_REQUIRED", 403)


class RateLimitError(JanSetuError):
    def __init__(self):
        super().__init__("Too many requests", "RATE_LIMIT", 429)


def _make_handlers(app: FastAPI) -> None:
    @app.exception_handler(JanSetuError)
    async def jan_setu_error_handler(request: Request, exc: JanSetuError):
        return JSONResponse(
            status_code=exc.status,
            content={"error": exc.code, "message": exc.message},
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={"error": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
        )


# Two aliases — both names work
register_error_handlers = _make_handlers
register_handlers = _make_handlers
