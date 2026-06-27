from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional, Union

import numpy as np
import pandas as pd


def read_dataset(path: Union[str, Path]) -> pd.DataFrame:
    path = Path(path)
    if path.suffix.lower() == ".json":
        return pd.read_json(path)
    return pd.read_csv(path)


def save_dataset(df: pd.DataFrame, path: Union[str, Path]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def clean_market_data(df: pd.DataFrame) -> pd.DataFrame:
    cleaned = df.copy()
    cleaned = cleaned.drop_duplicates()
    cleaned.columns = [str(col).strip().lower() for col in cleaned.columns]

    for column in cleaned.columns:
        if column in {"date", "datetime", "timestamp"}:
            cleaned[column] = pd.to_datetime(cleaned[column], errors="coerce")
        else:
            cleaned[column] = pd.to_numeric(cleaned[column], errors="ignore")

    numeric_columns = cleaned.select_dtypes(include=[np.number]).columns
    for column in numeric_columns:
        q1 = cleaned[column].quantile(0.25)
        q3 = cleaned[column].quantile(0.75)
        iqr = q3 - q1
        if pd.notna(iqr) and iqr > 0:
            lower = q1 - 3 * iqr
            upper = q3 + 3 * iqr
            cleaned[column] = cleaned[column].clip(lower, upper)
        cleaned[column] = cleaned[column].ffill().bfill()

    return cleaned.dropna(how="all").reset_index(drop=True)


def rename_columns(df: pd.DataFrame, column_mapping: dict[str, str]) -> pd.DataFrame:
    """重命名数据集的列。column_mapping = {旧列名: 新列名}"""
    existing = {k: v for k, v in column_mapping.items() if k in df.columns}
    if not existing:
        raise ValueError("没有匹配到任何可重命名的列")
    return df.rename(columns=existing)


def split_index_columns(
    df: pd.DataFrame,
    column: str,
    separator: str,
    new_columns: list[str],
) -> pd.DataFrame:
    """根据分隔符拆分多级索引列。例如将 '2024-01-15' 拆分为 year/month/day."""
    if column not in df.columns:
        raise ValueError(f"列 '{column}' 不存在")
    if len(new_columns) < 1:
        raise ValueError("至少需要指定一个新列名")
    result = df.copy()
    parts = result[column].astype(str).str.split(separator, expand=True)
    if parts.shape[1] < len(new_columns):
        raise ValueError(
            f"分隔符 '{separator}' 拆分后只有 {parts.shape[1]} 部分，但指定了 {len(new_columns)} 个新列名"
        )
    for i, new_col in enumerate(new_columns):
        result[new_col] = parts[i].str.strip()
    return result


def add_technical_features(df: pd.DataFrame, features: Optional[Iterable[str]] = None) -> pd.DataFrame:
    selected = set(features or ["ma", "macd", "rsi", "zscore"])
    featured = df.copy()
    close_col = "close" if "close" in featured.columns else None
    if not close_col:
        numeric_columns = featured.select_dtypes(include=[np.number]).columns.tolist()
        close_col = numeric_columns[0] if numeric_columns else None
    if not close_col:
        return featured

    close = featured[close_col].astype(float)
    if "ma" in selected:
        featured["ma_5"] = close.rolling(window=5, min_periods=1).mean()
        featured["ma_20"] = close.rolling(window=20, min_periods=1).mean()

    if "macd" in selected:
        ema_12 = close.ewm(span=12, adjust=False).mean()
        ema_26 = close.ewm(span=26, adjust=False).mean()
        featured["macd"] = ema_12 - ema_26
        featured["macd_signal"] = featured["macd"].ewm(span=9, adjust=False).mean()

    if "rsi" in selected:
        delta = close.diff().fillna(0)
        gain = delta.clip(lower=0).rolling(window=14, min_periods=1).mean()
        loss = -delta.clip(upper=0).rolling(window=14, min_periods=1).mean()
        rs = gain / loss.replace(0, np.nan)
        featured["rsi_14"] = (100 - (100 / (1 + rs))).fillna(50)

    if "zscore" in selected:
        for column in featured.select_dtypes(include=[np.number]).columns:
            std = featured[column].std()
            if pd.notna(std) and std > 0:
                featured[f"{column}_zscore"] = (featured[column] - featured[column].mean()) / std

    return featured.replace([np.inf, -np.inf], np.nan).ffill().bfill()


def add_custom_features(df: pd.DataFrame, rules: list[dict]) -> pd.DataFrame:
    """根据自定义规则生成特征。每条规则包含 name (新列名) 和 expression (pandas eval 表达式).
    
    示例规则:
      { "name": "hl_ratio", "expression": "high / low" }
      { "name": "vol_ma5", "expression": "volume.rolling(window=5).mean()" }
    """
    result = df.copy()
    for rule in rules:
        name = rule.get("name", "").strip()
        expr = rule.get("expression", "").strip()
        if not name or not expr:
            continue
        # 允许使用 df 或 pandas DataFrame 的方法
        safe_globals = {"df": result, "pd": pd, "np": np}
        safe_locals = {}
        for col in result.columns:
            safe_locals[col] = result[col]
        try:
            value = eval(expr, {"__builtins__": {}}, {**safe_globals, **safe_locals})
            result[name] = value
        except Exception as exc:
            raise ValueError(f"特征 '{name}' 表达式执行失败: {exc}") from exc
    return result
