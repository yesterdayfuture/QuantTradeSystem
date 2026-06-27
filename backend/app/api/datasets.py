"""数据集管理路由。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.api.datasets_helpers import (
    ensure_uploaded_file,
    fetch_api_dataframe,
    safe_upload_name,
    sanitize_filename,
    save_upload,
)
from app.core.config import get_settings
from app.models.entities import DataSource, Dataset, FeatureRule, User
from app.models.schemas import (
    ApiImportRequest,
    CustomFeatureRequest,
    DatasetOut,
    DatasetPreviewOut,
    FeatureRequest,
    RenameColumnsRequest,
    SourceImportRequest,
    SplitIndexRequest,
)
from app.services.data_pipeline import (
    add_custom_features,
    add_technical_features,
    clean_market_data,
    read_dataset,
    rename_columns,
    save_dataset,
    split_index_columns,
)

router = APIRouter(prefix="/api/datasets", tags=["数据集"])


def create_dataset_record(db: Session, name: str, df, source_id: Optional[int] = None) -> Dataset:
    from pandas import DataFrame as PdfDf

    if isinstance(df, PdfDf) and df.empty:
        raise HTTPException(status_code=400, detail="未获取到可用数据")
    destination = get_settings().upload_dir / f"{sanitize_filename(name) or 'dataset'}.csv"
    save_dataset(df, destination)
    item = Dataset(name=name, source_id=source_id, path=str(destination), row_count=len(df), status="raw")
    db.add(item)
    commit_or_409(db, "数据集保存失败")
    db.refresh(item)
    return item


@router.post("/upload", response_model=DatasetOut)
def upload_dataset(
    name: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not name.strip():
        raise HTTPException(status_code=400, detail="数据集名称不能为空")
    file = ensure_uploaded_file(file)
    settings = get_settings()
    filename = safe_upload_name(file, {".csv", ".json"})
    destination = settings.upload_dir / filename
    save_upload(file, destination)
    try:
        df = read_dataset(destination)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"数据文件读取失败: {exc}") from exc
    item = Dataset(name=name, path=str(destination), row_count=len(df), status="raw")
    db.add(item)
    commit_or_409(db, "数据集保存失败")
    db.refresh(item)
    return item


@router.post("/from-api", response_model=DatasetOut)
def import_dataset_from_api(
    payload: ApiImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not payload.name.strip() or not payload.url.strip():
        raise HTTPException(status_code=400, detail="名称和 URL 不能为空")
    df = fetch_api_dataframe(payload.url, payload.method, payload.params, payload.headers, payload.body)
    return create_dataset_record(db, payload.name, df, payload.source_id)


@router.post("/from-source", response_model=DatasetOut)
def import_dataset_from_source(
    payload: SourceImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    source = db.get(DataSource, payload.source_id)
    if not source:
        raise HTTPException(status_code=404, detail="数据源不存在")
    config = json.loads(source.config or "{}")
    if source.source_type == "api":
        base_url = str(config.get("base_url", "")).rstrip("/")
        url = f"{base_url}/{payload.path.lstrip('/')}" if payload.path else base_url
        headers = {**config.get("headers", {}), **payload.headers}
        df = fetch_api_dataframe(url, payload.method, payload.params, headers, payload.body)
        return create_dataset_record(db, payload.name, df, source.id)
    if source.source_type == "file":
        directory = Path(config.get("directory", ""))
        file_path = directory / payload.path if payload.path else directory
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="数据源文件不存在")
        df = read_dataset(file_path)
        return create_dataset_record(db, payload.name, df, source.id)
    raise HTTPException(status_code=400, detail="该数据源类型暂不支持直接导入")


@router.get("")
def list_datasets(
    page: int = 1, page_size: int = 10, keyword: str = "", exact: bool = False,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    query = apply_text_query(db.query(Dataset), Dataset, ["name", "status"], keyword, exact).order_by(Dataset.id.desc())
    return paginated(query, page, page_size)


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    return item


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewOut)
def preview_dataset(
    dataset_id: int,
    limit: int = Query(20, ge=1, le=1000),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    df = read_dataset(item.path)
    return {
        "columns": [str(col) for col in df.columns],
        "rows": df.head(limit).fillna("").to_dict(orient="records"),
        "row_count": len(df),
    }


@router.put("/{dataset_id}", response_model=DatasetOut)
def update_dataset(dataset_id: int, payload: dict, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    item.name = payload.get("name", item.name)
    item.status = payload.get("status", item.status)
    if "enabled" in payload:
        item.enabled = payload["enabled"]
    commit_or_409(db, "数据集更新失败")
    db.refresh(item)
    return item


@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.put("/{dataset_id}/toggle", response_model=DatasetOut)
def toggle_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    item.enabled = not item.enabled
    db.commit()
    db.refresh(item)
    return item


@router.post("/{dataset_id}/clean", response_model=DatasetOut)
def clean_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    dataset = db.get(Dataset, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在")
    try:
        df = clean_market_data(read_dataset(dataset.path))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"数据清洗失败: {exc}") from exc
    output = Path(dataset.path).with_name(f"{Path(dataset.path).stem}_clean.csv")
    save_dataset(df, output)
    dataset.path = str(output)
    dataset.row_count = len(df)
    dataset.status = "cleaned"
    commit_or_409(db, "数据集更新失败")
    db.refresh(dataset)
    return dataset


@router.post("/{dataset_id}/features", response_model=DatasetOut)
def build_features(
    dataset_id: int, payload: FeatureRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    dataset = db.get(Dataset, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="数据集不存在")
    try:
        df = add_technical_features(read_dataset(dataset.path), payload.features)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"特征生成失败: {exc}") from exc
    output = Path(dataset.path).with_name(f"{Path(dataset.path).stem}_features.csv")
    save_dataset(df, output)
    dataset.path = str(output)
    dataset.row_count = len(df)
    dataset.status = "featured"
    commit_or_409(db, "数据集更新失败")
    db.refresh(dataset)
    return dataset


@router.post("/{dataset_id}/rename-columns", response_model=DatasetOut)
def rename_dataset_columns(
    dataset_id: int, payload: RenameColumnsRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    try:
        df = rename_columns(read_dataset(item.path), payload.column_mapping)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"列重命名失败: {exc}") from exc
    output = Path(item.path).with_name(f"{Path(item.path).stem}_renamed.csv")
    save_dataset(df, output)
    item.path = str(output)
    item.row_count = len(df)
    item.status = "cleaned"
    commit_or_409(db, "数据集更新失败")
    db.refresh(item)
    return item


@router.post("/{dataset_id}/split-index", response_model=DatasetOut)
def split_dataset_index(
    dataset_id: int, payload: SplitIndexRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    try:
        df = split_index_columns(read_dataset(item.path), payload.column, payload.separator, payload.new_columns)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"索引拆分失败: {exc}") from exc
    output = Path(item.path).with_name(f"{Path(item.path).stem}_split.csv")
    save_dataset(df, output)
    item.path = str(output)
    item.row_count = len(df)
    item.status = "cleaned"
    commit_or_409(db, "数据集更新失败")
    db.refresh(item)
    return item


@router.post("/{dataset_id}/custom-features", response_model=DatasetOut)
def build_custom_features(
    dataset_id: int, payload: CustomFeatureRequest,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    item = db.get(Dataset, dataset_id)
    if not item:
        raise HTTPException(status_code=404, detail="数据集不存在")
    df = read_dataset(item.path)
    try:
        if payload.builtin_features:
            df = add_technical_features(df, payload.builtin_features)
        if payload.feature_ids:
            rules = db.query(FeatureRule).filter(
                FeatureRule.id.in_(payload.feature_ids),
                FeatureRule.enabled == True,
            ).all()
            custom_rules_from_db = [{"name": r.name, "expression": r.expression} for r in rules]
            if custom_rules_from_db:
                df = add_custom_features(df, custom_rules_from_db)
        if payload.custom_rules:
            df = add_custom_features(df, payload.custom_rules)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"特征生成失败: {exc}") from exc
    output = Path(item.path).with_name(f"{Path(item.path).stem}_features.csv")
    save_dataset(df, output)
    item.path = str(output)
    item.row_count = len(df)
    item.status = "featured"
    commit_or_409(db, "数据集更新失败")
    db.refresh(item)
    return item
