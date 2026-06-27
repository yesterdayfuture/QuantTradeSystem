from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    permissions: Mapped[str] = mapped_column(Text, default="")

    users: Mapped[List["User"]] = relationship(back_populates="role")


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    email: Mapped[str] = mapped_column(String(128), default="")
    password_hash: Mapped[str] = mapped_column(String(128))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))

    role: Mapped[Role] = relationship(back_populates="users")


class LLMModel(TimestampMixin, Base):
    __tablename__ = "llm_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    provider: Mapped[str] = mapped_column(String(64))
    endpoint: Mapped[str] = mapped_column(String(256), default="")
    api_key_alias: Mapped[str] = mapped_column(String(128), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="active")


class Prompt(TimestampMixin, Base):
    __tablename__ = "prompts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    scenario: Mapped[str] = mapped_column(String(128), default="strategy_research")
    content: Mapped[str] = mapped_column(Text)
    model_id: Mapped[Optional[int]] = mapped_column(ForeignKey("llm_models.id"), nullable=True)


class CompanyProfile(TimestampMixin, Base):
    __tablename__ = "company_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    company_name: Mapped[str] = mapped_column(String(128))
    industry: Mapped[str] = mapped_column(String(128), default="")
    recent_profit: Mapped[str] = mapped_column(Text, default="")
    employee_turnover_rate: Mapped[str] = mapped_column(String(64), default="")
    shareholder_changes: Mapped[str] = mapped_column(Text, default="")
    recent_development: Mapped[str] = mapped_column(Text, default="")
    cash_collection_profitability: Mapped[str] = mapped_column(Text, default="")
    source_type: Mapped[str] = mapped_column(String(32), default="manual")
    source_url: Mapped[str] = mapped_column(String(512), default="")
    source_method: Mapped[str] = mapped_column(String(16), default="GET")
    request_params: Mapped[str] = mapped_column(Text, default="{}")
    request_headers: Mapped[str] = mapped_column(Text, default="{}")
    request_body: Mapped[str] = mapped_column(Text, default="{}")
    database_config: Mapped[str] = mapped_column(Text, default="{}")
    fetch_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    fetch_interval_minutes: Mapped[int] = mapped_column(Integer, default=1440)
    last_fetch_status: Mapped[str] = mapped_column(String(64), default="")
    raw_content: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="active")


class LLMTask(TimestampMixin, Base):
    __tablename__ = "llm_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    model_id: Mapped[int] = mapped_column(ForeignKey("llm_models.id"))
    prompt_id: Mapped[int] = mapped_column(ForeignKey("prompts.id"))
    company_profile_ids: Mapped[str] = mapped_column(Text, default="[]")
    raw_input: Mapped[str] = mapped_column(Text, default="")
    executed_input: Mapped[str] = mapped_column(Text, default="")
    raw_output: Mapped[str] = mapped_column(Text, default="")
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, default=0)
    status: Mapped[str] = mapped_column(String(32), default="pending")
    error_reason: Mapped[str] = mapped_column(Text, default="")


class DataSource(TimestampMixin, Base):
    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    source_type: Mapped[str] = mapped_column(String(32))
    config: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="active")


class Dataset(TimestampMixin, Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    source_id: Mapped[Optional[int]] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    path: Mapped[str] = mapped_column(String(256))
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="raw")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class Strategy(TimestampMixin, Base):
    __tablename__ = "strategies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    script_path: Mapped[str] = mapped_column(String(256))
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    status: Mapped[str] = mapped_column(String(32), default="draft")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class FeatureRule(TimestampMixin, Base):
    __tablename__ = "feature_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    category: Mapped[str] = mapped_column(String(64), default="custom")
    expression: Mapped[str] = mapped_column(Text, default="")
    description: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)


class BacktestRun(TimestampMixin, Base):
    __tablename__ = "backtest_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(128), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    strategy_id: Mapped[int] = mapped_column(ForeignKey("strategies.id"))
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id"))
    initial_cash: Mapped[float] = mapped_column(Float, default=1_000_000)
    commission_rate: Mapped[float] = mapped_column(Float, default=0.0003)
    slippage_rate: Mapped[float] = mapped_column(Float, default=0.0002)
    market_impact_rate: Mapped[float] = mapped_column(Float, default=0.0001)
    metrics: Mapped[str] = mapped_column(Text, default="{}")
    equity_curve: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="completed")
