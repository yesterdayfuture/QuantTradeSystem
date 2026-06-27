"""特征规则管理路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import FeatureRule, User
from app.models.schemas import FeatureRuleIn, FeatureRuleOut

router = APIRouter(prefix="/api/features", tags=["特征规则"])


@router.post("", response_model=FeatureRuleOut)
def create_feature_rule(payload: FeatureRuleIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = FeatureRule(**payload.model_dump())
    db.add(item)
    commit_or_409(db, "特征规则名称已存在")
    db.refresh(item)
    return item


@router.get("")
def list_feature_rules(
    page: int = 1, page_size: int = 50, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(FeatureRule), FeatureRule, ["name", "category", "description"], keyword, exact).order_by(FeatureRule.id.desc())
    return paginated(query, page, page_size)


@router.get("/{feature_id}", response_model=FeatureRuleOut)
def get_feature_rule(feature_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(FeatureRule, feature_id)
    if not item:
        raise HTTPException(status_code=404, detail="特征规则不存在")
    return item


@router.put("/{feature_id}", response_model=FeatureRuleOut)
def update_feature_rule(feature_id: int, payload: FeatureRuleIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(FeatureRule, feature_id)
    if not item:
        raise HTTPException(status_code=404, detail="特征规则不存在")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    commit_or_409(db, "特征规则更新失败")
    db.refresh(item)
    return item


@router.delete("/{feature_id}")
def delete_feature_rule(feature_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(FeatureRule, feature_id)
    if not item:
        raise HTTPException(status_code=404, detail="特征规则不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.put("/{feature_id}/toggle", response_model=FeatureRuleOut)
def toggle_feature_rule(feature_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(FeatureRule, feature_id)
    if not item:
        raise HTTPException(status_code=404, detail="特征规则不存在")
    item.enabled = not item.enabled
    db.commit()
    db.refresh(item)
    return item
