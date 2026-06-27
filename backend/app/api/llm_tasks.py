"""大模型任务管理路由。"""

from __future__ import annotations

import json
from time import perf_counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_date_range, apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import CompanyProfile, LLMModel, LLMTask, Prompt, User
from app.models.schemas import LLMTaskIn, LLMTaskOut, LLMTaskUpdate
from app.services.llm import estimate_tokens, run_openai_chat_with_usage

router = APIRouter(prefix="/api/llm-tasks", tags=["大模型任务"])


def profile_ids_to_json(ids: list[int]) -> str:
    return json.dumps(ids, ensure_ascii=False)


def build_company_profile_input(task: LLMTask, db: Session) -> str:
    try:
        profile_ids = json.loads(task.company_profile_ids or "[]")
    except json.JSONDecodeError:
        profile_ids = []
    profiles = db.query(CompanyProfile).filter(CompanyProfile.id.in_(profile_ids)).all() if profile_ids else []
    blocks = []
    for profile in profiles:
        blocks.append(
            "\n".join(
                [
                    f"公司名称：{profile.company_name}",
                    f"涉及行业：{profile.industry or '信息不足'}",
                    f"近期盈利情况：{profile.recent_profit or '信息不足'}",
                    f"员工离职率：{profile.employee_turnover_rate or '信息不足'}",
                    f"股东持股增减持情况：{profile.shareholder_changes or '信息不足'}",
                    f"近期发展趋势：{profile.recent_development or '信息不足'}",
                    f"资金回款盈利：{profile.cash_collection_profitability or '信息不足'}",
                    f"原始资料：{profile.raw_content or '信息不足'}",
                ]
            )
        )
    return "\n\n".join(blocks)


def execute_task(task: LLMTask, db: Session) -> LLMTask:
    model = db.get(LLMModel, task.model_id)
    prompt = db.get(Prompt, task.prompt_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    if not prompt:
        raise HTTPException(status_code=404, detail="提示词不存在")

    task.status = "running"
    task.error_reason = ""
    db.commit()

    selected_profiles_input = build_company_profile_input(task, db)
    full_prompt = f"{prompt.content}\n\n## 资料管理中选择的公司资料\n{selected_profiles_input or '未选择'}\n\n## 人工输入的公司相关原始数据\n{task.raw_input or '未填写'}".strip()
    task.executed_input = full_prompt
    db.commit()
    start = perf_counter()
    try:
        if model.provider.lower() != "openai":
            raise ValueError("当前仅支持通过 OpenAI 库访问 provider=openai 的模型")
        output, input_tokens, output_tokens = run_openai_chat_with_usage(
            model,
            full_prompt,
            "你是一位金融领域专家和市场分析专家，请基于事实进行审慎分析。",
        )
        task.raw_output = output
        task.input_tokens = input_tokens
        task.output_tokens = output_tokens
        task.status = "completed"
    except Exception as exc:
        task.raw_output = ""
        task.input_tokens = estimate_tokens(full_prompt)
        task.output_tokens = 0
        task.status = "failed"
        task.error_reason = str(exc)
    finally:
        task.duration_ms = round((perf_counter() - start) * 1000, 2)
        db.commit()
        db.refresh(task)
    return task


@router.post("", response_model=LLMTaskOut)
def create_task(payload: LLMTaskIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    data = payload.model_dump(exclude={"status", "company_profile_ids"})
    task = LLMTask(**data, company_profile_ids=profile_ids_to_json(payload.company_profile_ids), status="pending")
    db.add(task)
    commit_or_409(db, "大模型任务信息不合法")
    db.refresh(task)
    return execute_task(task, db)


@router.get("")
def list_tasks(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    exact: bool = False,
    status: str = "",
    date_from: str = "",
    date_to: str = "",
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    query = apply_text_query(db.query(LLMTask), LLMTask, ["name", "description", "raw_input", "raw_output", "error_reason", "status"], keyword, exact)
    if status:
        query = query.filter(LLMTask.status == status)
    query = apply_date_range(query, LLMTask, date_from, date_to)
    return paginated(query.order_by(LLMTask.id.desc()), page, page_size)


@router.get("/{task_id}", response_model=LLMTaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(LLMTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.put("/{task_id}", response_model=LLMTaskOut)
def update_task(task_id: int, payload: LLMTaskUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(LLMTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    for key, value in payload.model_dump(exclude={"company_profile_ids"}).items():
        setattr(task, key, value)
    task.company_profile_ids = profile_ids_to_json(payload.company_profile_ids)
    commit_or_409(db, "大模型任务更新失败")
    db.refresh(task)
    return task


@router.post("/{task_id}/run", response_model=LLMTaskOut)
def run_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(LLMTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return execute_task(task, db)


@router.delete("/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    task = db.get(LLMTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.delete(task)
    db.commit()
    return {"deleted": True}
