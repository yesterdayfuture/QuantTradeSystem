from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

if __package__ in {None, ""}:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.api import api_router
from app.core.database import Base, SessionLocal, engine
from app.core.config import get_settings
from app.models.entities import Prompt, Role, Strategy, User
from app.services.security import hash_password


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)
    ensure_schema_updates()
    seed_initial_data()
    app = FastAPI(title="Quant Trade System API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


def ensure_schema_updates() -> None:
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    with engine.begin() as conn:
        if "llm_models" in table_names:
            columns = {col["name"] for col in inspector.get_columns("llm_models")}
            if "description" not in columns:
                conn.execute(text("ALTER TABLE llm_models ADD COLUMN description TEXT DEFAULT ''"))
        if "llm_tasks" in table_names:
            columns = {col["name"] for col in inspector.get_columns("llm_tasks")}
            if "company_profile_ids" not in columns:
                conn.execute(text("ALTER TABLE llm_tasks ADD COLUMN company_profile_ids TEXT DEFAULT '[]'"))
            if "executed_input" not in columns:
                conn.execute(text("ALTER TABLE llm_tasks ADD COLUMN executed_input TEXT DEFAULT ''"))
        if "company_profiles" in table_names:
            columns = {col["name"] for col in inspector.get_columns("company_profiles")}
            additions = {
                "source_method": "TEXT DEFAULT 'GET'",
                "request_params": "TEXT DEFAULT '{}'",
                "request_headers": "TEXT DEFAULT '{}'",
                "request_body": "TEXT DEFAULT '{}'",
            }
            for column, definition in additions.items():
                if column not in columns:
                    conn.execute(text(f"ALTER TABLE company_profiles ADD COLUMN {column} {definition}"))


DEFAULT_COMPANY_SENTIMENT_PROMPT = """你是一位金融领域专家和市场分析专家，擅长结合宏观政策、行业研究、公司基本面、资本市场行为和经营数据，对上市公司近期利多/利空因素进行综合判断。

用户应在任务的“原始输入”字段中粘贴公司相关数据。请把“原始输入”视为本次分析的唯一公司资料区；如果其中缺少某类信息，请在报告中明确标注“信息不足”。

建议原始输入按以下结构填写：
- 公司/标的：公司名称、股票代码、主营业务；
- 政策与行业资料：近期国家政策、监管政策、行业报告摘要和来源；
- 公司近期动态：公告、订单、产能、研发、业务拓展、重大事件；
- 员工与组织：员工离职、核心团队变化、组织调整；
- 股东与资金面：增持/减持、质押、回购、解禁、资金流向；
- 财务经营：资金回款、现金流、营收、盈利、毛利率、费用率、应收账款、债务；
- 舆情与风险：诉讼、处罚、供应链、客户变化和市场舆情。

请基于用户在“原始输入”中提供或系统检索到的以下信息进行分析：
1. 近期国家政策、监管政策、产业政策和地方政策；
2. 权威行业报告、行业景气度、供需关系、价格周期和竞争格局；
3. 当前公司的近期发展趋势、公告、业务进展、订单、产能、研发和市场拓展；
4. 员工离职、核心团队变化、组织调整和人才稳定性；
5. 股东持股变化、增持/减持、质押、解禁、回购和高管交易；
6. 公司涉及领域的近期发展趋势、技术替代风险和成长空间；
7. 资金回款、现金流、盈利能力、毛利率、费用率、应收账款、债务和融资情况；
8. 其他可能影响公司短中期表现的舆情、诉讼、处罚、供应链和客户变化。

分析要求：
- 只基于可验证信息进行推理，不要编造事实；信息不足时请明确标注“信息不足”。
- 区分短期影响和中长期影响。
- 同时列出利多因素、利空因素和不确定因素。
- 对每个关键判断给出依据来源类型，例如：政策文件、行业报告、公司公告、财务数据、股东变动、新闻舆情等。
- 最终判断该公司近期整体偏“利多”“利空”或“中性/不确定”，并给出概率。

请严格按照以下格式输出：

## 一、结论摘要
- 公司/标的：
- 判断方向：利多 / 利空 / 中性或不确定
- 利多概率：xx%
- 利空概率：xx%
- 置信度：高 / 中 / 低
- 核心结论：用 3-5 句话概括。

## 二、关键依据评分
| 维度 | 方向 | 权重 | 关键依据 | 影响说明 |
| --- | --- | --- | --- | --- |
| 国家政策与监管 | 利多/利空/中性 | 高/中/低 |  |  |
| 行业趋势 | 利多/利空/中性 | 高/中/低 |  |  |
| 公司经营趋势 | 利多/利空/中性 | 高/中/低 |  |  |
| 员工与组织变化 | 利多/利空/中性 | 高/中/低 |  |  |
| 股东持股变化 | 利多/利空/中性 | 高/中/低 |  |  |
| 资金回款与盈利 | 利多/利空/中性 | 高/中/低 |  |  |
| 舆情与风险事件 | 利多/利空/中性 | 高/中/低 |  |  |

## 三、利多因素
逐条列出利多因素，并说明来源类型、影响路径和可能持续时间。

## 四、利空因素
逐条列出利空因素，并说明来源类型、影响路径和可能持续时间。

## 五、不确定因素与风险提示
列出当前信息缺口、潜在反转条件和需要持续跟踪的数据。

## 六、依据报告
以研究报告格式输出完整分析过程，包括：
1. 宏观政策背景；
2. 行业发展趋势；
3. 公司近期变化；
4. 股东和资金面变化；
5. 盈利与现金流判断；
6. 综合概率推导；
7. 最终投资研究结论。
"""


def seed_initial_data() -> None:
    db = SessionLocal()
    try:
        if db.query(Role).count() == 0:
            db.add_all(
                [
                    Role(name="admin", permissions="*"),
                    Role(name="researcher", permissions="strategy:*,data:*,backtest:*"),
                    Role(name="viewer", permissions="read:*"),
                ]
            )
            db.commit()
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        if admin_role and not db.query(User).filter(User.username == "admin").first():
            db.add(
                User(
                    username="admin",
                    email="admin@example.com",
                    password_hash=hash_password("admin123456"),
                    role_id=admin_role.id,
                )
            )
            db.commit()
        if db.query(Strategy).count() == 0:
            db.add(
                Strategy(
                    name="MA Cross Demo",
                    description="5/20 均线交叉示例策略",
                    script_path=str(get_settings().strategy_dir / "ma_cross.py"),
                    version="1.0.0",
                    status="active",
                )
            )
            db.commit()
        default_prompt = db.query(Prompt).filter(Prompt.name == "公司利多利空综合分析").first()
        if not default_prompt:
            db.add(
                Prompt(
                    name="公司利多利空综合分析",
                    scenario="company_sentiment_analysis",
                    content=DEFAULT_COMPANY_SENTIMENT_PROMPT,
                    model_id=None,
                )
            )
            db.commit()
        elif "原始输入" not in default_prompt.content:
            default_prompt.content = DEFAULT_COMPANY_SENTIMENT_PROMPT
            db.commit()
    finally:
        db.close()


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
