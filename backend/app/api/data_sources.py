"""数据源管理路由。"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import DataSource, User
from app.models.schemas import DataSourceIn, DataSourceOut

router = APIRouter(prefix="/api/data-sources", tags=["数据源"])


@router.post("", response_model=DataSourceOut)
def create_data_source(payload: DataSourceIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = DataSource(
        name=payload.name,
        source_type=payload.source_type,
        config=json.dumps(payload.config, ensure_ascii=False),
        status=payload.status,
    )
    db.add(item)
    commit_or_409(db, "数据源信息不合法")
    db.refresh(item)
    return item


@router.get("")
def list_data_sources(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(DataSource), DataSource, ["name", "source_type", "status"], keyword, exact).order_by(DataSource.id.desc())
    return paginated(query, page, page_size)


@router.get("/{source_id}", response_model=DataSourceOut)
def get_data_source(source_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(DataSource, source_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据源不存在")
    return item


@router.put("/{source_id}", response_model=DataSourceOut)
def update_data_source(source_id: int, payload: DataSourceIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(DataSource, source_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据源不存在")
    item.name = payload.name
    item.source_type = payload.source_type
    item.config = json.dumps(payload.config, ensure_ascii=False)
    item.status = payload.status
    commit_or_409(db, "数据源更新失败")
    db.refresh(item)
    return item


@router.delete("/{source_id}")
def delete_data_source(source_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(DataSource, source_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据源不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}
