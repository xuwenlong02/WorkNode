## 结构化分析结果

### 1. 基本信息

| 属性 | 内容 |
|------|------|
| **技能名称** | `rn-plugin-example-generator` |
| **描述** | 基于 `04-test-cases.json` 生成完整的 RN 模块 `example_auto` 代码（三级页面 + ResultPanel），包括骨架生成和根据 PRD 公开 API 规格及测试信息填充完整的功能实现 |
| **所属项目** | React Native (RN) 鸿蒙适配项目 |

---

### 2. 核心功能

该技能是一个**自动化代码生成工具**，用于为 RN 鸿蒙插件生成完整的示例应用（Demo App）。主要功能包括：

1. **骨架生成**：从测试用例文件自动生成完整的代码结构
2. **功能填充**：根据 PRD 公开 API 规格和测试信息实现完整的功能逻辑
3. **构建验证**：提供构建、安装和测试验证的完整流程
4. **结果报告**：生成结构化的生成结果文件

---

### 3. 执行流程（4 步 Todo 清单）

| 步骤 | 名称 | 核心任务 |
|------|------|----------|
| **Step 1** | 调用代码生成器 | 运行 Python 脚本，从 `04-test-cases.json` 生成完整代码结构 |
| **Step 2** | 实现完整功能逻辑 | 根据 PRD 公开 API 规格和测试信息填充 `TestCaseDetail.tsx` 中的功能 |
| **Step 3** | 验收运行与可测性 | 安装依赖、构建应用、验证测试用例 |
| **Step 4** | 生成 Demo 结果文件 | 生成 `05-demo-gen.json` 和 `05-demo-gen-report.md` |

---

### 4. 输入参数/依赖文件

| 输入文件 | 路径 | 作用 |
|----------|------|------|
| **测试用例文件** | `.rn-ohos-adaptation/04-test-cases.json` | 提供测试用例数据，驱动代码生成 |
| **PRD 分析文档** | `.rn-ohos-adaptation/01-analysis-prd.md` | 提供公开 API 规格说明 |
| **原始示例目录** | `ohos/example` | 作为模板被复制到 `ohos/example_auto` |

---

### 5. 输出产物

#### 5.1 生成的代码文件（6 个）

| 文件路径 | 说明 |
|----------|------|
| `ohos/example_auto/data/testCases.ts` | 测试用例数据 |
| `ohos/example_auto/components/ResultPanel.tsx` | 结果展示组件 |
| `ohos/example_auto/pages/ModuleList.tsx` | 模块列表页（一级页面） |
| `ohos/example_auto/pages/TestCaseList.tsx` | 用例列表页（二级页面） |
| `ohos/example_auto/pages/TestCaseDetail.tsx` | 用例详情页（三级页面，含功能实现） |
| `ohos/example_auto/App.tsx` | 路由入口 |

#### 5.2 报告文件（2 个）

| 文件路径 | 说明 |
|----------|------|
| `.rn-ohos-adaptation/05-demo-gen.json` | JSON 格式的生成结果统计 |
| `.rn-ohos-adaptation/05-demo-gen-report.md` | 详细的 Demo 生成报告 |

---

### 6. 使用方法

#### 6.1 触发方式

```bash
# 运行代码生成器
python ".claude/skills/rn-plugin-example-generator/tool/generate_example.py"
```

#### 6.2 完整执行流程

```bash
# Step 1: 生成代码结构
python ".claude/skills/rn-plugin-example-generator/tool/generate_example.py"

# Step 2: 手动实现功能逻辑（根据 PRD 和测试用例）

# Step 3: 安装依赖并构建
cd ohos/example_auto
npm install
npm run dev

# 构建 HAP
cd ohos/example_auto/harmony
hvigorw assembleHap --no-daemon

# Step 4: 生成结果文件（手动创建）
```

---

### 7. 实现要求详解

#### 7.1 API 类条目（TurboModule 方法调用）

| 要求项 | 说明 |
|--------|------|
| **按钮组件** | 使用 `TouchableOpacity` 或 `Button` 包装 |
| **按钮文字** | 参考测试信息中的描述 |
| **语义 Key** | 添加 `testID`，如 `testID="btn_getTimeZone"` |
| **实现逻辑** | `onPress` 中调用对应 API，更新 `result` 状态 |
| **聚焦原则** | 只实现满足当前测试用例场景的功能 |

#### 7.2 UI 类条目（Fabric 组件）

| 要求项 | 说明 |
|--------|------|
| **放置方式** | 直接在 Actions 区域放置组件，不需要按钮包装 |
| **交互回调** | 实现组件的交互回调，将可验证状态写入 `result` |

#### 7.3 通用要求

- 实现 TODO 处的插件 import
- 每次功能触发都要更新 `result`，让 `ResultPanel` 可读
- 按钮文字要能看出"点这个按钮是在验证什么功能"

---

### 8. 关键设计特点

| 特点 | 说明 |
|------|------|
| **三级页面架构** | ModuleList → TestCaseList → TestCaseDetail，清晰的导航层级 |
| **数据驱动** | 基于 `04-test-cases.json` 自动生成，确保与测试用例一致 |
| **可测试性** | ResultPanel 输出明确的成功/失败文本，便于自动化测试 |
| **语义化标识** | 通过 `testID` 支持自动化测试定位 |
| **聚焦实现** | 只实现当前测试用例需要的功能，避免过度开发 |

---

### 9. 构建产物验证

| 验证项 | 路径/标准 |
|--------|-----------|
| JS Bundle | `harmony/entry/src/main/resources/rawfile/bundle.harmony.js` |
| HAP 文件 | `entry/build/default/outputs/default/entry-default.hap` |
| 构建命令 | `hvigorw assembleHap --no-daemon` |

---

### 10. 适用场景

该技能适用于以下场景：
- **RN 鸿蒙插件开发**：为新的 RN 模块快速生成鸿蒙平台的示例应用
- **API 适配验证**：根据 PRD 中的 API 规格，生成可运行的测试 Demo
- **测试驱动开发**：基于测试用例自动生成对应的 UI 和交互代码
- **跨平台适配**：将现有 RN 模块适配到鸿蒙平台时，快速搭建测试环境