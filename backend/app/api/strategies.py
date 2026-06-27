"""策略管理路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.api.datasets_helpers import ensure_uploaded_file, safe_upload_name, save_upload
from app.core.config import get_settings
from app.models.entities import Strategy, User
from app.models.schemas import StrategyIn, StrategyOut

router = APIRouter(prefix="/api/strategies", tags=["策略"])


@router.post("/upload", response_model=StrategyOut)
def upload_strategy(
    name: str,
    description: str = "",
    version: str = "1.0.0",
    status: str = "draft",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not name.strip():
        raise HTTPException(status_code=400, detail="策略名称不能为空")
    file = ensure_uploaded_file(file)
    filename = safe_upload_name(file, {".py"})
    destination = get_settings().strategy_dir / filename
    save_upload(file, destination)
    try:
        from app.services.backtest import load_strategy_module

        load_strategy_module(destination)
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"策略脚本校验失败: {exc}") from exc
    item = Strategy(
        name=name, description=description, version=version,
        status=status, script_path=str(destination),
    )
    db.add(item)
    commit_or_409(db, "策略名称已存在")
    db.refresh(item)
    return item


@router.get("")
def list_strategies(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(Strategy), Strategy, ["name", "description", "status"], keyword, exact).order_by(Strategy.id.desc())
    return paginated(query, page, page_size)


@router.get("/{strategy_id}", response_model=StrategyOut)
def get_strategy(strategy_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")
    return strategy


@router.put("/{strategy_id}", response_model=StrategyOut)
def update_strategy(strategy_id: int, payload: StrategyIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")
    for key, value in payload.model_dump().items():
        setattr(strategy, key, value)
    commit_or_409(db, "策略更新失败")
    db.refresh(strategy)
    return strategy


@router.delete("/{strategy_id}")
def delete_strategy(strategy_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    strategy = db.get(Strategy, strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="策略不存在")
    db.delete(strategy)
    db.commit()
    return {"deleted": True}


@router.put("/{strategy_id}/toggle", response_model=StrategyOut)
def toggle_strategy(strategy_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Strategy, strategy_id)
    if not item:
        raise HTTPException(status_code=404, detail="策略不存在")
    item.enabled = not item.enabled
    db.commit()
    db.refresh(item)
    return item
