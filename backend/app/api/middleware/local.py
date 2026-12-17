"""Ограничения локального API до чтения JSON фреймворком."""

import re
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from backend.app.api.schemas.error_response import ErrorResponse

LIMIT = 8192


def reject(request: Request, status: int, error: str, message: str) -> JSONResponse:
    response = ErrorResponse(
        error=error,
        message=message,
        status_code=status,
        request_id=request.state.request_id,
    )
    return JSONResponse(response.model_dump(), status_code=status)


async def local_only(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    host = request.headers.get("host", "")
    if len(request.headers.getlist("host")) != 1 or not re.fullmatch(
        r"(127\.0\.0\.1|localhost)(:\d{1,5})?", host
    ):
        return reject(request, 400, "invalid_host", "Недопустимый адрес сервера.")
    size = request.headers.get("content-length", "0")
    if (
        "transfer-encoding" in request.headers
        or not size.isdecimal()
        or len(size) > 5
        or int(size) > LIMIT
    ):
        return reject(request, 413, "payload_too_large", "Слишком большой запрос.")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origins = request.headers.getlist("origin")
        if origins and origins != [f"{request.url.scheme}://{host}"]:
            return reject(
                request, 403, "invalid_origin", "Недопустимый источник запроса."
            )
        media = (
            request.headers.get("content-type", "").partition(";")[0].strip().lower()
        )
        if media != "application/json":
            return reject(request, 415, "invalid_format", "Ожидается JSON.")
        if "content-length" not in request.headers:
            return reject(request, 411, "length_required", "Укажите размер запроса.")
    return await call_next(request)


async def headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    response.headers.update(
        {
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
        }
    )
    return response
