# -*- coding: utf-8 -*-
"""添加插件引导对话框 — 按插件类型生成表单，引导用户填内容而不是裸插模板。

用户原话：「添加插件不能只是插入插件模板，而是弹出一个对话框，引导用户填入
插件的内容。因为有些插件让用户手动输文本还是很麻烦」。

链路：右键「添加插件 ▸ <名称>」（名称下显示简短功能说明）→ 弹本对话框
（左侧插件清单与 ``core.md_plugins.templates.TEMPLATES`` 同源，右侧按插件类型
给出引导字段：命令 / 任务清单 / 节点连线 / 文件路径 …）→ 底部实时预览将插入
的围栏原文 → 确定后把生成的 ``(fence, anchor)`` 交给
``ScheduleEditor.insert_plugin_template``（插入语义与旧路径完全一致）。

约定：
- **控件不能太小、按钮高度 ≥ 30**（用户明确要求）：单行输入最小高 36、多行框
  最小高 110、对话框 760×680 起。
- **标签独占一行、输入框在下一行占满全宽**（用户原话「标签文字没必要占左侧，
  直接独自一行，下面是输入内容。否则不仅导致输入框无法对齐，还主次不分」）——
  故不用 QFormLayout（左标签右输入会把输入框挤成半截、彼此参差）。
- 字号/行高跟随应用默认（不再给输入框硬编码 13px 小字，用户抱怨「太窄了字
  显示不下」），代码类内容只保留等宽字体族、字号不动。
- 底部预览 = **源码 / 渲染双模式**（用户原话「改成 markdown_preview，可以切换
  源码和渲染」）：源码页是只读 QPlainTextEdit（默认，构造零 WebEngine），
  渲染页是真正的 ``MarkdownPreview``，经 ``preview_factory`` 注入点创建且
  **惰性**——首次切到渲染页才建（离屏测试给 Fake 工厂即可，对齐
  AIOutputTabs / EditorPanel 的既有先例）。
- 表单字段定义（``PLUGIN_FORMS``）与围栏生成（``build_fence``）都是本文件的
  纯数据/纯函数，可离屏单测；未配表单的插件回落「直接编辑模板原文」的
  多行框（未来新增插件没配表单也有对话框，不至于退回裸插）。
- **web 插件带「🧪 测试请求」**（用户原话「我配好了参数之后，我需要测试一下通不通啊，
  需要调试啊」）：按当前表单参数真发一次，结果占预览区的第三页（源码 / 渲染 / 测试
  结果）；面板本身在 ``ui/components/web_request_tester.py``，这里只做接线。
- **web 的「协议」下拉跟地址走**：表单默认 http，而插件要求协议与地址里的写法一致——
  地址填 ``https://…`` 时下拉自动改成 https（``_sync_web_protocol``），否则插入和测试
  都被判「参数有误」；地址不带协议（``IP:端口/路径``）才用下拉选的。
"""

from __future__ import annotations

from ui.i18n import tr
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import uuid4

from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QTextDocument, QPalette, QShortcut, QKeySequence
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.line_items_editor import LineItemsEditor
from .workflow_reference_picker import ITEMS_HINT, WorkflowReferencePicker
from ui.widgets.list_style import configure_navigation_list
from ui.widgets.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QLineEdit, QPlainTextEdit, QPushButton, QStackedWidget, QWidget, QScrollArea,
    QStyledItemDelegate, QStyle, QCheckBox, QMenu,
)

from core.md_plugins.params import format_fence_info
from core.md_plugins.templates import TEMPLATES, template_for
from core.md_plugins.web import address_scheme

if TYPE_CHECKING:
    from core.md_plugins.web import WebRequest
    from ui.components.web_request_tester import WebRequestTester

# 输入控件/按钮的最小高度（用户要求「控件不要太小，按钮高度至少30」）
_INPUT_MIN_H = 36
_MULTILINE_MIN_H = 110
_BTN_MIN_H = 32

# 预览区的三页：源码 / 渲染 / web 插件的测试结果
_SOURCE_PAGE, _RENDER_PAGE, _TEST_PAGE = 0, 1, 2


def _default_preview():
    """真渲染页的默认工厂（惰性 import：模块加载零 WebEngine 依赖）。"""
    from ui.widgets.markdown_preview import MarkdownPreview
    return MarkdownPreview()


def _default_tester(parent):
    """web 测试面板的默认工厂（惰性 import：其它插件不碰执行器，面板第一次点测试才建）。"""
    from ui.components.web_request_tester import WebRequestTester
    return WebRequestTester(parent)


def _field(values: dict[str, str], key: str) -> str:
    """表单字段值去首尾空白。"""
    return (values.get(key) or "").strip()


@dataclass(frozen=True)
class FormField:
    """一个引导字段（单行 QLineEdit / 多行 QPlainTextEdit）。"""

    key: str                      # values dict 里的键
    label: str                    # 表单左侧标签
    placeholder: str = ""         # 占位提示（示例值，不是预填值）
    multiline: bool = False       # True = 多行编辑框
    required: bool = True         # 空值时「插入」置灰
    default: str = ""             # 预填默认值（placeholder 之外的真值）
    choices: tuple[str, ...] = ()


# 每个插件的引导字段（键 = 模板规范名）。exec 家族（gitbash/wsl/powershell）
# 共用一套「命令多行框」；未列出的插件走「直接编辑模板原文」的兜底形态。
PLUGIN_FORMS: dict[str, list[FormField]] = {
    "loopref": [
        FormField("name", "工作流名称"),
        FormField("items", "本次处理列表", ITEMS_HINT, multiline=True, required=False),
        FormField("concurrency", "并发数（留空沿用模板）", required=False),
        FormField("container", "容器类型（留空沿用模板）", choices=('', 'queue', 'stack', 'list'), required=False),
        FormField("prompt", "本次补充目标（追加到模板提示词）", multiline=True, required=False),
        FormField("id", "本次调用标识（留空自动生成，同一循环的多次调用应不同）", required=False),
    ],
    "loop": [
        FormField("name", "循环名称", default="仓库巡检"),
        FormField("container", "容器类型", default="queue", choices=("queue", "stack", "list")),
        FormField("concurrency", "并发数（默认 1，最多为元素数量）", default="1"),
        FormField("items", "容器元素（每行一个仓库路径、名称或 URL）", "E:/repos/repo-a\nE:/repos/repo-b", multiline=True),
        FormField("prompt", "每项的目标 / 约束（支持 {{item}}、{{index}}、{{total}}）", multiline=True, default="分析 {{item}}，保持兼容，只修改必要文件。"),
        FormField("execution", "执行内容（散文任务、tasklist、流程引用或其他可执行插件）", multiline=True),
    ],
    "gitbash": [
        FormField("command", "要执行的命令", "npm run build", multiline=True),
        FormField("tag", "常用命令标签（可选，显示在 lesson 标题栏）", "编译", required=False),
        FormField("output", "输出文件路径（可选，命令跑完折叠展示）",
                  ".worknode/output/build.log", required=False),
    ],
    "wsl": [
        FormField("command", "要执行的命令", "ls -la", multiline=True),
        FormField("tag", "常用命令标签（可选，显示在 lesson 标题栏）", "查看目录", required=False),
        FormField("output", "输出文件路径（可选，命令跑完折叠展示）",
                  ".worknode/output/build.log", required=False),
    ],
    "powershell": [
        FormField("command", "要执行的命令", "Get-ChildItem", multiline=True),
        FormField("tag", "常用命令标签（可选，显示在 lesson 标题栏）", "查看目录", required=False),
        FormField("output", "输出文件路径（可选，命令跑完折叠展示）",
                  ".worknode/output/build.log", required=False),
    ],
    "web": [
        FormField("protocol", "协议", default="http", choices=("http", "https")),
        FormField("method", "方法", default="GET",
                  choices=("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")),
        FormField("address", "地址（完整的 URL，或 IP:端口/路径）", "192.168.1.100:8080/api/status"),
        FormField("headers", "请求头（可选，每行一个「名称: 值」）",
                  "Content-Type: application/json", multiline=True, required=False),
        FormField("body", "请求体（可选，原样发送）", '{"device": "camera"}', multiline=True,
                  required=False),
        FormField("format", "响应格式（可选）", choices=("auto", "json", "csv", "text"),
                  required=False),
        FormField("select", "只显示哪一部分（可选，JSONPath，如 $.data）", "$.data", required=False),
        FormField("fields", "输出字段（可选，每行一个「标签: JSONPath」）",
                  "名称: $.list[*].name\n状态: $.list[*].status", multiline=True, required=False),
        FormField("layout", "输出版式（可选：输出字段取到的记录怎么排）", choices=("table", "list", "custom"),
                  required=False),
        FormField("template", "条目模板（可选，自定义版式用：每条记录照这几行输出，用 {{标签}} 引用输出字段）",
                  "- {{名称}}（{{状态}}）", multiline=True, required=False),
        FormField("cell_width", "表格单元最宽多少列（可选，汉字算 2；0 = 不截断）", "80", required=False),
        FormField("output", "响应体另存为（可选，项目内相对路径；内容多时留一份完整的）",
                  ".worknode/output/response.json", required=False),
        FormField("name", "显示名称（可选，写在块标题里）", required=False),
    ],
    "tasklist": [
        FormField("title", "列表标题", default="任务列表"),
        FormField(
            "tasks", "任务清单（逐项添加，每项支持多行正文）",
            "修复登录 Bug\n优化首页加载", multiline=True),
    ],
    "flowchart": [
        FormField("name", "流水线名（引用名，可含中文）", "适配补全流程"),
        FormField("direction", "图方向（可选：TD / LR / RL / BT）", "TD",
                  required=False),
        FormField(
            "nodes", "节点（每行一个：`节点名: 任务描述`）",
            "build: 构建项目\ntest: 跑测试", multiline=True),
        FormField(
            "edges", "依赖连线（每行一条：`A --> B`，可留空）",
            "build --> test", multiline=True, required=False),
    ],
    "flowref": [
        FormField("name", "工作流名称"),
        FormField("task", "归属任务标题（可选；跨任务引用同一流水线时区分状态）",
                  "引用该流水线的任务标题", required=False),
        FormField("prompt", "私有提示词（可选；执行时作为「本次目标」，只归这个引用）",
                  "本次要重点处理的内容…", multiline=True, required=False),
    ],
    "flow_status": [
        FormField("flow_name", "流水线名", "适配补全流程"),
        FormField("task_title", "归属任务标题（可选；不写 = 默认/唯一调用处）",
                  "引用该流水线的任务标题", required=False),
        FormField(
            "nodes", "节点清单（可留空；▶ 执行流程会按定义自动生成）",
            "build\ntest", multiline=True, required=False),
    ],
    "lesson": [
        FormField("lesson_name", "经验名（经验库里的同名文件夹）", "经验名"),
        FormField("param", "变量替换（可选，替换文件内 {{project}} 占位）",
                  required=False),
    ],
    "output": [
        FormField("path", "输出文件路径（相对项目根）",
                  ".worknode/output/report.md"),
    ],
    "output_show": [
        FormField("path", "输出文件路径（相对项目根）",
                  ".worknode/output/report.md"),
    ],
    "archify": [
        FormField("path", "archify 交互图 HTML 路径（相对项目根）",
                  ".worknode/diagrams/architecture.html"),
        FormField("title", "标题（可选，默认取文件名）", required=False),
    ],
    "inout": [
        FormField("title", "标题", default="输入输出"),
        FormField("inputs", "IN 输入内容", "输入内容", multiline=True),
        FormField("outputs", "OUT 输出内容", "输出内容", multiline=True),
    ],
    "action": [
        FormField("summary", "操作摘要（首行，可带 ✅/❌ 前缀）", "✅ 操作摘要"),
        FormField("detail", "操作详情（可选）", multiline=True, required=False),
    ],
}

# 节点行已自带状态括号（如 `[ ] build: x` / `[✓] build: x`）时的识别
_NODE_STATUS_PREFIX_RE = re.compile(r"^\[[^\]]*\]\s*")


def _lines(text: str) -> list[str]:
    """按行拆分、去首尾空白行；中间的空行剔除。"""
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


@dataclass(frozen=True)
class WebFormSpec:
    """「添加插件 ▸ web」表单值的解析结果：参数区 + 可发送的请求（写错了给原因）。"""
    params: dict
    request: WebRequest | None     # 参数有误时为 None
    error: str


def web_form_spec(values: dict[str, str]) -> WebFormSpec:
    """web 表单值 → 参数区 + 请求规格；参数写错时 ``request`` 为 None、``error`` 是原因。

    生成围栏、测试请求、预览里的「参数有误」提示共用这一份映射和校验。
    """
    from core.md_plugins.web import parse_web
    params = {"protocol": _field(values, "protocol") or None,
              "method": _field(values, "method") or None,
              "address": _field(values, "address")}
    if _field(values, "headers"):
        params["headers"] = _lines(_field(values, "headers"))
    if _field(values, "fields"):
        params["fields"] = _lines(_field(values, "fields"))
    # 输出版式：表格是默认值不写；逐条要自己选；填了条目模板就按自定义（解析端同样以模板为准）。
    # 模板行首的缩进要保留（Markdown 的续行靠缩进），所以不走会 strip 的 _lines
    layout, template = _field(values, "layout"), _field(values, "template")
    template = [line.rstrip() for line in template.splitlines() if line.strip()]
    if template:
        params["template"] = template
        if layout == "list":
            params["layout"] = "list"      # 两个互相矛盾：交给解析端报「逐条时不用再写 template」
    elif layout and layout != "table":
        params["layout"] = layout
    for key in ("format", "select", "cell_width", "output", "name"):
        if _field(values, key):
            params[key] = _field(values, key)
    try:
        return WebFormSpec(params, parse_web(_field(values, "body"), params), "")
    except ValueError as error:
        return WebFormSpec(params, None, str(error))


def build_fence(name: str, values: dict[str, str]) -> tuple[str, str]:
    """按用户填的字段值组装该插件的完整围栏文本（参数区一律新语法）。

    info string 的参数区统一经 ``core.md_plugins.params.format_fence_info`` 生成
    （唯一事实源）：值带引号/转义规则与解析端互逆，勿在这里手拼字符串。

    Returns:
        ``(fence, anchor)``；必填内容缺失时 ``("", "")``（调用方提示/不插入）。
        anchor 统一为空串——引导表单已让用户填完最终内容，无需插入后选占位符。
    """
    val = lambda k: _field(values, k)  # noqa: E731

    if name in ("gitbash", "wsl", "powershell"):
        command = "\n".join(_lines(val("command")))
        if not command:
            return "", ""
        info = format_fence_info(name, {"tag": val("tag") or None, "output": val("output") or None})
        return f"```{info}\n{command}\n```", ""

    if name == "web":
        spec = web_form_spec(values)
        if spec.request is None:
            return "", ""
        info = format_fence_info("web", spec.params)
        body = val("body")
        mark = "`" * max(3, max((len(run) + 1 for run in re.findall(r"`{3,}", body)), default=3))
        return f"{mark}{info}\n{body}\n{mark}" if body else f"{mark}{info}\n{mark}", ""

    if name == "loopref":
        from core.md_plugins.loop_reference import reference_args
        params = {k: val(k) for k in ('name', 'id', 'container', 'concurrency') if val(k)}
        if 'id' not in params:
            params['id'] = uuid4().hex[:12]
        if val('items'):
            params['items'] = _lines(val('items'))
        try:
            reference_args(params)
        except ValueError:
            return '', ''
        body = val('prompt').strip()
        mark = '`' * max(3, max((len(run) + 1 for run in re.findall(r'`{3,}', body)), default=3))
        return mark + format_fence_info('loopref', params) + '\n' + (body + '\n' if body else '') + mark, ''

    if name == "loop":
        from core.md_plugins.loop import parse_loop
        params = {k: val(k) for k in ("name", "container", "concurrency", "executor", "target") if val(k)}
        body = "## 容器\n" + "\n".join('- ' + line.removeprefix('- ') for line in _lines(val('items')))
        body += "\n## 提示词\n" + val('prompt') + "\n## 执行\n" + val('execution')
        try:
            parse_loop(body, params)
        except ValueError:
            return "", ""
        runs = re.findall(r'`+', body)
        mark = '`' * max(4, max((len(r) + 1 for r in runs), default=4))
        return f"{mark}{format_fence_info('loop', params)}\n{body}\n{mark}", ""

    if name == "tasklist":
        title = val("title") or "任务列表"
        supplied = values.get("tasks", [])
        tasks = [t.strip() for t in supplied if t.strip()] if isinstance(supplied, list) else _lines(supplied)
        if not tasks:
            return "", ""
        body = "\n".join(f"- [ ] {t}" for t in tasks)
        # 标题写 info string 参数区（新语法）：不占正文首行，避免跟首个任务冲突
        info = format_fence_info("tasklist", {"name": title})
        mark = '`' * max(3, max((len(m) + 1 for m in re.findall(r'`{3,}', body)), default=3))
        return f"{mark}{info}\n{body}\n{mark}", ""

    if name == "flowchart":
        fname = val("name")
        nodes = _lines(val("nodes"))
        if not fname or not nodes:
            return "", ""
        node_lines = []
        for ln in nodes:
            # 用户逐行填 `节点名: 描述`；已自带状态括号的行原样保留
            if _NODE_STATUS_PREFIX_RE.match(ln):
                node_lines.append(ln)
            else:
                node_lines.append(f"[ ] {ln}")
        edges = _lines(val("edges"))
        info = format_fence_info(
            "flowchart", {"name": fname, "direction": val("direction") or None}
        )
        parts = [f"```{info}", "graph TD", *node_lines, *edges, "```"]
        return "\n".join(parts), ""

    if name == "flowref":
        fname = val("name")
        if not fname:
            return "", ""
        info = format_fence_info("flowref", {"name": fname, "task": val("task") or None})
        # 围栏正文 = 私有提示词（执行时作为该调用处的「本次目标」，站点级私有）
        body = (val("prompt") or "").strip()
        return f"```{info}\n{body}\n```" if body else f"```{info}\n```", ""

    if name == "flow_status":
        fname = val("flow_name")
        if not fname:
            return "", ""
        nodes = _lines(val("nodes"))
        body = "".join(f"- [ ] {n}\n" for n in nodes)
        info = format_fence_info(
            "flow_status", {"name": fname, "task": val("task_title") or None}
        )
        return f"```{info}\n{body}```", ""

    if name == "lesson":
        lname = val("lesson_name")
        if not lname:
            return "", ""
        info = format_fence_info("lesson", {"name": lname, "param": val("param") or None})
        return f"```{info}\n```", ""

    if name in ("output", "output_show"):
        path = val("path")
        if not path:
            return "", ""
        info = format_fence_info(name, {"path": path})
        return f"```{info}\n```", ""

    if name == "archify":
        path = val("path")
        if not path:
            return "", ""
        info = format_fence_info("archify", {"path": path, "title": val("title") or None})
        return f"```{info}\n```", ""

    if name == "inout":
        title = val("title") or "输入输出"
        inputs, outputs = _lines(val("inputs")), _lines(val("outputs"))
        if not inputs and not outputs:
            return "", ""
        body = "\n".join(
            [title, "IN:", *inputs, "OUT:", *outputs])
        return f"```inout\n{body}\n```", ""

    if name == "action":
        summary = val("summary")
        if not summary:
            return "", ""
        detail = _lines(val("detail"))
        body = "\n".join([summary, *detail])
        return f"```action\n{body}\n```", ""

    return "", ""


class _TaskPreviewDelegate(QStyledItemDelegate):
    def _document(self, option, index):
        doc = QTextDocument()
        doc.setDefaultFont(option.font)
        doc.setMarkdown(index.data(Qt.ItemDataRole.UserRole) or '')
        doc.setTextWidth(max(100, option.rect.width() - 24))
        return doc

    def paint(self, painter, option, index):
        painter.save()
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.fillRect(option.rect, option.palette.highlight() if selected else option.palette.base())
        doc = self._document(option, index)
        from PyQt6.QtGui import QAbstractTextDocumentLayout
        context = QAbstractTextDocumentLayout.PaintContext()
        context.palette = option.palette
        if selected:
            context.palette.setColor(QPalette.ColorRole.Text, option.palette.highlightedText().color())
        painter.setClipRect(option.rect)
        painter.translate(option.rect.left() + 12, option.rect.top() + 8)
        doc.documentLayout().draw(painter, context)
        painter.restore()

    def sizeHint(self, option, index):
        return QSize(100, max(56, int(self._document(option, index).size().height()) + 16))


class TaskItemsEditor(QWidget):
    textChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self._tasks = []
        self._selected = -1
        self._new_text = ''
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(8)
        self.mode_label = QLabel(tr('新任务'))
        self.box.addWidget(self.mode_label)
        self.editor = QPlainTextEdit()
        self.editor.setFixedHeight(130)
        self.editor.setPlaceholderText(tr('首行填写标题，后续行填写说明；支持 Markdown'))
        shortcut = QShortcut(QKeySequence('Ctrl+Return'), self.editor)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(lambda: self.add_task())
        self.box.addWidget(self.editor)
        actions = QHBoxLayout()
        self.add_button = QPushButton(tr('增加任务'))
        set_primary(self.add_button)
        self.remove_button = QPushButton(tr('删除任务'))
        self.new_button = QPushButton(tr('新任务'))
        self.add_button.setToolTip(tr('加入下方列表并继续输入（Ctrl+Enter）'))
        for button in (self.add_button, self.remove_button, self.new_button):
            button.setFixedHeight(_BTN_MIN_H)
            actions.addWidget(button)
        actions.addStretch()
        self.box.addLayout(actions)
        self.count_label = QLabel(tr('还没有任务 · 在上方输入，按 Ctrl+Enter 添加'))
        self.box.addWidget(self.count_label)
        self.preview = QListWidget()
        self.preview.setItemDelegate(_TaskPreviewDelegate(self.preview))
        self.preview.setSpacing(6)
        self.preview.setMinimumHeight(160)
        self.preview.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.preview.setWordWrap(True)
        self.preview.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.preview.customContextMenuRequested.connect(self._item_menu)
        self.box.addWidget(self.preview)
        self.preview.currentRowChanged.connect(self._select)
        self.editor.textChanged.connect(self._input_changed)
        self.add_button.clicked.connect(lambda: self.add_task())
        self.remove_button.clicked.connect(self._remove)
        self.new_button.clicked.connect(self._new)
        self._input_changed()

    def _item_menu(self, pos):
        item = self.preview.itemAt(pos)
        if item is None:
            return
        self.preview.setCurrentItem(item)
        menu = QMenu(self)
        up = menu.addAction(tr('上移'))
        down = menu.addAction(tr('下移'))
        menu.addSeparator()
        delete = menu.addAction(tr('删除任务'))
        up.setEnabled(self._selected > 0)
        down.setEnabled(self._selected < len(self._tasks) - 1)
        chosen = menu.exec(self.preview.viewport().mapToGlobal(pos))
        if chosen is delete:
            self._remove()
        elif chosen in (up, down):
            index = self._selected
            target = index + (-1 if chosen is up else 1)
            tasks = self.tasks()
            tasks[index], tasks[target] = tasks[target], tasks[index]
            pending = self._new_text
            self.set_tasks(tasks)
            self._new_text = pending
            self.preview.setCurrentRow(target)

    def _input_changed(self):
        text = self.editor.toPlainText()
        self.add_button.setEnabled(bool(text.strip()))
        self.remove_button.setEnabled(self._selected >= 0)
        self.new_button.setVisible(self._selected >= 0)
        if self._selected >= 0 and text.strip():
            self._tasks[self._selected] = text
            self.preview.item(self._selected).setData(Qt.ItemDataRole.UserRole, text)
        elif self._selected < 0:
            self._new_text = text
        self.textChanged.emit()

    def _select(self, index):
        self._selected = index
        self.mode_label.setText(f'编辑任务 {index + 1} · 修改自动保存' if index >= 0 else tr('新任务'))
        self.add_button.setText(tr('完成修改') if index >= 0 else tr('增加任务'))
        self.editor.setPlainText(self._tasks[index] if index >= 0 else self._new_text)
        self._input_changed()

    def _new(self):
        self.preview.setCurrentRow(-1)
        self._select(-1)
        self.editor.setFocus()

    def add_task(self, text=None):
        supplied = text is not None
        text = self.editor.toPlainText() if text is None else text
        if not text.strip():
            return
        if supplied or self._selected < 0:
            self._tasks.append(text)
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, text)
            self.preview.addItem(item)
        else:
            self._tasks[self._selected] = text
        if self._selected < 0:
            self._new_text = ''
        self._new()
        self.preview.scrollToBottom()
        self.count_label.setText(f'任务预览 · {len(self._tasks)} 项 · 点击可修改')
        self.textChanged.emit()

    def _remove(self):
        index = self._selected
        if index < 0:
            return
        self.preview.blockSignals(True)
        self.preview.takeItem(index)
        del self._tasks[index]
        self.preview.blockSignals(False)
        self._new()
        self.count_label.setText(f'任务预览 · {len(self._tasks)} 项 · 点击可修改')
        self.textChanged.emit()

    def set_tasks(self, tasks):
        self.preview.blockSignals(True)
        self.preview.clear()
        self._tasks = []
        self._selected = -1
        self._new_text = ''
        self.preview.blockSignals(False)
        for text in tasks:
            self.add_task(text)
        self._new()

    def tasks(self):
        return list(self._tasks)


class PluginInsertDialog(QDialog):
    """「添加插件」引导式填写对话框（左选插件 → 右填字段 → 底部源码/渲染预览）。"""

    def __init__(self, parent=None, plugin_name: str = "", preview_factory=None, tester_factory=None,
                 *, definition_provider=None):
        super().__init__(parent)
        self._definition_provider = definition_provider or getattr(parent, 'definition_document', None)
        self._loopref_id = uuid4().hex[:12]  # One identity for preview and insertion.
        self.setWindowTitle(tr("添加插件"))
        self.resize(760, 680)
        self.setMinimumSize(620, 520)
        # 渲染页工厂（测试注入点：传 Fake 桩防 WebEngine；渲染页惰性创建）
        self._preview_factory = preview_factory or _default_preview
        self._render_page = None          # 惰性：首次切渲染页才经工厂创建
        # web 测试面板工厂（测试注入点：换成带假发送器的面板，离屏验证不联网）
        self._tester_factory = tester_factory or _default_tester
        self._tester: WebRequestTester | None = None   # 惰性：web 插件第一次点「测试请求」才建

        # 当前选中插件的表单值缓存（切插件再切回来，已填内容不丢）
        self._value_cache: dict[str, dict[str, str]] = {}
        # 当前表单是为哪个插件建的（currentRowChanged 在行已变之后才发，
        # 缓存键必须记「建表单时的插件名」而不是现在的选中行）
        self._form_plugin: str = ""
        # 表单是否已建过（构造里 setCurrentRow 会同步触发一次 _build_form，
        # 之后不可重复再建——旧控件 deleteLater 在无事件循环时仍挂在树上）
        self._form_built = False
        # 兜底形态=直接编辑模板原文时的多行框
        self._raw_edit: QPlainTextEdit | None = None
        self._result: tuple[str, str] = ("", "")
        self._direct_tasklist = plugin_name == 'tasklist'

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        body = QHBoxLayout()
        body.setSpacing(10)

        # 左：插件清单（与右键子菜单同一份 TEMPLATES）
        self.template_list = QListWidget()
        self.template_list.setMinimumWidth(170)
        self.template_list.setAccessibleName(tr('插件列表'))
        for tpl in TEMPLATES:
            item = QListWidgetItem(tpl.name)
            item.setToolTip(tpl.summary)
            self.template_list.addItem(item)
        configure_navigation_list(self.template_list)
        self.template_list.currentRowChanged.connect(self._on_template_picked)
        body.addWidget(self.template_list)

        # 右：插件说明 + 引导表单（按插件动态重建；标签独占一行、输入框占满全宽）
        right = self._right_layout = QVBoxLayout()
        right.setSpacing(8)
        self.summary_label = QLabel("")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet("color: #666;")
        right.addWidget(self.summary_label)

        self.form_host = QWidget()
        self._form_box = QVBoxLayout(self.form_host)
        self._form_box.setSpacing(6)
        self.form_scroll = QScrollArea()
        self.form_scroll.setWidgetResizable(True)
        self.form_scroll.setWidget(self.form_host)
        self.form_scroll.setMinimumHeight(200)
        right.addWidget(self.form_scroll, 1)

        # 预览标题行 + 源码/渲染切换（按钮显示**目标视图**，对齐 start_work 惯例）
        preview_head = QHBoxLayout()
        self.preview_label = QLabel(tr("将插入的内容："))
        preview_head.addWidget(self.preview_label)
        preview_head.addStretch()
        # web 插件专有：按当前参数真发一次，结果占预览区第三页（其它插件不显示）
        self.test_btn = QPushButton(tr("🧪 测试请求"))
        self.test_btn.setMinimumHeight(_BTN_MIN_H)
        self.test_btn.setToolTip(tr("按当前参数真发一次请求，结果显示在下方（不会插入围栏）"))
        self.test_btn.clicked.connect(self._on_test_request)
        self.test_btn.setVisible(False)
        preview_head.addWidget(self.test_btn)
        self.preview_toggle_btn = QPushButton(tr("👁 渲染"))
        self.preview_toggle_btn.setMinimumHeight(_BTN_MIN_H)
        self.preview_toggle_btn.setToolTip(tr("在围栏源码与渲染效果之间切换"))
        self.preview_toggle_btn.clicked.connect(self._toggle_preview_mode)
        preview_head.addWidget(self.preview_toggle_btn)
        right.addLayout(preview_head)

        # 预览双页：0 = 源码（只读，构造零 WebEngine）/ 1 = 渲染（惰性创建）
        self.preview_stack = QStackedWidget()
        self.preview_edit = QPlainTextEdit()
        self.preview_edit.setReadOnly(True)
        self.preview_edit.setMinimumHeight(_MULTILINE_MIN_H)
        self.preview_edit.setStyleSheet("font-family: Consolas, monospace;")
        self.preview_stack.addWidget(self.preview_edit)
        self._render_placeholder = QWidget()
        self.preview_stack.addWidget(self._render_placeholder)
        right.addWidget(self.preview_stack, 1)
        body.addLayout(right, 1)
        root.addLayout(body, 1)

        # 底：取消 / 插入（按钮高度 ≥ 30，用户明确要求）
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.cancel_btn = QPushButton(tr("取消"))
        self.cancel_btn.setMinimumHeight(_BTN_MIN_H)
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)
        self.insert_btn = QPushButton(tr("✅ 插入"))
        self.insert_btn.setMinimumHeight(_BTN_MIN_H)
        self.insert_btn.clicked.connect(self._on_insert)
        btn_row.addWidget(self.insert_btn)
        root.addLayout(btn_row)
        self.advanced_preview = QCheckBox(tr('查看完整源码 / 渲染效果'))
        self.advanced_preview.toggled.connect(self._update_tasklist_layout)
        btn_row.insertWidget(0, self.advanced_preview)

        # 预选插件（右键子菜单点的那一项）；setCurrentRow 已同步触发
        # _build_form，仅在未触发（如 TEMPLATES 为空）时兜底建一次
        row = self._row_of(plugin_name)
        self.template_list.setCurrentRow(row if row >= 0 else 0)
        if not self._form_built:
            self._build_form()

    def showEvent(self, event):
        super().showEvent(event)
        if self._form_plugin == 'tasklist':
            for i in range(self._form_box.count()):
                widget = self._form_box.itemAt(i).widget()
                if isinstance(widget, TaskItemsEditor):
                    widget.editor.setFocus()
                    break

    def _update_tasklist_layout(self, *_):
        is_tasks = self._form_plugin == 'tasklist'
        self._right_layout.setStretchFactor(self.form_scroll, 2 if self._form_plugin in ('loopref', 'flowref') else 1)
        advanced = not is_tasks or self.advanced_preview.isChecked()
        self.template_list.setVisible(not self._direct_tasklist)
        self.advanced_preview.setVisible(is_tasks)
        for widget in (self.preview_label, self.preview_toggle_btn, self.preview_stack):
            widget.setVisible(advanced)
        self.test_btn.setVisible(self._form_plugin == 'web')
        self.setWindowTitle(tr('添加任务列表') if is_tasks else tr('添加插件'))
        if is_tasks:
            self.summary_label.setText(tr('把要做的事逐项记下来\nCtrl+Enter 添加下一项 · 点击下方任务修改 · 右键调整顺序'))
        self.form_scroll.setFrameShape(QScrollArea.Shape.NoFrame)

    # ---- 公共接口 ----

    def result_fence(self) -> tuple[str, str]:
        """确定后取生成的 ``(fence, anchor)``（未确定为空串，调用方跳过插入）。"""
        return self._result

    # ---- 内部 ----

    @staticmethod
    def _row_of(plugin_name: str) -> int:
        for i, tpl in enumerate(TEMPLATES):
            if tpl.name == plugin_name:
                return i
        return -1

    def _current_template(self):
        row = self.template_list.currentRow()
        if 0 <= row < len(TEMPLATES):
            return TEMPLATES[row]
        return None

    def _on_template_picked(self, row: int) -> None:
        # 切插件前把已填值存进缓存，切回来恢复
        self._stash_current_values()
        self._build_form()

    def _build_form(self) -> None:
        """按当前插件重建右侧表单（有 PLUGIN_FORMS 走引导字段，否则兜底原文框）。

        布局契约（用户原话「标签文字没必要占左侧，直接独自一行，下面是输入
        内容」）：每个字段 = 标签 QLabel 一行 + 输入控件一行占满全宽——
        输入框彼此对齐、标签不挤占输入宽度。"""
        self._form_built = True
        tpl = self._current_template()
        # 测试结果是上一个插件（web）的：换插件就回源码页，在飞的测试请求一并停掉
        if self._tester is not None:
            self._tester.stop()
            if self.preview_stack.currentIndex() == _TEST_PAGE:
                self._show_preview_page(_SOURCE_PAGE)
        # 清掉旧表单（布局条目逐个移除 + 控件删除）
        while self._form_box.count():
            item = self._form_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._raw_edit = None
        if tpl is None:
            self._form_plugin = ""
            self.summary_label.setText("")
            self._refresh_preview()
            return

        self._form_plugin = tpl.name
        self.summary_label.setText(f"🧩 {tpl.name} — {tpl.summary}")
        self._update_tasklist_layout()
        cached = self._value_cache.get(tpl.name, {})
        fields = PLUGIN_FORMS.get(tpl.name)
        if fields:
            for f in fields:
                edit = self._make_editor(f)
                edit.setProperty("wb_field_key", f.key)
                edit.setProperty("wb_required", f.required)
                initial = cached.get(f.key, f.default)
                if isinstance(edit, TaskItemsEditor):
                    edit.set_tasks(initial if isinstance(initial, list) else _lines(initial))
                    draft = cached.get('__task_input__', {})
                    edit._new_text = draft.get('new', '')
                    selected = draft.get('selected', -1)
                    if 0 <= selected < len(edit.tasks()):
                        edit.preview.setCurrentRow(selected)
                    else:
                        edit._new()
                elif isinstance(edit, WorkflowReferencePicker):
                    if initial:
                        edit.setCurrentIndex(edit.findData(initial))
                elif isinstance(edit, ChoiceBox):
                    edit.setCurrentText(initial)
                elif isinstance(edit, (QPlainTextEdit, LineItemsEditor)):
                    edit.setPlainText(initial)
                else:
                    edit.setText(initial)
                label = QLabel(tr(f.label))
                label.setVisible(not isinstance(edit, TaskItemsEditor))
                self._form_box.addWidget(label)
                self._form_box.addWidget(edit, 1 if isinstance(edit, TaskItemsEditor) else 0)
            if tpl.name in ('flowchart', 'loop'):
                visual = QPushButton(tr('可视化编排并插入'))
                visual.setMinimumHeight(_BTN_MIN_H)
                visual.clicked.connect(self._insert_visual_plugin)
                self._form_box.addWidget(visual)
        else:
            # 兜底：没配引导表单的插件 → 直接编辑模板原文（不退回裸插）
            self._raw_edit = QPlainTextEdit()
            self._raw_edit.setMinimumHeight(180)
            self._raw_edit.setStyleSheet("font-family: Consolas, monospace;")
            self._raw_edit.setPlainText(cached.get("__raw__", tpl.fence))
            self._form_box.addWidget(QLabel(tr("模板原文：")))
            self._form_box.addWidget(self._raw_edit)
        self._refresh_preview()

    def _insert_visual_plugin(self):
        values = self.collect_values()
        if self._form_plugin == 'loop':
            from ui.components.loop_editor import LoopEditorDialog
            values['name'] = values.get('name') or '新循环'
            values['items'] = values.get('items') or '待处理对象'
            values['execution'] = values.get('execution') or '填写 {{item}} 的任务目标与验收标准。'
            factory = LoopEditorDialog
        else:
            from ui.components.flowchart_editor import FlowchartEditorDialog
            values['name'] = values.get('name') or '新流程'
            values['nodes'] = values.get('nodes') or '任务1: 填写目标与验收标准'
            factory = FlowchartEditorDialog
        raw, _ = build_fence(self._form_plugin, values)
        if not raw:
            self.summary_label.setText(tr('请先修正表单中的名称、并发数和执行内容。'))
            return
        dialog = factory(self, raw=raw)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._result = dialog.result_fence()
            self.accept()

    def _make_editor(self, field: FormField):
        """造一个输入控件（多行 QPlainTextEdit / 单行 QLineEdit），挂变更刷新。

        字号跟随应用默认（不硬编码小字，用户抱怨「太窄了字显示不下」）。"""
        if field.key == 'name' and self._form_plugin in ('loopref', 'flowref'):
            edit = WorkflowReferencePicker(self._form_plugin, self._definition_provider)
            edit.currentIndexChanged.connect(self._refresh_preview)
        elif field.key == 'tasks':
            edit = TaskItemsEditor()
            edit.textChanged.connect(self._refresh_preview)
        elif field.key == 'items' and self._form_plugin in ('loop', 'loopref'):
            edit = LineItemsEditor(placeholder=tr(field.placeholder))
            edit.textChanged.connect(self._refresh_preview)
        elif field.choices:
            edit = ChoiceBox()
            edit.addItems(list(field.choices))
            edit.setMinimumHeight(_INPUT_MIN_H)
            edit.currentTextChanged.connect(self._refresh_preview)
        elif field.multiline:
            edit = QPlainTextEdit()
            edit.setMinimumHeight(_MULTILINE_MIN_H)
            edit.setPlaceholderText(field.placeholder)
            edit.textChanged.connect(self._refresh_preview)
        else:
            edit = QLineEdit()
            edit.setMinimumHeight(_INPUT_MIN_H)
            edit.setPlaceholderText(field.placeholder)
            edit.textChanged.connect(self._refresh_preview)
        return edit

    def _stash_current_values(self) -> None:
        """把当前表单的已填值存进缓存（切换插件前调用，防丢输入）。

        键用 ``_form_plugin``（建表单时的插件名）：``currentRowChanged``
        在行已变之后才发，此刻 ``_current_template()`` 已是新插件。
        """
        if not self._form_plugin:
            return
        values = self.collect_values()
        for i in range(self._form_box.count()):
            widget = self._form_box.itemAt(i).widget()
            if isinstance(widget, TaskItemsEditor):
                values['__task_input__'] = dict(new=widget._new_text, selected=widget._selected)
                values['tasks'] = widget.tasks()
        if self._raw_edit is not None:
            values["__raw__"] = self._raw_edit.toPlainText()
        self._value_cache[self._form_plugin] = values

    def collect_values(self) -> dict[str, str]:
        """收集当前引导表单的全部字段值（兜底形态返回空 dict）。"""
        values: dict[str, str] = {}
        for i in range(self._form_box.count()):
            item = self._form_box.itemAt(i)
            w = item.widget() if item is not None else None
            if w is None:
                continue
            key = w.property("wb_field_key")
            if not key:
                continue
            if isinstance(w, TaskItemsEditor):
                values[key] = w.tasks()
                if w._selected < 0 and w.editor.toPlainText().strip():
                    values[key].append(w.editor.toPlainText())
            elif isinstance(w, (QPlainTextEdit, LineItemsEditor)):
                values[key] = w.toPlainText()
            elif isinstance(w, QLineEdit):
                values[key] = w.text()
            elif isinstance(w, WorkflowReferencePicker):
                values[key] = w.currentData() or ''
            elif isinstance(w, ChoiceBox):
                values[key] = w.currentText()
        return values

    def _missing_required(self) -> list[str]:
        """还空着的必填字段标签（全填完返回空列表 → 插入按钮点亮）。"""
        tpl = self._current_template()
        if tpl is None:
            return []
        fields = PLUGIN_FORMS.get(tpl.name)
        if not fields:
            return []  # 兜底原文框：有内容即可（_on_insert 里校验非空）
        values = self.collect_values()
        picker = self._field_widget('name')
        if isinstance(picker, WorkflowReferencePicker) and picker.requires_items() and not values.get('items', '').strip():
            return [tr('本次处理列表')]
        for i in range(self._form_box.count()):
            widget = self._form_box.itemAt(i).widget()
            if isinstance(widget, TaskItemsEditor):
                if widget._selected >= 0 and not widget.editor.toPlainText().strip():
                    return ['任务内容不能为空；如不需要该任务，请点击「删除任务」']
        return [tr(f.label) for f in fields
                if f.required and not (any(t.strip() for t in values[f.key])
                    if isinstance(values.get(f.key), list) else (values.get(f.key) or "").strip())]

    def _current_fence(self) -> tuple[str, str]:
        """现算当前表单将生成的围栏（兜底形态直接取原文框内容）。"""
        tpl = self._current_template()
        if tpl is None:
            return "", ""
        if self._raw_edit is not None:
            text = self._raw_edit.toPlainText().strip()
            return (text, "") if text else ("", "")
        values = self.collect_values()
        if tpl.name == 'loopref' and not _field(values, 'id'):
            values['id'] = self._loopref_id
        return build_fence(tpl.name, values)

    def _toggle_preview_mode(self) -> None:
        """源码 ↔ 渲染切换（渲染页**惰性**创建：首次切过去才经工厂建真件）。"""
        if self.preview_stack.currentIndex() == 0:
            self._ensure_render_page()
            # 先切页再喂内容——_push_render_preview 以「渲染页可见」为前提
            self.preview_stack.setCurrentIndex(1)
            self._push_render_preview()
            self.preview_toggle_btn.setText(tr("📝 源码"))
        else:
            self.preview_stack.setCurrentIndex(0)
            self.preview_toggle_btn.setText(tr("👁 渲染"))
        self.preview_label.setText(tr("将插入的内容："))

    # ---- web 插件：测试请求 ----

    def _tester_page(self) -> WebRequestTester:
        """测试面板（惰性创建）：建好即作为预览区第三页，忙着/发完了经 busy_changed 通知。"""
        if self._tester is None:
            tester = self._tester_factory(self)
            self.preview_stack.addWidget(tester)
            tester.busy_changed.connect(self._on_test_busy)
            self._tester = tester
        return self._tester

    def _on_test_request(self) -> None:
        """「🧪 测试请求」：按当前表单参数真发一次；在飞时按钮是「⏹ 停止」。"""
        tester = self._tester_page()
        if tester.is_busy():
            tester.stop()
            return
        spec = web_form_spec(self.collect_values())
        self._show_preview_page(_TEST_PAGE)
        if spec.request is None:
            tester.show_error(spec.error)     # 参数写错了：不发请求，把原因摆出来
        else:
            tester.start(spec.request)

    def _on_test_busy(self, busy: bool) -> None:
        self.test_btn.setText(tr("⏹ 停止") if busy else tr("🧪 测试请求"))
        self.test_btn.setToolTip(
            tr("取消在途的测试请求") if busy else
            tr("按当前参数真发一次请求，结果显示在下方（不会插入围栏；POST 等会真的执行）"))

    def _show_preview_page(self, index: int) -> None:
        """切预览页并同步标题行：0 源码 / 1 渲染 / 2 测试结果。"""
        self.preview_stack.setCurrentIndex(index)
        self.preview_label.setText(
            tr("测试结果（按当前参数发送一次，不会插入围栏）：") if index == _TEST_PAGE
            else tr("将插入的内容："))
        self.preview_toggle_btn.setText(tr("📝 源码") if index else tr("👁 渲染"))

    def _ensure_render_page(self) -> None:
        """把占位页换成真渲染页（MarkdownPreview）；已建过则复用不重建。"""
        if self._render_page is not None:
            return
        page = self._preview_factory()
        from ui.document_links import bind_preview_links
        bind_preview_links(page)
        idx = self.preview_stack.indexOf(self._render_placeholder)
        self.preview_stack.removeWidget(self._render_placeholder)
        self._render_placeholder.deleteLater()
        self._render_placeholder = None
        self.preview_stack.insertWidget(idx, page)
        self._render_page = page

    def _push_render_preview(self) -> None:
        """把当前围栏原文喂给渲染页（仅渲染页可见时才喂，避免逐键重渲空页）。"""
        if self._render_page is None or self.preview_stack.currentIndex() != 1:
            return
        fence = self.preview_edit.toPlainText()
        if hasattr(self._render_page, 'set_document_provider'):
            picker = self._field_widget('name')
            # The new invocation isn't in the note yet. Include it only for preview lookup.
            provider = None
            if isinstance(picker, WorkflowReferencePicker) and fence:
                document = picker.document + '\n\n' + fence
                provider = lambda: document
            self._render_page.set_document_provider(provider)
        self._render_page.set_markdown(fence)

    def _field_widget(self, key: str):
        """引导表单里键为 ``key`` 的输入控件（没建表单 / 没这个字段返回 None）。"""
        for i in range(self._form_box.count()):
            widget = self._form_box.itemAt(i).widget()
            if widget is not None and widget.property("wb_field_key") == key:
                return widget
        return None

    def _sync_web_protocol(self) -> None:
        """地址里写了 ``https://``（或 ``http://``）时，「协议」下拉跟着地址走。

        表单默认协议是 http，而插件要求协议与地址里的写法一致——地址填 ``https://…``
        又没改下拉时，插入和测试都会被判「参数有误」。地址自带协议就以地址为准；
        地址没写协议（``IP:端口/路径``）才用下拉选的；下拉里没有的协议（暂未实现的）不动。"""
        combo = self._field_widget("protocol")
        scheme = address_scheme(self.collect_values().get("address", ""))
        if (isinstance(combo, ChoiceBox) and combo.findText(scheme) >= 0
                and combo.currentText() != scheme):
            combo.setCurrentText(scheme)    # 触发一次 _refresh_preview；再进来已一致，不会循环

    def _refresh_preview(self) -> None:
        """预览 + 必填校验联动（任何输入变化都会走到这里）。"""
        if self._form_plugin == 'web':
            self._sync_web_protocol()       # 先于现算围栏：联动后的值才算数
        fence, _anchor = self._current_fence()
        missing = self._missing_required()
        self.insert_btn.setEnabled(bool(fence) and not missing)
        set_primary(self.insert_btn, self.insert_btn.isEnabled())
        if self._form_plugin == 'tasklist':
            count = len(self.collect_values().get('tasks', []))
            self.insert_btn.setText(f'插入任务列表（{count} 项）' if count else tr('插入任务列表'))
            self.insert_btn.setToolTip(tr('最后一项还在输入框也可以直接插入，会一并保存'))
        else:
            self.insert_btn.setText(tr('✅ 插入'))
        problem = ""
        if missing:
            problem = f"必填项还没填完：{'、'.join(missing)}"
        elif not fence and self._form_plugin == 'web':
            # 参数写错了（JSONPath 无效、地址不像地址…）：插入是灰的，原因写在这里
            problem = "参数有误：" + web_form_spec(self.collect_values()).error
        self.preview_edit.setPlaceholderText(problem)
        self.preview_edit.setPlainText(fence if not missing else "")
        self._push_render_preview()

    def done(self, result: int) -> None:
        if self._tester is not None:
            self._tester.shutdown()     # 关对话框时不留还在发的测试请求
        super().done(result)

    def _on_insert(self) -> None:
        fence, anchor = self._current_fence()
        if not fence or self._missing_required():
            return  # 必填缺失（按钮本就置灰，这里兜底）
        self._result = (fence, anchor)
        self.accept()
