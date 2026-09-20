# WorkNode

AI 驱动的工作流管理桌面应用，帮助开发者高效管理工作任务、代码仓库、AI 协作与知识库。

---

## 功能概述

WorkNode 是一款基于 PyQt6 的桌面应用，集成了以下核心功能：

| 功能模块 | 说明 |
|---------|------|
| **工作流管理** | 通过 `schedule.md` 管理项目进度，支持多层级任务、状态标记、技能关联 |
| **AI 智能助手** | 基于 Claude Agent SDK 的 AI 对话，支持任务追踪、代码分析、自动总结 |
| **GitCode 集成** | 管理代码仓库、Pull Request，支持组织级仓库浏览 |
| **知识库** | 基于 ChromaDB 的本地向量知识库，支持代码文件语义检索 |
| **SKILL 管理** | 发现、同步和管理 AI 技能，支持 AI 生成技能描述 |
| **嵌入式终端** | 内置 PowerShell 和 WSL 终端，支持 Tab 自动补全 |
| **Markdown 预览** | 支持代码块执行按钮、结构化列表渲染 |

---

## 功能特点

- **AI 原生设计**：深度集成 Claude Agent SDK，支持会话续传、分支对话、工具调用
- **本地知识库**：基于 `all-MiniLM-L6-v2` 的语义检索，代码文件自动摘要
- **多终端支持**：PowerShell + WSL 双终端，WSL 支持本地文件/命令补全
- **工作流驱动**：`schedule.md` 格式化管理任务进度，支持状态、技能、经验教训标记
- **GitCode 一站式**：仓库浏览、MR 管理、组织切换，无需离开应用
- **可扩展 SKILL 系统**：自定义 AI 技能，支持 AI 自动生成技能描述文档

---

## 环境要求

- **操作系统**：Windows 10+
- **Python**：3.14+
- **Node.js**（可选）：用于增强终端功能的 `node-pty`

---

## 安装步骤

### 1. 克隆仓库

```bash
git clone <repository-url>
cd WorkNode
```

### 2. 创建虚拟环境

```bash
python -m venv .venv
```

### 3. 激活虚拟环境

```bash
# Windows
.venv\Scripts\activate
```

### 4. 安装依赖

```bash
pip install -r requirements.txt
```

> 依赖包会自动从阿里云 PyPI 镜像下载。

### 5. 配置（首次运行）

首次运行时会自动创建 `settings.json`，你需要配置：
- **工作空间路径**：项目存放目录
- **GitCode Token**：用于 GitCode API 访问
- **组织名称**：GitCode 组织（可选）

---

## 运行

```bash
python main.py
```

---

## 项目结构

```
WorkNode/
├── main.py                 # 应用入口
├── ui/                     # PyQt6 UI 组件
│   ├── main_window.py      # 主窗口
│   ├── terminal_widget.py    # 终端控件
│   ├── markdown_preview.py   # Markdown 渲染
│   └── ...
├── core/                   # 业务逻辑
│   ├── bridge/            # 上层交互、终端、提问与权限桥
│   ├── ai_module/         # AI 调用、配置、会话、任务提示词及 MCP
│   ├── markdown/          # 通用 Markdown 语法
│   ├── md_plugins/        # 插件语法、渲染及编辑
│   ├── project/           # 项目管理、进度解析及统计
│   ├── integrations/      # 外部服务 API
│   ├── testing/           # 测试证据和复现约定
│   ├── knowledge_base/    # 向量知识库
│   └── ...
├── models/                 # 数据模型
├── config/                 # 配置管理
├── utils/                  # 工具函数
├── tests/                  # 测试用例
├── requirements.txt        # Python 依赖
└── settings.json           # 应用配置（运行时生成）
```

模块职责和依赖约定见 [core/README.md](core/README.md)。

---

## 测试

```bash
# 运行所有测试
python -m unittest discover tests/

# 运行单个测试
python tests/test_schedule_parser.py
python tests/test_ai_module.py
python tests/test_tool_markers.py
python tests/test_markdown_full.py
```

---

## 技术栈

| 技术 | 用途 |
|------|------|
| PyQt6 + QWebEngineView | 桌面 UI 和 Markdown 渲染 |
| Claude Agent SDK | AI 对话和工具调用 |
| ChromaDB + sentence_transformers | 本地向量知识库 |
| gitcode-api | GitCode REST API |
| markdown | Markdown 解析 |

---

## 许可证

MIT License
