"""认证相关路由 — 登录、个人信息。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import commit_or_409, current_user, get_db
from app.models.entities import User
from app.models.schemas import LoginOut, LoginRequest, UserOut, UserUpdate
from app.services.security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/login", response_model=LoginOut)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return {"token": create_token(user.id), "user": user}


@router.get("/me", response_model=UserOut)
def get_profile(user: User = Depends(current_user)):
    return user


@router.put("/me", response_model=UserOut)
def update_profile(payload: UserUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.username = payload.username
    user.email = payload.email
    if payload.password:
        user.password_hash = hash_password(payload.password)
    commit_or_409(db, "用户名已存在")
    db.refresh(user)
    return user
