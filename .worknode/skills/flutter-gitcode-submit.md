## 基本信息

**名称**：`flutter-gitcode-submit`（GitCode 单条提交）

**功能**：把已经完成鸿蒙化适配的 Flutter 库导出为「干净快照」，以**一条 commit** 推送到 GitCode。核心要点：

- 在**独立导出目录**中 `git init`，不改写原仓库历史（Gitee 上可能已有多条 commit），不动原仓库的 `gitee`/`origin` 远程
- 自动过滤：丢弃所有路径中任意一段以 `.` 开头的目录（含 `.ohos-adaptation`、`.github`、`.omc`、`.vscode`、`.idea`、`.claude` 等）、build 产物目录（`build`、`.hvigor`、`oh_modules`、`node_modules`、`.cxx`）、任意位置的 `CLAUDE.md`；但保留点**文件**（`.gitignore`、`.gitattributes` 等）和工程配置文件（`build.gradle`、`build-profile.json5`、`buildinfo.json5`）
- 修改导出快照中 `example/ohos/AppScope/app.json5` 与 `example_auto/ohos/AppScope/app.json5`（存在才改）的 `bundleName` 为 `com.hxa.flutter.{pubspec.name}`
- commit 标题固定为「鸿蒙化适配」，**禁止** `Co-authored-by`（防止 Cursor 注入）
- 快照必须来自 `git archive HEAD`，导出后 `signingConfigs` 必须为 `[]`，不得出现 `storeFile`/`storePassword`
- 不修改任何 `git config`，作者信息只用环境变量 / `commit-tree` 参数
- 默认只改导出快照，不改原仓库；回复语言为简体中文

**硬性门禁**：每次执行都必须确认两件事——**完整 GitCode HTTPS 地址** 和 **完整作者名+邮箱**，未齐前禁止 `--commit`、禁止 `--push`、禁止自行套用默认组织/上次会话/全局 config/原仓库 local。

**触发场景**：用户提到 GitCode 提交、往 gitcode 推、一条 commit、hxa-flutter、鸿蒙化适配推送、不要提交点目录 / CLAUDE.md / .ohos-adaptation、确认作者、确认 gitcode 地址等。

## 用法

以技能方式调用，遵循 5 步进度清单，分两个阶段执行：

1. **收集输入**：向用户确认库路径、GitCode 地址、作者。GitCode 地址先按默认组织探测 `https://gitcode.com/hxa-flutter/<库目录名>`（用 `git ls-remote` 检查是否存在/是否占位仓），把拟定地址写给用户后**停住等回复**；作者则只读打印 `git config --global`、原仓库 `--local`、原仓库生效值三行候选后**停住等回复**。用户回复中必须出现完整 URL 和完整「用户名 / 邮箱」字符串才算确认，只说「用默认/还是那个」要再追问。
2. **导出与过滤**：优先跑本 skill 的脚本 `python scripts/export_gitcode.py --src <库路径> --dest <导出目录> --prepare`，脚本完成 `git archive HEAD` → 删点目录/build 产物/`CLAUDE.md` → 写 bundleName → 打印统计与检查项。把将提交的顶层目录、文件数、bundleName、拟定地址、作者候选报给用户，等确认。
3. **提交与推送**（只有地址和作者都已确认、且用户明确同意后）：跑脚本 `--commit --push`，脚本用 `git commit-tree` 写一条 commit 再推送。远程若只有 GitCode 建仓占位（`Initial commit` + 仅 `README.md`）用 `--force-with-lease` 覆盖；远程已有真实内容时先停下来问用户，禁止默默 force。

**特殊分支行为**：
- 用户说「先不要直接提交」或未明确「可以提交/推送」时：只做到步骤 2，把将包含/排除清单、拟定地址、作者候选列出，停住
- 两项确认可写在同一条回复里（例如地址 + `xiawenqiang / 971609531@qq.com` + 可以提交）

## 参数

脚本 `scripts/export_gitcode.py` 的参数：

| 参数 | 说明 |
|------|------|
| `--src <库路径>` | 源 Flutter 库路径，如 `repos/swipeable_page_route` |
| `--dest <导出目录>` | 独立导出目录（新仓库），工作区建议 `_gitcode_export/<库名>/`（可先清空） |
| `--prepare` | 仅执行导出与过滤阶段：`git archive HEAD` → 删除点目录/build 产物/`CLAUDE.md` → 写入 bundleName → 打印统计与检查项，不提交 |
| `--author-name <名>` | 提交作者姓名（经确认后传入，替代 git config） |
| `--author-email <邮箱>` | 提交作者邮箱（经确认后传入） |
| `--remote <地址>` | GitCode 远程地址，推送时用 SSH 格式 `git@gitcode.com:<org>/<repo>.git` |
| `--commit` | 执行提交（写一条 commit，用 `git commit-tree`） |
| `--push` | 执行推送 |

**输入变量（需用户确认）**：
- **库路径**：源仓库路径（必填，缺则停）
- **GitCode HTTPS 地址**：默认探测 `https://gitcode.com/hxa-flutter/<库目录名>`，必须得到用户本轮确认的完整 URL
- **作者名+邮箱**：展示全局/原仓库本地/原仓库生效三组 `git config` 候选，必须得到用户本轮确认的完整「名 / 邮箱」字符串

**bundleName 取值**：`com.hxa.flutter.{name}`，其中 `{name}` 取自包根 `pubspec.yaml` 的 `name` 字段。

## 示例

以 `swipeable_page_route` 库为例：

- 库名 `swipeable_page_route` → bundleName `com.hxa.flutter.swipeable_page_route`
- 拟定 GitCode 地址：`https://gitcode.com/hxa-flutter/swipeable_page_route`
- 作者示例：`xiawenqiang` / `971609531@qq.com`

**步骤 2（导出与过滤）**：
```bash
python scripts/export_gitcode.py --src repos/swipeable_page_route --dest _gitcode_export/swipeable_page_route --prepare
```

**步骤 3（确认后提交与推送）**：
```bash
python scripts/export_gitcode.py --src repos/swipeable_page_route --dest _gitcode_export/swipeable_page_route \
  --author-name xiawenqiang --author-email 971609531@qq.com \
  --remote git@gitcode.com:hxa-flutter/swipeable_page_route.git \
  --commit --push
```

**排除内容**：`.ohos-adaptation`、`.github`、`.omc`、`CLAUDE.md`、工作区带密钥的 `build-profile.json5`；可选排除（先问再删）：`flake.nix`/`flake.lock`、`*.log`、`*.iml`。

**推完核对标准**：
- `git rev-list --count HEAD` = 1
- `git log -1 --format=%B` 只有 `鸿蒙化适配`，无 `Co-authored-by`
- 作者为用户指定的名/邮箱
- 远程 `HEAD` 与本地一致