"""统计趋势路由 — 按日期聚合各业务实体的数量，供总览页折线图使用。"""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Date, func
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.models.entities import (
    BacktestRun,
    CompanyProfile,
    Dataset,
    DataSource,
    FeatureRule,
    LLMModel,
    LLMTask,
    Prompt,
    Strategy,
    User,
)

router = APIRouter(prefix="/api/stats", tags=["统计趋势"])

# 实体 → (展示名称, 模型类)
_METRIC_MAP = {
    "users": ("用户", User),
    "models": ("大模型", LLMModel),
    "prompts": ("提示词", Prompt),
    "llmTasks": ("大模型任务", LLMTask),
    "companyProfiles": ("公司资料", CompanyProfile),
    "dataSources": ("数据源", DataSource),
    "datasets": ("数据集", Dataset),
    "features": ("特征规则", FeatureRule),
    "strategies": ("策略", Strategy),
    "backtests": ("回测", BacktestRun),
}


def _date_range(days: int):
    end = datetime.utcnow().date()
    start = end - timedelta(days=days - 1)
    return start, end


@router.get("/trends")
def trends(
    days: int = Query(30, ge=1, le=365),
    metrics: str = Query(
        "llmTasks,backtests,companyProfiles,datasets",
        description="逗号分隔的指标 key，见 _METRIC_MAP",
    ),
    _: object = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """返回各指标在最近 N 天内每天的累计数量。

    返回结构：
    {
      "dates": ["2025-06-01", ...],
      "series": [
        {"key": "llmTasks", "label": "大模型任务", "data": [12, 13, ...]},
        ...
      ]
    }
    """
    keys = [k.strip() for k in metrics.split(",") if k.strip() in _METRIC_MAP]
    if not keys:
        keys = ["llmTasks", "backtests"]

    start, end = _date_range(days)
    # 完整日期序列（含无数据日期，填 0 或前值）
    all_dates = [(start + timedelta(days=i)) for i in range((end - start).days + 1)]
    date_labels = [d.isoformat() for d in all_dates]

    series = []
    for key in keys:
        label, model = _METRIC_MAP[key]
        # 按日期分组，统计每天新建数量
        rows = (
            db.query(func.date(model.created_at).label("d"), func.count(model.id).label("c"))
            .filter(model.created_at >= start)
            .group_by(func.date(model.created_at))
            .all()
        )
        daily_map = {str(r.d): int(r.c) for r in rows}
        # 累计数量：从该指标的总数倒推
        total = db.query(func.count(model.id)).scalar() or 0
        # 计算窗口期之前的累计数
        prior_total = total - sum(daily_map.values())
        cumulative = []
        running = prior_total
        for d in all_dates:
            running += daily_map.get(d.isoformat(), 0)
            cumulative.append(running)
        series.append({"key": key, "label": label, "data": cumulative})

    return {"dates": date_labels, "series": series}
