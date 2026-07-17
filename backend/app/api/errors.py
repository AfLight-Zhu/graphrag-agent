"""统一 API 错误响应。"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)


def error_response(
    code: str,
    message: str,
    status_code: int = 400,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    rid = request_id or uuid.uuid4().hex[:16]
    body = {
        "error": {
            "code": code,
            "message": message,
            "details": details,
            "request_id": f"req_{rid}",
        }
    }
    return JSONResponse(status_code=status_code, content=body)


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return error_response(
        exc.code,
        exc.message,
        exc.status_code,
        exc.details,
        getattr(request.state, "request_id", None),
    )
