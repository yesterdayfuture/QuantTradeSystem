"""用户管理路由 — CRUD，仅管理员可用。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated, require_admin
from app.models.entities import Role, User
from app.models.schemas import RoleOut, UserCreate, UserOut, UserUpdate
from app.services.security import hash_password

router = APIRouter(prefix="/api", tags=["用户"])


@router.get("/roles", response_model=list[RoleOut])
def list_roles(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Role).all()


@router.post("/users", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role_id=payload.role_id,
    )
    db.add(user)
    commit_or_409(db, "用户名已存在")
    db.refresh(user)
    return user


@router.get("/users")
def list_users(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    exact: bool = False,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = apply_text_query(db.query(User), User, ["username", "email"], keyword, exact).order_by(User.id.desc())
    return paginated(query, page, page_size)


@router.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    item = db.get(User, user_id)
    if not item:
        raise HTTPException(status_code=404, detail="用户不存在")
    return item


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    item = db.get(User, user_id)
    if not item:
        raise HTTPException(status_code=404, detail="用户不存在")
    item.username = payload.username
    item.email = payload.email
    if payload.role_id:
        item.role_id = payload.role_id
    if payload.password:
        item.password_hash = hash_password(payload.password)
    commit_or_409(db, "用户名已存在")
    db.refresh(item)
    return item


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除当前登录用户")
    item = db.get(User, user_id)
    if not item:
        raise HTTPException(status_code=404, detail="用户不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}
