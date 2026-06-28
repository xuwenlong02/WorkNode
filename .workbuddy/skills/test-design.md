# test-design Skill 结构化分析

## 一、基本信息

| 项目 | 内容 |
|------|------|
| **名称** | `test-design` |
| **定位** | 测试设计主 Agent Skill |
| **适用范围** | Flutter/RN/原生库鸿蒙化适配测试设计 |
| **最后更新** | 2026-04-14 |

---

## 二、核心功能

`test-design` 是一个**编排型主 Agent**，负责协调 5 个 SubAgent 完成端到端的测试设计流程。它不是直接执行测试设计，而是作为调度器按阶段调用不同的 SubAgent。

### 功能特点：
- **分阶段执行**：5 个阶段依次执行，每个阶段由独立 SubAgent 负责
- **输入输出管理**：统一处理 PRD 输入和各阶段产物输出
- **质量验证**：每个阶段都有验证检查点
- **错误重试**：支持失败重试和自动修订

---

## 三、输入参数

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `prd_path` | ❌ 否 | `.rn-ohos-adaptation/01-analysis-prd.md` | PRD 文档路径 |
| `output_dir` | ❌ 否 | `.rn-ohos-adaptation` | 输出目录 |
| `stage` | ❌ 否 | `all` | 指定执行阶段（可选值见下方） |
| `continue_from` | ❌ 否 | `none` | 从指定阶段继续执行 |
| `verbose` | ❌ 否 | `false` | 是否输出详细日志 |

### `stage` 可选值：
- `requirement-parse` — 需求解析
- `test-analysis` — 测试分析
- `analysis-review` — 报告评审
- `test-case-gen` — 测试用例生成
- `case-review` — 用例评审

---

## 四、执行流程（5 阶段流水线）

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  阶段1: 需求解析  │ ──→ │  阶段2: 测试分析  │ ──→ │  阶段3: 报告评审  │
│ requirement-parse │     │  test-analysis  │     │ analysis-review  │
│   [重试2次]       │     │   [重试2次]       │     │   [重试3次]       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
┌─────────────────┐     ┌─────────────────┐            │
│  阶段5: 用例评审  │ ←── │  阶段4: 用例生成  │ ←───────┘
│   case-review    │     │  test-case-gen  │
│   [重试3次]       │     │   [重试2次]       │
└─────────────────┘     └─────────────────┘
```

### 各阶段详情：

| 阶段 | SubAgent | 输入 | 输出 | 验证项 | 失败重试 |
|------|----------|------|------|--------|----------|
| **1** | `requirement-parse` | PRD 文档 | `00-requirement.json`<br>`00-requirement-report.md` | JSON 格式有效性<br>模块数 > 0 | 最多 2 次 |
| **2** | `test-analysis` | 需求解析结果 | `02-test-analysis-report.md`<br>`02-test-points.json` | 章节完整性（1.1~4.4 共 22 章）<br>测试点描述规范 | 最多 2 次 |
| **3** | `analysis-review` | 测试分析报告 | `03-analysis-review-report.md`<br>`03-analysis-review.json` | 评审结论 | 修订后最多 3 次 |
| **4** | `test-case-gen` | 评审后的测试分析报告 | `04-test-cases.md`<br>`04-test-cases.json` | 三方一致性校验 | 最多 2 次 |
| **5** | `case-review` | 测试用例 | `05-case-review-report.md`<br>`05-case-review.json` | 评审结论 | 修订后最多 3 次 |

---

## 五、输出产物

执行完成后在 `{output_dir}` 目录生成 **10 个文件**：

```
{output_dir}/
├── 00-requirement.json              # 结构化需求数据
├── 00-requirement-report.md         # 需求解析报告
├── 02-test-analysis-report.md       # 测试分析报告
├── 02-test-points.json              # 测试点数据
├── 03-analysis-review-report.md     # 分析报告评审报告
├── 03-analysis-review.json          # 评审结论数据
├── 04-test-cases.md                 # 测试用例文档
├── 04-test-cases.json              # 结构化测试用例
├── 05-case-review-report.md         # 用例评审报告
└── 05-case-review.json             # 用例评审结论
```

> **注意**：产物编号跳过了 `01`，从 `00` 直接到 `02`。

---

## 六、错误处理机制

### 错误类型与处理：

| 错误类型 | 错误码 | 处理方式 |
|----------|--------|----------|
| PRD 文件不存在 | `ERR_PRD_NOT_FOUND` | 报告用户，终止流程 |
| PRD 解析失败 | `ERR_PRD_PARSE_FAILED` | 重试 2 次，仍失败则终止 |
| SubAgent 调用失败 | `ERR_SUBAGENT_FAILED` | 重试 2 次，仍失败则终止 |
| 格式验证失败 | `ERR_FORMAT_INVALID` | 重试 2 次，仍失败则终止 |
| 评审不通过 | `ERR_REVIEW_FAILED` | 修订后重试 3 次，仍失败则终止 |

### 错误报告格式：
```
❌ 错误：{错误类型}
错误码：{ERR_XXX}
详情：{详细描述}
建议操作：{建议的下一步}
```

---

## 七、配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `max_retries` | `2` | 最大重试次数（评审阶段除外） |
| `review_max_retries` | `3` | 评审阶段最大重试次数 |
| `enable_auto_revision` | `true` | 是否启用自动修订 |

---

## 八、相关资源路径

| 资源 | 路径 |
|------|------|
| 主 Agent Prompt | `.claude/prompts/test/test-design-master.md` |
| 需求解析 Prompt | `.claude/prompts/test/primary-01-requirement-parse.md` |
| 测试分析 Prompt | `.claude/prompts/test/primary-02-test-analysis.md` |
| 报告评审 Prompt | `.claude/prompts/test/primary-03-analysis-review.md` |
| 用例生成 Prompt | `.claude/prompts/test/primary-04-test-case-gen.md` |
| 用例评审 Prompt | `.claude/prompts/test/primary-05-case-review.md` |

---

## 九、使用示例

### 完整执行（默认行为）：
```bash
# 使用默认 PRD 路径和输出目录，执行全部阶段
claude skill test-design
```

### 指定参数：
```bash
# 指定 PRD 文档路径
claude skill test-design --prd-path ./docs/my-prd.md

# 指定输出目录
claude skill test-design --output-dir ./output/test-design

# 只执行特定阶段
claude skill test-design --stage test-analysis

# 从指定阶段继续
claude skill test-design --continue-from analysis-review

# 启用详细日志
claude skill test-design --verbose
```

---

## 十、关键设计特点

1. **流水线架构**：5 个阶段严格串行，前一阶段的输出作为后一阶段的输入
2. **质量门禁**：每个阶段都有验证检查点，不通过则重试
3. **评审闭环**：阶段 3 和阶段 5 是评审环节，支持修订后重试（最多 3 次）
4. **产物标准化**：每个阶段都输出 `.md`（报告）和 `.json`（结构化数据）两种格式
5. **错误分类处理**：根据错误类型采取不同的重试策略# test-design Skill 结构化分析

## 一、基本信息

| 项目 | 内容 |
|------|------|
| **名称** | `test-design` |
| **定位** | 测试设计主 Agent Skill |
| **适用范围** | Flutter/RN/原生库鸿蒙化适配测试设计 |
| **最后更新** | 2026-04-14 |

---

## 二、核心功能

`test-design` 是一个**编排型主 Agent**，负责协调 5 个 SubAgent 完成端到端的测试设计流程。它不是直接执行测试设计，而是作为调度器按阶段调用不同的 SubAgent。

### 功能特点：
- **分阶段执行**：5 个阶段依次执行，每个阶段由独立 SubAgent 负责
- **输入输出管理**：统一处理 PRD 输入和各阶段产物输出
- **质量验证**：每个阶段都有验证检查点
- **错误重试**：支持失败重试和自动修订

---

## 三、输入参数

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `prd_path` | ❌ 否 | `.rn-ohos-adaptation/01-analysis-prd.md` | PRD 文档路径 |
| `output_dir` | ❌ 否 | `.rn-ohos-adaptation` | 输出目录 |
| `stage` | ❌ 否 | `all` | 指定执行阶段（可选值见下方） |
| `continue_from` | ❌ 否 | `none` | 从指定阶段继续执行 |
| `verbose` | ❌ 否 | `false` | 是否输出详细日志 |

### `stage` 可选值：
- `requirement-parse` — 需求解析
- `test-analysis` — 测试分析
- `analysis-review` — 报告评审
- `test-case-gen` — 测试用例生成
- `case-review` — 用例评审

---

## 四、执行流程（5 阶段流水线）

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  阶段1: 需求解析  │ ──→ │  阶段2: 测试分析  │ ──→ │  阶段3: 报告评审  │
│ requirement-parse │     │  test-analysis  │     │ analysis-review  │
│   [重试2次]       │     │   [重试2次]       │     │   [重试3次]       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                        │
┌─────────────────┐     ┌─────────────────┐            │
│  阶段5: 用例评审  │ ←── │  阶段4: 用例生成  │ ←───────┘
│   case-review    │     │  test-case-gen  │
│   [重试3次]       │     │   [重试2次]       │
└─────────────────┘     └─────────────────┘
```

### 各阶段详情：

| 阶段 | SubAgent | 输入 | 输出 | 验证项 | 失败重试 |
|------|----------|------|------|--------|----------|
| **1** | `requirement-parse` | PRD 文档 | `00-requirement.json`<br>`00-requirement-report.md` | JSON 格式有效性<br>模块数 > 0 | 最多 2 次 |
| **2** | `test-analysis` | 需求解析结果 | `02-test-analysis-report.md`<br>`02-test-points.json` | 章节完整性（1.1~4.4 共 22 章）<br>测试点描述规范 | 最多 2 次 |
| **3** | `analysis-review` | 测试分析报告 | `03-analysis-review-report.md`<br>`03-analysis-review.json` | 评审结论 | 修订后最多 3 次 |
| **4** | `test-case-gen` | 评审后的测试分析报告 | `04-test-cases.md`<br>`04-test-cases.json` | 三方一致性校验 | 最多 2 次 |
| **5** | `case-review` | 测试用例 | `05-case-review-report.md`<br>`05-case-review.json` | 评审结论 | 修订后最多 3 次 |

---

## 五、输出产物

执行完成后在 `{output_dir}` 目录生成 **10 个文件**：

```
{output_dir}/
├── 00-requirement.json              # 结构化需求数据
├── 00-requirement-report.md         # 需求解析报告
├── 02-test-analysis-report.md       # 测试分析报告
├── 02-test-points.json              # 测试点数据
├── 03-analysis-review-report.md     # 分析报告评审报告
├── 03-analysis-review.json          # 评审结论数据
├── 04-test-cases.md                 # 测试用例文档
├── 04-test-cases.json              # 结构化测试用例
├── 05-case-review-report.md         # 用例评审报告
└── 05-case-review.json             # 用例评审结论
```

> **注意**：产物编号跳过了 `01`，从 `00` 直接到 `02`。

---

## 六、错误处理机制

### 错误类型与处理：

| 错误类型 | 错误码 | 处理方式 |
|----------|--------|----------|
| PRD 文件不存在 | `ERR_PRD_NOT_FOUND` | 报告用户，终止流程 |
| PRD 解析失败 | `ERR_PRD_PARSE_FAILED` | 重试 2 次，仍失败则终止 |
| SubAgent 调用失败 | `ERR_SUBAGENT_FAILED` | 重试 2 次，仍失败则终止 |
| 格式验证失败 | `ERR_FORMAT_INVALID` | 重试 2 次，仍失败则终止 |
| 评审不通过 | `ERR_REVIEW_FAILED` | 修订后重试 3 次，仍失败则终止 |

### 错误报告格式：
```
❌ 错误：{错误类型}
错误码：{ERR_XXX}
详情：{详细描述}
建议操作：{建议的下一步}
```

---

## 七、配置项

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `max_retries` | `2` | 最大重试次数（评审阶段除外） |
| `review_max_retries` | `3` | 评审阶段最大重试次数 |
| `enable_auto_revision` | `true` | 是否启用自动修订 |

---

## 八、相关资源路径

| 资源 | 路径 |
|------|------|
| 主 Agent Prompt | `.claude/prompts/test/test-design-master.md` |
| 需求解析 Prompt | `.claude/prompts/test/primary-01-requirement-parse.md` |
| 测试分析 Prompt | `.claude/prompts/test/primary-02-test-analysis.md` |
| 报告评审 Prompt | `.claude/prompts/test/primary-03-analysis-review.md` |
| 用例生成 Prompt | `.claude/prompts/test/primary-04-test-case-gen.md` |
| 用例评审 Prompt | `.claude/prompts/test/primary-05-case-review.md` |

---

## 九、使用示例

### 完整执行（默认行为）：
```bash
# 使用默认 PRD 路径和输出目录，执行全部阶段
claude skill test-design
```

### 指定参数：
```bash
# 指定 PRD 文档路径
claude skill test-design --prd-path ./docs/my-prd.md

# 指定输出目录
claude skill test-design --output-dir ./output/test-design

# 只执行特定阶段
claude skill test-design --stage test-analysis

# 从指定阶段继续
claude skill test-design --continue-from analysis-review

# 启用详细日志
claude skill test-design --verbose
```

---

## 十、关键设计特点

1. **流水线架构**：5 个阶段严格串行，前一阶段的输出作为后一阶段的输入
2. **质量门禁**：每个阶段都有验证检查点，不通过则重试
3. **评审闭环**：阶段 3 和阶段 5 是评审环节，支持修订后重试（最多 3 次）
4. **产物标准化**：每个阶段都输出 `.md`（报告）和 `.json`（结构化数据）两种格式
5. **错误分类处理**：根据错误类型采取不同的重试策略