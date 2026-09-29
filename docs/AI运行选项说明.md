# AI 运行选项说明

这些选择只影响本次运行，不修改项目保存的 AI 配置。输入框底部只显示选项，悬停可查看名称和说明。

| 选项 | 作用 | 与其他选项的关系 |
| --- | --- | --- |
| 模型 | 决定本次使用哪个模型；支持输入模型名 | 单独指定时覆盖运行预设中的模型；沿用项不产生覆盖 |
| 思考深度 | 向 SDK 传递 effort：Low、Medium、High、Extra high、Max | 新窗口默认选 Medium，实际发送 `medium`；不负责打开扩展思考 |
| 运行预设 | 一次应用一组配置字段 | 是配置组合，不是独立模型或运行阶段；只覆盖预设包含的字段 |
| 扩展思考 | 控制是否显式请求 SDK 的扩展思考模式 | “随预设”沿用预设/项目值；单独选择开启或关闭会覆盖该布尔值 |

## 思考深度与扩展思考

思考深度表达“投入多少推理努力”；扩展思考表达“是否显式启用扩展思考模式”。选择 High 不等于自动打开扩展思考，开启扩展思考也不等于自动选择 High。最终支持哪些组合、实际消耗多少，取决于所选模型和接入服务，档位不对应固定 token 数。

按当前 `options_builder.py`：扩展思考开启且配置了 `max_thinking_tokens` 时，发送 `thinking={type: enabled, budget_tokens: ...}`；未配置预算时发送 `thinking={type: adaptive}`。思考深度独立通过 `effort` 发送。

当前实现中的“关闭”将 thinking 设为 False，构建器不发送显式 thinking 配置；它尚未发送 `type: disabled`，也不会自动清除已有的 `max_thinking_tokens`。因此不能将其解释为“保证模型完全不推理”或“强制禁用服务端默认思考”。这属于现有 SDK 参数映射的限制，本次界面调整没有改动该行为。

## 运行预设如何生效

当前内置预设的实际字段：

| 预设 | 覆盖的配置 |
| --- | --- |
| 标准编码（默认） | acceptEdits 权限、strict、默认工具白名单、Medium；不指定模型，也不指定扩展思考开关 |
| 深度思考 | Sonnet、扩展思考开启、8192 token 思考预算、High、默认工具白名单 |
| 放手写码 | bypassPermissions、strict、扩展思考 False、默认工具白名单；不指定 effort |
| 轻量工具面 | Sonnet，以及 Read/Write/Edit/Glob/Grep/WebFetch/WebSearch 工具集合 |
| 沿用项目 | 不应用预设，使用项目配置作为基础 |

组合顺序是：**项目配置 → 覆盖预设包含的字段 → 覆盖本次单独选择的选项**。因此预设不会重置它未包含的字段，例如“标准编码”不会自动关闭项目已启用的扩展思考。

例如：选择“深度思考”，但深度滑块保持 Medium，本次最终是 Medium，预设的 High 被覆盖；扩展思考选择“随预设”时仍按该预设开启，模型未单独指定时使用 Sonnet。若想采用预设自身的 High，将滑块移到最左侧的沿用档，或直接选择 High。

权限和工具还会结合其各自的临时选择及执行策略解析，不应只看预设名称判断最终可执行操作。发送前可通过上下文镜检查实际参数。

实现参考：`ui/floating_ai_window.py` 的 `get_run_options()`、`ui/start_work.py` 的运行配置合并、`core/ai_module/ai_config.py` 的 `BUILTIN_PRESETS`、`core/ai_module/options_builder.py` 的参数构造。
