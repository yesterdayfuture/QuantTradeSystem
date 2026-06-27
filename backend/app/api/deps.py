"""共享依赖项和工具函数 — 供所有路由模块使用。"""

from __future__ import annotations

from typing import List

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlite3 import IntegrityError as SQLiteIntegrityError

from app.core.database import get_db
from app.models.entities import User
from app.services.security import read_token


def commit_or_409(db: Session, duplicate_message: str) -> None:
    try:
        db.commit()
    except (IntegrityError, SQLiteIntegrityError) as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=duplicate_message) from exc


def current_user(authorization: str = Header(""), db: Session = Depends(get_db)) -> User:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="请先登录")
    user_id = read_token(token)
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=401, detail="登录状态无效")
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if not user.role or user.role.name != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可执行该操作")
    return user


def paginated(query, page: int, page_size: int) -> dict[str, object]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return {"items": items, "total": total, "page": page, "page_size": page_size}


def apply_text_query(query, model, fields: List[str], keyword: str = "", exact: bool = False):
    keyword = keyword.strip()
    if not keyword:
        return query
    filters = []
    for field in fields:
        column = getattr(model, field)
        filters.append(column == keyword if exact else column.ilike(f"%{keyword}%"))
    from sqlalchemy import or_

    return query.filter(or_(*filters))


def apply_date_range(query, model, date_from: str = "", date_to: str = "", column: str = "created_at"):
    """按日期范围过滤；date_from/date_to 为 YYYY-MM-DD 字符串。
    date_to 会包含当天（截止到次日 00:00:00 之前）。"""
    date_from = (date_from or "").strip()
    date_to = (date_to or "").strip()
    if not date_from and not date_to:
        return query
    col = getattr(model, column)
    from datetime import datetime, timedelta

    if date_from:
        try:
            query = query.filter(col >= datetime.strptime(date_from, "%Y-%m-%d"))
        except ValueError:
            pass
    if date_to:
        try:
            end = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(col < end)
        except ValueError:
            pass
    return query
