你要在 **Python 中通过 GitCode（类似 GitLab 的国产平台）API**，用 **Private Token（具备 api 权限）** 拉取**近一个月已合并/创建的 Merge Request（PR）**，直接用 GitCode 的 **GitLab REST API v4** 即可。

---

## ✅ GitCode API 基本信息

GitCode 兼容 **GitLab API v4**，端点格式：

```
https://gitcode.net/api/v4/projects/{project_id}/merge_requests
```

> ⚠️ 注意域名：GitCode 是 `gitcode.net`（不是 github / gitee）

---

## ✅ Python 示例（requests）

```python
import requests
from datetime import datetime, timedelta, timezone

# ===== 配置 =====
GITCODE_TOKEN = "glpat-xxxxxxxxxxxxxxxxxxxx"   # 你的 Private Token（api 权限）
PROJECT_ID   = 123456                           # 项目 ID（URL 里能看到，或调 /projects 查）
BASE_URL     = "https://gitcode.net/api/v4"

# 近一个月
since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

# ===== 请求 MR 列表 =====
url = f"{BASE_URL}/projects/{PROJECT_ID}/merge_requests"
params = {
    "state": "merged",      # 或 "opened"/"closed"/"all"
    "created_after": since,  # 按创建时间过滤；也可用 updated_after
    "order_by": "updated_at",
    "sort": "desc",
    "per_page": 100,         # 最多 100，翻页需处理 pagination
    "scope": "all",          # all / created_by_me / assigned_to_me
}
headers = {
    "PRIVATE-TOKEN": GITCODE_TOKEN
}

resp = requests.get(url, params=params, headers=headers, timeout=30)
resp.raise_for_status()
mrs = resp.json()

# ===== 简单输出 =====
for mr in mrs:
    print(
        f"!{mr['iid']:>5}  [{mr['state']}]  {mr['title']}"
        f"  author={mr['author']['username']}"
        f"  merged_at={mr.get('merged_at', '-')}"
    )
```

---

## ✅ 关键参数说明

| 参数 | 说明 |
|---|---|
| `state` | `merged` / `opened` / `closed` / `all` |
| `created_after` | ISO8601，过滤近一个月创建的 MR |
| `updated_after` | 按最后更新时间过滤（有时更实用） |
| `per_page` / `page` | 默认 20，最大 100；超过需翻页 |
| `scope` | `created_by_me` / `assigned_to_me` / `all` |
| `PRIVATE-TOKEN` Header | 放你的 GitCode Token（不是 Bearer） |

---

## ✅ 获取 PROJECT_ID（两种方式）

### 方式 1：从 URL 看
```
https://gitcode.net/your-group/your-repo/-/merge_requests/1
```
→ 有时项目 ID 直接显示在设置 → General → Project ID

### 方式 2：API 查（搜项目名）
```python
resp = requests.get(
    "https://gitcode.net/api/v4/projects",
    params={"search": "your-repo-name"},
    headers={"PRIVATE-TOKEN": GITCODE_TOKEN}
)
for p in resp.json():
    print(p["id"], p["path_with_namespace"])
```

---

## ✅ 翻页示例（超过 100 条 MR）

```python
all_mrs = []
page = 1
while True:
    params["page"] = page
    r = requests.get(url, params=params, headers=headers, timeout=30)
    r.raise_for_status()
    batch = r.json()
    if not batch:
        break
    all_mrs.extend(batch)
    if len(batch) < 100:
        break
    page += 1
```

---

## ✅ Token 权限要求

你的 Private Token 需勾选：
- ✅ `api`（必须）
- ✅ `read_api`（通常包含在 api 里）
- ✅ `read_repository`（如要查 repo 信息）

在 GitCode → **用户设置 → 访问令牌（Access Tokens）** 创建。

---

## ✅ 一句话总结

> **GitCode 兼容 GitLab v4 API，用 `GET /api/v4/projects/{id}/merge_requests?created_after=<近30天>&state=merged` + `PRIVATE-TOKEN` Header 即可拉取近一个月 PR，Python 侧用 `requests` 调。**

如果你要：
- 只统计你本人提交的 MR（`scope=created_by_me` + 登录用户 ID 过滤）
- 输出为 CSV / JSON / 发企微通知
- 同时拉 **Commit 列表（非 MR）**

告诉我，我给你补全。