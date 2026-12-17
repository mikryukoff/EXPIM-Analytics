from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from backend.app.api.exception_handlers import register_exception_handlers
from backend.app.api.middleware.cache_control import register_cache_control
from backend.app.api.middleware.local import headers, local_only
from backend.app.api.middleware.request_logging import request_logging
from backend.app.api.routers.analytics import router as analytics_router
from backend.app.api.routers.health import router as health_router
from backend.app.api.schemas.error_response import ErrorResponse
from backend.app.application.health import check_ready
from backend.app.application.services.analytics import initialize
from backend.app.config import get_config
from backend.app.shared.logging_config import (
    get_logger,
    setup_logger,
)

BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logger()
    log = get_logger()
    try:
        await run_in_threadpool(initialize, app.state.database_path)
        await check_ready(app.state.database_path)
        log.info("App startup completed")
        yield
    finally:
        log.info("App shutdown")


def create_app(database_path: Path | None = None) -> FastAPI:
    config = get_config()
    application = FastAPI(
        title=config.app.project_name,
        version=config.app.version,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        responses={
            code: {"model": ErrorResponse}
            for code in (400, 401, 403, 404, 409, 422, 429, 500, 503)
        },
    )

    application.state.database_path = (
        database_path or Path(config.user_data.base_path) / "expim.sqlite3"
    )
    register_cache_control(application)
    application.middleware("http")(local_only)
    application.middleware("http")(request_logging)
    application.middleware("http")(headers)

    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(analytics_router)
    application.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True))

    return application


app = create_app()
