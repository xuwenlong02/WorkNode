"""Markdown 预览控件 - 基于 QWebEngineView 增强渲染，支持代码块执行按钮"""

import json
import os
import re
import html as _html
import markdown as md_lib
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import Qt, pyqtSignal, QObject, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel

from config.settings import load_settings


class _JsBridge(QObject):
    """JavaScript 桥接对象，用于接收前端点击事件"""
    execute_requested = pyqtSignal(int, str)

    @pyqtSlot(int, str)
    def onExecuteClicked(self, index: int, terminal_type: str):
        self.execute_requested.emit(index, terminal_type)


class MarkdownPreview(QWidget):
    """
    Markdown 预览控件，基于 QWebEngineView 增强渲染。
    支持代码块高亮、表格、TOC 等，同时为 wsl/powershell 代码块添加执行按钮。
    """

    # 信号：请求执行命令 (command, terminal_type)
    execute_command = pyqtSignal(str, str)

    # 预编译正则（避免每次渲染重复编译）
    _LESSON_RE = re.compile(r"^@LESSON\s+([^\s(]+)(?:\(([^)]+)\))?\s*$", re.MULTILINE)
    _CODE_BLOCK_RE = re.compile(
        r'<pre><code class="language-(\w+)">(.*?)</code></pre>', re.DOTALL
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self._code_blocks: list[dict] = []  # 存储代码块信息
        self._buffer = ""  # 累积原始 markdown 文本
        self._page_initialized = False  # 页面是否已初始化
        self._lesson_cache: dict[str, str] = {}  # LESSON 内容缓存
        self._lesson_counter = 0
        self._tool_placeholders: dict[str, str] = {}  # 工具占位符缓存 {tool_id: markdown_placeholder}
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web = QWebEngineView(self)
        layout.addWidget(self.web)

        # 设置 WebChannel，用于 JS 与 Python 通信
        self._channel = QWebChannel(self)
        self._bridge = _JsBridge(self)
        self._bridge.execute_requested.connect(self._on_execute_clicked)
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        # 基础 HTML 模板
        self._html_template = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.3.0/github-markdown.min.css">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
    <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
    <script>
        // 初始化 WebChannel
        var bridge = null;
        new QWebChannel(qt.webChannelTransport, function(channel) {
            bridge = channel.objects.bridge;
        });

        // 代码块执行按钮点击处理
        function onExecClicked(index, terminalType) {
            if (bridge) {
                bridge.onExecuteClicked(index, terminalType);
            }
        }

        // 页面加载完成后高亮代码
        document.addEventListener("DOMContentLoaded", function() {
            if (typeof hljs !== "undefined") {
                hljs.highlightAll();
            }
        });

        // 抑制 ResizeObserver 警告（频繁内容更新导致）
        window.addEventListener("error", function(e) {
            if (e.message && e.message.includes("ResizeObserver")) {
                e.stopPropagation();
                e.preventDefault();
            }
        });

        // LESSON 折叠切换（使用 details/summary 原生折叠）
        function toggleLesson(id) {
            var details = document.getElementById(id);
            if (details) {
                // details 的 open 属性会自动处理折叠，这里只做额外样式处理
                var content = document.getElementById('content_' + id);
                if (content) {
                    if (details.open) {
                        content.style.display = 'block';
                    } else {
                        content.style.display = 'none';
                    }
                }
            }
        }
    </script>
    <style>
        body {
            font-family: "Microsoft YaHei", -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
            padding: 16px 24px;
            max-width: 900px;
            margin: auto;
        }
        .markdown-body { font-size: 14px; line-height: 1.6; }
        pre code { font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace; }

        /* 执行按钮样式 */
        .exec-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 4px 8px;
            font-family: Consolas, monospace;
            font-size: 12px;
        }
        .exec-label { color: #888; }
        .exec-btn {
            display: inline-block;
            background: #28a745;
            color: white;
            text-decoration: none;
            padding: 3px 10px;
            border-radius: 3px;
            font-size: 12px;
            cursor: pointer;
            border: none;
        }
        .exec-btn:hover { background: #218838; }
        .exec-btn-wsl { background: #6f42c1; }
        .exec-btn-wsl:hover { background: #5a32a3; }
        .exec-btn-ps { background: #0078d4; }
        .exec-btn-ps:hover { background: #006cbd; }
        .code-block-wrapper {
            margin-top: 6px;
            margin-bottom: 6px;
        }
        .code-block-wrapper pre {
            margin: 0;
            background: #f0f7ff;
            padding: 8px;
            border-radius: 4px;
        }
        /* LESSON 引用块样式 - 使用 details/summary */
        .lesson-block {
            margin: 8px 0;
            border: 1px solid #d0e8d0;
            border-radius: 6px;
            overflow: hidden;
        }
        .lesson-block details {
            background: #f1f8e9;
        }
        .lesson-block summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #e8f5e9;
            padding: 6px 12px;
            font-size: 13px;
            color: #2e7d32;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .lesson-block summary::-webkit-details-marker {
            display: none;
        }
        .lesson-block summary:hover {
            background: #c8e6c9;
        }
        .lesson-title {
            font-weight: bold;
        }
        .lesson-content {
            background: #f1f8e9;
            padding: 10px 12px;
        }
        .lesson-content p {
            margin: 0.5em 0;
        }
        /* 工具结果折叠块样式 */
        .tool-result-block {
            margin: 8px 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
        }
        .tool-result-block details {
            background: #f8f9fa;
        }
        .tool-result-block summary {
            display: flex;
            align-items: center;
            background: #e9ecef;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .tool-result-block summary::-webkit-details-marker {
            display: none;
        }
        .tool-result-block summary:hover {
            background: #dee2e6;
        }
        .tool-result-block pre {
            margin: 0;
            background: #f8f9fa;
            padding: 10px 12px;
            overflow-x: auto;
        }
        .tool-result-block code {
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
    </style>
</head>
<body class="markdown-body">
<div id="content-container">
{content}
</div>
</body>
</html>"""

    def set_markdown(self, text: str) -> None:
        """设置 Markdown 文本并渲染"""
        self._buffer = text
        self._lesson_cache.clear()
        self._lesson_counter = 0
        self._render()
        self._page_initialized = True

    def append_markdown(self, text: str) -> None:
        """追加 Markdown 文本：使用增量方式追加到页面，避免重新渲染整个文档"""
        self._buffer += text
        # 首次调用或页面未初始化时，使用 setHtml 初始化
        if not self._page_initialized:
            self._render()
            self._page_initialized = True
            return
        # 增量追加：只将新文本转换为 HTML 并追加到现有页面
        self._append_html(text)

    def clear(self) -> None:
        """清空内容"""
        self._buffer = ""
        self._code_blocks.clear()
        self._lesson_cache.clear()
        self._lesson_counter = 0
        self._tool_placeholders.clear()
        self._page_initialized = False
        self.web.setHtml("")

    def append_tool_placeholder(self, tool_id: str, summary: str) -> None:
        """追加工具调用占位符（由上层组装好 summary 后调用）。

        Args:
            tool_id: 工具唯一标识
            summary: 工具摘要文本（如 "Bash: git log --oneline -5"）
        """
        placeholder = f"\n🔧 {summary}\n"
        self._tool_placeholders[tool_id] = placeholder
        self.append_markdown(placeholder)

    def append_tool_result(self, tool_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = True) -> None:
        """追加工具执行结果（折叠形式显示）。

        格式：
        ✅ Bash: git log --oneline -5
        <details open>
        ```
        b7c1beb 初始项目
        c21c8da 需增加求
        bd95195 Initial commit
        ```
        </details>

        Args:
            tool_id: 工具唯一标识
            content: 工具执行结果内容
            summary: 工具摘要（如 "Bash: git log --oneline -5"）
            is_error: 是否为错误结果
            expanded: 是否默认展开（True=展开，False=折叠）
        """
        status_icon = "❌" if is_error else "✅"
        details_attr = " open" if expanded else ""
        # 使用 HTML 直接渲染，避免 markdown 解析问题
        html_block = (
            f'<div class="tool-result-block">\n'
            f'<details{details_attr}>\n'
            f'<summary>{status_icon} {summary}</summary>\n'
            f'<pre><code>{_html.escape(content)}</code></pre>\n'
            f'</details>\n'
            f'</div>\n'
        )
        self._append_html(html_block)

    def append_tool_block(self, summary: str, content: str, is_error: bool = False, expanded: bool = True) -> None:
        """追加完整的工具调用+结果折叠块（由上层组装后调用）。

        格式：
        ✅ Bash: git log --oneline -5
        <details open>
        ```
        b7c1beb 初始项目
        c21c8da 需增加求
        bd95195 Initial commit
        ```
        </details>

        Args:
            summary: 工具摘要（如 "Bash: git log --oneline -5"）
            content: 工具执行结果内容
            is_error: 是否为错误结果
            expanded: 是否默认展开（True=展开，False=折叠）
        """
        status_icon = "❌" if is_error else "✅"
        details_attr = " open" if expanded else ""
        html_block = (
            f'<div class="tool-result-block">\n'
            f'<details{details_attr}>\n'
            f'<summary>{status_icon} {summary}</summary>\n'
            f'<pre><code>{_html.escape(content)}</code></pre>\n'
            f'</details>\n'
            f'</div>\n'
        )
        self._append_html(html_block)

    def _render(self) -> None:
        """将累积的 markdown 渲染为 HTML 并显示"""
        self._code_blocks = []
        html = self._markdown_to_html(self._buffer)
        full_html = self._html_template.replace("{content}", html)
        self.web.setHtml(full_html)

    def _append_html(self, text: str) -> None:
        """将新文本转换为 HTML 并追加到现有页面末尾"""
        if not text:
            return
        # 转换新文本为 HTML
        html = self._markdown_to_html(text)
        # 使用 JSON 编码确保正确的 JS 字符串转义
        html_json = json.dumps(html)
        # 使用 JS 追加到页面
        js = f"""
        (function() {{
            var container = document.getElementById('content-container');
            if (!container) {{
                // 首次追加，创建容器
                document.body.innerHTML += '<div id="content-container">' + {html_json} + '</div>';
            }} else {{
                // 追加到容器末尾
                var temp = document.createElement('div');
                temp.innerHTML = {html_json};
                while (temp.firstChild) {{
                    container.appendChild(temp.firstChild);
                }}
            }}
            // 高亮新添加的代码块
            if (typeof hljs !== 'undefined') {{
                document.querySelectorAll('pre code:not(.hljs)').forEach(function(block) {{
                    hljs.highlightElement(block);
                }});
            }}
            // 滚动到底部
            window.scrollTo(0, document.body.scrollHeight);
        }})();
        """
        self.web.page().runJavaScript(js)

    def _on_execute_clicked(self, index: int, terminal_type: str) -> None:
        """处理 JS 传来的代码块执行请求"""
        if 0 <= index < len(self._code_blocks):
            cmd = self._code_blocks[index]["code"]
            self.execute_command.emit(cmd, terminal_type)

    # 预编译正则：匹配工具调用和结果标记
    _TOOL_USE_RE = re.compile(r'\[TOOL_USE:([^\]]+)\](.+?)(?=\[TOOL_|\Z)', re.DOTALL)
    _TOOL_RESULT_RE = re.compile(r'\[TOOL_RESULT:([^\]]+)\](.+?)(?=\[TOOL_|\Z)', re.DOTALL)

    def _markdown_to_html(self, text: str) -> str:
        """Markdown 转 HTML，处理 @LESSON 指令并添加执行按钮"""
        # 1. 处理 @LESSON 指令：加载外部 .md 文件并替换变量
        text = self._expand_lessons(text)

        # 2. 处理工具调用和结果标记（[TOOL_USE:id] 和 [TOOL_RESULT:id]）
        text = self._expand_tool_markers(text)

        # 3. 使用 markdown 库转换基础 HTML
        html = md_lib.markdown(text, extensions=["extra", "tables", "fenced_code", "toc"])

        # 4. 处理代码块：为 wsl 和 powershell 代码块添加执行按钮
        html = self._add_execute_buttons(html)

        return html

    def _expand_tool_markers(self, text: str) -> str:
        """
        解析 [TOOL_USE:name] 和 [TOOL_RESULT:name] 标记，渲染为折叠块。

        格式：
        [TOOL_USE:Read]Read: file.md
        [TOOL_RESULT:Read]✅
        输出内容...

        转换为 HTML details/summary 折叠块。
        """
        import html as _html

        result = text

        # 先处理 TOOL_RESULT（包含结果内容，需要折叠显示）
        def _replace_tool_result(match):
            tool_name = match.group(1).strip()
            content = match.group(2).strip()
            # 提取状态图标（✅ 或 ❌）
            status_icon = ""
            if content.startswith("✅"):
                status_icon = "✅"
                content = content[1:].strip()
            elif content.startswith("❌"):
                status_icon = "❌"
                content = content[1:].strip()

            # 如果内容为空或很短，不渲染折叠块
            if not content or len(content) < 10:
                return f"\n> {status_icon} 工具结果 (`{tool_name}`)\n"

            # 渲染为折叠块
            escaped_content = _html.escape(content)
            return (
                f'\n<div class="tool-result-block">\n'
                f'<details open>\n'
                f'<summary>{status_icon} {tool_name}</summary>\n'
                f'<pre><code>{escaped_content}</code></pre>\n'
                f'</details>\n'
                f'</div>\n'
            )

        result = self._TOOL_RESULT_RE.sub(_replace_tool_result, result)

        # 再处理 TOOL_USE（工具调用摘要）
        def _replace_tool_use(match):
            tool_name = match.group(1).strip()
            summary = match.group(2).strip()
            return f"\n> 🔧 **工具调用**: `{tool_name}` — {summary}\n"

        result = self._TOOL_USE_RE.sub(_replace_tool_use, result)

        return result

    def _expand_lessons(self, text: str) -> str:
        """
        解析 @LESSON 指令，加载外部 .md 文件并替换变量。
        格式: @LESSON name(key1=value1,key2=value2)
        渲染为可折叠的引用块，保留 @LESSON 标签，内容加背景色。
        """
        def _replace_lesson(match):
            name_part = match.group(1).strip()
            params_str = match.group(2) if match.group(2) else ""

            # 解析参数
            params = {}
            if params_str:
                for pair in params_str.split(","):
                    if "=" in pair:
                        k, v = pair.split("=", 1)
                        params[k.strip()] = v.strip()

            # 构建文件路径
            settings = load_settings()
            lesson_path = settings.lesson_path
            if not lesson_path:
                return f"\n> [⚠️ 未配置经验路径，无法加载 LESSON: {name_part}]\n"

            file_path = os.path.join(lesson_path, f"{name_part}.md")
            if not os.path.exists(file_path):
                return f"\n> [⚠️ 找不到 LESSON 文件: {file_path}]\n"

            # 缓存键：文件名 + 参数（不同参数产生不同内容）
            cache_key = f"{name_part}:{params_str}"
            if cache_key in self._lesson_cache:
                content_html = self._lesson_cache[cache_key]
            else:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception as e:
                    return f"\n> [⚠️ 读取 LESSON 文件失败: {e}]\n"

                # 替换变量
                for key, value in params.items():
                    content = content.replace(f"{{{key}}}", value)

                # 将内容中的 markdown 转换为 HTML
                content_html = md_lib.markdown(
                    content,
                    extensions=["extra", "tables", "fenced_code", "toc"],
                )
                self._lesson_cache[cache_key] = content_html

            # 使用递增计数器生成唯一 ID（避免 random 冲突）
            self._lesson_counter += 1
            block_id = f"lesson_{self._lesson_counter}"

            # 包装为可折叠的 LESSON 块（保留 @LESSON 标签）
            # 使用 HTML details/summary 实现原生折叠，默认折叠（open 属性不加）
            wrapped = (
                f'\n<div class="lesson-block">\n'
                f'  <details id="{block_id}">\n'
                f'    <summary>\n'
                f'      <span class="lesson-title">📚 @LESSON {name_part}</span>\n'
                f'      <span class="lesson-toggle">▶ 点击展开</span>\n'
                f'    </summary>\n'
                f'    <div class="lesson-content" id="content_{block_id}">\n'
                f'{content_html}\n'
                f'    </div>\n'
                f'  </details>\n'
                f'</div>\n'
            )
            return wrapped

        # 匹配 @LESSON name 或 @LESSON name(params)
        return self._LESSON_RE.sub(_replace_lesson, text)

    def _add_execute_buttons(self, html: str) -> str:
        """
        在 HTML 中查找代码块，为 wsl/powershell 代码块添加执行按钮。
        使用 JS 函数 onExecClicked(index, terminalType) 与 Python 通信。
        """
        def _replace_code_block(match):
            lang = match.group(1).lower()
            code = match.group(2)
            # 解码 HTML 实体：使用标准库 html.unescape
            code = _html.unescape(code)

            # 只处理 wsl 和 powershell 代码块
            if lang not in ("wsl", "powershell", "ps", "pwsh"):
                return match.group(0)

            # 确定终端类型和显示标签
            if lang in ("powershell", "ps", "pwsh"):
                terminal_type = "powershell"
                display_lang = "powershell"
                btn_class = "exec-btn exec-btn-ps"
            else:
                terminal_type = "wsl"
                display_lang = "wsl"
                btn_class = "exec-btn exec-btn-wsl"

            # 存储代码块信息
            index = len(self._code_blocks)
            self._code_blocks.append({
                "code": code,
                "lang": lang,
                "terminal": terminal_type,
            })

            # 构建带执行按钮的代码块（使用 JS 函数通信）
            # 注意：需要对代码内容进行 HTML 转义，防止 highlight.js 安全警告
            escaped_code = _html.escape(match.group(2))
            wrapped_html = f"""
            <div class="code-block-wrapper">
                <div class="exec-bar">
                    <span class="exec-label">{display_lang}</span>
                    <button class="{btn_class}" onclick="onExecClicked({index}, '{terminal_type}')">▶ 执行</button>
                </div>
                <pre><code class="language-{lang}">{escaped_code}</code></pre>
            </div>
            """
            return wrapped_html

        return self._CODE_BLOCK_RE.sub(_replace_code_block, html)


class MarkdownTextEdit(QWebEngineView):
    """
    支持 Markdown 实时渲染的文本编辑器（用于 AI 输出，不支持执行按钮）。
    基于 QWebEngineView + marked.js 前端渲染，解决分片不完整导致的 Markdown 解析错误。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._buffer = ""
        self._page_initialized = False
        self._pending_text = ""  # 累积待渲染的文本
        self._render_timer = None  # 防抖定时器

        # HTML 模板：引入 marked.js 和 highlight.js，前端实时渲染
        self._html_template = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.3.0/github-markdown.min.css">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <script>
        // 抑制 ResizeObserver 警告（频繁内容更新导致）
        window.addEventListener("error", function(e) {
            if (e.message && e.message.includes("ResizeObserver")) {
                e.stopPropagation();
                e.preventDefault();
            }
        });

        var savedScrollTop = 0;
        var lastRenderedText = "";

        function renderFullMarkdown(mdText) {
            // 避免重复渲染相同内容（减少闪烁）
            if (mdText === lastRenderedText) return;
            lastRenderedText = mdText;

            // 保存当前滚动位置
            savedScrollTop = document.documentElement.scrollTop || document.body.scrollTop;

            // 使用 marked.js 解析完整 Markdown
            var html = marked.parse(mdText, { breaks: true, gfm: true });

            // 替换内容
            document.getElementById('content-container').innerHTML = html;

            // 高亮代码块
            if (typeof hljs !== 'undefined') {
                document.querySelectorAll('pre code').forEach(function(block) {
                    hljs.highlightElement(block);
                });
            }

            // 恢复滚动位置（如果用户没有手动滚动）
            var currentScrollTop = document.documentElement.scrollTop || document.body.scrollTop;
            if (currentScrollTop >= savedScrollTop - 50) {
                window.scrollTo(0, document.body.scrollHeight);
            }
        }
    </script>
    <style>
        body {
            font-family: "Microsoft YaHei", -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
            padding: 12px 20px;
            max-width: 900px;
            margin: auto;
        }
        .markdown-body { font-size: 13px; line-height: 1.5; }
        pre code { font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace; }
    </style>
</head>
<body class="markdown-body">
<div id="content-container"></div>
</body>
</html>"""

        # 初始化页面
        self.setHtml(self._html_template)

    def append_markdown(self, text: str) -> None:
        """追加 Markdown 文本：累积到缓冲区，防抖渲染"""
        if not text:
            return
        self._buffer += text
        self._pending_text += text

        # 使用防抖：100ms 内没有新文本到达才渲染
        if self._render_timer is not None:
            self.killTimer(self._render_timer)
        self._render_timer = self.startTimer(100)

    def timerEvent(self, _event) -> None:
        """定时器触发时渲染累积的文本"""
        if self._render_timer is not None:
            self.killTimer(self._render_timer)
            self._render_timer = None
        if self._pending_text:
            self._pending_text = ""
            self._render_buffer()

    def set_markdown(self, text: str) -> None:
        """设置 Markdown 文本并渲染"""
        self._buffer = text
        self._page_initialized = False
        self._pending_text = ""
        if self._render_timer is not None:
            self.killTimer(self._render_timer)
            self._render_timer = None
        self._render_buffer()
        self._page_initialized = True

    def clear_buffer(self) -> None:
        """清空缓冲区"""
        self._buffer = ""
        self._pending_text = ""
        self._page_initialized = False
        if self._render_timer is not None:
            self.killTimer(self._render_timer)
            self._render_timer = None
        self.setHtml(self._html_template)

    def _render_buffer(self) -> None:
        """调用前端 JS 渲染完整 Markdown 文本"""
        if not self._buffer:
            return
        # 使用 Base64 编码避免 JS 字符串转义问题
        import base64
        md_bytes = self._buffer.encode('utf-8')
        md_b64 = base64.b64encode(md_bytes).decode('ascii')
        js = f"renderFullMarkdown(decodeURIComponent(escape(atob('{md_b64}'))));"
        self.page().runJavaScript(js)
