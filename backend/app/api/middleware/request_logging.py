from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request
from starlette.responses import Response

from backend.app.shared.logging_config import get_structured_logger
from backend.app.shared.request_log_context import user_log_key_var


async def request_logging(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    slog = get_structured_logger()
    rid = request.headers.get("X-Request-ID", "")
    if not rid or len(rid) > 100 or not rid.isascii() or not rid.isprintable():
        rid = str(uuid.uuid4())
    request.state.request_id = rid
    user = user_log_key_var.set("unauthenticated")
    token = slog.set_request_id(rid)
    started = time.perf_counter()
    try:
        response = await call_next(request)
        slog.bind_request(rid).bind(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round((time.perf_counter() - started) * 1000, 2),
        ).info("Request handled")
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        slog.reset_request_id(token)
        user_log_key_var.reset(user)
