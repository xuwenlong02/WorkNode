有，**GitCode 有现成的 Python SDK**——`gitcode-api`（PyPI 上就有），拉 PR 直接调 `client.pulls.list()` / `client.pulls.get()` 就行，不用自己拼 REST。

## 装包

```bash
pip install -U gitcode-api
```

> 顺手设个环境变量，后面不用每次传 token：
> ```bash
> export GITCODE_ACCESS_TOKEN="你的token"
> # 或从 GITCODE_TOKEN 读也行，逻辑一样
> ```

## 拉 PR 示例

**同步版**——列某个仓库的 open PR：

```python
from gitcode_api import GitCode

with GitCode(
    api_key="你的token",
    owner="SushiNinja",
    repo="GitCode-API",
) as client:
    pulls = client.pulls.list(state="open", per_page=20)
    for p in pulls:
        print(p.number, p.title, p.state)
```

**异步版**：

```python
import asyncio
from gitcode_api import AsyncGitCode

async def main():
    async with AsyncGitCode(owner="xxx", repo="yyy") as client:
        pulls = await client.pulls.list(state="open")
        print(len(pulls))

asyncio.run(main())
```

**单 PR 详情** + 文件变更也能拿：

```python
pull = client.pulls.get(number=42)          # 单 PR
files = client.pulls.files(number=42)        # 变更文件列表
commits = client.pulls.commits(number=42)    # PR 内 commits
```

SDK 还带个 CLI，不想写代码直接 shell 跑也行：

```bash
gitcode-api pulls list --owner xxx --repo yyy --state open
```



---

## 不想装 SDK？直接 curl 也行

GitCode 的 REST 是 v5 风格，Base URL：

```
https://api.gitcode.com/api/v5
```

拉 PR 列表：

```bash
curl -H "PRIVATE-TOKEN: $GITCODE_TOKEN" \
  "https://api.gitcode.com/api/v5/repos/{owner}/{repo}/pulls?state=open&per_page=20"
```

返回的字段跟 GitLab MR 很像：`number` / `iid` / `title` / `state` / `source_branch` / `target_branch` / `mergeable` 这些都有。

---

## 几个踩坑提醒

1. **Token 权限**：去 https://gitcode.com/setting/token-classic 开 `read_api`、`read_repository`，不然 pulls 接口会 401
2. **限流**：默认 50/分钟、4000/小时，脚本批量扫的时候注意下
3. **PR vs MR**：GitCode 接口路径叫 `pulls`，但返回体里字段名（如 `mergeable`、`source_branch`）其实是 GitLab MR 那套，别跟 GitHub 的 PR schema 混了
4. **CLI 还能启 MCP**：`pip install "gitcode-api[mcp]" && gitcode-api serve`，给 Claude Code / OpenAI tools 当 function calling 用，更省事

> 💡 如果你只是想接入 CI/CD 或做个 PR 巡检机器人，`gitcode-api` + WebHook（MR 事件 `action=open/update/merge`）组合就够了，WebHook 配在仓库 设置 → WebHooks 里。

你要的是 Python 还是别的语言（Go/JS）？JS 那边目前没看到官方 SDK，基本都是直接调 v5 REST 或找个 axios/fetch 包自己封。


可以的，`pulls.list()` 原生就带 `page` / `per_page`（max 100），SDK 层不会自动给你翻完所有页，所以"一次性太卡"多半是 `per_page` 设太大，或者你想全量但要自己分页。 的 `PullsResource.list()` 签名里 `page`/`per_page` 都齐了。

## 基础：手动翻页

最稳的写法，一页一页来，内存也小：

```python
import asyncio
from gitcode_api import AsyncGitCode

async def list_all_pulls(owner, repo, state="open", page_size=50):
    async with AsyncGitCode(api_key="xxx", owner=owner, repo=repo) as client:
        all_pulls = []
        page = 1
        while True:
            chunk = await client.pulls.list(
                state=state, page=page, per_page=page_size
            )
            if not chunk:
                break
            all_pulls.extend(chunk)
            # 不满一页说明到尾了
            if len(chunk) < page_size:
                break
            page += 1
        return all_pulls

pulls = asyncio.run(list_all_pulls("xxx", "yyy", page_size=50))
print(len(pulls))
```

`per_page` 建议 **50 或 100**，太小会多一次 RTT，太大单页 payload 胀。

## 进阶：并发翻多页（AsyncGitCode 的正确姿势）

如果你 PR 总量几百上千，单页串行翻仍然慢，可以 `asyncio.gather` 并发几页一起拉——但**别贪多**，GitCode 限流 50/分钟，Semaphore 控一下：

```python
import asyncio
from gitcode_api import AsyncGitCode

async def list_pulls_concurrent(owner, repo, state="open", per_page=100, max_pages=5):
    async with AsyncGitCode(api_key="xxx", owner=owner, repo=repo) as client:
        sem = asyncio.Semaphore(5)  # 并发 ≤5，防限流

        async def fetch_page(p):
            async with sem:
                return await client.pulls.list(
                    state=state, page=p, per_page=per_page
                )

        # 先并发拉前 N 页
        tasks = [fetch_page(p) for p in range(1, max_pages + 1)]
        pages = await asyncio.gather(*tasks)

        # 拍平，遇到空页截断（简单版，严格点要再补拉）
        result = []
        for chunk in pages:
            if not chunk:
                break
            result.extend(chunk)
        return result
```

> 💡 `max_pages` 先估一下：比如你知道仓库 open PR 大概 300 个，`per_page=100` + `max_pages=3` 就够了，不用真的扫到尾。

## 如果你目的是"巡检 CI 状态"，还有更快的路子

接上一轮你问的 CI 编译状态——如果最终目标是"把所有 PR 的 `ci_state_passed` 扫一遍"，**不要每页拉完再拉详情**，`pulls.list()` 返回里其实已经有 `ci_state_passed` / `can_merge_check` 这些字段了，根本不用 `pulls.get(number)` 逐个补。所以最轻的量级是：

```python
async def scan_ci_status(owner, repo):
    async with AsyncGitCode(api_key="xxx", owner=owner, repo=repo) as client:
        pulls = await client.pulls.list(state="open", per_page=100)
        for p in pulls:
            print(p.number, p.title, p.ci_state_passed, p.can_merge_check)
```

一页 100 条，open PR 一般几十个的话**一次请求就够**，不存在"太卡"。

只有当你需要每 PR 的 **commit statuses 明细**（每步 job 的 success/pending/failure）时，才需要 list → 取 `head.sha` → 并发拉 statuses，那种场景下 `asyncio.gather` + Semaphore 才有价值。

## 几个容易踩的

- **`only_count=True`** 可以只拿计数不拿数组，先 `list(only_count=True)` 探总数，再决定翻几页，避免盲循环
- **`since` / `updated_after`** 参数可以裁掉老 PR，列表瞬间变小：`pulls.list(state="open", updated_after="2026-06-01T00:00:00+08:00")`
- 并发翻页别超过 5~8 路，GitCode 限流 50/分钟，撞了会 429
- 如果你用的是 `owner/repo` 在 client 构造器里定了，调 `pulls.list()` 不用再传 owner/repo，少打俩参数

你现在卡的是"PR 总数太多单页慢"，还是"拉完列表还要逐个拉详情导致慢"？前者调 `per_page=100` + 分页就够，后者得换 `gather` 并发详情。