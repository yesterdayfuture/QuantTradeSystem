"""公司资料管理路由。"""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import apply_text_query, commit_or_409, current_user, get_db, paginated
from app.models.entities import CompanyProfile, User
from app.models.schemas import CompanyProfileIn, CompanyProfileOut

router = APIRouter(prefix="/api/company-profiles", tags=["公司资料"])


def parse_json_object(raw: str) -> dict:
    if not raw:
        return {}
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("请求配置必须是 JSON 对象")
    return value


@router.post("", response_model=CompanyProfileOut)
def create_profile(payload: CompanyProfileIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = CompanyProfile(**payload.model_dump())
    db.add(item)
    commit_or_409(db, "公司资料信息不合法")
    db.refresh(item)
    return item


@router.get("")
def list_profiles(
    page: int = 1,
    page_size: int = 10,
    keyword: str = "",
    exact: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    query = apply_text_query(db.query(CompanyProfile), CompanyProfile, ["company_name", "industry"], keyword, exact)
    return paginated(query.order_by(CompanyProfile.id.desc()), page, page_size)


@router.get("/{profile_id}", response_model=CompanyProfileOut)
def get_profile(profile_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(CompanyProfile, profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="公司资料不存在")
    return item


@router.put("/{profile_id}", response_model=CompanyProfileOut)
def update_profile(profile_id: int, payload: CompanyProfileIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(CompanyProfile, profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="公司资料不存在")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    commit_or_409(db, "公司资料更新失败")
    db.refresh(item)
    return item


@router.post("/{profile_id}/fetch", response_model=CompanyProfileOut)
def fetch_profile(profile_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(CompanyProfile, profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="公司资料不存在")
    if item.source_type == "url" and item.source_url:
        try:
            method = (item.source_method or "GET").upper()
            params = parse_json_object(item.request_params)
            headers = parse_json_object(item.request_headers)
            body = parse_json_object(item.request_body)
            url = item.source_url
            data = None
            if method == "GET" and params:
                separator = "&" if "?" in url else "?"
                url = f"{url}{separator}{urlencode(params)}"
            if method == "POST":
                payload = body or params
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                headers = {"Content-Type": "application/json", **headers}
            request = Request(url, data=data, headers=headers, method=method)
            with urlopen(request, timeout=10) as response:
                item.raw_content = response.read(200_000).decode("utf-8", errors="ignore")
            item.last_fetch_status = f"URL {method} 拉取成功"
        except (URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            item.last_fetch_status = f"URL 拉取失败: {exc}"
    elif item.source_type == "database" and item.database_config:
        item.last_fetch_status = "已配置数据库拉取，请接入对应数据库采集器"
    else:
        item.last_fetch_status = "未配置可拉取的数据源"
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{profile_id}")
def delete_profile(profile_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    item = db.get(CompanyProfile, profile_id)
    if not item:
        raise HTTPException(status_code=404, detail="公司资料不存在")
    db.delete(item)
    db.commit()
    return {"deleted": True}
