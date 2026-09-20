"""GitCode API 封装模块（基于 gitcode-api SDK）

从 raw REST（v4, gitcode.net/api/v4）迁移到官方 SDK（v5, api.gitcode.com/api/v5）。
SDK 文档见 docs/如何从gitcode获取数据.md。

提供同步与异步两套接口：
- 同步：list_repos_in_org / search_projects / list_merge_requests / get_merge_request_detail
- 异步：对应 async_ 前缀版本，用 AsyncGitCode，需在 asyncio 事件循环中 await

所有函数返回本地数据模型（Repository / MergeRequest），SDK 模型仅用于内部映射。
"""

import asyncio
from typing import Callable, Optional

from gitcode_api import GitCode, AsyncGitCode

from models.data_models import MergeRequest, Repository, LabelInfo
from utils.helpers import get_iso_timestamp


def _get_client(token: str, owner: Optional[str] = None, repo: Optional[str] = None) -> GitCode:
    """构建同步 GitCode SDK 客户端。"""
    return GitCode(api_key=token, owner=owner, repo=repo)


def _get_async_client(token: str, owner: Optional[str] = None, repo: Optional[str] = None) -> AsyncGitCode:
    """构建异步 GitCode SDK 客户端。"""
    return AsyncGitCode(api_key=token, owner=owner, repo=repo)


def _to_bool(v) -> Optional[bool]:
    """将 API 返回值转为 bool，None/缺失返回 None。兼容 bool/str/0/1。"""
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("true", "1", "yes", "passed", "ok"):
            return True
        if s in ("false", "0", "no", "failed", ""):
            return False
    return None


def _norm_org_path(org: str) -> str:
    """组织名归一化：支持完整 URL 或纯路径，去掉协议和末尾斜杠。"""
    if org.startswith("http://") or org.startswith("https://"):
        from urllib.parse import urlparse
        parsed = urlparse(org)
        org = parsed.path.lstrip("/")
    return org.rstrip("/")


def _map_repository(r) -> Repository:
    """SDK Repository → 本地 Repository。"""
    # path_with_namespace 优先 full_name，去掉首尾空白和中间多余空格
    pwn = (
        getattr(r, "full_name", None)
        or getattr(r, "path", "")
        or getattr(r, "name", "")
        or ""
    )
    pwn = pwn.strip()
    # 规范化：去掉 "/" 两侧的空格（如 "CPF-RN / rnt" → "CPF-RN/rnt"）
    pwn = "/".join(part.strip() for part in pwn.split("/"))
    return Repository(
        id=getattr(r, "id", 0) or 0,
        name=(getattr(r, "name", "") or "").strip(),
        path_with_namespace=pwn,
        url=(getattr(r, "html_url", None) or getattr(r, "web_url", None) or getattr(r, "http_url_to_repo", "") or "").strip(),
        description=(getattr(r, "description", "") or "").strip(),
    )


def list_repos_in_org(org: str, token: str) -> list[Repository]:
    """获取组织/群组下的所有仓库（分页拉全）。"""
    org_path = _norm_org_path(org)
    client = _get_client(token)
    repos: list[Repository] = []
    page = 1
    per_page = 100
    while True:
        batch = client.orgs.list_repos(org=org_path, page=page, per_page=per_page)
        if not batch:
            break
        for r in batch:
            repos.append(_map_repository(r))
        if len(batch) < per_page:
            break
        page += 1
    return repos


def search_projects(query: str, token: str) -> list[Repository]:
    """搜索项目/仓库。"""
    client = _get_client(token)
    repos: list[Repository] = []
    page = 1
    per_page = 100
    while True:
        batch = client.search.repositories(q=query, page=page, per_page=per_page)
        if not batch:
            break
        for r in batch:
            repos.append(_map_repository(r))
        if len(batch) < per_page:
            break
        page += 1
    return repos


def list_merge_requests(
    owner: str,
    repo: str,
    token: str,
    state: str = "all",
    days: int = 30,
    author: Optional[str] = None,
) -> list[MergeRequest]:
    """获取指定仓库的 PR/MR 列表（分页拉全）。

    Args:
        owner: 仓库所有者（组织或用户名）
        repo: 仓库名
        token: GitCode access token
        state: all / opened / merged / closed
        days: 只查近 N 天创建的
        author: 按作者筛选（login）
    """
    client = _get_client(token, owner=owner, repo=repo)
    since = get_iso_timestamp(days)
    mrs: list[MergeRequest] = []
    page = 1
    per_page = 100
    while True:
        kwargs = {
            "page": page,
            "per_page": per_page,
            "state": state,
            "created_after": since,
            "sort": "updated_at",
            "direction": "desc",
        }
        if author:
            kwargs["author"] = author
        batch = client.pulls.list(**kwargs)
        if not batch:
            break
        for pr in batch:
            user = getattr(pr, "user", None)
            author_name = getattr(user, "name", None) or getattr(user, "login", "") or ""
            author_email = getattr(user, "email", "") or ""
            url = getattr(pr, "html_url", None) or getattr(pr, "web_url", "") or ""
            mrs.append(MergeRequest(
                iid=getattr(pr, "iid", None) or getattr(pr, "number", 0) or 0,
                title=getattr(pr, "title", "") or "",
                url=url,
                author_name=author_name,
                author_email=author_email,
                state=getattr(pr, "state", "") or "",
                created_at=getattr(pr, "created_at", "") or "",
                merged_at=getattr(pr, "merged_at", None),
                # 注意：列表接口不返回 ci/合并就绪字段，需 get_merge_request_detail 补全
            ))
        if len(batch) < per_page:
            break
        page += 1
    return mrs


def get_merge_request_detail(
    owner: str,
    repo: str,
    number: int,
    token: str,
) -> tuple:
    """获取单个 PR 详情，返回 5 个合并就绪状态字段。

    用 pulls.get(number) 拉取，这些字段在列表接口不返回，详情接口才有。
    通过属性访问（APIObject.__getattr__ 从原始 data 兜底取值）。

    Returns:
        (ci_state_passed, can_merge_check, mergeable, non_ff_passed, resolve_discussion_passed)
        每项为 Optional[bool]，缺失返回 None。
    """
    client = _get_client(token, owner=owner, repo=repo)
    pr = client.pulls.get(number=number)
    return (
        _to_bool(_safe_attr(pr, "ci_state_passed")),
        _to_bool(_safe_attr(pr, "can_merge_check")),
        _to_bool(_safe_attr(pr, "mergeable")),
        _to_bool(_safe_attr(pr, "non_ff_passed")),
        _to_bool(_safe_attr(pr, "resolve_discussion_passed")),
    )


def _safe_attr(obj, name):
    """安全取属性，缺失返回 None（避免 __getattr__ 抛 AttributeError）。"""
    try:
        return getattr(obj, name)
    except AttributeError:
        return None


# ============================================================
# 异步版本（用 AsyncGitCode，避免阻塞 UI）
# ============================================================

async def async_list_repos_in_org(org: str, token: str) -> list[Repository]:
    """异步获取组织/群组下的所有仓库（分页拉全）。"""
    org_path = _norm_org_path(org)
    repos: list[Repository] = []
    async with _get_async_client(token) as client:
        page = 1
        per_page = 100
        while True:
            batch = await client.orgs.list_repos(org=org_path, page=page, per_page=per_page)
            if not batch:
                break
            for r in batch:
                repos.append(_map_repository(r))
            if len(batch) < per_page:
                break
            page += 1
    return repos


async def async_list_merge_requests(
    owner: str,
    repo: str,
    token: str,
    state: str = "all",
    days: int = 30,
    author: Optional[str] = None,
    per_page: int = 50,
    max_pages: int = 1,
    start_page: int = 1,
    on_batch: Optional[Callable[[list], None]] = None,
) -> list[MergeRequest]:
    """异步获取指定仓库的 PR/MR 列表（分页，可限制页数和起始页）。

    每页拉取后立即调用 on_batch 回调（流式显示），无需等全部完成。
    每页并发补全该页 PR 的 CI / 合并就绪字段（pulls.get）。

    Args:
        per_page: 每页数量，默认 50
        max_pages: 最多拉取页数，默认 1（只拉第一页，避免限流）
        start_page: 起始页码，默认 1（"更多..."功能从下一页继续）
        on_batch: 每页完成后的回调，参数为该页的 MergeRequest 列表
    """
    since = get_iso_timestamp(days)
    mrs: list[MergeRequest] = []
    async with _get_async_client(token, owner=owner, repo=repo) as client:
        page = start_page
        end_page = start_page + max_pages - 1
        while page <= end_page:
            kwargs = {
                "page": page,
                "per_page": per_page,
                "state": state,
                "created_after": since,
                "sort": "updated_at",
                "direction": "desc",
            }
            if author:
                kwargs["author"] = author
            batch = await client.pulls.list(**kwargs)
            if not batch:
                break
            page_mrs: list[MergeRequest] = []
            for pr in batch:
                user = getattr(pr, "user", None)
                author_name = getattr(user, "name", None) or getattr(user, "login", "") or ""
                author_email = getattr(user, "email", "") or ""
                url = getattr(pr, "html_url", None) or getattr(pr, "web_url", "") or ""
                page_mrs.append(MergeRequest(
                    iid=getattr(pr, "iid", None) or getattr(pr, "number", 0) or 0,
                    title=getattr(pr, "title", "") or "",
                    url=url,
                    author_name=author_name,
                    author_email=author_email,
                    state=getattr(pr, "state", "") or "",
                    created_at=getattr(pr, "created_at", "") or "",
                    merged_at=getattr(pr, "merged_at", None),
                ))
            mrs.extend(page_mrs)
            # 并发补全本页 PR 的 CI 字段
            if page_mrs:
                await _enrich_prs_async(client, page_mrs)
            # 流式回调：本页（含 CI）就绪即通知 UI 显示
            if on_batch:
                on_batch(page_mrs)
            if len(batch) < per_page:
                break
            page += 1
    return mrs


async def _enrich_prs_async(client, mrs: list[MergeRequest]) -> None:
    """并发为每个 PR 补全 CI 等合并就绪字段。单条失败不中断整体。

    字段来源（实测 pulls.get 返回，见 docs/gitcode修正.md）：
    - can_merge_check / mergeable：顶层
    - ci_state_passed / non_ff_passed / resolve_discussion_passed：嵌套在 mergeable_state 对象里

    并发策略（文档解法 B）：
    - 并发上限 10
    - 遇 429 自动退避重试（最多 3 次，指数退避）
    """
    sem = asyncio.Semaphore(10)
    import asyncio as _aio

    async def _fill_one(pr: MergeRequest) -> None:
        async with sem:
            for attempt in range(3):
                try:
                    detail = await client.pulls.get(number=pr.iid)
                    # 顶层字段
                    pr.can_merge_check = _to_bool(_safe_attr(detail, "can_merge_check"))
                    pr.mergeable = _to_bool(_safe_attr(detail, "mergeable"))
                    # 嵌套字段：mergeable_state 对象内（兼容 dict 和 APIObject）
                    ms = _safe_attr(detail, "mergeable_state") or {}
                    if hasattr(ms, "data"):
                        ms = ms.data
                    pr.ci_state_passed = _to_bool(ms.get("ci_state_passed") if isinstance(ms, dict) else None)
                    pr.non_ff_passed = _to_bool(ms.get("non_ff_passed") if isinstance(ms, dict) else None)
                    pr.resolve_discussion_passed = _to_bool(ms.get("resolve_discussion_passed") if isinstance(ms, dict) else None)
                    # labels：PR 详情返回的标签列表（Label 对象或字符串）
                    raw_labels = _safe_attr(detail, "labels") or []
                    labels = []
                    for lb in raw_labels:
                        name = getattr(lb, "name", None) or (lb if isinstance(lb, str) else "")
                        if name:
                            color = (getattr(lb, "color", "") or "") if not isinstance(lb, str) else ""
                            text_color = (getattr(lb, "text_color", "") or "") if not isinstance(lb, str) else ""
                            labels.append(LabelInfo(name=name, color=color, text_color=text_color))
                    pr.labels = labels
                    return
                except Exception as e:
                    msg = str(e)
                    if "429" in msg or "too large" in msg.lower():
                        # 限流：指数退避（2s, 4s, 8s）
                        await _aio.sleep(2 ** (attempt + 1))
                        continue
                    # 非限流错误：打印后放弃该条
                    print(f"[DEBUG] 异步补全 PR {pr.iid} 失败: {e}")
                    return
            print(f"[DEBUG] PR {pr.iid} 补全失败：限流重试耗尽")

    await asyncio.gather(*[_fill_one(pr) for pr in mrs])


def run_async(coro):
    """在新事件循环中运行异步协程并返回结果（供 QThread 调用）。

    QThread 中不能复用主线程的事件循环，故新建独立循环。
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()

