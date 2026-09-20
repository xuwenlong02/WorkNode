- ## 基本信息
本技能名为 `failure-lessons`（失败经验总结），用于收录 Agent 在 coding-library 和 testing 阶段遇到的编译/运行错误及其修复方案，帮助 Agent 在鸿蒙适配等编码和测试过程中主动吸取经验、避免重复犯错。经验库以 `lessons.json` 文件形式存储，按阶段和模块类型分类管理。

- ## 用法
1. **阶段开始时预读**：在 `primary-03-coding-library` 和 `primary-04-testing` 阶段开始时，必须先调用本 Skill：
   ```
   skill({ name: "failure-lessons" })
   ```
   然后通过 `read_file` 加载 `.claude/skills/failure-lessons/lessons.json`。
2. **编码/测试时对照检查**：根据当前模块类型（`target_module_types` 或 `module_types`），筛选 `stage` 与当前阶段匹配且 `module_types` 包含当前类型的经验条目，对照 `wrong_pattern` 检查代码是否存在相同问题，若有风险则提前采用 `fix_pattern` 中的正确做法。
3. **新增经验条目**：在 testing 阶段修复编译/运行错误后，若发现新的、有代表性的失败经验，可追加到 `lessons.json`。新增前需检查是否已有相似条目（按 `error_type` + `category` 判断），无重复则追加到 `lessons` 数组末尾，并用 `write` 工具更新文件。

- ## 参数
| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | Skill 名称，固定为 `"failure-lessons"` |

经验条目（`lessons.json` 中每条记录）包含以下字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | string | 唯一标识，格式 `{stage}-{category}-{seq}` |
| `stage` | string | 发生阶段：`coding-library` / `testing` |
| `category` | string | 错误类别：`import` / `type` / `permission` / `cmake` / `api` / `config` / `access` |
| `module_types` | array | 适用模块类型，如 `type-turbo-module`、`type-fabric-component` 等 |
| `error_type` | string | 具体错误类型（如 ArkTS 编译错误 ID） |
| `wrong_pattern` | string | 错误写法/模式（代码片段或描述） |
| `fix_pattern` | string | 正确写法/修复方案（代码片段或描述） |
| `reason` | string | 错误原因解释 |
| `example_source` | string | 经验来源项目（可选） |

- ## 示例
**调用 Skill：**
```
skill({ name: "failure-lessons" })
```

**读取经验库：**
```
read_file({ path: ".claude/skills/failure-lessons/lessons.json" })
```

**新增经验条目示例流程：**
1. 检查 `lessons.json` 是否已有相似条目（按 `error_type` + `category` 判断）
2. 若无重复，追加新条目到 `lessons` 数组末尾，例如：
```json
{
  "id": "testing-import-001",
  "stage": "testing",
  "category": "import",
  "module_types": ["type-turbo-module"],
  "error_type": "ArkTS-Import-Not-Found",
  "wrong_pattern": "import { foo } from 'bar';",
  "fix_pattern": "import { foo } from '@ohos/bar';",
  "reason": "鸿蒙环境下需要使用 @ohos 前缀导入系统模块",
  "example_source": "project-name"
}
```
3. 用 `write` 工具更新 `lessons.json`