我已经阅读了所有文件内容。现在让我为您生成结构化的分析结果。

---

## 结构化分析结果：`ohos-coding-guide` Skill

### 一、基本信息

| 属性 | 值 |
|------|-----|
| **Skill 名称** | `ohos-coding-guide` |
| **功能定位** | 鸿蒙 ETS/C++ 编码统一指导 |
| **核心职责** | 前置检查 + 类型分发 |
| **适用阶段** | `coding-library` 阶段 |
| **前置依赖** | `01-analysis.json`、`02-planning.json` |

---

### 二、核心功能

该 Skill 是一个**统一入口**，负责将 React Native 插件适配到鸿蒙（HarmonyOS）平台。它的核心功能是：

1. **前置检查**：读取分析阶段和规划阶段的产物（`01-analysis.json`、`02-planning.json`），判断是否需要迁移、目标模块类型等
2. **类型分发**：根据 `target_module_types` 数组，加载对应的类型指导文件
3. **迁移处理**：若检测到旧架构需要迁移，执行 JS 侧迁移（创建 Spec 文件、修改导出代码、配置 codegenConfig）
4. **编码指导**：提供各类型的详细编码实现步骤、代码模板、常见错误修复方案

---

### 三、输入参数

| 参数来源 | 文件路径 | 关键字段 |
|---------|---------|---------|
| 分析阶段产物 | `.rn-ohos-adaptation/01-analysis.json` | `migration_needed` |
| 规划阶段产物 | `.rn-ohos-adaptation/02-planning.json` | `target_module_types`、`migration_plan`、`ohos_api_mapping`、`permission_mapping`、`native_dependency_mapping` |

---

### 四、支持的模块类型

| `target_module_types` | 加载文件 | 说明 |
|------------------------|---------|------|
| `turbo-module` | `turbo-module.md` | ArkTS TurboModule（最常见） |
| `cpp-turbo-module` | `cpp-turbo-module.md` | C++ TurboModule（跨线程场景） |
| `fabric-component` | `fabric-component.md` | Fabric 自定义组件 |
| `fabric-cpp-component` | `fabric-cpp-component.md` | Fabric C++ 自定义组件 |
| `js-only` | `js-only.md` | 纯 JS/TS 模块（无原生代码） |
| `monorepo` | `monorepo.md` | Monorepo 多包管理 |

---

### 五、执行流程（非 LangGraph 方案）

```
┌─────────────────────────────────────────────────────────────────┐
│  步骤 1：前置准备                                                  │
│  - 读取 01-analysis.json、02-planning.json                        │
│  - 提取关键字段：migration_needed、target_module_types 等          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  步骤 2：迁移处理（若 migration_needed = true）                     │
│  - 创建 Spec 文件到 src/specs/                                    │
│  - 修改 JS 导出代码                                               │
│  - 配置 package.json 的 codegenConfig                            │
│  - 标记 migration_executed = true                                  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  步骤 3：类型分发执行                                               │
│  - 根据 target_module_types 加载对应类型指导                        │
│  - 多类型时：读取所有类型文件 → 识别公共步骤 → 合并去重 → 按类型特化 │
│  - 单类型时：直接加载该指导文件并按步骤执行                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  步骤 4：产物输出                                                   │
│  - 加载 tool-schema-validation Skill                             │
│  - 输出：03-coding-library.json、03-coding-library-report.md      │
└─────────────────────────────────────────────────────────────────┘
```

---

### 六、各类型详细说明

#### 6.1 `turbo-module.md` — ArkTS TurboModule（最常见）

- **前置准备**：先执行 `common-setup-steps.md`（生成脚手架、安装依赖）
- **核心工作**：
  1. 实现 ETS：把 `Not implemented` 改成真实逻辑
  2. 添加原生依赖（ohpm 包）→ `oh-package.json5`
  3. 添加 RN 插件依赖（npm 包）→ `ohos/package.json`
  4. 添加权限 → `module.json5`
  5. 编译验证：`rn.py build har`
- **禁止**：跳过 `rn.py create` 手搓目录、使用 `hvigorw` 直接构建

#### 6.2 `cpp-turbo-module.md` — C++ TurboModule

- **适用场景**：高性能原生实现（加密、图像处理）、跨线程执行、调用系统 C API
- **核心文件**：
  - `CMakeLists.txt` — 配置 C++ 编译
  - `XxxTurboModule.h/.cpp` — C++ TurboModule 实现
  - `XxxPackage.cpp` — C++ Package 注册
  - `XxxModule.ets` — ETS 壳文件（Codegen 要求）
- **关键对照**：Android NDK ↔ 鸿蒙 NDK（日志、JNI/NAPI、架构、平台宏）

#### 6.3 `fabric-component.md` — Fabric 自定义组件

- **前置准备**：先执行 `common-setup-steps.md`
- **核心工作**：
  1. 读准 codegen 契约（`generated/components/<Name>.ts`）
  2. 在 `components/<Name>.ets` 的 `build()` 里用 `this.descriptorWrapper` 实现 ArkUI 布局
  3. 向 JS 发事件：使用 `this.eventEmitter`
  4. 接收 RN 命令：使用 `Spec.CommandReceiver`
- **注意**：不可在 `ts.ts` 里 re-export `.ets` 组件

#### 6.4 `fabric-cpp-component.md` — Fabric C++ 自定义组件

- **适用场景**：高性能自定义 UI 组件、C++ 渲染层交互
- **核心文件**：
  - `Props.h/.cpp` — C++ Props 定义
  - `EventEmitters.h/.cpp` — C++ EventEmitter
  - `XxxComponentInstance.h/.cpp` — ComponentInstance 实现
  - `XxxPackage.cpp` — C++ Package 注册
  - `XxxPackage.ets` — ETS Package 壳

#### 6.5 `js-only.md` — 纯 JS/TS 模块

- **适用条件**：无原生代码、无 TurboModule/Fabric Spec
- **核心差异**：
  - 使用 `ohos_skeleton_js` 模板
  - 自动拷贝源码到 `ohos/src/`
  - 顺序执行：ohos install → npm pack → example install tgz
  - 构建命令：`rn.py build hap`（非 `build har`）
- **关键配置**：`ohos/package.json` 必须添加 `"harmony": { "alias": "原始包名" }`
- **平台判断**：添加 `Platform.OS === 'harmony'` 分支

#### 6.6 `monorepo.md` — Monorepo 多包管理

- **核心工作**：
  1. 拓扑分析：扫描所有 `package.json`，构建依赖关系图
  2. 逐包分析：按拓扑顺序判断类型（纯 JS / TurboModule / Fabric / C++）
  3. 依赖协调：确保 workspace 依赖正确
- **编译顺序**：底层纯 JS 包 → 原生实现包 → 主包

---

### 七、通用步骤（`common-setup-steps.md`）

| 步骤 | 命令 | 说明 | 失败处理 |
|------|------|------|---------|
| 1. 生成脚手架 | `python ./.claude/skills/tool-ohos-plugin-repo/tool/rn.py create --template=plugin` | 生成 ohos 目录结构 | 报错则终止流程 |
| 2. 检查源码拷贝 | 人工对比 | 验证 ohos/src/ 内容正确 | 修复后重新执行 |
| 3. 清理非鸿蒙代码 | 删除 android/ios/web 目录及平台判断 | 只保留鸿蒙实现 | - |
| 4. 安装依赖 | `python ./.claude/skills/tool-ohos-plugin-repo/tool/rn.py init` | 安装 npm/ohpm 依赖、生成代码 | 报错则终止流程 |

---

### 八、关键辅助文件

| 文件 | 功能 |
|------|------|
| `library-fill-implementation.md` | 鸿蒙库「填充实现」通用规程：平台差异预防、API 实现通用做法、编码质量规范、典型错误模式 |
| `migration-unified.md` | 旧架构 → 新架构迁移：创建 Spec 文件、修改 JS 导出、配置 codegenConfig |
| `permission-request.md` | user_grant 权限动态请求指南：权限类型判断、ETS 动态请求代码、module.json5 配置 |
| `common-setup-steps.md` | 通用脚手架与依赖安装步骤 |

---

### 九、编码质量规范（强制执行）

| 维度 | 要求 |
|------|------|
| **可测试性** | 关键路径添加日志、错误记录详细上下文 |
| **可读性** | PascalCase/camelCase 命名、复杂逻辑加注释、方法单一职责 |
| **可维护性** | 所有对外方法包含 try-catch、禁止魔术字符串、资源正确释放 |
| **安全性** | 日志中不打印敏感信息、输入参数校验、权限合规 |

---

### 十、典型错误模式（预防性参考）

| 错误类别 | 错误信息 | 根因 | 修复方案 |
|---------|---------|------|---------|
| Hermes TypeError | `Super expression must either be null or a function` | extends forwardRef 组件 | 改为组合 + ref 转发 |
| 编译构建 | `CMake No SOURCES` | 纯 ETS 项目无 .cpp 源文件 | 创建 dummy.cpp（脚本自动处理） |
| 导入路径 | `Unable to resolve module X` | Metro bundler 找不到模块 | 检查依赖/路径/harmony.alias |
| 配置类 | harmony.alias 缺失 | js-only 模块未配置别名 | 添加 `"harmony": { "alias": "..." }` |

---

### 十一、LangGraph 方案说明

| 对比项 | LangGraph 方案 | 传统方案（本 Skill） |
|--------|---------------|-------------------|
| **是否加载本 Skill** | ❌ 不加载 | ✅ 加载 |
| **是否读取流程指导** | ❌ 不读取 `turbo-module.md` 等 | ✅ 读取 |
| **参考 Prompt** | `.scripts/coding/langgraph/prompts/` 目录 | 本 Skill 的 `.md` 文件 |
| **脚手架生成** | 上游节点已完成 | 本 Skill 负责 |
| **Agent 职责** | 只实现 ETS 代码、添加依赖/权限 | 完整流程（脚手架 + 实现 + 依赖 + 权限） |

---

### 十二、使用方式

在 Claude Code 中通过以下方式调用：

```javascript
// 加载本 Skill
skill({ name: "ohos-coding-guide" })

// 或加载子 Skill
skill({ name: "arkts-rules" })           // ArkTS 编码规范
skill({ name: "tool-schema-validation" }) // 产物验证
```

---

### 十三、产物输出

| 文件 | 说明 |
|------|------|
| `.rn-ohos-adaptation/03-coding-library.json` | 编码阶段产物 JSON |
| `.rn-ohos-adaptation/03-coding-library-report.md` | 编码阶段报告 |

---

### 十四、总结

`ohos-coding-guide` 是一个**高度结构化的编码指导 Skill**，它将复杂的鸿蒙适配工作拆解为：

1. **前置检查**（读取分析/规划产物）
2. **迁移处理**（旧架构 → 新架构）
3. **类型分发**（根据模块类型加载对应指导）
4. **编码实现**（ETS/C++ 代码实现）
5. **依赖与权限**（ohpm/npm 依赖、权限声明）
6. **编译验证**（`rn.py build har/hap`）

通过**类型分发机制**，它能够支持多种模块类型（TurboModule、Fabric、纯 JS、Monorepo），并提供详细的代码模板、常见错误修复方案和编码质量规范，确保 React Native 插件在鸿蒙平台上的正确适配。