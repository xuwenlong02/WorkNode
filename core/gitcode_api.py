"""GitCode API 封装模块"""

from typing import Optional

import requests

from models.data_models import MergeRequest, Repository
from utils.helpers import get_iso_timestamp

BASE_URL = "https://gitcode.net/api/v4"


def _headers(token: str) -> dict[str, str]:
    return {"PRIVATE-TOKEN": token}


def list_repos_in_org(org: str, token: str) -> list[Repository]:
    """获取组织/群组下的所有仓库"""
    repos: list[Repository] = []
    page = 1
    # 如果 org 是完整 URL（如 https://gitcode.com/thirdparty-transplant），提取路径部分
    if org.startswith("http://") or org.startswith("https://"):
        from urllib.parse import urlparse
        parsed = urlparse(org)
        # 提取域名后的路径作为 group 名称
        org_path = parsed.path.lstrip("/")
    else:
        org_path = org

    # 去掉末尾的斜杠
    org_path = org_path.rstrip("/")

    while True:
        # 使用 groups/{group_path}/projects 获取群组下的仓库
        resp = requests.get(
            f"{BASE_URL}/groups/{org_path}/projects",
            params={
                "per_page": 100,
                "page": page,
            },
            headers=_headers(token),
            timeout=30,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        for p in batch:
            repos.append(Repository(
                id=p["id"],
                name=p["name"],
                path_with_namespace=p["path_with_namespace"],
                url=p.get("web_url", p.get("http_url_to_repo", "")),
                description=p.get("description", ""),
            ))
        if len(batch) < 100:
            break
        page += 1
    return repos


def search_projects(query: str, token: str) -> list[Repository]:
    """搜索项目"""
    repos: list[Repository] = []
    resp = requests.get(
        f"{BASE_URL}/projects",
        params={"search": query, "per_page": 100},
        headers=_headers(token),
        timeout=30,
    )
    resp.raise_for_status()
    for p in resp.json():
        repos.append(Repository(
            id=p["id"],
            name=p["name"],
            path_with_namespace=p["path_with_namespace"],
            url=p.get("web_url", p.get("http_url_to_repo", "")),
            description=p.get("description", ""),
        ))
    return repos


def list_merge_requests(
    project_id: int,
    token: str,
    state: str = "all",
    days: int = 30,
    author: Optional[str] = None,
) -> list[MergeRequest]:
    """获取指定项目的 MR 列表"""
    mrs: list[MergeRequest] = []
    since = get_iso_timestamp(days)
    params: dict = {
        "state": state,
        "created_after": since,
        "order_by": "updated_at",
        "sort": "desc",
        "per_page": 100,
        "scope": "all",
    }
    if author:
        params["scope"] = "created_by_me"

    page = 1
    while True:
        params["page"] = page
        resp = requests.get(
            f"{BASE_URL}/projects/{project_id}/merge_requests",
            params=params,
            headers=_headers(token),
            timeout=30,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        for mr in batch:
            mrs.append(MergeRequest(
                iid=mr["iid"],
                title=mr["title"],
                url=mr.get("web_url", f"https://gitcode.net/{mr.get('references', {}).get('full', '')}"),
                author_name=mr["author"]["name"],
                author_email=mr.get("author", {}).get("email", ""),
                state=mr["state"],
                created_at=mr["created_at"],
                merged_at=mr.get("merged_at"),
            ))
        if len(batch) < 100:
            break
        page += 1
    return mrs


def get_project_id(project_path: str, token: str) -> Optional[int]:
    """根据项目路径获取项目ID"""
    encoded = project_path.replace("/", "%2F")
    try:
        resp = requests.get(
            f"{BASE_URL}/projects/{encoded}",
            headers=_headers(token),
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["id"]
    except requests.HTTPError:
        return None
