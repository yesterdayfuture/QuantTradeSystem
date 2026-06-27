from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RoleOut(ORMModel):
    id: int
    name: str
    permissions: str


class UserCreate(BaseModel):
    username: str
    email: str = ""
    password: str
    role_id: int


class LoginRequest(BaseModel):
    username: str
    password: str

class UserUpdate(BaseModel):
    username: str
    email: str = ""
    password: str = ""
    role_id: Optional[int] = None


class UserOut(ORMModel):
    id: int
    username: str
    email: str
    role_id: int
    created_at: datetime


class LoginOut(BaseModel):
    token: str
    user: UserOut


class LLMModelIn(BaseModel):
    name: str
    provider: str
    endpoint: str = ""
    api_key_alias: str = ""
    description: str = ""
    status: str = "active"


class LLMModelOut(LLMModelIn, ORMModel):
    id: int
    created_at: datetime


class PromptIn(BaseModel):
    name: str
    scenario: str = "strategy_research"
    content: str
    model_id: Optional[int] = None


class PromptOut(PromptIn, ORMModel):
    id: int
    created_at: datetime


class LLMChatRequest(BaseModel):
    model_id: int
    prompt: str
    system_prompt: str = "你是一个金融量化研究助手。"
    temperature: float = 0.2


class LLMChatOut(BaseModel):
    content: str


class CompanyProfileIn(BaseModel):
    company_name: str
    industry: str = ""
    recent_profit: str = ""
    employee_turnover_rate: str = ""
    shareholder_changes: str = ""
    recent_development: str = ""
    cash_collection_profitability: str = ""
    source_type: str = "manual"
    source_url: str = ""
    source_method: str = "GET"
    request_params: str = "{}"
    request_headers: str = "{}"
    request_body: str = "{}"
    database_config: str = "{}"
    fetch_enabled: bool = False
    fetch_interval_minutes: int = 1440
    raw_content: str = ""
    status: str = "active"


class CompanyProfileOut(CompanyProfileIn, ORMModel):
    id: int
    last_fetch_status: str
    created_at: datetime


class LLMTaskIn(BaseModel):
    name: str
    description: str = ""
    model_id: int
    prompt_id: int
    company_profile_ids: List[int] = []
    raw_input: str = ""
    status: str = "pending"


class LLMTaskUpdate(BaseModel):
    name: str
    description: str = ""
    model_id: int
    prompt_id: int
    company_profile_ids: List[int] = []
    raw_input: str = ""
    status: str = "pending"


class LLMTaskOut(ORMModel):
    id: int
    name: str
    description: str
    model_id: int
    prompt_id: int
    company_profile_ids: str
    raw_input: str
    executed_input: str
    raw_output: str
    input_tokens: int
    output_tokens: int
    duration_ms: float
    status: str
    error_reason: str
    created_at: datetime


class DataSourceIn(BaseModel):
    name: str
    source_type: str
    config: dict[str, Any] = {}
    status: str = "active"


class ApiImportRequest(BaseModel):
    name: str
    url: str
    method: str = "GET"
    params: dict[str, Any] = {}
    headers: dict[str, str] = {}
    body: dict[str, Any] = {}
    source_id: Optional[int] = None


class SourceImportRequest(BaseModel):
    name: str
    source_id: int
    method: str = "GET"
    path: str = ""
    params: dict[str, Any] = {}
    headers: dict[str, str] = {}
    body: dict[str, Any] = {}


class FeatureRequest(BaseModel):
    features: List[str] = ["ma", "macd", "rsi", "zscore"]


class CustomFeatureRequest(BaseModel):
    feature_ids: List[int] = []
    builtin_features: List[str] = []
    custom_rules: List[dict[str, str]] = []


class RenameColumnsRequest(BaseModel):
    column_mapping: dict[str, str]


class SplitIndexRequest(BaseModel):
    column: str
    separator: str = "-"
    new_columns: List[str]


class FeatureRuleIn(BaseModel):
    name: str
    category: str = "custom"
    expression: str = ""
    description: str = ""
    enabled: bool = True


class FeatureRuleOut(FeatureRuleIn, ORMModel):
    id: int
    created_at: datetime


class DatasetPreviewOut(BaseModel):
    columns: List[str]
    rows: List[dict[str, Any]]
    row_count: int


class DataSourceOut(ORMModel):
    id: int
    name: str
    source_type: str
    config: str
    status: str
    created_at: datetime


class DatasetOut(ORMModel):
    id: int
    name: str
    source_id: Optional[int]
    path: str
    row_count: int
    status: str
    enabled: bool
    created_at: datetime


class StrategyIn(BaseModel):
    name: str
    description: str = ""
    version: str = "1.0.0"
    status: str = "draft"
    enabled: bool = True


class StrategyOut(StrategyIn, ORMModel):
    id: int
    script_path: str
    created_at: datetime


class BacktestRequest(BaseModel):
    name: str = ""
    description: str = ""
    strategy_id: int
    dataset_id: int
    initial_cash: float = 1_000_000
    commission_rate: float = 0.0003
    slippage_rate: float = 0.0002
    market_impact_rate: float = 0.0001


class BacktestUpdate(BaseModel):
    name: str
    description: str = ""


class BacktestOut(ORMModel):
    id: int
    name: str
    description: str
    strategy_id: int
    dataset_id: int
    initial_cash: float
    commission_rate: float
    slippage_rate: float
    market_impact_rate: float
    metrics: str
    equity_curve: str
    status: str
    created_at: datetime
