"""历史回测路由 — 完整 CRUD + 重新执行 + 权益曲线数据。"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_date_range, apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import BacktestRun, Dataset, Strategy, User
from app.models.schemas import BacktestOut, BacktestRequest, BacktestUpdate
from app.services.backtest import dumps_json, run_vector_backtest
from app.services.data_pipeline import read_dataset

router = APIRouter(prefix="/api/backtests", tags=["回测"])


def execute_backtest(payload: BacktestRequest, db: Session, item: BacktestRun | None = None) -> BacktestRun:
    strategy = db.get(Strategy, payload.strategy_id)
    dataset = db.get(Dataset, payload.dataset_id)
    if not strategy or not dataset:
        raise HTTPException(status_code=404, detail="策略或数据集不存在")
    if payload.initial_cash <= 0:
        raise HTTPException(status_code=400, detail="初始资金必须大于 0")
    try:
        metrics, curve = run_vector_backtest(
            read_dataset(dataset.path),
            strategy.script_path,
            payload.initial_cash,
            payload.commission_rate,
            payload.slippage_rate,
            payload.market_impact_rate,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"回测执行失败: {exc}") from exc

    if item is None:
        item = BacktestRun(**payload.model_dump())
    else:
        item.strategy_id = payload.strategy_id
        item.dataset_id = payload.dataset_id
        item.initial_cash = payload.initial_cash
        item.commission_rate = payload.commission_rate
        item.slippage_rate = payload.slippage_rate
        item.market_impact_rate = payload.market_impact_rate
        if payload.name:
            item.name = payload.name
        if payload.description:
            item.description = payload.description

    item.metrics = dumps_json(metrics)
    item.equity_curve = dumps_json(curve)
    item.status = "completed"
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.post("", response_model=BacktestOut)
def create_backtest(
    payload: BacktestRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    return execute_backtest(payload, db)


@router.get("")
def list_backtests(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    date_from: str = "", date_to: str = "",
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(
        db.query(BacktestRun), BacktestRun,
        ["name", "description", "status"],
        keyword, exact,
    )
    query = apply_date_range(query, BacktestRun, date_from, date_to)
    return paginated(query.order_by(BacktestRun.id.desc()), page, page_size)


@router.get("/{backtest_id}", response_model=BacktestOut)
def get_backtest(backtest_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(BacktestRun, backtest_id)
    if not item:
        raise HTTPException(status_code=404, detail="回测记录不存在")
    return item


@router.get("/{backtest_id}/equity-curve")
def get_equity_curve(backtest_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(BacktestRun, backtest_id)
    if not item:
        raise HTTPException(status_code=404, detail="回测记录不存在")
    try:
        return {"data": json.loads(item.equity_curve or "[]")}
    except json.JSONDecodeError:
        return {"data": []}


@router.put("/{backtest_id}", response_model=BacktestOut)
def update_backtest(
    backtest_id: int, payload: BacktestUpdate,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    item = db.get(BacktestRun, backtest_id)
    if not item:
        raise HTTPException(status_code=404, detail="回测记录不存在")
    item.name = payload.name
    item.description = payload.description
    commit_or_409(db, "回测记录更新失败")
    db.refresh(item)
    return item


@router.delete("/{backtest_id}")
def delete_backtest(backtest_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(BacktestRun, backtest_id)
    if not item:
        raise HTTPException(status_code=404, detail="回测记录不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.post("/{backtest_id}/rerun", response_model=BacktestOut)
def rerun_backtest(
    backtest_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    item = db.get(BacktestRun, backtest_id)
    if not item:
        raise HTTPException(status_code=404, detail="回测记录不存在")
    payload = BacktestRequest(
        name=item.name,
        description=item.description,
        strategy_id=item.strategy_id,
        dataset_id=item.dataset_id,
        initial_cash=item.initial_cash,
        commission_rate=item.commission_rate,
        slippage_rate=item.slippage_rate,
        market_impact_rate=item.market_impact_rate,
    )
    return execute_backtest(payload, db, item)
