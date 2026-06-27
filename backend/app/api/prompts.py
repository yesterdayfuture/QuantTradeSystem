"""提示词管理路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import Prompt, User
from app.models.schemas import PromptIn, PromptOut

router = APIRouter(prefix="/api/prompts", tags=["提示词"])


@router.post("", response_model=PromptOut)
def create_prompt(payload: PromptIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = Prompt(**payload.model_dump())
    db.add(item)
    commit_or_409(db, "提示词信息不合法")
    db.refresh(item)
    return item


@router.get("")
def list_prompts(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(Prompt), Prompt, ["name", "scenario", "content"], keyword, exact).order_by(Prompt.id.desc())
    return paginated(query, page, page_size)


@router.get("/{prompt_id}", response_model=PromptOut)
def get_prompt(prompt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Prompt, prompt_id)
    if not item:
        raise HTTPException(status_code=404, detail="提示词不存在")
    return item


@router.put("/{prompt_id}", response_model=PromptOut)
def update_prompt(prompt_id: int, payload: PromptIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Prompt, prompt_id)
    if not item:
        raise HTTPException(status_code=404, detail="提示词不存在")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    commit_or_409(db, "提示词更新失败")
    db.refresh(item)
    return item


@router.delete("/{prompt_id}")
def delete_prompt(prompt_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Prompt, prompt_id)
    if not item:
        raise HTTPException(status_code=404, detail="提示词不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}
