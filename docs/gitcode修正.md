你这提醒对，我上一轮有两处讲得不够准，先认一下，再对齐最新版（gitcode-api 现在 PyPI 最新是 **1.3.2，2026-06-14** 发 的，1.2.21 是 06-05 的，你如果是最近 `pip install -U` 大概率已经是 1.3.x）。

## 上一轮我讲错/讲模糊的两个点

**① `ci_state_passed` 不在 `pulls.list()` 返回里，只在 `pulls.get()` 的 `mergeable_state` 子对象里**

`GET /repos/{owner}/{repo}/pulls`（列表）返回体字段  ：`number` / `title` / `state` / `mergeable` / `draft` / `source_branch` / `target_branch` 这类基础字段有，但 **`ci_state_passed`、`can_merge_check` 这些不在列表接口返回里**。

它们藏在 **单 PR 接口** `GET /repos/{owner}/{repo}/pulls/{number}` 的 `mergeable_state` 对象下 ：

```json
"mergeable_state": {
  "ci_state_passed": true,
  "resolve_discussion_passed": true,
  "branch_missing_passed": true,
  "non_ff_passed": true,
  "merged_by_user_passed": true,
  "work_in_progress_passed": true,
  "approval_reviewers_required_passed": true,
  ...
}
```

所以 SDK 侧如果你写 `pull.ci_state_passed`——**大概率是 `pull.mergeable_state.ci_state_passed`**，取决于 1.3.x 有没有把 mergeable_state 拍平到顶层。你可以 `dir(pull)` 或 `as_dict(pull)` 看一眼真实属性名。

**② `pulls.list()` 在 1.3.x 下 `page` / `per_page` / `state` / `sort` / `direction` 都还在**（collaboration 模块的 `AsyncPullsResource.list` 签名 ，跟 issues 同形），分页机制没变，所以"分次拉"那部分思路没问题，但你"太卡"的根因可能不是分页，而是——

## 你"太卡"的真凶八成是：list 没有 ci_state_passed，你得逐条 get

如果你流程是"拉 PR 列表 → 读每个 PR 的 CI 状态"，那：

- `pulls.list()` 一页 100 条很快（一次 HTTP）
- 但 `ci_state_passed` 只在 `pulls.get(number)` 才有 → 100 个 PR = 100 次 HTTP，**这才是卡的原因**，不是 list 分页的问题

## 针对"要 CI 状态又不想逐条 get 慢"的两个解法

**解法 A：用 v5 REST 直调 `mergeable_state` 批量？不行，v5 没这接口**

GitCode v5 没有 GitHub 那种 `list PRs with mergeable_state` 的 `?include=mergeable_state` 参数，列表就是不给 `mergeable_state`。所以要么接受逐条 get，要么——

**解法 B：用 `only_count` + 并发 get（最快的靠谱方案）**

先用 list 只拿 ID 列表 + count，再并发 `get` 补 `mergeable_state`：

```python
import asyncio
from gitcode_api import AsyncGitCode

async def scan_pr_ci(owner, repo, max_concurrent=10):
    async with AsyncGitCode(api_key="xxx", owner=owner, repo=repo) as client:
        # 1）先拿总数，不拿数组（only_count 是 CLI --set only_count=true 那个参数）
        # SDK 侧 pulls.list 没把 only_count 暴露成关键字参？看 1.3.x 源码——
        # 没有的话就正常 list 拿 IDs 就好，per_page=100 一页够
        pulls = await client.pulls.list(state="open", per_page=100)
        ids = [p.number for p in pulls]

    # 2）并发 pulls.get，Semaphore 控速
    sem = asyncio.Semaphore(max_concurrent)
    async with AsyncGitCode(api_key="xxx", owner=owner, repo=repo) as client:
        async def fetch_pr(n):
            async with sem:
                return await client.pulls.get(number=n)

        prs = await asyncio.gather(*(fetch_pr(n) for n in ids), return_exceptions=True)

    # 3）读 ci_state_passed（注意路径可能是 mergeable_state 下）
    for p in prs:
        if isinstance(p, Exception):
            continue
        ms = p.mergeable_state  # 1.3.x 属性名，自己 dir(p) 确认
        print(p.number, ms.ci_state_passed, ms.resolve_discussion_passed)

asyncio.run(scan_pr_ci("xxx", "yyy"))
```

`max_concurrent=10` 差不多，GitCode 限流 50/分钟，10 路并发一轮 100 个 PR 也就 10 次 batch，不会撞 429。

**解法 C：如果你其实只关心"CI 没过的 PR"，换个思路**

不走 PR 接口，走 **commit statuses**——每个 PR 的 `head.sha` 去查 `/repos/.../commits/{sha}/statuses`，但这个 v5 也没批量接口，省不了多少。真正省事的是 **WebHook**：配个 `merge_request` 事件的 WebHook，`action=open/update`，事件体里就带 `mergeable_state`，不用轮询。

## 建议你先确认两件事

```bash
pip show gitcode-api          # 看版本，1.2.21 还是 1.3.x？
```

```python
from gitcode_api import AsyncGitCode
import asyncio

async def peek():
    async with AsyncGitCode(api_key="xxx", owner="x", repo="y") as c:
        p = (await c.pulls.list(state="open", per_page=1))[0]
        print(p.as_dict())   # 看 list 返回到底有没有 ci_state_passed
        d = await c.pulls.get(number=p.number)
        print(d.as_dict())   # 看 get 返回 mergeable_state 在哪

asyncio.run(peek())
```

跑一下把 `as_dict()` 贴出来，我就知道你这版 SDK 把 `mergeable_state` 拍没拍平，前面代码能对齐到你真实版本。

你现在是卡在"list 分页慢"还是"list + 逐 get 慢"？前者调 `per_page=100` 就够，后者就得走上面并发 get 那套。