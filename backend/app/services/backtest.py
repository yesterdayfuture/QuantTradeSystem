from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Tuple, Union

import numpy as np
import pandas as pd


def load_strategy_module(script_path: Union[str, Path]) -> ModuleType:
    path = Path(script_path)
    spec = importlib.util.spec_from_file_location(f"strategy_{path.stem}", path)
    if not spec or not spec.loader:
        raise ValueError("无法加载策略脚本")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "generate_signals"):
        raise ValueError("策略脚本必须定义 generate_signals(dataframe) 函数")
    return module


def run_vector_backtest(
    df: pd.DataFrame,
    strategy_path: Union[str, Path],
    initial_cash: float,
    commission_rate: float,
    slippage_rate: float,
    market_impact_rate: float,
) -> Tuple[Dict[str, float], List[Dict[str, float]]]:
    if df.empty:
        raise ValueError("数据集为空")
    module = load_strategy_module(strategy_path)
    raw_signals = module.generate_signals(df.copy())
    if len(raw_signals) != len(df):
        raise ValueError("策略信号长度必须与数据集行数一致")
    signals = pd.Series(raw_signals, index=df.index).fillna(0).clip(-1, 1)
    numeric_columns = df.select_dtypes(include=[np.number]).columns
    if "close" not in df.columns and len(numeric_columns) == 0:
        raise ValueError("数据集必须包含 close 字段或至少一个数值列")
    close_col = "close" if "close" in df.columns else numeric_columns[0]
    prices = df[close_col].astype(float).ffill().bfill()
    if prices.isna().all():
        raise ValueError("价格序列无有效数值")
    returns = prices.pct_change().fillna(0)

    position = signals.shift(1).fillna(0)
    turnover = position.diff().abs().fillna(position.abs())
    total_cost_rate = commission_rate + slippage_rate + market_impact_rate
    strategy_returns = position * returns - turnover * total_cost_rate
    equity = initial_cash * (1 + strategy_returns).cumprod()
    equity = equity.replace([np.inf, -np.inf], np.nan).ffill().fillna(initial_cash)

    metrics = calculate_metrics(strategy_returns, equity, trades=turnover)
    curve = [
        {
            "index": int(idx),
            "equity": float(value),
            "daily_return": float(strategy_returns.iloc[idx]),
            "position": float(position.iloc[idx]),
        }
        for idx, value in enumerate(equity)
    ]
    return metrics, curve


def calculate_metrics(returns: pd.Series, equity: pd.Series, trades: pd.Series) -> dict[str, float]:
    periods = max(len(returns), 1)
    total_return = equity.iloc[-1] / equity.iloc[0] - 1 if len(equity) > 1 and equity.iloc[0] else 0
    annualized_return = (1 + total_return) ** (252 / periods) - 1 if total_return > -1 else -1
    volatility = returns.std() * np.sqrt(252)
    sharpe = annualized_return / volatility if volatility and not np.isnan(volatility) else 0
    drawdown = equity / equity.cummax() - 1
    max_drawdown = drawdown.min() if len(drawdown) else 0
    winning_periods = returns[returns > 0]
    losing_periods = returns[returns < 0]
    win_rate = len(winning_periods) / max(len(winning_periods) + len(losing_periods), 1)
    profit_loss_ratio = winning_periods.mean() / abs(losing_periods.mean()) if len(winning_periods) and len(losing_periods) else 0

    return {
        "total_return": float(total_return),
        "annualized_return": float(annualized_return),
        "max_drawdown": float(max_drawdown),
        "sharpe_ratio": float(sharpe),
        "win_rate": float(win_rate),
        "profit_loss_ratio": float(profit_loss_ratio),
        "turnover": float(trades.sum()),
    }


def dumps_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)
