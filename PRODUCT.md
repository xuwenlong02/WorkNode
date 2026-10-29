# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop

PyQt6 桌面应用（Windows 优先，当前验证于 Windows 10/11）。视觉面为混合形态：应用外壳是 Qt/QSS（令牌系统在 `ui/theme.py`），内容渲染面是内嵌 QWebEngineView 的 HTML/CSS 模板（`ui/markdown_preview.py` 两个 `_html_template` + `ui/markdown_assets/`）。后者可经模板提取桥用 Web 工具链（如 impeccable detect）审计，前者不适用浏览器类工具。schema 枚举值（web/ios/android/adaptive）均不属实，如实记 `desktop`。

## Users

开发者。主要场景：一人同时推进多个开发项目——在 WorkNode 里维护每个项目的任务计划（schedule.md 任务树）、编辑代码、发起并监督 AI 执行多步骤工作（流水线逐节点、修改审阅、非阻塞确认），并沉淀技能与工作产出。

产品计划公开发布：主要用户是外部开发者（非仅作者本人），首次上手、默认值与文档质量属于产品范围。

## Product Purpose

WorkNode 是面向开发者的多项目 AI 工作台：管理任务、编辑代码、执行工作流、审阅 AI 修改，并沉淀技能与工作产出。它把「AI 参与的开发工作」组织成可监督、可审计、可续接的日常流程，而不是一次性对话。

成功 = 用户能把多步骤 AI 协作当作可靠的日常工具用起来：每一步看得见、卡得住、审得了、续得上。

## Positioning

与通用 AI IDE（Cursor / Copilot 等）相比，差异机制两者并重：

1. **宿主编排 + 人工卡点**：AI 不自主跑完全程。流水线由宿主本地按拓扑序逐节点串行发起（每节点一次独立 AI run）；AI 的文件修改实时落成类 PR 审阅卡（拒绝即回退文件）；需要人确认的决策走非阻塞确认卡片（AI 不等待，用户择时处理，答复按原会话续接）。这套人机协作协议是产品主张本身。
2. **Markdown 即界面**：任务、流程、执行都声明在 markdown 围栏插件里（schedule.md 任务树、tasklist / flowchart / flow_status / exec 等 13 种内置围栏），界面是文档的交互投影；第三方工具（Typora 等）可直接 import 同一套 `core/md_plugins` 渲染。

## Operating Context

- Windows 10/11 桌面环境；中文界面
- 每个项目是工作区下的一个目录，WorkNode 元数据住在项目内 `.worknode/`（schedule.md、ai_out/<会话>.md、flow_runs/、sessions/、usage.jsonl 等纯文件契约）
- AI 执行后端：Claude Agent SDK（claude-agent-sdk），模型/网关/单价可按项目配置
- 代码托管集成：GitCode（api.gitcode.com v5）
- 内嵌终端：PowerShell / WSL / Git Bash（pywinpty + xterm.js）
- MCP 扩展：进程内工具包（hypium 鸿蒙设备 UI 自动化、user 非阻塞确认等），提示词可按项目覆写
- 明暗主题（应用内选择、不随系统）；每项目稳定渐变图标等既定视觉惯例见 CLAUDE.md

## Capabilities and Constraints

当前事实（非硬性承诺——用户明确暂不设长期硬约束）：

- 技术栈：Python 3.14 + PyQt6 + QWebEngineView；claude-agent-sdk；gitcode-api SDK；chromadb + sentence_transformers（本地向量知识库）
- 多项目并行：每项目独立工作区上下文与 AI 会话主线；同项目内允许多条 run 并发（分组标记 + 颜色前缀区分）
- 预览渲染性能与大文档加载有既定方案（视口感知高亮、图片懒加载、临时文件路径加载）
- 主题系统：功能色（AI 绿/会话紫/停止红等）不随主题，框架色走令牌
- 深度设计约束与回归红线以 CLAUDE.md「Key Design Decisions」为准（数十条勿回退规则）

**未决**：长期硬约束/品牌承诺暂未设定；无障碍标准未设定；公开发布的渠道与形态（安装包/开源）未定。

## Evidence on Hand

- README.md：产品概述、功能表、安装与首次使用流程
- CLAUDE.md：架构与关键设计决策全记录
- docs/：面向用户的使用文档（右键菜单、任务AI分析窗口、外部MCP接入、循环语句插件、围栏插件系统等）
- 可运行的真机应用本体
- 无用户证言、客户案例、基准数据、媒体报道——未来工作不得虚构

## Product Principles

1. **人工卡点优先**：AI 的关键动作（执行节点、文件修改、待确认决策）都有人类决策位；不追求「一键全自动」。
2. **文档即产品**：任务、流程、执行声明在 markdown 里；界面是投影，第三方可复用同一渲染。
3. **本地优先、可审计**：状态是项目目录里的纯文件，用户可读、可改、可迁移；AI 用量与输出全程留痕。
4. **为公开发布打磨**：外部开发者是主要用户，首次上手、默认值与文档质量属于产品范围，不是附属品。
