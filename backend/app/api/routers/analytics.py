from typing import Annotated

from fastapi import APIRouter, Body, Query
from starlette.concurrency import run_in_threadpool

from backend.app.api.dependencies import DatabasePath
from backend.app.api.schemas.analytics import (
    Dashboard,
    Period,
    ReceiptIn,
    Recorded,
    SaleIn,
)
from backend.app.application.services import analytics
from backend.app.domain.accounting import Operation

router = APIRouter(prefix="/api")


@router.get("/dashboard", response_model=Dashboard)
async def dashboard(
    path: DatabasePath, period: Annotated[Period, Query()]
) -> Dashboard:
    data = await run_in_threadpool(analytics.dashboard, path, period.start, period.end)
    return Dashboard.model_validate(data)


@router.post("/operations", response_model=Recorded)
async def record(
    path: DatabasePath, body: Annotated[SaleIn | ReceiptIn, Body(discriminator="kind")]
) -> Recorded:
    op = Operation(**body.model_dump())
    return Recorded(id=await run_in_threadpool(analytics.record, path, op))
