"""数据集相关工具函数 — 供 datasets 和 data_sources 路由复用。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
from fastapi import HTTPException, UploadFile

from app.core.config import get_settings
from app.services.data_pipeline import save_dataset
from app.models.entities import Dataset


def sanitize_filename(filename: str) -> str:
    name = Path(filename).name.strip().replace(" ", "_")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    return name.strip("._")


def safe_upload_name(file: UploadFile, allowed_suffixes: set[str]) -> str:
    filename = sanitize_filename(file.filename or "")
    suffix = Path(filename).suffix.lower()
    if not filename or suffix not in allowed_suffixes:
        raise HTTPException(status_code=400, detail=f"仅支持 {', '.join(sorted(allowed_suffixes))} 文件")
    return filename


def ensure_uploaded_file(file: UploadFile) -> UploadFile:
    if not file or not file.filename:
        raise HTTPException(status_code=400, detail="请选择上传文件")
    return file


def save_upload(file: UploadFile, destination: Path) -> None:
    import shutil

    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)


def dataframe_from_json(data) -> pd.DataFrame:
    if isinstance(data, list):
        return pd.DataFrame(data)
    if isinstance(data, dict):
        if isinstance(data.get("data"), list):
            return pd.DataFrame(data["data"])
        if isinstance(data.get("items"), list):
            return pd.DataFrame(data["items"])
        return pd.DataFrame([data])
    return pd.DataFrame()


def fetch_api_dataframe(url: str, method: str, params: dict, headers: dict, body: dict) -> pd.DataFrame:
    method = method.upper()
    if method not in {"GET", "POST"}:
        raise HTTPException(status_code=400, detail="仅支持 GET 或 POST")
    try:
        json_body = body or None if method == "POST" else None
        response = requests.request(method, url, params=params or None, json=json_body, headers=headers or None, timeout=20)
        response.raise_for_status()
        return dataframe_from_json(response.json())
    except requests.RequestException as exc:
        raise HTTPException(status_code=400, detail=f"接口请求失败: {exc}") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="接口返回内容不是有效 JSON") from exc
