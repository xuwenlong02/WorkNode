官方 CLI reference 在 https://code.claude.com/docs/zh-CN/cli-reference，下面这份是按"你这种非交互+续 session+init 等价"的使用路径重排过的速查版，比官方表更贴脚本化场景。适用 **Claude Code CLI v2.1.168+**。

---

# Claude Code CLI 完整用法参考

## 一、三种调用形态

| 形态 | 触发 | 示例 |
|---|---|---|
| **交互式 REPL** | `claude` 进终端 | `claude "explain this project"` |
| **非交互 print** | `-p` / `--print` | `claude -p "explain" --output-format json` |
| **管道** | stdin 喂入 | `cat logs.txt \| claude -p "分析错误"` |

---

## 二、顶层子命令

| 子命令 | 作用 | 示例 |
|---|---|---|
| `claude` | 启动交互式会话 | `claude` |
| `claude "query"` | 带初始提示启交互 | `claude "explain this project"` |
| `claude -p "query"` | 非交互，输出后退出 | `claude -p "explain" --output-format json` |
| `claude -c` | 续当前目录最近会话 | `claude -c` |
| `claude -r <id/name>` | 按 ID/名称恢复会话 | `claude -r "auth-refactor" "Finish PR"` |
| `claude update` | 更新到最新版 | `claude update` |
| `claude install [ver]` | 装/重装本机二进制 | `claude install stable` |
| `claude auth login/out/status` | 认证管理 | `claude auth login --console` |
| `claude mcp` | MCP 服务器配置 | `claude mcp list` |
| `claude plugin` | 插件管理 | `claude plugin install xxx` |
| `claude agents` | 监控/分派后台 sub-agent | `claude agents --json` |
| `claude attach <id>` | 终端挂到后台会话 | `claude attach 7c5dcf5d` |
| `claude stop/kill <id>` | 停后台会话 | `claude stop 7c5dcf5d` |
| `claude rm <id>` | 删后台会话（记录保留可 `--resume`） | `claude rm 7c5dcf5d` |
| `claude respawn <id>` | 重启后台会话（对话保留） | `claude respawn 7c5dcf5d` |
| `claude logs <id>` | 后台会话最近输出 | `claude logs 7c5dcf5d` |
| `claude daemon status/stop` | supervisor 诊断/停止 | `claude daemon status` |
| `claude remote-control` | 启 Remote Control 服（被 Claude.ai 控） | `claude remote-control --name "My Proj"` |
| `claude setup-token` | 生成长期 OAuth token（CI 用） | `claude setup-token` |
| `claude project purge [path]` | 清项目本地状态 | `claude project purge --dry-run` |
| `claude ultrareview [target]` | 非交互跑 ultrareview | `claude ultrareview 1234 --json` |

> 💡 `claude --help` **不会列出全部 flag**，缺的不代表不存在。

---

## 三、CLI 启动 Flag（按场景分组）

### 🔹 会话控制（你最关心的那组）

| Flag | 说明 | 示例 |
|---|---|---|
| `-p, --print` | 非交互输出后退出 | `claude -p "query"` |
| `-c, --continue` | 续当前目录最近会话 | `claude -c -p "check types"` |
| `-r, --resume <id/name>` | 按 ID/名称恢复 | `claude -r abc123 "continue"` |
| `--session-id <uuid>` | **主动指定会话 ID**（续 session 必用） | `claude -p "..." --session-id xxx` |
| `--fork-session` | 恢复时新建 fork ID（原会话不动） | `claude -r xxx -p "..." --fork-session` |
| `-n, --name <name>` | 给会话设显示名 | `claude -n "refactor-auth"` |
| `--max-turns <n>` | 限制 agent 轮次（非交互） | `--max-turns 5` |
| `--from-pr <pr>` | 恢复与 PR 关联的会话 | `claude --from-pr 42` |

### 🔹 模型与推理

| Flag | 说明 | 示例 |
|---|---|---|
| `--model <alias\|full>` | 指定模型（sonnet/opus/haiku 或全名） | `--model claude-opus-4-7` |
| `--effort <low/med/high/max>` | 思考力度 | `--effort high` |
| `--fallback-model <model>` | 主模型过载时备用（仅 `-p`） | `--fallback-model haiku` |
| `--max-budget-usd <amt>` | API 花费上限（仅 `-p`） | `--max-budget-usd 5` |
| `--advisor <model>` | 开 server-side advisor（v2.1.170+） | `--advisor opus` |

### 🔹 权限（非交互脚本核心）

| Flag | 说明 | 示例 |
|---|---|---|
| `--allowedTools <list>` | 免确认白名单（支持限定符） | `"Bash(git:*)" "Write" "Read"` |
| `--disallowedTools <list>` | 禁止列表 | `"Bash(rm:*)"` |
| `--permission-mode <mode>` | default / plan / auto / dontAsk / bypassPermissions | `--permission-mode plan` |
| `--permission-prompt-tool <tool>` | 非交互下用指定 MCP tool 处理权限弹窗 | `--permission-prompt-tool mcp_auth` |
| `--dangerously-skip-permissions` | 跳过全部权限（沙箱/CI 用，**本地慎用**） | — |

> `allowedTools` 限定符上一轮讲过了：Bash 前缀锁、文件路径 glob、WebFetch 域名锁、MCP 全名，脚本化必用。

### 🔹 提示与输出

| Flag | 说明 | 示例 |
|---|---|---|
| `--system-prompt <text>` | **替换**整个系统提示 | `--system-prompt "You are a security auditor"` |
| `--append-system-prompt <text>` | 追加到默认系统提示后 | `--append-system-prompt "Always use TS"` |
| `--system-prompt-file <path>` | 从文件加载系统提示（替换，print 模式） | `--system-prompt-file ./sp.txt` |
| `--output-format <fmt>` | text / json / stream-json | `--output-format json` |
| `--input-format <fmt>` | text / stream-json | `--input-format stream-json` |
| `--include-partial-messages` | stream-json 时含部分事件 | 需配 `--output-format stream-json` |
| `--json-schema <schema>` | 结构化输出 schema | — |
| `--verbose` | 详细日志（turn-by-turn） | `claude --verbose` |
| `--context <text>` | 额外上下文文本 | `--context "$(cat NOTES.md)"` |

### 🔹 工作区与 Agent

| Flag | 说明 | 示例 |
|---|---|---|
| `--add-dir <dir>` | 追加可访问目录（**不是 `--work-dir`**，工作目录就是 cwd） | `--add-dir ../lib ../apps` |
| `--agent <name>` | 指定当前会话 agent（覆盖设置） | `--agent my-custom-agent` |
| `--agents <json>` | JSON 动态定义 sub-agent | `'{"reviewer":{"description":"...","prompt":"..."}}'` |
| `--tools <list>` | 指定可用工具，`""` 禁用全部 MCP | — |
| `-w, --worktree [name]` | 新 git worktree 中启会话 | `claude --worktree feat-x` |
| `--tmux` | worktree 时建 tmux 会话 | — |
| `--mcp-config <file>` | 从 JSON 加载 MCP 配置 | `--mcp-config mcp.json` |
| `--strict-mcp-config` | 仅用 `--mcp-config` 指定的 MCP | — |
| `--ide` | 自动连 IDE | — |

### 🔹 其他

| Flag | 说明 |
|---|---|
| `--config <path>` | 自定义 settings 文件路径 |
| `--brief` | 简洁的 agent→user 通信 |
| `-d, --debug [filter]` | 调试模式，可按类过滤 |
| `--debug-file <path>` | 调试日志写文件 |
| `--chrome / --no-chrome` | Chrome 集成开关 |
| `--enable-auto-mode` | 启用 auto 模式（Shift+Tab 多一个 auto 档） |
| `-v, --version` | 版本号 |
| `-h, --help` | 帮助 |

---

## 四、会话内 Slash 命令（交互式才有，`/` 触发）

挑和你场景相关的列：

| 命令 | 作用 |
|---|---|
| `/init` | 扫项目生成 `CLAUDE.md`（非交互等价见上一轮） |
| `/compact [指令]` | 压缩对话腾上下文（续 session 时常用） |
| `/clear` | 清对话历史（alias: `/reset`, `/new`） |
| `/cost` / `/usage` | token 用量 & 费用 |
| `/model [model]` | 中途切模型 |
| `/memory` | 编辑 `CLAUDE.md` |
| `/permissions` | 查看/管权限 |
| `/resume` | 恢复历史（alias `/continue`） |
| `/agent` / `/agents` | 管 sub-agent |
| `/config [k=v]` | 改设置（v2.1.181+ 支持 `key=value` 直设） |
| `/effort [level/auto]` | 调推理深度 |
| `/diff` | 交互式 diff 查看 |
| `/doctor` | 诊断安装 |
| `/help` | 列全部 |

---

## 五、你的场景：非交互 + 续 session + init 等价 组合示例

```bash
# ① 进项目（工作目录 = cwd，额外目录靠 --add-dir）
cd /your/project

# ② "init" 等价轮 —— 定死 session-id，放 Write/Bash 权限
MY_ID="550e8400-e29b-41d4-a716-446655440000"
claude -p "
扫描本项目代码库，生成根目录 CLAUDE.md，包含：技术栈、目录结构、
构建/测试/启动命令、编码规范。写完直接落盘，不要确认。
" \
  --session-id "$MY_ID" \
  --allowedTools "Read" "Write" "Glob" "Grep" \
  --allowedTools "Bash(git:*)" "Bash(npm:*)" \
  --output-format json

# ③ 续同一 session 干活
claude -p "基于 CLAUDE.md 的规范，给登录模块加单测" \
  --resume "$MY_ID" \
  --max-turns 5 \
  --allowedTools "Read" "Edit" "Write" "Glob" "Grep" \
  --allowedTools "Bash(npm test:*)" "Bash(git:*)"

# ④ fork 出新分支会话（原会话不动）
claude -p "换种方案重做登录" \
  --resume "$MY_ID" --fork-session \
  --allowedTools "Read" "Write" "Edit" "Bash(git:*)"
```

---

> ⚠️ 版本迭代快，`claude --help` 不全，**以 `code.claude.com/docs/zh-CN/cli-reference` 最新页为准**。上面表里 `--advisor`（v2.1.170+）、`/config key=value`（v2.1.181+）这类带版本的我都标了，用之前 `claude --version` 对一下。

要不要我把这份再缩成一张 **"非交互脚本专用" 的极简表**（去掉交互/slash/worktree 那些你用不上的），只留 `-p` / `--resume` / `--session-id` / `--allowedTools` / `--max-turns` / `--output-format` 这组？你这种 CI/脚本化场景一张表就够了。




官方 tools-reference 页  给的是 **Claude Code 全部内置工具 ~40 个**，工具名就是 `--allowedTools` / `--disallowedTools` / permission rules 里用的那个字符串。下面按类别重排，并把"是否需权限弹窗"一并标了——**标 Yes 的才需要在 `--allowedTools` 里显式放行，No 的默认免确认**（但写上也能跑，无害）。

---

# `--allowedTools` 完整工具列表

## 📁 文件操作

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `Read` | 读文件（文本/图片/PDF/Jupyter） | **No** |
| `Write` | 新建/覆写文件（已存在文件需先 Read） | **Yes** |
| `Edit` | 精确字符串替换改文件 | **Yes** |
| `Glob` | 按名称模式找文件（`**/*.ts`） | **No** |
| `Grep` | ripgrep 按内容搜 | **No** |
| `NotebookEdit` | 按 cell_id 改 Jupyter notebook | **Yes** |
| `LSP` | 语言服务器：跳定义/找引用/类型报错 | **No** |

## 🖥️ 执行环境

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `Bash` | 跑 shell 命令（git/npm/pytest 都在这） | **Yes** |
| `PowerShell` | Windows 原生 PowerShell（其他 OS 需 opt-in） | **Yes** |
| `Monitor` | 后台跑命令，每行输出回喂给 Claude（v2.1.98+） | **Yes** |

## 🌐 网络

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `WebSearch` | API 级联网搜索 | **Yes** |
| `WebFetch` | 抓 URL → HTML 转 Markdown + 抽取 | **Yes** |

## 🤖 Agent & 编排

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `Agent` | 派 sub-agent（独立 context window） | **No** |
| `Workflow` | 动态 workflow：协调多 sub-agent 返回统一结果 | **Yes** |
| `Skill` | 执行 `.claude/skills/` 下的 skill（prompt-driven） | **Yes** |
| `SendMessage` | 给 agent team 队友发消息 / 按 ID 恢复 subagent | **No** |

> 💡 `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` 才开的 team 工具：`TeamCreate` / `TeamDelete`，不上表（实验性）。

## ✅ 任务管理（v2.1.16+ 新 Task* 族，替代旧 `TodoWrite`）

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `TaskCreate` | 任务列表新建 | **No** |
| `TaskGet` | 取单任务详情 | **No** |
| `TaskList` | 列全部任务及状态 | **No** |
| `TaskUpdate` | 改状态/依赖/详情，也可删任务 | **No** |
| `TaskStop` | 按 ID 杀后台任务 | **No** |
| ~~`TaskOutput`~~ | 取后台任务输出（**已弃用**，改走 Read 读输出路径） | — |
| ~~`TodoWrite`~~ | 旧会话清单（v2.1.142 起**默认禁用**，改 `Task*` 族；设 `CLAUDE_CODE_ENABLE_TASKS=0` 可回退） | — |

## ⏰ 计划任务 & worktree

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `CronCreate` | 会话内建 cron（--resume 可恢复，未过期） | **No** |
| `CronDelete` | 按 ID 撤 cron | **No** |
| `CronList` | 列会话内全部 cron | **No** |
| `EnterPlanMode` | 切入 Plan Mode（先设计再写码） | **No** |
| `ExitPlanMode` | 提计划待批 + 退出 Plan Mode | **Yes** |
| `EnterWorktree` | 建隔离 git worktree 并切入 | **No** |
| `ExitWorktree` | 退回原目录 | **No** |

## 🔧 其他 / 集成

| 工具名 | 说明 | 需权限 |
|---|---|---|
| `AskUserQuestion` | 多选提问收需求 | **No** |
| `Artifact` | 把 HTML/MD 发布成交互式 claude.ai 页面（Team/Enterprise + /login） | **Yes** |
| `ListMcpResourcesTool` | 列已连 MCP server 暴露的 resource | **No** |
| `ReadMcpResourceTool` | 按 URI 读指定 MCP resource | **No** |
| `RemoteTrigger` | claude.ai 上 CRUD Routine（Pro/Max/Team/Enterprise） | **No** |
| `PushNotification` | 桌面/手机推送（Remote Control 连上时） | **No** |
| `ScheduleWakeup` | 重排 self-paced /loop 下次迭代时间（Claude 自调用，你不用管） | **No** |
| `ToolSearch` | tool search 启用时搜/加载延迟工具 | **No** |
| `WaitForMcpServers` | 等后台还在连的 MCP server（tool search 关时才出现） | **No** |
| `ShareOnboardingGuide` | 传 ONBOARDING.md 拿共享链接（Pro/Max/Team/Enterprise） | **Yes** |

## 🔌 MCP 工具命名规则

不在上表，但 `--allowedTools` 里常要写：

```
mcp__<server>__<tool>          # 单工具，如 mcp__puppeteer__navigate
mcp__<server>                  # 整个 server 全放
```

> ⚠️ MCP 权限**不支持 `*` 通配**，必须写全名。

---

## 附：几种常见白名单组合（直接抄）

来自官方 + 社区实践 ，按场景挑：

**① 只读分析（code review / 架构梳理）**
```bash
--allowedTools "Read" "Glob" "Grep"
```

**② 测试 runner（读 + 搜 + 跑 test/lint）**
```bash
--allowedTools "Read" "Glob" "Grep" \
  --allowedTools "Bash(npm test:*)" "Bash(npm run lint:*)" "Bash(git:*)"
```

**③ init 等价轮（你上一轮那个场景）**
```bash
--allowedTools "Read" "Write" "Glob" "Grep" \
  --allowedTools "Bash(git:*)" "Bash(npm:*)" "WebFetch(domain:*)"
```

**④ 完整写码 + 提交（CI 里谨慎用）**
```bash
--allowedTools "Read" "Edit" "Write" "Glob" "Grep" \
  --allowedTools "Bash(git:*)" "Bash(npm test:*)" "Bash(npm run build:*)"
```

**⑤ 彻底裸奔（沙箱/容器里才用）**
```bash
--dangerously-skip-permissions
# 等价于 allowedTools 放全部 + 免确认，本地千万别开
```

---

> 工具总数随版本涨（v2.1.142 弃 `TodoWrite` 换 `Task*` 族、v2.1.98 加 `Monitor`、v2.1.170 加 `--advisor` 对应的 advisor tool 走服务端不算内置），**最新以 `code.claude.com/docs/zh-CN/tools-reference` 为准**。上面这套在 v2.1.168+ 是齐的。