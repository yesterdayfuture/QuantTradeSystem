"""API 路由聚合 — 按领域模块化拆分。"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.backtests import router as backtests_router
from app.api.company_profiles import router as company_profiles_router
from app.api.data_sources import router as data_sources_router
from app.api.datasets import router as datasets_router
from app.api.features import router as features_router
from app.api.health import router as health_router
from app.api.llm_tasks import router as llm_tasks_router
from app.api.models import router as models_router
from app.api.prompts import router as prompts_router
from app.api.stats import router as stats_router
from app.api.strategies import router as strategies_router
from app.api.users import router as users_router

api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(models_router)
api_router.include_router(prompts_router)
api_router.include_router(llm_tasks_router)
api_router.include_router(company_profiles_router)
api_router.include_router(data_sources_router)
api_router.include_router(datasets_router)
api_router.include_router(features_router)
api_router.include_router(strategies_router)
api_router.include_router(backtests_router)
api_router.include_router(stats_router)
