"""健康检查路由。"""

from __future__ import annotations

from fastapi import APIRouter

from app.services.tdengine import TimeSeriesStorage

router = APIRouter(prefix="/api", tags=["系统"])


@router.get("/health")
def health() -> dict[str, object]:
    return {"status": "ok", "storage": TimeSeriesStorage().status()}
