"""大模型管理路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import LLMModel, User
from app.models.schemas import LLMModelIn, LLMModelOut, LLMChatRequest, LLMChatOut
from app.services.llm import run_openai_chat

router = APIRouter(prefix="/api/models", tags=["大模型"])


@router.post("", response_model=LLMModelOut)
def create_model(payload: LLMModelIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = LLMModel(**payload.model_dump())
    db.add(item)
    commit_or_409(db, "模型信息已存在或不合法")
    db.refresh(item)
    return item


@router.get("")
def list_models(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(LLMModel), LLMModel, ["name", "provider", "description", "status"], keyword, exact).order_by(LLMModel.id.desc())
    return paginated(query, page, page_size)


@router.get("/{model_id}", response_model=LLMModelOut)
def get_model(model_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(LLMModel, model_id)
    if not item:
        raise HTTPException(status_code=404, detail="模型不存在")
    return item


@router.put("/{model_id}", response_model=LLMModelOut)
def update_model(model_id: int, payload: LLMModelIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(LLMModel, model_id)
    if not item:
        raise HTTPException(status_code=404, detail="模型不存在")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    commit_or_409(db, "模型更新失败")
    db.refresh(item)
    return item


@router.delete("/{model_id}")
def delete_model(model_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(LLMModel, model_id)
    if not item:
        raise HTTPException(status_code=404, detail="模型不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.post("/chat", response_model=LLMChatOut)
def chat_with_model(payload: LLMChatRequest, db: Session = Depends(get_db), user: User = Depends(current_user)):
    model = db.get(LLMModel, payload.model_id)
    if not model:
        raise HTTPException(status_code=404, detail="模型不存在")
    if model.provider.lower() != "openai":
        raise HTTPException(status_code=400, detail="当前仅支持通过 OpenAI 库访问 provider=openai 的模型")
    try:
        return {"content": run_openai_chat(model, payload.prompt, payload.system_prompt, payload.temperature)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"大模型调用失败: {exc}") from exc
