"""Markdown 预览控件 - 基于 QWebEngineView 增强渲染，支持代码块执行按钮"""

import json
import os
import re
import html as _html
import markdown as md_lib
from dataclasses import dataclass
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import Qt, pyqtSignal, QObject, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel

from config.settings import load_settings


@dataclass
class StructuredListItem:
    """通用结构化列表项，MarkdownPreview 只渲染这个，不关心业务"""
    id: str
    label: str
    status: str = "pending"   # 状态标签字符串，如 "pending"/"running"/"done"/"failed"
    meta: str = ""
    sort_order: int = 0


class _JsBridge(QObject):
    """JavaScript 桥接对象，用于接收前端点击事件"""
    execute_requested = pyqtSignal(int, str)
    execute_with_code_requested = pyqtSignal(int, str, str)
    download_excel_requested = pyqtSignal(str)
    generate_excel_requested = pyqtSignal(str)

    @pyqtSlot(int, str, str)
    def onExecuteClicked(self, index: int, terminal_type: str, code: str):
        """携带编辑后代码内容的执行请求"""
        self.execute_with_code_requested.emit(index, terminal_type, code)

    @pyqtSlot(str)
    def onDownloadExcel(self, file_path: str):
        """下载 Excel 文件请求"""
        self.download_excel_requested.emit(file_path)

    @pyqtSlot(str)
    def onGenerateExcel(self, md_path: str):
        """生成 Excel 文件请求"""
        self.generate_excel_requested.emit(md_path)


class MarkdownPreview(QWidget):
    """
    Markdown 预览控件，基于 QWebEngineView 增强渲染。
    支持代码块高亮、表格、TOC 等，同时为 wsl/powershell 代码块添加执行按钮。
    """

    # 信号：请求执行命令 (command, terminal_type)
    execute_command = pyqtSignal(str, str)
    # 信号：请求保存（Ctrl+S）
    save_requested = pyqtSignal()
    # 信号：请求下载 Excel 文件 (file_path)
    download_excel_requested = pyqtSignal(str)

    # 预编译正则（避免每次渲染重复编译）
    _LESSON_RE = re.compile(r"^@LESSON\s+([^\s(]+)(?:\(([^)]+)\))?\s*$", re.MULTILINE)
    _CODE_BLOCK_RE = re.compile(
        r'<pre><code class="language-(\w+)">(.*?)</code></pre>', re.DOTALL
    )
    _OUTPUT_RE = re.compile(r"^[ \t]*@OUTPUT\s+(.+)$", re.MULTILINE)
    # 代码块内的 OUT: 行（声明执行结果文件路径，渲染时显示内容）
    _OUT_LINE_RE = re.compile(r"^[ \t]*OUT:[ \t]*(.+?)[ \t]*$", re.MULTILINE)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._code_blocks: list[dict] = []  # 存储代码块信息
        self._buffer = ""  # 累积原始 markdown 文本
        self._page_initialized = False  # 页面是否已初始化
        self._lesson_cache: dict[str, str] = {}  # LESSON 内容缓存
        self._lesson_counter = 0
        self._action_placeholders: dict[str, str] = {}  # 操作占位符缓存 {action_id: markdown_placeholder}
        self._project_path: str = ""  # 项目根目录路径（用于解析相对路径）
        self._project_name: str = ""  # 项目名称（用于 PROJECT_NAME 环境变量）
        self._init_ui()

    def set_project_path(self, path: str) -> None:
        """设置项目根目录路径，用于解析 @OUTPUT 等相对路径"""
        self._project_path = path

    def set_project_name(self, name: str) -> None:
        """设置项目名称，用于 PROJECT_NAME 环境变量"""
        self._project_name = name

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.web = QWebEngineView(self)
        layout.addWidget(self.web)

        # 安装事件过滤器，捕获键盘快捷键
        self.web.installEventFilter(self)

        # 设置 WebChannel，用于 JS 与 Python 通信
        self._channel = QWebChannel(self)
        self._bridge = _JsBridge(self)
        self._bridge.execute_with_code_requested.connect(self._on_execute_clicked)
        self._bridge.download_excel_requested.connect(self._on_download_excel)
        self._bridge.generate_excel_requested.connect(self._on_generate_excel)
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        # 拦截自定义协议链接（用于下载 Excel）
        self.web.page().profile().downloadRequested.connect(self._on_download_requested)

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

        // 代码块执行按钮点击处理：读取编辑后的代码内容，传回 Python
        function onExecClicked(index, terminalType) {
            if (!bridge) return;
            // 优先读取可编辑代码块的当前内容；读取失败则回退到原始缓存
            var codeEl = document.getElementById('code-' + index);
            var code = codeEl ? codeEl.innerText : '';
            bridge.onExecuteClicked(index, terminalType, code);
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
        /* 操作结果折叠块样式 */
        .action-result-block {
            margin: 8px 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
        }
        .action-result-block details {
            background: #f8f9fa;
        }
        .action-result-block summary {
            display: flex;
            align-items: center;
            background: #e9ecef;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .action-result-block summary::-webkit-details-marker {
            display: none;
        }
        .action-result-block summary:hover {
            background: #dee2e6;
        }
        .action-result-block pre {
            margin: 0;
            background: #f8f9fa;
            padding: 10px 12px;
            overflow-x: auto;
        }
        .action-result-block code {
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
        /* IN/OUT 折叠块样式 */
        .inout-block {
            margin: 8px 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
        }
        .inout-block details {
            background: #f8f9fa;
        }
        .inout-block summary {
            display: flex;
            align-items: center;
            background: #e9ecef;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .inout-block summary::-webkit-details-marker {
            display: none;
        }
        .inout-block summary:hover {
            background: #dee2e6;
        }
        .inout-content {
            padding: 10px 12px;
        }
        .inout-section {
            margin: 8px 0;
        }
        .inout-section:first-child {
            margin-top: 0;
        }
        .inout-label {
            font-weight: bold;
            font-size: 12px;
            color: #495057;
            margin-bottom: 4px;
        }
        .inout-section pre {
            margin: 0;
            background: #f0f7ff;
            padding: 8px;
            border-radius: 4px;
            overflow-x: auto;
        }
        .inout-section code {
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
        /* @OUTPUT 折叠块样式 */
        .output-block {
            margin: 8px 0;
            border: 1px solid #d0e0f0;
            border-radius: 6px;
            overflow: hidden;
        }
        .output-block details {
            background: #f0f7ff;
        }
        .output-block summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #e3f2fd;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .output-block summary::-webkit-details-marker {
            display: none;
        }
        .output-block summary:hover {
            background: #bbdefb;
        }
        .output-title {
            font-weight: bold;
            color: #1565c0;
        }
        .output-path {
            font-size: 11px;
            color: #666;
            margin-left: 8px;
        }
        .output-content {
            background: #f0f7ff;
            padding: 10px 12px;
            max-height: 600px;
            overflow-y: auto;
        }
        .output-content pre {
            margin: 0;
            background: #ffffff;
            padding: 8px;
            border-radius: 4px;
            overflow-x: auto;
        }
        .output-content code {
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
        /* 可折叠代码块样式 */
        .collapsible-code-block {
            margin: 8px 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
        }
        .collapsible-code-block details {
            background: #f8f9fa;
        }
        .collapsible-code-block summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #f0f0f0;
            padding: 4px 8px;
            font-size: 12px;
            cursor: pointer;
            user-select: none;
            list-style: none;
        }
        .collapsible-code-block summary::-webkit-details-marker {
            display: none;
        }
        .collapsible-code-block summary:hover {
            background: #e0e0e0;
        }
        .collapsible-code-block .exec-bar {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 4px 8px;
            font-family: Consolas, monospace;
            font-size: 12px;
        }
        .collapsible-code-block .exec-bar button {
            flex-shrink: 0;
            min-width: 64px;
        }
        .collapsible-code-block .exec-label {
            flex: 1;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .collapsible-code-block pre {
            margin: 0;
            background: #f0f7ff;
            padding: 8px;
            border-radius: 0 0 4px 4px;
        }
        /* 可编辑代码块：hover/focus 时高亮边框，提示可编辑 */
        .collapsible-code-block code[contenteditable] {
            display: block;
            outline: none;
            border: 1px dashed transparent;
            border-radius: 3px;
            padding: 2px 4px;
            transition: border-color 0.15s;
            cursor: text;
        }
        .collapsible-code-block code[contenteditable]:hover {
            border-color: #90caf9;
        }
        .collapsible-code-block code[contenteditable]:focus {
            border-color: #2196f3;
            background: #ffffff;
        }
        .collapsible-code-block code[contenteditable] {
            display: block;
            outline: none;
            cursor: text;
            border: 1px dashed transparent;
            border-radius: 3px;
            padding: 2px 4px;
            transition: border-color 0.15s;
        }
        .collapsible-code-block code[contenteditable]:hover {
            border-color: #90caf9;
        }
        .collapsible-code-block code[contenteditable]:focus {
            border-color: #2196f3;
            border-style: solid;
            background: #ffffff;
        }
        /* 结构化列表样式 */
        .structured-list-area {
            margin: 0 0 12px 0;
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            overflow: hidden;
        }
        .structured-list-area .list-header {
            background: #e9ecef;
            padding: 6px 12px;
            font-size: 13px;
            font-weight: bold;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .structured-list-area .list-body {
            padding: 6px 12px;
            font-size: 13px;
        }
        .structured-list-item {
            display: flex;
            align-items: baseline;
            gap: 6px;
            padding: 2px 0;
        }
        .structured-list-item .item-status-icon { flex-shrink: 0; width: 18px; }
        .structured-list-item .item-label { flex: 1; }
        .structured-list-item .item-meta { flex-shrink: 0; color: #888; font-size: 11px; }
        .item-status-pending .item-status-icon { color: #999; }
        .item-status-running .item-status-icon { color: #f0ad4e; }
        .item-status-done .item-status-icon { color: #5cb85c; }
        .item-status-failed .item-status-icon { color: #d9534f; }
    </style>
</head>
<body class="markdown-body">
<div id="structured-list-container" class="structured-list-area"></div>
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
        self._action_placeholders.clear()
        self._page_initialized = False
        self.web.setHtml("")

    def append_action_placeholder(self, action_id: str, summary: str) -> None:
        """追加操作调用占位符（由上层组装好 summary 后调用）。

        Args:
            action_id: 操作唯一标识
            summary: 操作摘要文本（如 "Bash: git log --oneline -5"）
        """
        placeholder = f"\n🔧 {summary}\n"
        self._action_placeholders[action_id] = summary
        self.append_markdown(placeholder)

    def append_action_result(self, action_id: str, content: str, summary: str = "", is_error: bool = False, expanded: bool = False) -> None:
        """追加操作执行结果（折叠形式显示，默认折叠）。

        格式：
        ✅ Bash: git log --oneline -5
        <details>
        ```
        b7c1beb 初始项目
        c21c8da 需增加求
        bd95195 Initial commit
        ```
        </details>

        Args:
            action_id: 操作唯一标识
            content: 操作执行结果内容
            summary: 操作摘要（如 "Bash: git log --oneline -5"）
            is_error: 是否为错误结果
            expanded: 是否默认展开（True=展开，False=折叠，默认折叠）
        """
        # 从占位符缓存中获取 summary，如果没有则使用传入的 summary
        cached_summary = self._action_placeholders.get(action_id, summary)
        status_icon = "❌" if is_error else "✅"
        details_attr = " open" if expanded else ""
        # 使用 HTML 直接渲染，避免 markdown 解析问题
        html_block = (
            f'<div class="action-result-block">\n'
            f'<details{details_attr}>\n'
            f'<summary>{status_icon} {cached_summary}</summary>\n'
            f'<pre><code>{_html.escape(content)}</code></pre>\n'
            f'</details>\n'
            f'</div>\n'
        )
        self._append_html(html_block)

    def append_action_block(self, summary: str, content: str, is_error: bool = False, expanded: bool = False) -> None:
        """追加完整的操作调用+结果折叠块（由上层组装后调用，默认折叠）。

        格式：
        ✅ Bash: git log --oneline -5
        <details>
        ```
        b7c1beb 初始项目
        c21c8da 需增加求
        bd95195 Initial commit
        ```
        </details>

        Args:
            summary: 操作摘要（如 "Bash: git log --oneline -5"）
            content: 操作执行结果内容
            is_error: 是否为错误结果
            expanded: 是否默认展开（True=展开，False=折叠，默认折叠）
        """
        status_icon = "❌" if is_error else "✅"
        details_attr = " open" if expanded else ""
        html_block = (
            f'<div class="action-result-block">\n'
            f'<details{details_attr}>\n'
            f'<summary>{status_icon} {summary}</summary>\n'
            f'<pre><code>{_html.escape(content)}</code></pre>\n'
            f'</details>\n'
            f'</div>\n'
        )
        self._append_html(html_block)

    def append_inout_block(self, title: str, input_content: str, output_content: str, expanded: bool = True) -> None:
        """追加 IN/OUT 折叠块（用于显示 AI 交互过程）。

        格式：
        📥 IN: 用户输入 / AI 命令
        📤 OUT: 执行结果 / AI 输出

        Args:
            title: 块标题（如 "Read: file.md"）
            input_content: 输入内容（用户提示词 / 命令）
            output_content: 输出内容（结果 / AI 回答）
            expanded: 是否默认展开（True=展开，False=折叠）
        """
        details_attr = " open" if expanded else ""
        # 使用 HTML 直接渲染，避免 markdown 解析问题
        html_block = (
            f'<div class="inout-block">\n'
            f'<details{details_attr}>\n'
            f'<summary>📥 {title}</summary>\n'
            f'<div class="inout-content">\n'
            f'<div class="inout-section">\n'
            f'<div class="inout-label">📥 IN</div>\n'
            f'<pre><code>{_html.escape(input_content)}</code></pre>\n'
            f'</div>\n'
            f'<div class="inout-section">\n'
            f'<div class="inout-label">📤 OUT</div>\n'
            f'<pre><code>{_html.escape(output_content)}</code></pre>\n'
            f'</div>\n'
            f'</div>\n'
            f'</details>\n'
            f'</div>\n'
        )
        self._append_html(html_block)

    def append_command_result(self, command: str, filepath: str, output: str = "") -> None:
        """追加命令执行结果折叠块（显示在代码块下方）。

        格式：
        📄 输出: 20250101_1234_5678.md
        ```
        命令输出内容
        ```

        Args:
            command: 执行的命令
            filepath: 结果文件路径
            output: 命令输出内容（可选，如果为空则只显示文件路径）
        """
        import html as _html
        import os

        filename = os.path.basename(filepath)
        # 尝试读取文件内容
        content = output
        if not content and os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
            except Exception as e:
                content = f"[读取文件失败: {e}]"

        # 如果内容太长，截断显示
        display_content = content
        if len(display_content) > 2000:
            display_content = display_content[:2000] + "\n... (内容已截断，完整内容请查看文件)"

        escaped_content = _html.escape(display_content)
        html_block = (
            f'\n<div class="output-block">\n'
            f'<details>\n'
            f'<summary><span class="output-title">📄 {filename}</span><span class="output-path">{filepath}</span></summary>\n'
            f'<div class="output-content"><pre><code>{escaped_content}</code></pre></div>\n'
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

    # ------------------------------------------------------------------
    # 结构化列表 UI 方法（TaskTracker 驱动）
    # ------------------------------------------------------------------
    def update_structured_list(self, items: list[StructuredListItem]) -> None:
        """更新结构化列表区域（完全替换）"""
        js = self._build_list_update_js(items)
        self.web.page().runJavaScript(js)

    def clear_structured_list(self) -> None:
        """清空结构化列表区域"""
        js = "document.getElementById('structured-list-container').innerHTML = '';"
        self.web.page().runJavaScript(js)

    def _build_list_update_js(self, items: list[StructuredListItem]) -> str:
        """构建更新结构化列表的 JS 代码"""
        status_emoji = {
            "pending": "⚪",
            "running": "🟡",
            "done": "✅",
            "failed": "❌",
        }
        rows = []
        for item in sorted(items, key=lambda x: x.sort_order):
            emoji = status_emoji.get(item.status, "⬜")
            meta_html = _html.escape(item.meta) if item.meta else ""
            label_html = _html.escape(item.label)
            cls = f"structured-list-item item-status-{item.status}"
            row = (
                f'<div class="{cls}">'
                f'<span class="item-status-icon">{emoji}</span>'
                f'<span class="item-label">{label_html}</span>'
                f'<span class="item-meta">{meta_html}</span>'
                f'</div>'
            )
            rows.append(row)
        html_content = (
            f'<div class="list-header">📋 任务列表 <span id="list-count">{len(items)}</span></div>'
            f'<div class="list-body">{ "".join(rows) }</div>'
        )
        escaped = json.dumps(html_content)
        return f"document.getElementById('structured-list-container').innerHTML = {escaped};"

    def _append_html(self, text: str) -> None:
        """将新文本转换为 HTML 并追加到现有页面末尾。

        注意：不清空 _code_blocks，新代码块的索引从当前列表末尾开始追加，
        保证页面上原有代码块的执行按钮索引仍然有效。
        """
        if not text:
            return
        # 转换新文本为 HTML（_code_blocks 会增量追加，保留原有索引）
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

    def _on_execute_clicked(self, index: int, terminal_type: str, code: str) -> None:
        """处理 JS 传来的代码块执行请求，使用编辑后的代码（若有）"""
        if 0 <= index < len(self._code_blocks):
            # 优先使用 JS 传回的编辑后内容；为空则回退到缓存
            cmd = code if code else self._code_blocks[index]["code"]
            self.execute_command.emit(cmd, terminal_type)

    def _on_download_excel(self, file_path: str) -> None:
        """处理下载 Excel 文件请求，使用 Qt 打开文件"""
        if os.path.exists(file_path):
            from PyQt6.QtCore import QUrl
            from PyQt6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
        else:
            self.download_excel_requested.emit(file_path)

    def _on_generate_excel(self, md_path: str) -> None:
        """点击按钮后，读取 md 文件，生成 Excel，然后打开"""
        excel_path = self._generate_excel_from_file(md_path)
        if excel_path and os.path.exists(excel_path):
            from PyQt6.QtCore import QUrl
            from PyQt6.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl.fromLocalFile(excel_path))
        else:
            self.download_excel_requested.emit(md_path)

    def _on_download_requested(self, download):
        """拦截 QWebEngine 下载请求，用于打开 Excel 文件"""
        url = download.url().toString()
        if url.startswith("wbexcel://"):
            file_path = url[len("wbexcel://"):]
            # 取消默认下载行为
            download.cancel()
            # 用 Qt 打开文件
            if os.path.exists(file_path):
                from PyQt6.QtCore import QUrl
                from PyQt6.QtGui import QDesktopServices
                QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
        # 其他下载请求不做处理

    def eventFilter(self, obj, event):
        """拦截键盘事件，处理 Ctrl+S 保存快捷键"""
        if obj is self.web and event.type() == event.Type.KeyPress:
            key_event = event
            key = key_event.key()
            modifiers = key_event.modifiers()

            # Ctrl+S: 保存
            if key == Qt.Key.Key_S and modifiers == Qt.KeyboardModifier.ControlModifier:
                self.save_requested.emit()
                return True

            # Ctrl+C: 复制（让 WebEngineView 自己处理）
            if key == Qt.Key.Key_C and modifiers == Qt.KeyboardModifier.ControlModifier:
                return False

            # Ctrl+V: 粘贴（让 WebEngineView 自己处理）
            if key == Qt.Key.Key_V and modifiers == Qt.KeyboardModifier.ControlModifier:
                return False

        return super().eventFilter(obj, event)

    # 预编译正则：匹配操作调用和结果标记
    # 格式: [ACTION_USE:action_name:command] 或 [ACTION_RESULT:action_name]
    _ACTION_USE_RE = re.compile(r'\[ACTION_USE:([^\]]+)\]', re.DOTALL)
    _ACTION_RESULT_RE = re.compile(r'\[ACTION_RESULT:([^\]]+)\](.+?)(?=\[ACTION_|\Z)', re.DOTALL)

    # IN/OUT 块正则
    _INOUT_RE = re.compile(
        r'<!--\s*@INOUT\s+(.*?)\s*-->\n'
        r'([\s\S]*?)'
        r'<!--\s*@ENDINOUT\s*-->',
        re.MULTILINE
    )

    # @OUTPUT_SHOW 正则：在 Markdown 中手动显示输出文件内容
    # 用法: <!-- @OUTPUT_SHOW path/to/file.md -->
    _OUTPUT_SHOW_RE = re.compile(
        r'<!--\s*@OUTPUT_SHOW\s+(.+?)\s*-->'
    )

    # URL 正则：匹配纯文本中的链接（非 Markdown 链接语法）
    # 匹配 http://, https://, ftp://, file:// 等 URL
    _URL_RE = re.compile(
        r'(?<![\]\(])'  # 前面不是 ] 或 (（避免匹配 Markdown 链接语法）
        r'(https?://|ftp://|file://)'
        r'[^\s<>"\')\]]+'
        r'(?<![.,;:!?\'\")])'  # 末尾不是标点符号
    )

    def _to_wsl_path(self, path: str) -> str:
        """将 Windows 路径转换为 WSL 路径格式。

        例如 C:\\Users\\name\\project → /mnt/c/Users/name/project
        """
        wsl_path = path.replace("\\", "/")
        if len(wsl_path) >= 2 and wsl_path[1] == ":":
            drive = wsl_path[0].lower()
            wsl_path = f"/mnt/{drive}" + wsl_path[2:]
        return wsl_path

    def _to_windows_path(self, path: str) -> str:
        """将路径统一转换为 Windows 格式（使用反斜杠）。"""
        return path.replace("/", "\\")

    def _expand_env_vars_skip_codeblocks(self, text: str) -> str:
        """替换环境变量占位符，但跳过 Markdown 代码块（```wsl 和 ```powershell 内的内容）。

        普通文本中的环境变量使用 Windows 路径格式。
        """
        import re

        # 匹配 fenced code block
        _CODE_BLOCK_PATTERN = re.compile(
            r'(```(?:wsl|powershell|ps|pwsh)\n[\s\S]*?```)',
            re.MULTILINE
        )

        parts = []
        last_end = 0
        for m in _CODE_BLOCK_PATTERN.finditer(text):
            # 替换代码块之前的普通文本
            parts.append(self._expand_env_vars(text[last_end:m.start()], terminal_type=""))
            # 代码块原样保留（不替换）
            parts.append(m.group(0))
            last_end = m.end()
        # 替换最后一段普通文本
        parts.append(self._expand_env_vars(text[last_end:], terminal_type=""))
        return "".join(parts)

    def _expand_env_vars(self, text: str, terminal_type: str = "") -> str:
        """替换文本中的环境变量占位符 ${VAR_NAME}。

        支持的环境变量：
        - 全局环境变量：从 AppSettings.env_vars 读取
        - 项目级别变量：PROJECT_DIR, PROJECT_NAME, PRODUCT_DIR

        Args:
            text: 要替换的文本
            terminal_type: 终端类型，"wsl" 表示 WSL 终端，其他为 Windows/PowerShell
        """
        import re
        from config.settings import load_settings

        is_wsl = terminal_type == "wsl"

        def _replace_var(match):
            var_name = match.group(1)

            # 项目级别变量（最高优先级）
            if var_name == "PROJECT_DIR":
                path = self._project_path or ""
                return self._to_wsl_path(path) if is_wsl else self._to_windows_path(path)
            elif var_name == "PROJECT_NAME":
                return self._project_name or ""
            elif var_name == "PRODUCT_DIR":
                if self._project_path:
                    path = os.path.join(self._project_path, ".workbuddy", "output")
                    return self._to_wsl_path(path) if is_wsl else self._to_windows_path(path)
                return ""

            # 全局环境变量
            settings = load_settings()
            for ev in settings.env_vars:
                if ev.name == var_name:
                    # 根据类型转换值
                    if ev.var_type == "bool":
                        return "true" if ev.value.lower() in ("true", "1", "yes", "on") else "false"
                    elif ev.var_type == "int":
                        try:
                            return str(int(ev.value))
                        except ValueError:
                            return ev.value
                    elif ev.var_type == "float":
                        try:
                            return str(float(ev.value))
                        except ValueError:
                            return ev.value
                    elif ev.var_type == "path":
                        # path 类型根据终端类型决定格式
                        return self._to_wsl_path(ev.value) if is_wsl else self._to_windows_path(ev.value)
                    else:
                        return ev.value

            # 未找到匹配的变量，保持原样
            return match.group(0)

        # 匹配 ${VAR_NAME} 格式
        return re.sub(r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}', _replace_var, text)

    def _markdown_to_html(self, text: str) -> str:
        """Markdown 转 HTML，处理 @LESSON 指令并添加执行按钮"""
        # 0. 替换环境变量占位符（跳过代码块，让代码块在 _add_execute_buttons 里按终端类型替换）
        text = self._expand_env_vars_skip_codeblocks(text)

        # 1. 自动将纯文本中的 URL 转换为 Markdown 链接语法（必须在 @LESSON 展开前执行，
        #    避免 LESSON 内容生成 HTML 后再次匹配到 <a> 标签内的 URL）
        text = self._auto_link_urls(text)

        # 2. 处理 @LESSON 指令：加载外部 .md 文件并替换变量
        text = self._expand_lessons(text)

        # 3. 处理 @OUTPUT 指令：渲染为可折叠块
        text = self._expand_output_blocks(text)

        # 4. 处理 <!-- @OUTPUT_SHOW path --> 指令：手动显示输出文件
        text = self._expand_output_show(text)

        # 5. 处理操作调用和结果标记（[ACTION_USE:id] 和 [ACTION_RESULT:id]）
        text = self._expand_action_markers(text)

        # 6. 处理 IN/OUT 折叠块
        text = self._expand_inout_blocks(text)

        # 7. 使用 markdown 库转换基础 HTML
        html = md_lib.markdown(text, extensions=["extra", "tables", "fenced_code", "toc", "sane_lists"])

        # 8. 处理代码块：为 wsl 和 powershell 代码块添加执行按钮（可折叠）
        html = self._add_execute_buttons(html)

        return html

    def _expand_action_markers(self, text: str) -> str:
        """
        解析 [ACTION_USE:name:command] 和 [ACTION_RESULT:name] 标记，渲染为折叠块。

        格式：
        [ACTION_USE:Read: file.md]
        [ACTION_RESULT:Read]✅
        输出内容...

        转换为 HTML details/summary 折叠块（默认折叠）。
        """
        import html as _html

        result = text

        # 先处理 ACTION_RESULT（包含结果内容，需要折叠显示，默认折叠）
        def _replace_action_result(match):
            action_name = match.group(1).strip()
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
                return f"\n> {status_icon} 操作结果 (`{action_name}`)\n"

            # 渲染为折叠块（默认折叠）
            escaped_content = _html.escape(content)
            return (
                f'\n<div class="action-result-block">\n'
                f'<details>\n'
                f'<summary>{status_icon} {action_name}</summary>\n'
                f'<pre><code>{escaped_content}</code></pre>\n'
                f'</details>\n'
                f'</div>\n'
            )

        result = self._ACTION_RESULT_RE.sub(_replace_action_result, result)

        # 再处理 ACTION_USE（操作调用摘要）
        # 格式: [ACTION_USE:action_name:command]
        def _replace_action_use(match):
            summary = match.group(1).strip()
            return f"\n> 🔧 **操作调用**: `{summary}`\n"

        result = self._ACTION_USE_RE.sub(_replace_action_use, result)

        return result

    def _expand_inout_blocks(self, text: str) -> str:
        """
        解析 IN/OUT 折叠块语法，渲染为 HTML。

        语法（完整版）：
        <!-- @INOUT 标题 -->
        📥 IN:
        ```
        输入内容
        ```
        📤 OUT:
        ```
        输出内容
        ```
        <!-- @ENDINOUT -->

        语法（简化版）：
        <!-- @INOUT 标题 -->
        IN:
        输入内容
        OUT:
        输出内容
        <!-- @ENDINOUT -->

        转换为 HTML details/summary 折叠块。
        """
        import html as _html

        def _replace_inout(match):
            title = match.group(1).strip()
            content = match.group(2).strip()

            # 解析 IN 和 OUT 部分
            in_content = ""
            out_content = ""

            # 查找 📥 IN: / IN: 和 📤 OUT: / OUT: 标记
            # 支持多种格式：📥 IN:, IN:, 📤 OUT:, OUT:
            in_match = re.search(r'(?:📥\s*)?IN:\s*\n?(.*?)\n?(?:📤\s*)?OUT:', content, re.DOTALL)
            if in_match:
                in_content = in_match.group(1).strip()
            else:
                # 如果没有 IN: 标记，尝试查找代码块
                in_match = re.search(r'```\n?(.*?)```', content, re.DOTALL)
                if in_match:
                    in_content = in_match.group(1).strip()

            out_match = re.search(r'(?:📤\s*)?OUT:\s*\n?(.*)', content, re.DOTALL)
            if out_match:
                out_content = out_match.group(1).strip()
            else:
                # 如果没有 OUT: 标记，使用剩余内容
                out_content = content

            # 渲染为折叠块
            return (
                f'\n<div class="inout-block">\n'
                f'<details open>\n'
                f'<summary>📥 {title}</summary>\n'
                f'<div class="inout-content">\n'
                f'<div class="inout-section">\n'
                f'<div class="inout-label">📥 IN</div>\n'
                f'<pre><code>{_html.escape(in_content)}</code></pre>\n'
                f'</div>\n'
                f'<div class="inout-section">\n'
                f'<div class="inout-label">📤 OUT</div>\n'
                f'<pre><code>{_html.escape(out_content)}</code></pre>\n'
                f'</div>\n'
                f'</div>\n'
                f'</details>\n'
                f'</div>\n'
            )

        return self._INOUT_RE.sub(_replace_inout, text)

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

                # 替换变量（包括环境变量 ${VAR}，LESSON 文件内使用默认 Windows 路径格式）
                content = self._expand_env_vars_skip_codeblocks(content)
                for key, value in params.items():
                    content = content.replace(f"{{{key}}}", value)

                # 自动将纯文本 URL 转换为 Markdown 链接（LESSON 内部也启用自动链接）
                content = self._auto_link_urls(content)

                # 将内容中的 markdown 转换为 HTML
                content_html = md_lib.markdown(
                    content,
                    extensions=["extra", "tables", "fenced_code", "toc", "sane_lists"],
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

    def _build_output_block_html(self, filepath: str, title: str = "") -> str:
        """构建输出文件内容的可折叠 HTML 块（公共方法，供多处复用）。

        相对路径基于 _project_path 解析。文件不存在时显示提示文本。
        如果文件包含 Markdown 表格，自动转换为 Excel 格式并提供下载按钮。
        """
        import os

        filename = os.path.basename(filepath)
        # 解析路径（相对路径基于项目根目录）
        abs_path = filepath
        if self._project_path and not os.path.isabs(filepath):
            abs_path = os.path.join(self._project_path, filepath)
        content = ""
        has_tables = False
        if os.path.exists(abs_path):
            try:
                with open(abs_path, "r", encoding="utf-8") as f:
                    content = f.read()
                filepath = abs_path
                has_tables = self._has_tables(content)
            except Exception as e:
                content = f"[读取文件失败: {e}]"
        else:
            content = "[文件尚未生成或路径不存在]"

        title_text = title if title else f"📄 {filename}"
        safe_filepath = _html.escape(filepath, quote=True)
        safe_title = _html.escape(title_text, quote=True)

        # 有表格就显示按钮，点击时才生成 Excel
        excel_button = ""
        if has_tables:
            js_path = filepath.replace("\\", "/")
            safe_js_path = js_path.replace("'", "\\'")
            onclick_js = (
                "if(typeof bridge!=='undefined'&&bridge){"
                "bridge.onGenerateExcel('" + safe_js_path + "');"
                "}else{console.error('[JS] bridge not available');}"
            )
            excel_button = (
                '<div style="margin:8px 0;">'
                '<a href="javascript:void(0)" onclick="' + onclick_js + '" '
                'style="display:inline-block;background:#217346;color:white;padding:4px 12px;'
                'border-radius:4px;text-decoration:none;font-size:12px;cursor:pointer;">'
                '📊 打开 Excel</a></div>'
            )

        safe_content = _html.escape(content, quote=True)
        return (
            f'\n<div class="output-block">\n'
            f'<details>\n'
            f'<summary><span class="output-title">{safe_title}</span><span class="output-path">{safe_filepath}</span></summary>\n'
            f'<div class="output-content">{excel_button}<pre><code>{safe_content}</code></pre></div>\n'
            f'</details>\n'
            f'</div>\n'
        )

    def _has_tables(self, md_text: str) -> bool:
        """快速检测 Markdown 文本是否包含表格（有表头行且后跟分隔行）。"""
        import re
        lines = md_text.splitlines()
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("|") and not re.match(r"^\|[\s\-:|]+\|?$", stripped):
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if re.match(r"^\|[\s\-:|]+\|?$", next_line):
                        return True
        return False

    def _generate_excel_from_file(self, md_path: str) -> str:
        """读取 Markdown 文件，解析表格，生成带样式的 Excel，返回 xlsx 路径。"""
        import os, re
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError:
            return ""

        if not os.path.exists(md_path):
            return ""

        with open(md_path, "r", encoding="utf-8") as f:
            md_text = f.read()

        tables = []
        current_rows = []
        current_headers = None
        in_table = False

        for line in md_text.splitlines():
            stripped = line.strip()
            if stripped.startswith("|") and "|" in stripped[1:]:
                if re.match(r"^\|[\s\-:|]+\|?$", stripped):
                    in_table = True
                    continue
                cells = [cell.strip() for cell in stripped.strip("|").split("|")]
                if current_headers is None:
                    current_headers = cells
                else:
                    while len(cells) < len(current_headers):
                        cells.append("")
                    current_rows.append(cells)
                in_table = True
            else:
                if in_table and current_headers is not None:
                    tables.append({"headers": current_headers, "rows": current_rows})
                    current_headers = None
                    current_rows = []
                in_table = False

        if in_table and current_headers is not None:
            tables.append({"headers": current_headers, "rows": current_rows})

        if not tables:
            return ""

        base, _ = os.path.splitext(md_path)
        excel_path = base + ".xlsx"

        wb = Workbook()
        ws = wb.active
        ws.title = "表格1"

        header_font = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
        data_font = Font(name="微软雅黑", size=10)
        data_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin", color="999999"),
            right=Side(style="thin", color="999999"),
            top=Side(style="thin", color="999999"),
            bottom=Side(style="thin", color="999999"),
        )

        for idx, table in enumerate(tables):
            headers = table["headers"]
            rows = table["rows"]

            if idx == 0:
                sheet_ws = wb.active
            else:
                sheet_ws = wb.create_sheet(title=f"表格{idx + 1}")

            row_num = 1
            for col_idx, header in enumerate(headers, 1):
                cell = sheet_ws.cell(row=row_num, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border
            row_num += 1

            for r in rows:
                for col_idx, val in enumerate(r, 1):
                    cell = sheet_ws.cell(row=row_num, column=col_idx, value=val)
                    cell.font = data_font
                    cell.alignment = data_align
                    cell.border = thin_border
                row_num += 1

            for col_idx, header in enumerate(headers, 1):
                max_len = len(str(header))
                for r in rows:
                    val = str(r[col_idx - 1]) if col_idx - 1 < len(r) else ""
                    max_len = max(max_len, len(val))
                col_letter = get_column_letter(col_idx)
                sheet_ws.column_dimensions[col_letter].width = min(max_len * 2 + 4, 50)

        try:
            wb.save(excel_path)
        except PermissionError:
            import time
            base2, ext2 = os.path.splitext(excel_path)
            excel_path = f"{base2}_{int(time.time())}{ext2}"
            wb.save(excel_path)
        return excel_path

    def _expand_output_blocks(self, text: str) -> str:
        """
        解析 @OUTPUT 指令，渲染为可折叠块。
        格式: @OUTPUT <filepath>
        """
        import os

        def _replace_output(match):
            filepath = match.group(1).strip()
            # 如果路径是相对路径，基于项目根目录解析为绝对路径
            if self._project_path and not os.path.isabs(filepath):
                filepath = os.path.join(self._project_path, filepath)
            return self._build_output_block_html(filepath)

        return self._OUTPUT_RE.sub(_replace_output, text)

    def _expand_output_show(self, text: str) -> str:
        """
        解析 <!-- @OUTPUT_SHOW path --> 指令，手动显示输出文件内容。
        与 @OUTPUT 不同，这个指令会直接内联显示文件内容（可折叠）。

        用法示例：
        ```wsl
        git clone https://gitcode.com/xxx.git
        ```
        <!-- @OUTPUT_SHOW .workbuddy/results/20250101_1234_5678.md -->
        """
        def _replace_show(match):
            filepath = match.group(1).strip()
            import os
            filename = os.path.basename(filepath)
            return self._build_output_block_html(filepath, title=f"📄 输出: {filename}")

        return self._OUTPUT_SHOW_RE.sub(_replace_show, text)

    # 行内代码正则：匹配 `...` 或 ``...`` 包裹的内容
    _INLINE_CODE_RE = re.compile(r'`[^`]+`')
    # 引用块行正则：匹配以 > 开头的行（包括 > 后的空格）
    _BLOCKQUOTE_RE = re.compile(r'^>[ \t].*$', re.MULTILINE)

    def _auto_link_urls(self, text: str) -> str:
        """
        自动将纯文本中的 URL 转换为 Markdown 链接语法 [text](url)。

        只转换未被 Markdown 链接语法包裹的 URL，避免重复转换。
        支持的协议：http://, https://, ftp://, file://

        跳过以下区域中的 URL：
        - 代码块（``` 或 ~~~ 包裹的内容）
        - 行内代码（`...` 包裹的内容）
        - 引用块（> 开头的行）
        避免代码/配置中的 URL 被转成链接，导致显示异常或执行错误。
        """
        import html as _html

        def _replace_url(match):
            url = match.group(0)
            # 保留原始 URL 作为链接文本
            return f"[{url}]({url})"

        # 保护区域正则：匹配 fenced code block、inline code、blockquote 行
        # 按优先级排序：先匹配 fenced code block（跨行），再匹配其他
        _PROTECTED_RE = re.compile(
            r'(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`]+`|^>[ \t].*$)',
            re.MULTILINE
        )

        result_parts = []
        last_end = 0
        for m in _PROTECTED_RE.finditer(text):
            # 替换保护区域之前的普通文本
            result_parts.append(self._URL_RE.sub(_replace_url, text[last_end:m.start()]))
            # 保护区域原样保留
            result_parts.append(m.group(0))
            last_end = m.end()
        # 替换最后一段普通文本
        result_parts.append(self._URL_RE.sub(_replace_url, text[last_end:]))
        return "".join(result_parts)

    def _add_execute_buttons(self, html: str) -> str:
        """
        在 HTML 中查找代码块，为 wsl/powershell 代码块添加执行按钮。
        代码块默认可折叠，使用 JS 函数 onExecClicked(index, terminalType) 与 Python 通信。

        支持代码块内的 OUT: <path> 语句：声明执行结果文件路径，
        渲染时自动在该代码块下方显示文件内容（可折叠），并从代码中移除 OUT 行（不当作命令执行）。
        """
        def _replace_code_block(match):
            lang = match.group(1).lower()
            code = match.group(2)
            # 解码 HTML 实体：使用标准库 html.unescape
            code = _html.unescape(code)

            # 只处理 wsl 和 powershell 代码块
            if lang not in ("wsl", "powershell", "ps", "pwsh"):
                return match.group(0)

            # 解析并移除 OUT: 行（声明执行结果文件路径，不当作命令执行）
            out_paths = [m.strip() for m in self._OUT_LINE_RE.findall(code)]
            if out_paths:
                code = self._OUT_LINE_RE.sub('', code)
                # 清理移除后留下的多余空行（连续空行压成单个）
                code = re.sub(r'\n{3,}', '\n\n', code).strip()

            # 确定终端类型和显示标签
            if lang in ("powershell", "ps", "pwsh"):
                terminal_type = "powershell"
                display_lang = "powershell"
                btn_class = "exec-btn exec-btn-ps"
            else:
                terminal_type = "wsl"
                display_lang = "wsl"
                btn_class = "exec-btn exec-btn-wsl"

            # 对代码块内容替换环境变量（根据终端类型决定路径格式）
            code = self._expand_env_vars(code, terminal_type=terminal_type)

            # 存储代码块信息（code 已移除 OUT 行且替换环境变量后）
            index = len(self._code_blocks)
            self._code_blocks.append({
                "code": code,
                "lang": lang,
                "terminal": terminal_type,
            })

            # 构建带执行按钮的可折叠代码块
            # 使用解码后的 code 重新转义，确保 < > & " 等字符被正确转义
            # quote=True 转义引号，避免 highlight.js 安全警告
            escaped_code = _html.escape(code, quote=True)
            # 获取代码第一行作为摘要（使用解码后的 code），并转义防止破坏 HTML
            first_line = code.strip().split('\n')[0][:50] if code.strip() else ""
            if len(first_line) >= 50:
                first_line += "..."
            first_line = _html.escape(first_line, quote=True)
            wrapped_html = f"""
            <div class="collapsible-code-block">
                <details>
                    <summary>
                        <div class="exec-bar">
                            <button class="{btn_class}" onclick="event.stopPropagation(); onExecClicked({index}, '{terminal_type}')">▶ 执行</button>
                            <span class="exec-label">{display_lang} — {first_line}</span>
                        </div>
                    </summary>
                    <pre><code id="code-{index}" class="language-{lang}" contenteditable="plaintext-only" spellcheck="false">{escaped_code}</code></pre>
                </details>
            </div>
            """
            # 若有 OUT 声明，在代码块下方追加输出内容折叠块
            if out_paths:
                output_html = "".join(
                    self._build_output_block_html(p) for p in out_paths
                )
                wrapped_html = wrapped_html + output_html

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
