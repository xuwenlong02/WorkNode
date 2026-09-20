根据对 `SKILL.md` 文件及相关参考资料的分析，以下是结构化的分析结果：

---

## Skill 结构化分析：`rn-adapted-library`

### 1. 基本信息

| 属性 | 内容 |
|------|------|
| **Skill 名称** | `rn-adapted-library` |
| **功能定位** | 查找已完成鸿蒙（OpenHarmony）适配的 React Native 三方库 |
| **数据来源** | OpenHarmony-RN 三方库适配列表、社区贡献 |
| **维护文件** | `references/adapted-libraries.json`（结构化数据）、`references/adapted-libraries.md`（可读表格） |

---

### 2. 核心功能

该 Skill 用于回答以下问题：
- 某个 React Native 模块是否已有 OHOS（鸿蒙）适配版本
- 获取适配仓库地址和版本信息
- 寻找替代方案

**触发关键词**：已适配库、鸿蒙适配、OHOS 三方库、rn_packages、TPC 库、替代方案、是否支持鸿蒙

---

### 3. 使用方式与执行流程

该 Skill 要求**严格按优先级顺序执行检索**，采用"命中即停"策略：

```
┌─────────────────────────────────────────────────────────────┐
│  Step 1: 本地 JSON 数据库匹配（优先级最高）                   │
│     ↓ 命中 adapted → 停止                                    │
│     ↓ 未命中 / 其他状态 → 继续                                │
│  Step 2: 本地已适配项目参考                                   │
│     ↓ 命中 → 停止                                            │
│     ↓ 未命中 → 继续                                          │
│  Step 3: 在线仓库检索（usage-docs）                           │
│     ↓ 命中 adapted → 停止                                    │
│     ↓ 未命中 → 继续                                          │
│  Step 4: 全网搜索（最后手段）                                 │
└─────────────────────────────────────────────────────────────┘
```

---

### 4. 各步骤详细说明

#### Step 1：本地 JSON 数据库匹配
- **目标文件**：`references/adapted-libraries.json`
- **搜索方式**：在 JSON 中搜索库名关键词（不区分大小写、忽略 `_` 和 `-` 差异）
- **返回信息**：
  - 适配状态（`adapted` / `in_development` / `not_adapted` / `js_only`）
  - 最新适配版本号
  - OHOS 仓库名
  - 仓库地址
  - 是否支持 Autolinking

#### Step 2：本地已适配项目参考
- **目标文件**：`$ROOT/repos-rn/plugins.json`（路径：`../../repos-rn/plugins.json`）
- **筛选条件**：status 为 `completed` 或 `coding-library` 等成功状态
- **参考内容**：`repos-rn/{module_name}/.rn-ohos-adaptation/` 下的产物和代码实现
- **适用场景**：要适配的模块与已完成模块功能相近时参考

#### Step 3：在线仓库检索（usage-docs）
- **克隆仓库**：
  ```bash
  git clone --depth 1 https://gitcode.com/OpenHarmony-RN/usage-docs.git agent-rn/.claude/skills/rn-adapted-library/_usage-docs/usage-docs
  ```
- **搜索文件**：`agent-rn/.claude/skills/rn-adapted-library/_usage-docs/usage-docs/zh-cn/README.md`
- **搜索关键词**：
  - `<package_name>`（原 npm 包名，如 `react-native-xxx`）
  - `<repo_name>`（原仓库名）
  - `<scope_name>`（原 scope，如 `@react-native-community`）
  - `@react-native-oh-tpl`（鸿蒙化 npm scope）
  - `鸿蒙化库名`
- **判定规则**：
  - 出现 `@react-native-oh-tpl/...` → `adapted`，立即停止
  - 未命中则在 `zh-cn/` 目录下搜索单库文档（文件名匹配 + 内容阅读）
  - 单库文档中出现 `@react-native-oh-tpl/...` / `react-native-oh-library` / 明确"鸿蒙化库名" → `adapted`
  - 出现"开发中" → `in_development`
  - 以上都未命中 → 继续 Step 4

#### Step 4：全网搜索
- **执行条件**：Step 1-3 全部未命中时
- **搜索关键词组合**：
  - `{package_name} OpenHarmony react-native 适配`
  - `{package_name} HarmonyOS react-native harmony`
  - `react-native-harmony-{package_name}`

---

### 5. 数据字段说明（JSON 数据库）

每个库包含以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `original_name` | string | 原 npm 包名 |
| `original_version` | string | 原库版本 |
| `new_architecture` | boolean/null | 是否支持新架构 |
| `ohos_package_name` | string/null | 鸿蒙化后的包名（@react-native-oh-tpl/...） |
| `npm_url` | string/null | npm 包地址 |
| `status` | string | 适配状态（adapted/in_development/not_adapted/js_only） |
| `doc_url` | string/null | 文档路径 |

---

### 6. 适配状态说明

| 状态值 | 中文 | 含义 | 建议操作 |
|--------|------|------|----------|
| `adapted` | 已适配 | 可直接通过 npm 或仓库依赖引入 | 返回仓库地址和版本号，建议 npm install 或 git 依赖 |
| `in_development` | 开发中 | 社区正在适配，暂不可用 | 告知正在开发，建议寻找替代方案或自行适配 |
| `not_adapted` | 未适配 | 无 OHOS 支持 | 需自行实现原生代码，参考 `ohos-coding-guide` Skill |
| `js_only` | 纯 JS | 无原生平台代码，天然兼容 | 直接使用原始 npm 包，无需适配 |

---

### 7. 使用建议示例（当库已适配时）

```bash
# 方式一：npm 安装 harmony 版本
npm install <package_name>@harmony

# 方式二：package.json 中通过 git 依赖引入
"dependencies": {
  "<package_name>": "git+<仓库地址>#<分支>"
}
```

---

### 8. 注意事项

1. **JSON 数据库为静态快照**，如果没有命中结果，**必须**执行 Step 3 和 Step 4 进行在线验证
2. **命名变体**：搜索时注意 `react-native-xxx`、`@react-native-community/xxx`、`react-native-harmony-xxx` 等命名惯例
3. **仓库名差异**：部分库在鸿蒙生态中的仓库名与原库名不同，应同时尝试原名和变体名
4. **禁止跳过**：Step 3 未执行前禁止直接跳到 Step 4

---

### 9. 统计数据（截至 2026-03-31）

| 状态 | 数量 |
|------|------|
| 已适配（adapted） | 203 |
| 开发中（in_development） | 51 |
| 纯 JS（js_only） | 114 |
| **总计** | **368** |