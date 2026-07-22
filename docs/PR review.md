GitCode 确实有官方 Python SDK，包名叫 **`gitcode-api`**（注意不是 `gitcode`，那个是模型上传 CLI，装错就白忙）——社区维护，底层 `httpx`，sync/async 双客户端，资源分组跟 GitHub SDK 类似（`client.pulls` / `client.repos` / `client.issues`），PR 评论全封装在 `client.pulls` 下。

---

## 一、包区分（别装错）

| PyPI 包名 | 用途 | 你要的 |
|---|---|---|
| **`pip install gitcode-api`** | REST API SDK（sync/async httpx）| ✅ 这个 |
| `pip install gitcode` | 模型/数据集上传 CLI（类似 huggingface_hub）| ❌ 不是这个 |

Go 侧也有 `github.com/yi-nology/gitcode_api`，但你是 Python + WorkBuddy，忽略。

---

## 二、安装 + 鉴权

```bash
pip install -U gitcode-api
```

鉴权两种：

```python
# 方式 A：环境变量（推荐）
export GITCODE_ACCESS_TOKEN="your-token"

# 方式 B：代码里传
from gitcode_api import GitCode
client = GitCode(api_key="your-token", owner="thirdparty-transplant", repo="usage-docs")
```

`owner` / `repo` 挂 client 上后，后面所有 `client.pulls.xxx(number=42)` 就不用再传 owner/repo 了，SDK 自动拼 URL。

---

## 三、PR 评论的 SDK 方法（对照你上轮 REST 接口）

`client.pulls` 资源组下 PR 评论相关：

| SDK 方法 | 对应 REST | 说明 |
|---|---|---|
| `list_comments(number=, page=, per_page=)` | `GET /repos/.../pulls/{n}/comments` | 拿评论列表 |
| `create_comment(number=, body, commit_id, path, position)` | `POST .../comments` | 发评论（整体/行内） |
| `get_comment(comment_id=)` | `GET .../comments/{id}` | 单条评论 |
| `update_comment(comment_id=, body=)` | `PATCH .../comments/{id}` | 改评论 |
| （delete 也有，文档略） | `DELETE .../comments/{id}` | 删评论 |

---

## 四、Sync 示例（WorkBuddy 侧最贴合）

```python
from gitcode_api import GitCode

client = GitCode(
    api_key="your-token",
    owner="thirdparty-transplant",
    repo="usage-docs",
)

# 1. 拿 PR #42 的所有评论（含行内 + 整体）
comments = client.pulls.list_comments(number=42, per_page=100)
for c in comments:
    print(c.id, c.user.login, getattr(c, "path", None), c.body[:60])

# 2. 只拿行内 diff comment（comment_type 靠 **params 透传，SDK 没封成命名参）
diff_comments = client.pulls.list_comments(
    number=42, per_page=100,
    **{"comment_type": "diff_comment"}  # SDK 没给 comment_type 命名参，走 **params
)
for c in diff_comments:
    print(f"[{c.path}:L{c.position}] {c.user.login}: {c.body[:80]}")

# 3. 发整体评论
comment = client.pulls.create_comment(
    number=42,
    body="整体 LGTM，下版把 null 判掉就行",
)
print(comment.id)

# 4. 发行内评论（要 commit_id + path + position）
comment = client.pulls.create_comment(
    number=42,
    body="这里判空有问题，应该用 weak_ptr",
    commit_id="abc123def456",        # PR head commit SHA
    path="entry/src/main/cpp/PackageProvider.cpp",
    position=120,                     # diff 内行号（不是文件绝对行号）
)
print(comment.id)

# 5. 读单条 + 改
c = client.pulls.get_comment(comment_id=123456)
print(c.body)
c2 = client.pulls.update_comment(comment_id=123456, body="修正后的评论")
```

> ⚠️ `comment_type` / `direction` 这类筛选参，SDK 的 `list_comments` 签名里**没封成命名参**（只封了 `page`/`per_page`），要透传 `**{"comment_type": "diff_comment"}` 给底层请求。这是 `gitcode-api` v1.1.3 的现状，作者后续可能会补。

---

## 五、Async 示例（WorkBuddy `ai_module` 是 asyncio 世界，用这个）

```python
import asyncio
from gitcode_api import AsyncGitCode

async def main():
    client = AsyncGitCode(
        api_key="your-token",
        owner="thirdparty-transplant",
        repo="usage-docs",
    )
    # 拿 PR #42 行内 review 意见
    comments = await client.pulls.list_comments(
        number=42, per_page=100, **{"comment_type": "diff_comment"}
    )
    for c in comments:
        print(c.id, c.path, c.position, c.body[:80])
    
    # 回复一条评论（走 discussions 路径，SDK 目前没封，需手调）
    # await client._request("POST", f".../pulls/42/discussions/{did}/comments", json={"body": "已修"})
    
    await client.close()

asyncio.run(main())
```

`AsyncGitCode` 支持 `async with`，WorkBuddy 的 `ClaudeAgentClient` 同生命周期管就行。

---

## 六、WorkBuddy 里怎么嵌（落地建议）

你 `ai_module` 现在 Claude 只看得见 `git diff` + 文件内容，看不见 PR review 意见——这是 Claude 改不准 reviewer 诉求的主因。嵌一个 `GitCodeClient` 单例到 `ai_module`：

```python
# ai_module/gitcode_client.py
from gitcode_api import AsyncGitCode
from functools import lru_cache

@lru_cache(None)
def get_gitcode_client():
    import os
    return AsyncGitCode(
        api_key=os.getenv("GITCODE_ACCESS_TOKEN"),
        owner=os.getenv("GITCODE_OWNER"),
        repo=os.getenv("GITCODE_REPO"),
    )

async def fetch_pr_review_comments(pr_number: int) -> list[dict]:
    """拿 PR 行内 review 意见，喂给 Claude 当上下文"""
    client = get_gitcode_client()
    comments = await client.pulls.list_comments(
        number=pr_number, per_page=100, **{"comment_type": "diff_comment"}
    )
    return [
        {
            "file": c.path,
            "line": c.position,
            "reviewer": c.user.login,
            "body": c.body,
        }
        for c in comments
    ]
```

然后在 `ContextPicker` 里加一个候选源 `"pr_review"`，`StartWorkPanel` 如果当前分支关联了 PR（`git branch --contains` + `git remote` 反查 PR number，或让用户手动绑），就把 review 意见塞进 Claude 的 system prompt append：

```
## Reviewer 意见（PR#42）
- PackageProvider.cpp L120 @alice: 这里判空有问题，应该用 weak_ptr
- PackageProvider.cpp L205 @bob: 这个循环可以 parallel_for
```

Claude 改代码时就对着这些意见修，比裸 `git diff` 准一个量级。改完再 `client.pulls.create_comment(number=42, body="已按 review 修 L120 weak_ptr，见 commit xxx")` 回一条，闭环。

---

要不要我把 **`GitCodeClient` 单例 + `ContextPicker` 的 `pr_review` 候选源 + Claude system prompt 注入** 这三段直接嵌进你现有 `ai_module/` 出个 diff？还是你先 `pip install gitcode-api` 把 sync 示例跑通 PR #42 的评论列表再说？