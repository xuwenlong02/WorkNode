"""Markdown 预览控件 - 基于 QWebEngineView 增强渲染，支持代码块执行按钮"""

import json
import os
import re
import html as _html
from textwrap import dedent
import markdown as md_lib
from dataclasses import dataclass
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import Qt, pyqtSignal, QObject, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel

from config.settings import load_settings
from core.task_list import (
    STATUS_DONE,
    STATUS_PENDING,
    TaskEntry,
    parse_task_sections,
    split_task_sections,
)


@dataclass
class TaskDisplayItem:
    """任务看板的展示条目（TaskQueue 快照 dict 的结构）"""
    id: str
    subject: str
    status: str = "pending"       # pending / running / done / failed
    status_label: str = "未开始"
    order: int = 0


class _JsBridge(QObject):
    """JavaScript 桥接对象，用于接收前端点击事件"""
    execute_requested = pyqtSignal(int, str)
    execute_with_code_requested = pyqtSignal(int, str, str)
    ask_user_answered = pyqtSignal(str, str)  # (question_id, answer_json)
    task_toggle_requested = pyqtSignal(str, str)  # (task_title, "pending"|"done")

    @pyqtSlot(int, str, str)
    def onExecuteClicked(self, index: int, terminal_type: str, code: str):
        """携带编辑后代码内容的执行请求"""
        self.execute_with_code_requested.emit(index, terminal_type, code)

    @pyqtSlot(str, str)
    def onAskAnswered(self, question_id: str, answer_json: str):
        """AskUserQuestion 用户作答回调"""
        self.ask_user_answered.emit(question_id, answer_json)

    @pyqtSlot(str, str)
    def onTaskToggle(self, title: str, status: str):
        """任务列表勾选状态切换回调"""
        self.task_toggle_requested.emit(title, status)


class MarkdownPreview(QWidget):
    """
    Markdown 预览控件，基于 QWebEngineView 增强渲染。
    支持代码块高亮、表格、TOC 等，同时为 wsl/powershell/gitbash 代码块添加执行按钮。
    """

    # 信号：请求执行命令 (command, terminal_type)
    execute_command = pyqtSignal(str, str)
    # 信号：请求保存（Ctrl+S）
    save_requested = pyqtSignal()
    # 信号：AskUserQuestion 用户已作答 (question_id, answer_json)
    ask_user_answered = pyqtSignal(str, str)
    # 信号：任务列表勾选切换 (task_title, "pending"|"done")
    task_toggle_requested = pyqtSignal(str, str)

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
        self._last_task_items: list[dict] = []  # 最近一次任务看板快照
        self._init_ui()

    def set_project_path(self, path: str) -> None:
        """设置项目根目录路径，用于解析 @OUTPUT 等相对路径"""
        self._project_path = path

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
        self._bridge.ask_user_answered.connect(self.ask_user_answered)
        self._bridge.task_toggle_requested.connect(self.task_toggle_requested)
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

        // ===== AskUserQuestion 选择记录 =====
        // askSelections[qid][qidx] = label | [label,...]
        var askSelections = {};

        function _blockId(el) {
            var block = el.closest('.ask-user-block');
            return block ? block.id.replace('ask-', '') : '';
        }
        function _qidx(el) {
            var qdiv = el.closest('.ask-user-question');
            return qdiv ? qdiv.getAttribute('data-qidx') : '';
        }

        // 单选：点击选项即记录并高亮
        function onAskSelect(btn) {
            var qid = _blockId(btn);
            var qidx = _qidx(btn);
            var label = btn.getAttribute('data-label');
            if (!askSelections[qid]) askSelections[qid] = {};
            askSelections[qid][qidx] = label;
            var qdiv = btn.closest('.ask-user-question');
            qdiv.querySelectorAll('.ask-option').forEach(function(b) {
                b.classList.remove('selected');
            });
            btn.classList.add('selected');
        }

        // 多选：勾选复选框
        function onAskCheck(cb) {
            var qid = _blockId(cb);
            var qidx = _qidx(cb);
            var label = cb.getAttribute('data-label');
            if (!askSelections[qid]) askSelections[qid] = {};
            if (!Array.isArray(askSelections[qid][qidx])) askSelections[qid][qidx] = [];
            var arr = askSelections[qid][qidx];
            if (cb.checked) {
                if (arr.indexOf(label) < 0) arr.push(label);
            } else {
                askSelections[qid][qidx] = arr.filter(function(l) { return l !== label; });
            }
        }

        // 提交：收集所有问题的选择 + 自定义文本，回传 Python
        function onAskSubmit(btn) {
            var block = btn.closest('.ask-user-block');
            if (!block || block.classList.contains('answered')) return;
            var qid = block.id.replace('ask-', '');
            var responses = [];
            block.querySelectorAll('.ask-user-question').forEach(function(qdiv) {
                var qidx = qdiv.getAttribute('data-qidx');
                var qtextEl = qdiv.querySelector('.ask-q-text');
                var qtext = qtextEl ? qtextEl.innerText : '';
                var ftEl = qdiv.querySelector('.ask-freetext');
                var ftVal = ftEl ? ftEl.value.trim() : '';
                var sel = (askSelections[qid] && askSelections[qid][qidx]) || [];
                var answers = ftVal ? [ftVal] : (Array.isArray(sel) ? sel : (sel ? [sel] : []));
                responses.push({ question: qtext, answers: answers });
            });
            block.classList.add('answered');
            if (bridge) {
                bridge.onAskAnswered(qid, JSON.stringify({ answered: true, responses: responses }));
            }
        }

        // 任务列表勾选切换：把状态回传 Python
        function onTaskToggle(cb) {
            if (!bridge) return;
            var item = cb.closest ? cb.closest('.task-item') : null;
            var title = cb.getAttribute('data-title') || '';
            var status = cb.checked ? 'done' : 'pending';
            if (title) bridge.onTaskToggle(title, status);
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
        .exec-btn-gitbash { background: #f1502f; }
        .exec-btn-gitbash:hover { background: #d43f24; }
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
        /* 任务看板样式（TaskQueue 驱动，流内原位更新） */
        .task-board {
            margin: 12px 0;
            border: 1px solid #b0c4de;
            border-radius: 8px;
            overflow: hidden;
            background: #f8fafd;
        }
        .task-board-header {
            background: #e3ecf7;
            padding: 8px 12px;
            font-size: 13px;
            font-weight: bold;
            color: #2c4a6e;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .task-board-count {
            margin-left: auto;
            font-weight: normal;
            font-size: 12px;
            color: #4a6a8e;
            background: #ffffff;
            border-radius: 10px;
            padding: 1px 10px;
        }
        .task-board-body { padding: 6px 12px; }
        .task-row {
            display: flex;
            align-items: baseline;
            gap: 8px;
            padding: 4px 0;
            font-size: 13px;
            border-bottom: 1px dashed #e4ecf4;
        }
        .task-row:last-child { border-bottom: none; }
        .task-row .task-icon { flex-shrink: 0; width: 20px; text-align: center; }
        .task-row .task-subject { flex: 1; color: #333; }
        .task-row .task-status-label { flex-shrink: 0; font-size: 11px; color: #888; }
        .task-row.task-status-running .task-subject { color: #b06a00; font-weight: 600; }
        .task-row.task-status-running .task-status-label { color: #f0ad4e; font-weight: bold; }
        .task-row.task-status-done .task-subject { color: #777; text-decoration: line-through; }
        .task-row.task-status-done .task-status-label { color: #5cb85c; }
        .task-row.task-status-failed .task-subject { color: #a94442; }
        .task-row.task-status-failed .task-status-label { color: #d9534f; }
        /* 任务列表样式（schedule.md 内 #### 任务列表 章节渲染，交互式勾选） */
        .task-list-block {
            margin: 12px 0;
            border: 1px solid #b0c4de;
            border-radius: 8px;
            overflow: hidden;
            background: #f8fafd;
        }
        .task-list-header {
            background: #e3ecf7;
            padding: 8px 12px;
            font-size: 13px;
            font-weight: bold;
            color: #2c4a6e;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .task-list-count {
            margin-left: auto;
            font-weight: normal;
            font-size: 12px;
            color: #4a6a8e;
            background: #ffffff;
            border-radius: 10px;
            padding: 1px 10px;
        }
        .task-list-body { padding: 8px 12px; }
        .task-item { padding: 6px 0; border-bottom: 1px dashed #e4ecf4; }
        .task-item:last-child { border-bottom: none; }
        .task-item-head {
            display: flex;
            align-items: center;
            gap: 8px;
            cursor: pointer;
            font-size: 13px;
            user-select: none;
        }
        .task-toggle { width: 15px; height: 15px; cursor: pointer; flex-shrink: 0; accent-color: #28a745; }
        .task-item-title { flex: 1; color: #333; }
        .task-item-status {
            flex-shrink: 0;
            font-size: 11px;
            padding: 1px 8px;
            border-radius: 8px;
        }
        .task-item.task-status-pending .task-item-status { color: #b06a00; background: #fdf0d5; }
        .task-item.task-status-done .task-item-title { color: #777; text-decoration: line-through; }
        .task-item.task-status-done .task-item-status { color: #5cb85c; background: #e6f5e6; }
        .task-item-body { margin-top: 6px; font-size: 13px; }
        .task-item-body summary {
            cursor: pointer;
            color: #4a6a8e;
            font-size: 12px;
            user-select: none;
        }
        /* AskUserQuestion 提问卡片样式 */
        .ask-user-block {
            margin: 12px 0;
            border: 1px solid #f0c419;
            border-radius: 8px;
            overflow: hidden;
            background: #fffdf5;
        }
        .ask-user-title {
            background: #fff3cd;
            padding: 8px 12px;
            font-size: 13px;
            font-weight: bold;
            color: #856404;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        .ask-user-question {
            padding: 8px 12px;
            border-top: 1px dashed #e0d080;
        }
        .ask-user-question:first-of-type { border-top: none; }
        .ask-q-header {
            font-size: 11px;
            font-weight: bold;
            color: #6c757d;
            text-transform: uppercase;
            margin-bottom: 2px;
        }
        .ask-q-text {
            font-size: 14px;
            color: #333;
            margin-bottom: 8px;
            font-weight: 500;
        }
        .ask-options {
            display: flex;
            flex-direction: column;
            gap: 6px;
            margin-bottom: 6px;
        }
        .ask-option {
            display: block;
            text-align: left;
            background: #ffffff;
            border: 1px solid #d0d0d0;
            border-radius: 4px;
            padding: 6px 10px;
            font-size: 13px;
            cursor: pointer;
            color: #333;
            transition: border-color 0.15s, background 0.15s;
        }
        .ask-option:hover { border-color: #2196f3; background: #f0f7ff; }
        .ask-option.selected {
            border-color: #2e7d32;
            background: #e8f5e9;
            color: #1b5e20;
            font-weight: 600;
        }
        .ask-option-multi {
            display: flex;
            align-items: flex-start;
            gap: 6px;
            background: #ffffff;
            border: 1px solid #d0d0d0;
            border-radius: 4px;
            padding: 6px 10px;
            font-size: 13px;
            cursor: pointer;
        }
        .ask-option-multi input { margin-top: 3px; }
        .ask-opt-label { font-weight: 500; color: #333; }
        .ask-opt-desc { display: block; font-size: 11px; color: #888; margin-top: 2px; }
        .ask-freetext {
            width: 100%;
            box-sizing: border-box;
            padding: 5px 8px;
            border: 1px dashed #c0c0c0;
            border-radius: 4px;
            font-size: 13px;
            margin-top: 4px;
        }
        .ask-submit {
            display: block;
            width: 100%;
            background: #28a745;
            color: white;
            border: none;
            border-radius: 4px;
            padding: 8px;
            font-size: 14px;
            font-weight: bold;
            cursor: pointer;
            margin: 8px 12px;
            width: calc(100% - 24px);
        }
        .ask-submit:hover { background: #218838; }
        .ask-user-block.answered .ask-submit {
            background: #999;
            cursor: not-allowed;
        }
        .ask-user-block.answered .ask-option,
        .ask-user-block.answered .ask-option-multi,
        .ask-user-block.answered .ask-freetext {
            opacity: 0.7;
            pointer-events: none;
        }
        .ask-answered-note {
            padding: 6px 12px;
            font-size: 12px;
            color: #2e7d32;
            background: #e8f5e9;
            border-top: 1px solid #c8e6c9;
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
        self._action_placeholders.clear()
        self._last_task_items = []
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

    def append_action_diff(self, action_id: str, diff_text: str) -> None:
        """追加文件修改差异块（默认展开，彩色渲染）。

        diff_text 为 unified diff 文本：`@@` 行蓝色加粗、`+` 行绿色、`-` 行红色，
        其余为灰色上下文行。summary 复用调用占位符（如 "Edit: E:/path/file.dart"）。

        Args:
            action_id: 操作唯一标识
            diff_text: 差异文本（unified diff）
        """
        cached_summary = self._action_placeholders.get(action_id, "文件修改")
        rows = []
        for line in diff_text.split("\n"):
            esc = _html.escape(line, quote=True)
            if line.startswith("@@"):
                rows.append(f'<span style="color:#0550ae;font-weight:bold">{esc}</span>')
            elif line.startswith("+"):
                rows.append(f'<span style="color:#1a7f37;background:#ecfdf3">{esc}</span>')
            elif line.startswith("-"):
                rows.append(f'<span style="color:#cf222e;background:#ffefef">{esc}</span>')
            else:
                rows.append(f'<span style="color:#57606a">{esc}</span>')
        body = "\n".join(rows)
        html_block = (
            f'<div class="action-result-block">\n'
            f'<details open>\n'
            f'<summary>📝 {cached_summary}</summary>\n'
            f'<pre style="white-space:pre-wrap;font-family:Consolas,Monaco,monospace;'
            f'font-size:12px;line-height:1.4;margin:4px 0;"><code>{body}</code></pre>\n'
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

    def append_ask_user(self, question_id: str, payload: dict) -> None:
        """渲染 AskUserQuestion 提问卡片。

        Args:
            question_id: 问题唯一标识（与回传答案配对）
            payload: ``{"questions": [...]}``，每个 question 含 question/header/options/multiSelect
        """
        questions = payload.get("questions") if isinstance(payload, dict) else None
        if not isinstance(questions, list) or not questions:
            # 没有结构化选项时，退化为纯文本提示
            self.append_markdown("\n> ❓ AI 有问题需要您确认，但未提供可选选项。\n")
            return
        html = self._build_ask_user_html(question_id, questions)
        self._append_html(html)

    def _build_ask_user_html(self, question_id: str, questions: list) -> str:
        """构建提问卡片的 HTML（含选项按钮/复选框 + 自定义文本 + 提交按钮）。"""
        parts = [f'<div class="ask-user-block" id="ask-{_html.escape(question_id, quote=True)}">']
        parts.append('<div class="ask-user-title">❓ AI 需要您的确认，请选择后点击「提交回答」继续</div>')

        for qidx, q in enumerate(questions):
            if not isinstance(q, dict):
                continue
            qtext = _html.escape(str(q.get("question", "")))
            header = str(q.get("header", "")).strip()
            multi = bool(q.get("multiSelect", False))
            options = q.get("options") or []

            parts.append(f'<div class="ask-user-question" data-qidx="{qidx}">')
            if header:
                parts.append(f'<div class="ask-q-header">{_html.escape(header)}</div>')
            parts.append(f'<div class="ask-q-text">{qtext}</div>')

            parts.append('<div class="ask-options">')
            for opt in options:
                if not isinstance(opt, dict):
                    continue
                label_raw = str(opt.get("label", "")).strip()
                if not label_raw:
                    continue
                label_attr = _html.escape(label_raw, quote=True)
                desc = str(opt.get("description", "")).strip()
                if multi:
                    desc_html = (
                        f'<span class="ask-opt-desc">{_html.escape(desc)}</span>' if desc else ""
                    )
                    parts.append(
                        '<label class="ask-option-multi">'
                        f'<input type="checkbox" data-label="{label_attr}" onchange="onAskCheck(this)">'
                        f'<span><span class="ask-opt-label">{_html.escape(label_raw)}</span>'
                        f'{desc_html}</span>'
                        '</label>'
                    )
                else:
                    desc_html = (
                        f'<br><span class="ask-opt-desc">{_html.escape(desc)}</span>' if desc else ""
                    )
                    parts.append(
                        f'<button class="ask-option" data-label="{label_attr}" '
                        f'onclick="onAskSelect(this)">{_html.escape(label_raw)}{desc_html}</button>'
                    )
            parts.append('</div>')

            # 自定义文本输入（任意选项之外的手写回答）
            parts.append(
                f'<input type="text" class="ask-freetext" data-qidx="{qidx}" '
                f'placeholder="或其他自定义回答（可选，填写后优先采用）">'
            )
            parts.append('</div>')

        parts.append('<button class="ask-submit" onclick="onAskSubmit(this)">提交回答</button>')
        parts.append('</div>')
        return "".join(parts)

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
    # 任务看板 UI 方法（TaskQueue 快照驱动）
    # ------------------------------------------------------------------
    def update_task_list(self, items: list[dict]) -> None:
        """渲染/更新完整任务看板。

        看板不存在时在内容流末尾创建（#task-board）；已存在时原位重渲染
        看板主体，不追加新块，保证始终展示整个任务列表的全量状态。

        Args:
            items: TaskQueue 快照，每项含 id/subject/status/status_label/order
        """
        self._last_task_items = items
        if not items:
            return
        body_html, count_text = self._build_task_board_html(items)
        board_html = (
            f'<div class="task-board" id="task-board">'
            f'<div class="task-board-header">📋 任务列表'
            f'<span class="task-board-count">{_html.escape(count_text)}</span></div>'
            f'<div class="task-board-body">{body_html}</div>'
            f'</div>'
        )
        body_json = json.dumps(body_html)
        count_json = json.dumps(count_text)
        board_json = json.dumps(board_html)
        js = f"""
        (function() {{
            var board = document.getElementById('task-board');
            if (board) {{
                board.querySelector('.task-board-body').innerHTML = {body_json};
                board.querySelector('.task-board-count').textContent = {count_json};
                return;
            }}
            var container = document.getElementById('content-container');
            if (!container) return;
            var temp = document.createElement('div');
            temp.innerHTML = {board_json};
            while (temp.firstChild) container.appendChild(temp.firstChild);
            // 只有用户在底部时才滚动到底部；翻到前面时不打扰
            var scrollTop = window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop;
            var scrollHeight = document.body.scrollHeight || document.documentElement.scrollHeight;
            if ((scrollTop + window.innerHeight) >= (scrollHeight - 100)) {{
                window.scrollTo(0, document.body.scrollHeight);
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def _build_task_board_html(self, items: list[dict]) -> tuple[str, str]:
        """构建看板主体 HTML 与统计文本。"""
        status_emoji = {
            "pending": "⬜",
            "running": "🟡",
            "done": "✅",
            "failed": "❌",
        }
        ordered = sorted(items, key=lambda x: x.get("order", 0))
        rows = []
        for item in ordered:
            status = item.get("status", "pending")
            emoji = status_emoji.get(status, "⬜")
            subject = _html.escape(str(item.get("subject") or item.get("id", "")))
            label = _html.escape(str(item.get("status_label") or status))
            rows.append(
                f'<div class="task-row task-status-{_html.escape(status)}">'
                f'<span class="task-icon">{emoji}</span>'
                f'<span class="task-subject">{subject}</span>'
                f'<span class="task-status-label">{label}</span>'
                f'</div>'
            )
        done = sum(1 for i in ordered if i.get("status") == "done")
        failed = sum(1 for i in ordered if i.get("status") == "failed")
        total = len(ordered)
        parts = [f"{done}/{total} 已完成"]
        if failed:
            parts.append(f"{failed} 失败")
        count_text = " · ".join(parts)
        return "".join(rows), count_text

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
            // 记录追加前用户是否位于底部（离底部 ≤100px）。
            // 用户翻到前面查看旧内容时（离底部较远），追加后不强制滚动到末尾，以用户为准。
            var scrollTop = window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop;
            var scrollHeight = document.body.scrollHeight || document.documentElement.scrollHeight;
            var nearBottom = (scrollTop + window.innerHeight) >= (scrollHeight - 100);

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
            // 只有用户在底部时才滚动到底部（跟随输出）；否则保持当前位置不动
            if (nearBottom) {{
                window.scrollTo(0, document.body.scrollHeight);
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def _on_execute_clicked(self, index: int, terminal_type: str, code: str) -> None:
        """处理 JS 传来的代码块执行请求，使用编辑后的代码（若有）"""
        if 0 <= index < len(self._code_blocks):
            # 优先使用 JS 传回的编辑后内容；为空则回退到缓存
            cmd = code if code else self._code_blocks[index]["code"]
            self.execute_command.emit(cmd, terminal_type)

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

    # 代码块保护占位符（用于预处理阶段隔离代码块内容）
    _CODE_BLOCK_PLACEHOLDER_RE = re.compile(r'CODE_BLOCK_\d+')

    def _protect_code_blocks(self, text: str) -> tuple[str, dict[str, str]]:
        """保护 fenced code blocks 和 inline code，返回 (处理后的文本, 占位符映射)。

        在预处理阶段将代码块内容替换为占位符，避免 # 标题等 Markdown 语法
        在代码块内被误解析为文档结构的一部分。
        """
        placeholders: dict[str, str] = {}

        def _replace_codeblock(match):
            placeholder = f"CODE_BLOCK_{len(placeholders)}"
            placeholders[placeholder] = match.group(0)
            return placeholder

        # 匹配 fenced code blocks (```...``` 或 ~~~...~~~)
        text = re.sub(r'```[\s\S]*?```', _replace_codeblock, text)
        text = re.sub(r'~~~[\s\S]*?~~~', _replace_codeblock, text)
        # 匹配 inline code (`...`)
        text = re.sub(r'`[^`]+`', _replace_codeblock, text)

        return text, placeholders

    def _restore_code_blocks(self, text: str, placeholders: dict[str, str]) -> str:
        """将占位符替换回原始的代码块内容。"""
        for placeholder, original in placeholders.items():
            text = text.replace(placeholder, original, 1)
        return text

    def _markdown_to_html(self, text: str) -> str:
        """Markdown 转 HTML，处理 @LESSON 指令并添加执行按钮"""
        # 0. 保护代码块：将 fenced code blocks 和 inline code 替换为占位符，
        #    避免预处理步骤误改代码块内的内容（先于任务章节剥离，避免代码块内
        #    出现 `#### 任务列表` 之类的行被误识别为任务章节）
        text, code_placeholders = self._protect_code_blocks(text)

        # 1. 处理任务列表章节：剥离为 token，单独渲染为交互式任务列表 HTML。
        #    此时正文中的代码已是 CODE_BLOCK_N 占位符，渲染任务正文时用同一份
        #    占位符映射恢复，保证代码块内容不被丢弃
        text, task_tokens = self._process_task_sections(text, code_placeholders)

        # 2. 自动将纯文本中的 URL 转换为 Markdown 链接语法（必须在 @LESSON 展开前执行，
        #    避免 LESSON 内容生成 HTML 后再次匹配到 <a> 标签内的 URL）
        text = self._auto_link_urls(text)

        # 3. 处理 @LESSON 指令：加载外部 .md 文件并替换变量
        text = self._expand_lessons(text)

        # 4. 处理 @OUTPUT 指令：渲染为可折叠块
        text = self._expand_output_blocks(text)

        # 5. 处理 <!-- @OUTPUT_SHOW path --> 指令：手动显示输出文件
        text = self._expand_output_show(text)

        # 6. 处理操作调用和结果标记（[ACTION_USE:id] 和 [ACTION_RESULT:id]）
        text = self._expand_action_markers(text)

        # 7. 处理 IN/OUT 折叠块
        text = self._expand_inout_blocks(text)

        # 8. 恢复代码块占位符（任务正文占位符已随章节剥离并恢复，这里只恢复剩余的主文本占位符）
        text = self._restore_code_blocks(text, code_placeholders)

        # 9. 使用 markdown 库转换基础 HTML
        html = md_lib.markdown(text, extensions=["extra", "tables", "fenced_code", "toc", "sane_lists"])

        # 10. 还原任务列表 HTML（token 可能被 md_lib 包进 <p> 标签）
        for token, task_html in task_tokens:
            html = html.replace(f"<p>{token}</p>", task_html)
            html = html.replace(token, task_html)

        # 11. 处理代码块：为 wsl 和 powershell 代码块添加执行按钮（可折叠）。
        #     此时任务正文 HTML 已合并进全文，统一处理保证按钮索引按页面出现顺序分配
        html = self._add_execute_buttons(html)

        return html

    def _process_task_sections(
        self,
        text: str,
        code_placeholders: dict[str, str],
    ) -> tuple[str, list[tuple[str, str]]]:
        """剥离所有任务列表章节，渲染为交互式任务列表 HTML token。

        章节判定与 core.task_list.split_task_sections 一致：任何 `####`（4 级）
        标题、内容中带 `- [ ]` / `- [✓]` 勾选列表项的即视为任务列表（标题文字不限）。

        返回 (tokenized_text, [(token, task_html), ...])。token 为 HTML 注释
        `<!-- TASK_LIST_N -->`，md_lib 转换后由调用方替换回 task_html。

        code_placeholders 是调用方（_markdown_to_html）对全文做代码块保护后的
        占位符映射，任务正文中引用的占位符需要它来恢复代码内容。
        """
        lines = text.splitlines(keepends=True)
        out: list[str] = []
        tokens: list[tuple[str, str]] = []
        idx = 0
        cursor = 0
        for start, end in split_task_sections(text):
            # 章节之前的普通内容原样保留
            out.extend(lines[cursor:start])
            section_raw = "".join(lines[start:end])
            # 章节标题（`#### xxx` 行的实际文字，如 `任务清单`/`PF review问题:`），
            # 作为渲染头部标题原样显示，而非固定「任务列表」
            heading_text = lines[start].strip().lstrip("#").strip()
            tasks = parse_task_sections(section_raw)
            if not tasks:
                # 有勾选行但无有效任务（如空标题），保留原文，不 token 化
                out.append("".join(lines[start:end]))
            else:
                token = f"<!-- TASK_LIST_{idx} -->"
                tokens.append((token, self._build_task_list_html(tasks, code_placeholders, heading_text)))
                idx += 1
                out.append(token + "\n")
            cursor = end
        # 最后一个章节之后的剩余内容
        out.extend(lines[cursor:])
        return "".join(out), tokens

    def _build_task_list_html(
        self,
        tasks: list[TaskEntry],
        code_placeholders: dict[str, str],
        heading_text: str = "",
    ) -> str:
        """把任务列表渲染为交互式 HTML（checkbox + 标题 + 状态徽标 + 可折叠正文）。

        头部标题用章节的实际 `####` 标题文字（如 `任务清单`/`PF review问题:`），
        而不是固定「任务列表」；无标题时回退到「📋 任务列表」。
        已完成任务打勾（✓）并默认折叠正文，未完成默认展开。
        """
        if not tasks:
            return ""
        pending = [t for t in tasks if t.status != STATUS_DONE]
        done = [t for t in tasks if t.status == STATUS_DONE]
        count = f"{len(pending)} 未完成 · {len(done)} 已完成"
        header = heading_text or "📋 任务列表"

        rows: list[str] = []
        for t in tasks:
            is_done = t.status == STATUS_DONE
            checked = " checked" if is_done else ""
            open_attr = "" if is_done else " open"
            badge = "✓ 已完成" if is_done else "未完成"
            title = _html.escape(t.title, quote=True)
            body_html = self._render_task_body(t.body, code_placeholders) if t.body else ""
            rows.append(
                f'<div class="task-item task-status-{t.status}">'
                f'<label class="task-item-head">'
                f'<input type="checkbox" class="task-toggle"{checked} '
                f'data-title="{title}" onchange="onTaskToggle(this)">'
                f'<span class="task-item-title">{title}</span>'
                f'<span class="task-item-status">{badge}</span>'
                f"</label>"
                f'<details class="task-item-body"{open_attr}>'
                f"<summary>正文</summary>"
                f"{body_html}"
                f"</details>"
                f"</div>"
            )
        body = "".join(rows)
        return (
            '<div class="task-list-block">'
            f'<div class="task-list-header">{_html.escape(header)}'
            f'<span class="task-list-count">{_html.escape(count)}</span>'
            "</div>"
            f'<div class="task-list-body">{body}</div>'
            "</div>"
        )

    def _render_task_body(self, body: str, code_placeholders: dict[str, str]) -> str:
        """独立渲染任务正文为 HTML（支持表格、代码块等全部 markdown）。

        正文中的代码块在 _markdown_to_html 阶段已被替换为 CODE_BLOCK_N 占位符，
        这里先做 auto_link，再恢复占位符，最后 md 转换。执行按钮不在此处添加，
        由 _markdown_to_html 末段对合并后的全文统一添加，保证按钮索引按页面顺序。

        正文在源文件里是列表项下的缩进内容，恢复代码块后先 dedent 去掉公共缩进，
        使其作为独立 markdown 文档正常渲染（表格、围栏代码等需在行首）。
        """
        body = self._auto_link_urls(body)
        body = self._restore_code_blocks(body, code_placeholders)
        body = dedent(body)
        return md_lib.markdown(
            body,
            extensions=["extra", "tables", "fenced_code", "toc", "sane_lists"],
        )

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

                # 替换变量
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
        内容直接放入 <pre><code>，不做 HTML 实体编码（原样显示）。

        Args:
            filepath: 文件路径（相对或绝对）
            title: 自定义标题文本，为空则用 "📄 文件名"
        """
        import os

        filename = os.path.basename(filepath)
        # 解析路径（相对路径基于项目根目录）
        abs_path = filepath
        if self._project_path and not os.path.isabs(filepath):
            abs_path = os.path.join(self._project_path, filepath)
        content = ""
        if os.path.exists(abs_path):
            try:
                with open(abs_path, "r", encoding="utf-8") as f:
                    content = f.read()
                filepath = abs_path  # 使用绝对路径显示
            except Exception as e:
                content = f"[读取文件失败: {e}]"
        else:
            content = "[文件尚未生成或路径不存在]"

        title_text = title if title else f"📄 {filename}"
        # 对 HTML 中的特殊字符进行转义，防止中文路径破坏 HTML 结构
        safe_filepath = _html.escape(filepath, quote=True)
        safe_title = _html.escape(title_text, quote=True)
        return (
            f'\n<div class="output-block">\n'
            f'<details>\n'
            f'<summary><span class="output-title">{safe_title}</span><span class="output-path">{safe_filepath}</span></summary>\n'
            f'<div class="output-content"><pre><code>{content}</code></pre></div>\n'
            f'</details>\n'
            f'</div>\n'
        )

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
        在 HTML 中查找代码块，为 wsl/powershell/gitbash 代码块添加执行按钮。
        代码块默认可折叠，使用 JS 函数 onExecClicked(index, terminalType) 与 Python 通信。

        支持代码块内的 OUT: <path> 语句：声明执行结果文件路径，
        渲染时自动在该代码块下方显示文件内容（可折叠），并从代码中移除 OUT 行（不当作命令执行）。
        """
        def _replace_code_block(match):
            lang = match.group(1).lower()
            code = match.group(2)
            # 解码 HTML 实体：使用标准库 html.unescape
            code = _html.unescape(code)

            # 只处理 wsl、powershell、gitbash 代码块
            if lang not in ("wsl", "powershell", "ps", "pwsh", "gitbash", "git_bash", "bash"):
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
            elif lang in ("gitbash", "git_bash", "bash"):
                terminal_type = "gitbash"
                display_lang = "git bash"
                btn_class = "exec-btn exec-btn-gitbash"
            else:
                terminal_type = "wsl"
                display_lang = "wsl"
                btn_class = "exec-btn exec-btn-wsl"

            # 存储代码块信息（code 已移除 OUT 行）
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
