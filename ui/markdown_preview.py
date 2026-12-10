"""Markdown 预览控件 - 基于 QWebEngineView 增强渲染，支持代码块执行按钮"""

import json
import logging
import os
import re
import html as _html
from textwrap import dedent
from typing import Callable
from core.markdown.rendering import markdown_to_html
from dataclasses import dataclass
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QMenu, QMessageBox
from PyQt6.QtGui import QCursor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtCore import Qt, QUrl, QTimer, pyqtSignal, QObject, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel

from config.settings import load_settings
from core.output_phases import PHASE_TITLES, wrap_output_phases
from core.ai_module.code_changes import format_diff_spans as _format_diff_spans, format_diff_file_summary
from ui.components.task_input_dialog import ask_task_text
from ui.preview_exec import PreviewCommandRunner
from ui.preview_exec_results import PreviewExecutionResults
from ui.preview_web import EXECUTOR as WEB_EXECUTOR, execute_web
from core.ai_module.ai_run_group import (
    RUN_COLORS,
    build_run_group_open,
    build_run_end_marker,
    build_run_marker,
    wrap_run_groups,
)
from core.md_plugins.exec_fences import extract_exec_fences
from core.md_plugins.flowchart_ai import FLOW_STATUS_ALL, NOT_SUBMITTED_STATUSES, flow_status_label
from core.md_plugins import PluginContext, extract_plugin_fences, restore_plugin_tokens, render_markdown
from core.md_plugins.lesson import LESSON_ENTRY_HINT, expand_lesson_template, lesson_entry
from core.md_plugins.builtins import build_flow_run_button, build_local_run_button, render_lesson_content
from core.md_plugins.plugin import get as plugin_get
from core.md_plugins.task_list import (
    STATUS_ALL,
    STATUS_AI_DONE,
    STATUS_DONE,
    TaskEntry,
    parse_flow_ref,
    parse_task_sections,
    split_task_sections,
    status_label,
    strip_flow_ref,
)


# 内嵌静态资源目录（github-markdown-css / highlight.js / marked.js 本地副本）。
# 模板里把 CDN 引用改为内联，保证 setHtml(data URL) 与 setUrl(file://) 两种
# 加载方式都不依赖外网：QtWebEngine 默认 LocalContentCanAccessRemoteUrls=False，
# file:// 页面加载不了 https:// CDN（大文档走临时文件 + setUrl，样式会全丢）。
_ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "markdown_assets")
_asset_cache: dict = {}


def _read_asset(name: str) -> str:
    """读取 ui/markdown_assets/ 下的内嵌资源（CSS/JS），带进程级缓存。"""
    if name not in _asset_cache:
        with open(os.path.join(_ASSET_DIR, name), "r", encoding="utf-8") as f:
            _asset_cache[name] = f.read()
    return _asset_cache[name]


def _read_user_css() -> str:
    """读取可选的用户自定义样式层（ui/markdown_assets/user.css，缺省空串）。

    对齐 Typora base.user.css 的思路：用户无代码自定义预览观感，改动只落在
    这一层、不碰内联资产。**不走 _read_asset 进程缓存**——用户改完 CSS 重开
    预览即生效，无需重启应用；``</style`` 换成注释防提前闭合 <style> 块。
    """
    path = os.path.join(_ASSET_DIR, "user.css")
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                css = f.read()
            return css.replace("</style", "/*</style*/")
    except OSError:
        pass
    return ""


# hljs 语言分包目录：罕见语言不进 highlight.min.js 主包，按需从这里注入
# （Typora 懒加载 CodeMirror mode.min.js 的同款思路，离线约束不破）。
_HLJS_LANG_NAME_RE = re.compile(r"^[a-z0-9_-]+$")


def _hljs_langs_dir() -> str:
    return os.path.join(_ASSET_DIR, "hljs_langs")


def _hljs_lang_src(lang: str) -> "str | None":
    """读取语言分包源码（<lang>.js，内容须自调 hljs.registerLanguage）。

    名字严格白名单（小写字母/数字/``-``/``_``）防路径逃逸；不存在/读不了返回
    None。不走 _read_asset 进程缓存：用户随时丢新语言包进来即生效。
    """
    name = (lang or "").strip().lower()
    if not _HLJS_LANG_NAME_RE.match(name):
        return None
    path = os.path.join(_hljs_langs_dir(), name + ".js")
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
    except OSError:
        pass
    return None


# 渲染产物里的 <img> 统一补懒加载属性（Typora 同款）：已带 loading= 的不碰，
# 单次正则替换、幂等；data: 内联图与 http 图同样安全。
_IMG_NO_LAZY_RE = re.compile(r"<img\b(?![^>]*\bloading=)", re.IGNORECASE)


def _lazy_img_attrs(html: str) -> str:
    """给 HTML 里的 <img> 统一补 loading="lazy" decoding="async"。

    AI 输出里反复出现的截图（hypium 场景）不再随首渲染全部解码。
    """
    return _IMG_NO_LAZY_RE.sub('<img loading="lazy" decoding="async"', html)


#: 折叠块标题行的长度上限（字符）：工具摘要可能是一整份计划或多行命令，标题只留第一行并截断
_SUMMARY_LINE_MAX = 200


def _summary_text(text) -> str:
    """摘要的第一行非空文字，空白压成一行（不截断、不转义）。"""
    return re.sub(r"\s+", " ", next((part.strip() for part in str(text or "").splitlines() if part.strip()), ""))


def _summary_html(icon: str, text) -> str:
    """折叠块的标题行 ``<summary>``：图标 + 转义过的单行摘要。

    ⚠️ 文字必须转义、多行必须压成一行（勿回退成 f-string 直接拼）：

    - 摘要来自模型的工具入参（``_emit_tool_use_summary`` 取入参里第一个字符串，不截断）。原样
      写进 ``<summary>`` 时里面的标签会被当成 HTML。真机事故（2026-12-08 flutter_webrtc）：
      ExitPlanMode 的摘要是一整份计划，计划里的 ``SAMPLE t=<s>`` 成了没闭合的删除线标签，
      HTML 解析器把它一路重建到后面的每个文字节点上——那个会话的输出全都带上了删除线
      （从会话文件整页重渲才恢复：文件里的摘要是围栏代码块，转义是对的）。
      ``<img onerror>`` 这类还能在预览页里执行脚本。
    - 整份计划塞进标题行也没法看：只留第一行非空文字，超过上限截断。完整内容在上面的占位符
      （多行入参折叠块，见 ``append_action_placeholder``）和会话文件里（``fenced_output``）。
    """
    line = _summary_text(text)
    if len(line) > _SUMMARY_LINE_MAX:
        line = line[:_SUMMARY_LINE_MAX].rstrip() + "…"
    return f'<summary>{icon} {_html.escape(line)}</summary>\n'


#: 预览内部执行结果块正文显示上限（字符）：保**尾部**（错误/退出信息在末尾），
#: 全文在落盘文件里，块里只留必要的一段。
_EXEC_DISPLAY_LIMIT = 200 * 1024


def _clip_for_display(text: str) -> str:
    """结果块正文超限时保尾部（头部加截断标记；全文看落盘文件）。"""
    if len(text) <= _EXEC_DISPLAY_LIMIT:
        return text
    return "…（前文截断，完整输出见落盘文件）\n" + text[-_EXEC_DISPLAY_LIMIT:]


def build_run_color_css() -> str:
    """按 ``core/ai_run_group.RUN_COLORS`` 生成分组的按色样式（每色一条）。

    由 Python 生成而非在 CSS 里手抄 8 份：颜色表与「下标怎么分配/怎么回退」
    同源（``RUN_COLOR_COUNT`` = 颜色条数），改配色只改一处。
    """
    lines = []
    for idx, color in enumerate(RUN_COLORS):
        lines.append(
            f'.ai-run-group[data-color="{idx}"] {{ border-color: {color}55; }}'
            f'\n.ai-run-group[data-color="{idx}"] > .ai-run-head {{ '
            f"border-bottom-color: {color}55; }}\n"
            f'.ai-run-group[data-color="{idx}"] .ai-run-prefix {{ color: {color}; }}'
            f'\n.ai-run-group[data-color="{idx}"] .ai-run-status {{ color: {color}; }}'
        )
    return "\n".join(lines)


# ── AskUser/confirm 卡片 statement 的 markdown 渲染 ──────────────────────────
# 卡片 statement 超过此字符数时默认折叠（防 AI 失控写长文淹没卡片窗口）。
_ASK_FOLD_CHARS = 300
# md 渲染产物里 <a href> 的 scheme 白名单（其余换 #）：卡片页面挂 QWebChannel
# 桥，javascript: 这类伪协议绝不能落卡。
_ASK_HREF_RE = re.compile(r'(<a\s+[^>]*href=")([^"]*)(")', re.IGNORECASE)
_ASK_HREF_OK = ("http://", "https://", "ftp://", "file://", "mailto:", "#")


def _ask_md_html(text: str) -> str:
    """把卡片 statement 渲染成 markdown HTML（灭内联 HTML → md → href 白名单）。

    先 :func:`html.escape(quote=False)` 灭掉内联 HTML（``<script>`` 之类以文本
    落卡、不进 DOM），再交给 md_lib（与主渲染同源的扩展集）。产物里的链接再过
    scheme 白名单——escape 后 href 只可能来自 md 链接语法，但仍可能是
    ``javascript:``（python-markdown 无 sanitizer）。
    """
    safe = _html.escape(str(text), quote=False)
    out = markdown_to_html(safe, extensions=["extra", "tables", "fenced_code", "sane_lists", "nl2br"])

    def _fix(m: "re.Match") -> str:
        href = m.group(2)
        from ui.document_links import resolve_document_link
        target = resolve_document_link(_html.unescape(href))
        if href.startswith(_ASK_HREF_OK) or (target.isValid() and not target.isEmpty()):
            return m.group(0)
        return f"{m.group(1)}#{m.group(3)}"

    return _ASK_HREF_RE.sub(_fix, out)


def _ask_raw_attr(text: str) -> str:
    """statement 原文编进 ``data-raw`` 属性（onAskSubmit 回传原文的唯一来源）。

    三段转义缺一不可：``escape(quote=True)`` 管引号/尖括号；``\\n→&#10;`` 防
    ``_FENCED_BLOCK_PROTECT_RE`` 把属性里落到行首的 ``` 围栏提走（会破坏属性
    结构）；``://→&#58;//`` 防 ``_auto_link_urls`` 改写 URL（作答回传的
    question 与落盘记录失配 → 答复永远配不上对）。浏览器 getAttribute 把
    数字字符引用解码回原文。
    """
    return (
        _html.escape(str(text), quote=True)
        .replace("\n", "&#10;")
        .replace("://", "&#58;//")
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
    execute_with_code_requested = pyqtSignal(int, str, str)
    view_analysis_requested = pyqtSignal(str)
    session_cards_requested = pyqtSignal(str, str)
    link_activated = pyqtSignal(str, str)
    document_review_requested = pyqtSignal(str)

    @pyqtSlot(str)
    def onDocumentReview(self, payload):
        self.document_review_requested.emit(payload)

    @pyqtSlot(str)
    @pyqtSlot(str, str)
    def onLinkActivated(self, href, card_id=''):
        self.link_activated.emit(href, card_id)

    @pyqtSlot(str, str)
    def onSessionCards(self, project_dir: str, session_id: str):
        self.session_cards_requested.emit(project_dir, session_id)

    @pyqtSlot(str)
    def onViewAnalysis(self, owner):
        self.view_analysis_requested.emit(owner)
    ask_user_answered = pyqtSignal(str, str)  # (question_id, answer_json)
    permission_answered = pyqtSignal(str, str)  # (request_id, decision_json)
    change_answered = pyqtSignal(str, str)  # (change_id, answer_json) 代码审阅卡接受/拒绝
    task_toggle_requested = pyqtSignal(str, str)  # (task_title, 状态名，见 core.md_plugins.task_list.STATUS_ALL)
    task_context_requested = pyqtSignal(str, int, str)
    plugin_context_requested = pyqtSignal(str, str, int, str, int, str)
    task_edit_requested = pyqtSignal(str, str, int, str, int)

    @pyqtSlot(str, str, int, str, int)
    def onTaskEdit(self, idx, raw, row, scroll, occurrence):
        self.task_edit_requested.emit(idx, raw, row, scroll, occurrence)

    @pyqtSlot(str, str, int, str, int)
    @pyqtSlot(str, str, int, str, int, str)
    def onPluginContext(self, idx, raw, row, scroll, occurrence, copy_raw=''):
        self.plugin_context_requested.emit(idx, raw, row, scroll, occurrence, copy_raw or raw)

    @pyqtSlot(str, result=bool)
    def onPluginCopyContent(self, raw):
        from ui.components.plugin_menu import copy_plugin_content
        return copy_plugin_content(raw)

    @pyqtSlot(str, result=bool)
    def onCopyText(self, text):
        from PyQt6.QtWidgets import QApplication
        if QApplication.instance() is None:
            return False
        QApplication.clipboard().setText(text)
        return True
    # (流水线名, 任务标题, 节点 id, 状态名，见 core.md_plugins.flowchart_ai.FLOW_STATUS_ALL)。
    # 任务标题是必需的定位维度——状态按**调用处**存，两个任务引用同一条流水线时
    # 只按节点 id 写回会改错那个调用处。
    flow_toggle_requested = pyqtSignal(str, str, str, str)
    # (流水线名, 任务标题)：点了「▶ 执行流程」，由宿主的执行器逐节点串行跑
    flow_run_requested = pyqtSignal(str, str, str)
    flow_restart_requested = pyqtSignal(str, str, str)
    flow_inspect_requested = pyqtSignal(str, str)
    loop_action_requested = pyqtSignal(str, str)
    # (任务标题)：点了本地执行任务卡片上的「▶ 本地执行」——宿主直接跑任务
    # 正文里的命令围栏（不经 AI）
    task_run_requested = pyqtSignal(str)
    # (任务标题, 追问内容)：任务卡「💬 追问」内联输入框保存——写入任务正文
    task_followup_save_requested = pyqtSignal(str, str)
    # (question_id)：非阻塞卡片上的「▶ 立即处理」——把已确认的答复当场交给 AI
    pending_process_requested = pyqtSignal(str)
    # (question_id)：非阻塞卡片上的「🗑 删除」——用户主动丢弃这条待确认
    pending_ignore_requested = pyqtSignal(str)
    card_analysis_requested = pyqtSignal(str)
    human_task_requested = pyqtSignal(str)
    pending_delete_requested = pyqtSignal(str)
    # (question_id)：非阻塞卡片上的「🔄 复现」——宿主 resume 该卡片所在会话、
    # 把 AI 调工具时留下的 repro 复现指令发给 AI，让它重新呈现该场景
    pending_repro_requested = pyqtSignal(str)
    ai_append_requested = pyqtSignal(str)
    # (块索引)：双击了带 data-wb-edit 的渲染块，请求进入就地编辑
    edit_block_requested = pyqtSignal(str)
    # (job_id)：预览内部执行结果块上的「⏹ 停止」——停当前在跑的一次性作业
    exec_stop_requested = pyqtSignal(str)
    exec_delete_requested = pyqtSignal(str)
    # (lang)：页面发现未注册的 highlight.js 语言——宿主从
    # ui/markdown_assets/hljs_langs/<lang>.js 读分包注入（离线，绝不联网）
    hljs_lang_requested = pyqtSignal(str)
    # ()：页面发现 ```mermaid 块——宿主从 ui/markdown_assets/ 读
    # mermaid.min.js 惰性注入（离线，绝不联网；无 mermaid 的页面零开销）
    mermaid_requested = pyqtSignal()
    # (图路径)：archify 引用卡「🖼 弹出」按钮——图已内嵌正文，弹出供大图/分屏
    archify_open_requested = pyqtSignal(str)
    # (块索引, 新源码, 页面滚动位置)：就地编辑完成且内容有变，宿主写回源文件。
    # 未改动/取消走页面内还原（不发这个信号），避免无谓的整页重渲。
    edit_block_committed = pyqtSignal(str, str, str)
    edit_block_drafted = pyqtSignal(str, str, str)
    edit_block_cancelled = pyqtSignal(str)
    edit_preview_requested = pyqtSignal(str, str, str)
    # (块索引, 插入点 JSON, 拖入的文件 JSON)：页面里粘贴 / 拖入了图片。宿主读剪贴板、把图片
    # 落盘，再调页面的 wbInsertImages 插回插入点（ui/preview_image_paste.py）。
    image_paste_requested = pyqtSignal(str, str, str)

    @pyqtSlot(str, str, str)
    def onEditPreview(self, idx: str, value: str, revision: str):
        self.edit_preview_requested.emit(idx, value, revision)

    @pyqtSlot(int, str, str)
    def onExecuteClicked(self, index: int, terminal_type: str, code: str):
        """携带编辑后代码内容的执行请求"""
        self.execute_with_code_requested.emit(index, terminal_type, code)

    @pyqtSlot(str, str)
    def onAskAnswered(self, question_id: str, answer_json: str):
        """AskUserQuestion 用户作答回调"""
        self.ask_user_answered.emit(question_id, answer_json)

    @pyqtSlot(str, str)
    def onPermissionAnswered(self, request_id: str, decision_json: str):
        """权限卡片用户作答回调（允许/拒绝/全部允许）"""
        self.permission_answered.emit(request_id, decision_json)

    @pyqtSlot(str, str)
    def onChangeAnswered(self, change_id: str, answer_json: str):
        """代码审阅卡（接受/拒绝回退）用户作答回调"""
        self.change_answered.emit(change_id, answer_json)

    @pyqtSlot(str, str)
    def onTaskToggle(self, title: str, status: str):
        """任务列表勾选状态切换回调"""
        self.task_toggle_requested.emit(title, status)

    @pyqtSlot(str, int, str)
    def onTaskContext(self, idx: str, row: int, scroll: str):
        self.task_context_requested.emit(idx, row, scroll)

    @pyqtSlot(str, str, str, str)
    def onFlowToggle(self, name: str, task_title: str, node_id: str, status: str):
        """流水线节点状态切换回调（按**调用处**定位：名 + 任务标题 + 节点 id）"""
        self.flow_toggle_requested.emit(name, task_title, node_id, status)

    @pyqtSlot(str, str)
    def onFlowInspect(self, name: str, task_title: str):
        self.flow_inspect_requested.emit(name, task_title)

    @pyqtSlot(str, str)
    def onLoopAction(self, key: str, action: str):
        self.loop_action_requested.emit(key, action)

    @pyqtSlot(str, str)
    @pyqtSlot(str, str, str)
    def onFlowRun(self, name: str, task_title: str, viewport: str = ""):
        """「▶ 执行流程」点击回调（流水线名 + 归属任务标题）"""
        self.flow_run_requested.emit(name, task_title, viewport)

    @pyqtSlot(str, str, str)
    def onFlowRestart(self, name: str, task_title: str, viewport: str):
        self.flow_restart_requested.emit(name, task_title, viewport)

    @pyqtSlot(str)
    def onTaskRun(self, title: str):
        """本地执行任务「▶ 本地执行」点击回调（按任务标题定位）"""
        self.task_run_requested.emit(title)

    @pyqtSlot(str, str)
    def onTaskFollowupSave(self, title: str, question: str):
        """任务卡「💬 追问」保存回调：写入任务正文的追问引用块（不发 AI run）"""
        self.task_followup_save_requested.emit(title, question)

    @pyqtSlot(str)
    def onArchifyOpen(self, path: str):
        """archify 引用卡「🖼 弹出」回调（自包含 HTML 的绝对路径）"""
        self.archify_open_requested.emit(path)

    @pyqtSlot(str)
    def onPendingProcess(self, question_id: str):
        """非阻塞卡片「▶ 立即处理」回调"""
        self.pending_process_requested.emit(question_id)

    @pyqtSlot(str)
    def onPendingIgnore(self, question_id: str):
        self.pending_ignore_requested.emit(question_id)

    @pyqtSlot(str)
    def onCardAnalysis(self, question_id: str):
        self.card_analysis_requested.emit(question_id)

    @pyqtSlot(str)
    def onHumanTask(self, question_id: str):
        self.human_task_requested.emit(question_id)

    @pyqtSlot(str)
    def onPendingDelete(self, question_id: str):
        """非阻塞卡片「🗑 删除」回调"""
        self.pending_delete_requested.emit(question_id)

    @pyqtSlot(str)
    def onPendingRepro(self, question_id: str):
        """非阻塞卡片「🔄 复现」回调（不随作答态门控——pending/answered/consumed 都可复现）"""
        self.pending_repro_requested.emit(question_id)

    @pyqtSlot(str)
    def onAIAppend(self, run_id: str):
        self.ai_append_requested.emit(run_id)

    @pyqtSlot(str)
    def onEditBlock(self, idx: str):
        """双击渲染块回调（请求进入就地编辑）"""
        self.edit_block_requested.emit(idx)

    @pyqtSlot(str, str, str)
    def onEditBlockCommit(self, idx: str, value: str, scroll_y: str):
        """就地编辑完成回调（内容有变化才发）"""
        self.edit_block_committed.emit(idx, value, scroll_y)

    @pyqtSlot(str, str, str)
    def onEditBlockDraft(self, idx: str, value: str, scroll_y: str):
        """输入中实时同步草稿，宿主只暂存，不触发重渲。"""
        self.edit_block_drafted.emit(idx, value, scroll_y)

    @pyqtSlot(str)
    def onEditBlockCancel(self, idx: str):
        from ui.markdown_prose_join import finish_prose_join
        finish_prose_join(self.parent(), idx, cancelled=True)
        self.edit_block_cancelled.emit(idx)

    @pyqtSlot(str, str, str)
    def onPasteImages(self, idx: str, bookmark: str, files: str):
        """页面里粘贴 / 拖入了图片：交给宿主的图片粘贴控制器落盘并回插（见 ui/preview_image_paste.py）。"""
        self.image_paste_requested.emit(idx, bookmark, files)

    @pyqtSlot(str, str, result=str)
    def onProseJoin(self, current: str, previous: str):
        from ui.markdown_prose_join import begin_prose_join
        return begin_prose_join(self.parent(), current, previous)

    @pyqtSlot(str)
    def onProseJoinAbort(self, idx: str):
        from ui.markdown_prose_join import finish_prose_join
        finish_prose_join(self.parent(), idx, aborted=True)

    @pyqtSlot(str)
    def onExecStop(self, job_id: str):
        """预览内部执行「⏹ 停止」回调（按 job_id 停当前作业）"""
        self.exec_stop_requested.emit(job_id)

    @pyqtSlot(str)
    def onExecDelete(self, result_id: str):
        self.exec_delete_requested.emit(result_id)

    @pyqtSlot(str)
    def requestHljsLang(self, lang: str):
        """页面请求注入 hljs 语言分包（wbHighlightBlock 发现未注册语言时调）"""
        self.hljs_lang_requested.emit(lang)

    @pyqtSlot()
    def requestMermaid(self):
        """页面请求注入 mermaid.min.js（wbRequestMermaid 发现未加载时调）"""
        self.mermaid_requested.emit()


class MarkdownPreview(QWidget):
    session_cards_requested = pyqtSignal(str, str)
    link_activated = pyqtSignal(QUrl)
    """
    Markdown 预览控件，基于 QWebEngineView 增强渲染。
    支持代码块高亮、表格、TOC 等，同时为 wsl/powershell/gitbash 代码块添加执行按钮。
    """

    # 信号：请求保存（Ctrl+S）
    save_requested = pyqtSignal()
    # 信号：AskUserQuestion 用户已作答 (question_id, answer_json)
    ask_user_answered = pyqtSignal(str, str)
    # 信号：权限卡片用户已作答 (request_id, decision_json)
    permission_answered = pyqtSignal(str, str)
    # 信号：代码审阅卡用户已作答 (change_id, answer_json)——拒绝走宿主回退文件
    change_answered = pyqtSignal(str, str)
    # 信号：任务列表状态切换 (task_title, 状态名，见 core.md_plugins.task_list.STATUS_ALL)
    task_toggle_requested = pyqtSignal(str, str)
    # 信号：流水线节点状态切换 (流水线名, 任务标题, 节点 id, 状态名)
    # —— 状态按**调用处**存，任务标题是必需的第二定位维度
    flow_toggle_requested = pyqtSignal(str, str, str, str)
    # 信号：请求执行整条流水线（流水线名, 任务标题）——宿主执行器逐节点串行跑
    flow_run_requested = pyqtSignal(str, str)
    flow_restart_requested = pyqtSignal(str, str)
    flow_inspect_requested = pyqtSignal(str, str)
    loop_action_requested = pyqtSignal(str, str)
    # 信号：本地执行任务「▶ 本地执行」(任务标题) —— 宿主直接跑命令围栏、不经 AI
    task_run_requested = pyqtSignal(str)
    # 信号：任务卡「💬 追问」保存(任务标题, 追问内容) —— 写入任务正文引用块，
    # 随下次「任务列表」AI 分析一并带入
    task_followup_save_requested = pyqtSignal(str, str)
    # 信号：archify 引用卡「🖼 弹出」(HTML 绝对路径) —— 宿主查看器窗口打开
    archify_open_requested = pyqtSignal(str)
    # 信号：非阻塞卡片「▶ 立即处理」(question_id) —— 答复当场交给 AI
    pending_process_requested = pyqtSignal(str)
    # 信号：非阻塞卡片「🗑 删除」(question_id)
    pending_ignore_requested = pyqtSignal(str)
    pending_delete_requested = pyqtSignal(str)
    # 信号：非阻塞卡片「🔄 复现」(question_id) —— 宿主 resume 卡片会话让 AI 重现场景
    pending_repro_requested = pyqtSignal(str)
    ai_append_requested = pyqtSignal(str)
    # 信号：预览块就地编辑提交 (块索引, 新源码, 页面滚动位置) —— 宿主写回源文件。
    # 只在 enable_inline_edit() 开启（开始工作编辑器的预览页）时才会有块被标记/
    # 被双击；ai_out 等只读预览不开启，信号永不发射。
    edit_block_committed = pyqtSignal(str, str, str)
    edit_block_drafted = pyqtSignal(str, str, str)
    edit_block_cancelled = pyqtSignal(str)
    # 信号：页面里粘贴 / 拖入了图片 (块索引, 插入点 JSON, 拖入的文件 JSON)。宿主侧由
    # ui/preview_image_paste.py 的 ImagePasteController 接住（enable_inline_edit 开启）。
    image_paste_requested = pyqtSignal(str, str, str)
    # 信号：整页渲染就绪（_on_web_load_finished 判定可用之后）。页面上的覆盖层（文档
    # 评审）靠它同步状态——就绪不只来自 web.loadFinished：加载看门狗在 loadFinished
    # 迟迟不来时会直接调 _on_web_load_finished 放行页面，只听信号的覆盖层就永远等不到。
    page_ready = pyqtSignal()

    # 完整 HTML 超过此字节数时，改用临时文件 + setUrl(file://) 加载。
    # setHtml 内部把整份 HTML 编码成 data URL（中文 percent-encoding 会显著膨胀），实测
    # ~1.7MB HTML 的导航会静默失败（页面空白、loadFinished 不触发），
    # 表现为「切换项目后 ai_out.md 不显示」。file:// 无此限制。
    # 阈值取 1MB（×1.33 ≈ 1.33MB data URL，离 ~2MB 上限留有余量）：模板本体
    # 已 ~200KB（内联 css/js + 就地编辑脚本），200KB 阈值会让**所有**渲染
    # （哪怕空文档）都走临时文件路径——小文档高频 setUrl + 落盘纯属浪费。
    _LARGE_HTML_BYTES = 1024 * 1024
    # 页面加载看门狗超时（毫秒）：超过仍未就绪视为 loadFinished 丢失
    _LOAD_WATCHDOG_MS = 15000
    # 就地编辑开关的类级默认（关闭）：`__new__` 直装的验证桩实例不经 __init__，
    # 渲染主路径要能安全读它（关闭时整个标记路径零参与）。
    _inline_edit = False
    _restore_scroll_y = None
    # 图片粘贴 / 拖入控制器（None = 未开启）。类级默认与 _inline_edit 同理。
    _image_paste = None
    # 整篇文档供给者（None = 传入文本自身就是整篇）。类级默认与 _inline_edit 同理：
    # `__new__` 直装的验证桩不经 __init__ 也能安全读。
    _document_provider = None
    # 运行状态芯片文本（run_id → 最近一条状态行）。类级默认空 dict 同上——
    # 重渲自愈路径（_on_web_load_finished）在验证桩上也要安全可读。
    _run_statuses: dict = {}
    _render_recovery_attempts = 0
    _force_file_render = False
    _standard_document = False
    _document_url = ''

    # 预编译正则（避免每次渲染重复编译）
    _LESSON_RE = re.compile(r"^@LESSON\s+([^\s(]+)(?:\(([^)]+)\))?\s*$", re.MULTILINE)
    _OUTPUT_RE = re.compile(r"^[ \t]*@OUTPUT\s+(.+)$", re.MULTILINE)

    def __init__(self, parent=None, *, standard_document=False):
        super().__init__(parent)
        self._standard_document = bool(standard_document)
        self._code_blocks: list[dict] = []  # 存储代码块信息
        self._buffer = ""  # 累积原始 markdown 文本
        self._page_initialized = False  # 页面是否已初始化
        # WebEngine 页面加载状态：setHtml 是异步加载，加载期间增量 runJavaScript
        # 会在旧页面上下文执行并被新文档顶掉导致内容丢失。用 loadStarted/loadFinished
        # 计数追踪，未就绪时 append 回退全量重渲（_buffer 全量），保证显示与 buffer 一致。
        self._page_ready = True
        self._load_count = 0  # 进行中的页面加载数
        self._needs_render = False  # 加载期间有追加 → 加载完成后需重渲一次
        self._rendered_buffer = ""  # 最后一次渲染进页面的 buffer（用于加载完成后的补齐）
        # 追加日志（按序回放）：("md", 原始markdown) 或 ("html", 已组装HTML块)。
        # 页面未就绪时 append 回退全量重渲，必须按序重放全部追加（含不写进 _buffer
        # 的 HTML 块：操作结果/差异/提问卡片等），否则这些内容会在重渲时丢失。
        self._append_log: list[tuple[str, str]] = []
        self._lesson_cache: dict[str, str] = {}  # LESSON 内容缓存
        self._action_placeholders: dict[str, str] = {}  # 操作占位符缓存 {action_id: markdown_placeholder}
        self._project_path: str = ""  # 项目根目录路径（用于解析相对路径）
        self._document_path = ""  # 文档链接/图片的基准目录，与执行 cwd 分开。
        self._last_task_items: list[dict] = []  # 最近一次任务看板快照
        # 最近一次的流水线按钮态：{流水线名: (state, detail)}。**跨整页重渲存活**——
        # 切编辑页再切回预览会 _refresh_preview 重建文档，按钮会回到默认态；
        # 这里留着最终态，在每次 loadFinished 后自动补推（与 _last_task_items 同款机制）。
        # 键 = (流水线名, 任务标题)：状态按**调用处**记，两个调用处的按钮态各自独立
        self._last_pipeline_states: dict[tuple[str, str], tuple[str, str]] = {}
        # 大文档用临时文件 + setUrl 加载（setHtml 的 data URL 有长度限制），
        # 记录当前临时文件以便替换/清空时清理。
        self._temp_html_path: str | None = None
        # 渲染看门狗：setHtml/setUrl 的 loadFinished 可能因导航被顶掉/失败而丢失，
        # 导致 _page_ready 永久为 False、后续 append 全部被延迟。每次 _render 递增
        # 令牌并调度单次看门狗，超时仍未就绪则强制恢复（必要时重渲）。
        self._last_render_token = 0
        self._dom_render_token = None  # Full-page generation; prose edits only advance the content revision.
        from ui.preview_loading import PreviewRenderScheduler
        self._render_scheduler = PreviewRenderScheduler(self)
        # 「紧接着这次 append 归属哪个 run 的分组」（空 = 未分组，落在 #content-container）。
        # 同项目并发 run 共享本控件，但**每次 append 都自带归属**，故单值字段足够：
        # 由 MainWindow 的槽在 append 之前紧邻 set_active_run（Qt 信号槽在 UI 线程
        # 串行投递，两次 append 之间不会插进另一条 run 的槽）——不给 10 个
        # append_* 方法各加一个 run 形参，见 set_active_run 的说明。
        self._active_run_id: str = ""
        # run_id → (表头文字, 颜色下标)：切换回某条 run 时要能重建它的标记行
        # （标记只在切换时补写，见 _switch_run_marker）。
        self._run_labels: dict[str, tuple[str, int]] = {}
        self._run_statuses: dict[str, str] = {}
        self._running_phase_runs: set[str] = set()
        # 最近一次真正写进 _buffer/_append_log 的标记所属 run（"" = 尚未写/已收尾）。
        # 它是「内容归属只在切换时才补一行标记」的依据，与落盘的标记行同源。
        self._last_marker_run_id: str = ""
        # Typora 式就地编辑：默认关闭（ai_out 等只读预览不标记、双击无响应），
        # 仅开始工作的步骤预览页 enable_inline_edit() 打开。
        self._inline_edit = False
        # 可编辑块登记表：每次全量重渲时重建，索引即 DOM 上的 data-wb-edit 值。
        # 条目 = {"kind": "plugin"|"task"|"code", "raw": 原始源码, "nth": 同文重复序号}。
        # 增量 append（页面未整页重渲）时只追加，与 _code_blocks 的活引用同思路。
        self._edit_sources: list[dict] = []
        # 整页重渲后要恢复的滚动位置（就地编辑提交 → set_markdown 重渲 → 滚回原处，
        # 否则每次提交都把用户打回顶部）。None = 无需恢复。
        self._restore_scroll_y: float | dict | None = None
        # 预览内部一次性执行（▶ 按钮 / 本地任务链共用，见 ui/preview_exec.py）：
        # 隐藏 PTY 跑完即退（进程退出=完成、真实退出码），结果块渲染在代码块
        # 下方，输出全文落盘 <项目>/.worknode/output/exec_*.log。
        self._exec_runner = PreviewCommandRunner(parent=self)
        self._exec_runner.job_output.connect(self._on_exec_job_output)
        self._exec_runner.job_finished.connect(self._on_exec_job_finished)
        self._exec_runner.job_outcome.connect(self._on_exec_job_outcome)
        # web 围栏的 HTTP 请求走同一个执行器（排队 / 停止 / 落盘 / 结果块都沿用）
        self._exec_runner.register_executor(WEB_EXECUTOR, execute_web)
        self._execution_scope = ''
        self._exec_results = PreviewExecutionResults(
            self._exec_runner, self._display_exec_result, self._remove_exec_result)
        self._init_ui()

    def set_execution_scope(self, scope: str) -> None:
        """Identify a document section when one preview displays several steps."""
        self._execution_scope = scope

    def set_project_path(self, path: str) -> None:
        """设置项目根目录路径（@OUTPUT 相对路径解析 + 预览内部执行工作目录）"""
        self._project_path = path
        self._exec_runner.set_cwd(path)

    def set_document_path(self, path: str) -> None:
        """Set the source file for relative document links and embedded assets."""
        self._document_path = os.path.abspath(path) if path else ''
        self._document_url = ''

    def set_document_url(self, url: str) -> None:
        """Remote document context, independent of local execution directories."""
        target = QUrl(url)
        if url and (not target.isValid() or target.scheme() not in ('http', 'https') or not target.host()):
            raise ValueError('远程文档需要有效的 HTTP(S) 地址')
        self._document_url = str(url or '')
        self._document_path = ''

    def _on_link_activated(self, href, card_id='') -> None:
        from ui.document_links import resolve_document_link
        if self._document_url:
            from core.markdown.documents import document_url
            target = document_url(href, self._document_url)
            if target:
                self.link_activated.emit(QUrl(self._document_url).resolved(QUrl(target)))
            return
        document_path, project_path = getattr(self, '_document_path', ''), self._project_path
        if card_id:
            from core.ai_module.pending_questions import card_project
            project_path = card_project(card_id) or project_path
            document_path = ''
        target = resolve_document_link(href, document_path, project_path)
        if target.isValid() and not target.isEmpty():
            self.link_activated.emit(target)

    def set_document_provider(self, provider) -> None:
        """注入「整篇文档」供给者（ctx.document 的回查源，渲染范围不变）。

        默认 None：set_markdown 传入的文本自身就是整篇（ai_out / 技能面板 / 帮助
        对话框等整篇渲染场景）。分步编辑的宿主（ScheduleEditor）传入回调（如
        ``document_text()``）——``flow_status`` 调用处要按名回查 ``flowchart_ai``
        定义围栏，而「定义集中在 # 项目任务计划、引用散在各 # 步骤」时步骤内回查
        必落空，预览只能出降级块（真机 second 项目报过「⚠️ 没找到名为 X 的流水线
        定义」）。供给者在每次渲染时求值；返回空或抛异常都回落传入文本。
        """
        self._document_provider = provider

    def _lookup_document(self, text: str) -> str:
        """ctx.document 的取值：供给者优先（跨步骤定义回查），空/异常回落传入文本。"""
        if self._document_provider is None:
            return text
        try:
            return self._document_provider() or text
        except Exception:
            return text

    # ------------------------------------------------------------------
    # Typora 式双击就地编辑（仅 enable_inline_edit 开启的预览实例生效）
    # ------------------------------------------------------------------

    def enable_inline_edit(self, image_paste: bool = True) -> None:
        """开启散文/标题点击原位输入，以及插件/代码的源码编辑。

        开启后给普通文字、插件块、任务列表及代码块注入 data-wb-edit 标记；
        只读预览（ai_out / 技能面板等）不调用本方法，行为与从前完全一致。

        ``image_paste``：同时开启图片粘贴 / 拖入（对齐 Typora：落盘到文档旁的
        ``<文档名>.assets``，插 ``![alt](相对路径)``）。不接提交信号的预览（如模板页的
        评审面）传 False——插了图也没处保存。
        """
        self._inline_edit = True
        if image_paste and getattr(self, '_image_paste', None) is None:
            from ui.preview_image_paste import ImagePasteController
            try:
                self._image_paste = ImagePasteController(self)
            except RuntimeError:
                # 验证脚本里不经 __init__ 的预览桩：没有可连的信号对象，图片粘贴保持关闭
                self._image_paste = None

    def editable_source(self, idx: int) -> dict | None:
        """取可编辑块登记条目（{"kind", "raw", "nth"}）；越界/未开启返回 None"""
        if 0 <= idx < len(self._edit_sources):
            entry = self._edit_sources[idx]
            return entry if entry['kind'] != 'retired' else None
        return None

    @staticmethod
    def find_nth(text: str, needle: str, nth: int) -> int:
        """needle 在 text 里第 nth+1 次出现的起始位置；不足那么多次返回 -1。

        薄委托到 ``core.markdown.prose.find_nth``（共享实现，零 Qt；就地编辑
        提交的定位依据）：同文重复块按登记时的出现序号（nth）定位，两个位置
        嵌一模一样的围栏也不会串。ScheduleEditor._find_nth 直接委托 core 同一
        实现（勿在 ui.markdown_preview 之外经本方法中转——验证脚本会用桩模块
        替换本模块，中转会在槽里炸 RuntimeError 原生中止）。
        """
        from core.markdown.prose import find_nth

        return find_nth(text, needle, nth)

    def _on_edit_block(self, idx: str) -> None:
        """激活指定块；页面按散文或插件类型选择编辑方式。"""
        if not self._inline_edit:
            return
        entry = self.editable_source(int(idx) if idx.isdigit() else -1)
        if entry is None:
            return
        # wbBeginEdit 是模板里的全局函数；raw 经 json.dumps 转成 JS 字符串字面量
        # （runJavaScript 直接求值 JS，不经 <script> 标签解析，无标签逃逸问题）
        self.web.page().runJavaScript(
            f"wbBeginEdit({int(idx)}, {json.dumps('' if entry['kind'] == 'prose-gap' else entry['raw'], ensure_ascii=False)})"
        )

    def _on_edit_preview(self, idx: str, value: str, revision: str) -> None:
        """Render a draft without changing the live page's source/command registry."""
        if not self._inline_edit or not idx.isdigit():
            return
        if self.editable_source(int(idx)) is None:
            return
        renderer = MarkdownPreview.__new__(MarkdownPreview)
        renderer._inline_edit = False
        renderer._code_blocks = []
        renderer._lesson_cache = dict(self._lesson_cache)
        renderer._action_placeholders = {}
        renderer._project_path = self._project_path
        renderer._document_provider = self._document_provider
        try:
            html = renderer._markdown_to_html(value)
        except Exception as exc:
            html = '<p>预览暂不可用：' + _html.escape(str(exc)) + '</p>'
        self.web.page().runJavaScript(
            f"wbUpdateEditPreview({json.dumps(idx)}, {json.dumps(revision)}, "
            f"{json.dumps(html, ensure_ascii=False)})"
        )

    def inline_edit_commit_failed(self, idx: str) -> None:
        """保存失败时保留当前输入，并解除提交锁供用户继续编辑或重试。"""
        if idx.isdigit():
            self.web.page().runJavaScript(f"wbEditCommitFailed({int(idx)})")

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._render_error_bar = QWidget(self)
        error_layout = QHBoxLayout(self._render_error_bar)
        self._render_error_label = QLabel("预览暂时无法显示，内容已保留。", self._render_error_bar)
        self._render_error_label.setWordWrap(True)
        error_layout.addWidget(self._render_error_label, 1)
        retry = QPushButton("重新显示", self._render_error_bar)
        retry.clicked.connect(self._retry_render)
        error_layout.addWidget(retry)
        self._render_error_bar.hide()
        layout.addWidget(self._render_error_bar)
        from ui.components.diagram_web_view import DiagramWebView
        self.web = DiagramWebView(self)
        self.web.examples_requested.connect(self.show_diagram_examples, Qt.ConnectionType.QueuedConnection)
        from ui.preview_link_page import PreviewLinkPage
        link_page = PreviewLinkPage(self.web)
        link_page.link_activated.connect(self._on_link_activated)
        self.web.setPage(link_page)
        # 测试证据轮播使用 file:/// 原图并按步骤惰性加载。卡片页自身也会切到
        # file:/// 临时 HTML；不要依赖 Qt/Chromium 不同版本的默认策略，否则
        # 路径和文件都正确时仍会触发 img.onerror，界面只剩“截图无法加载”。
        self.web.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True
        )
        self.web.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        if self._standard_document:
            self.web.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, False)
        layout.addWidget(self.web)

        # 追踪页面加载状态：加载期间增量 append 的 runJavaScript 会丢，须等页面就绪
        self.web.loadStarted.connect(self._on_web_load_started)
        self.web.loadFinished.connect(self._on_web_load_finished)
        self.web.renderProcessTerminated.connect(self._on_render_process_terminated)

        # 安装事件过滤器，捕获键盘快捷键
        self.web.installEventFilter(self)

        # 设置 WebChannel，用于 JS 与 Python 通信
        self._channel = QWebChannel(self)
        self._bridge = _JsBridge(self)
        self._bridge.ai_append_requested.connect(self.ai_append_requested, Qt.ConnectionType.QueuedConnection)
        self._bridge.execute_with_code_requested.connect(self._on_execute_clicked)
        self._bridge.ask_user_answered.connect(self.ask_user_answered)
        self._bridge.permission_answered.connect(self.permission_answered)
        self._bridge.change_answered.connect(self.change_answered)
        self._bridge.task_toggle_requested.connect(self.task_toggle_requested)
        # Return from WebEngine/WebChannel before entering a native modal loop.
        # A child WebEngine preview cannot finish loading inside that IPC callback.
        self._bridge.task_context_requested.connect(self._on_task_context, Qt.ConnectionType.QueuedConnection)
        self._bridge.view_analysis_requested.connect(self._view_source_analysis)
        self._bridge.session_cards_requested.connect(self.session_cards_requested)
        self._bridge.link_activated.connect(self._on_link_activated)
        self._bridge.task_edit_requested.connect(self._on_task_edit)
        self._bridge.plugin_context_requested.connect(self._on_plugin_context, Qt.ConnectionType.QueuedConnection)
        self._bridge.flow_toggle_requested.connect(self.flow_toggle_requested)
        self._bridge.flow_inspect_requested.connect(self._on_flow_inspect_view)
        self._bridge.flow_run_requested.connect(self._on_flow_run_view)
        self._bridge.flow_restart_requested.connect(
            lambda name, task, viewport: self._on_flow_run_view(name, task, viewport, restart=True))
        self._bridge.loop_action_requested.connect(self.loop_action_requested)
        self._bridge.task_run_requested.connect(self.task_run_requested)
        self._bridge.task_followup_save_requested.connect(self.task_followup_save_requested)
        self._bridge.archify_open_requested.connect(self.archify_open_requested)
        self._bridge.pending_process_requested.connect(self.pending_process_requested)
        self._bridge.pending_ignore_requested.connect(self.pending_ignore_requested)
        self._bridge.card_analysis_requested.connect(self._refresh_card_analysis, Qt.ConnectionType.QueuedConnection)
        self._bridge.human_task_requested.connect(self._open_human_task, Qt.ConnectionType.QueuedConnection)
        self._bridge.pending_delete_requested.connect(self.pending_delete_requested)
        self._bridge.pending_repro_requested.connect(self.pending_repro_requested)
        # 双击编辑：进入编辑由预览自己注入 textarea（宿主不参与）；提交才上报宿主
        self._bridge.edit_block_requested.connect(self._on_edit_block)
        self._bridge.edit_block_drafted.connect(self.edit_block_drafted)
        self._bridge.edit_block_cancelled.connect(self.edit_block_cancelled)
        self._bridge.edit_block_committed.connect(self.edit_block_committed)
        self._bridge.edit_preview_requested.connect(self._on_edit_preview)
        # 图片粘贴 / 拖入：页面只报插入点，落盘在宿主（ui/preview_image_paste.py）
        self._bridge.image_paste_requested.connect(self.image_paste_requested)
        # 预览内部执行：⏹ 停止按钮
        self._bridge.exec_stop_requested.connect(self._on_exec_stop_requested)
        self._bridge.exec_delete_requested.connect(self._on_exec_delete_requested)
        # hljs 语言分包按需注入：页面发现未注册语言时请求（只读本地文件）
        self._bridge.hljs_lang_requested.connect(self._on_hljs_lang_requested)
        # mermaid 惰性注入：页面发现 ```mermaid 块时请求（只读本地文件）
        self._bridge.mermaid_requested.connect(self._on_mermaid_requested)
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        # 基础 HTML 模板（CDN 资源改为内联本地副本，见模块顶部 _read_asset 说明）
        self._html_template = (
            """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>@@GITHUB_MARKDOWN_CSS@@</style>
    <style>@@HIGHLIGHT_GITHUB_CSS@@</style>
    <style>@@MARKDOWN_BASE_CSS@@</style>
    <style id="wb-user-css">@@USER_CSS@@</style>
    <script>@@HIGHLIGHT_JS@@</script>
    <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
    <script>
        // 初始化 WebChannel
        var bridge = null;
        new QWebChannel(qt.webChannelTransport, function(channel) {
            bridge = channel.objects.bridge;
            wbFlushLinkRequests();
            if (document.querySelector('pre[data-wb-mermaid="pending"]')) {
                wbRequestMermaid();
            }
        });

        // 代码块执行按钮点击处理：读取编辑后的代码内容，传回 Python
        function onExecClicked(index, terminalType) {
            if (!bridge) return;
            // 优先读取可编辑代码块的当前内容；读取失败则回退到原始缓存
            var codeEl = document.getElementById('code-' + index);
            var code = codeEl ? codeEl.innerText : '';
            bridge.onExecuteClicked(index, terminalType, code);
        }

        @@EXEC_RESULTS_JS@@

        // ===== 视口感知的代码高亮（Typora 式懒装饰，勿回退成整页 highlightAll）=====
        // 1.7MB 的 ai_out.md 一次几百个代码块，整页高亮会把首渲染拖到秒级：
        // 只装饰滚进视口（含上下缓冲）的块；滚动未静止（距上次滚动事件 <60ms，
        // Typora isScrolling 判据）时推迟，滚动帧率优先；无 IntersectionObserver
        // 的环境整页直亮（回退为旧行为，不比旧版差）。
        var wbLastScrollTs = 0;
        window.addEventListener('scroll', function() {
            wbLastScrollTs = Date.now();
        }, { passive: true, capture: true });

        function wbIsScrolling() {
            return (Date.now() - wbLastScrollTs) < 60;
        }

        // 空闲调度（Typora requestSmartSchedule 思路）：先让出一帧再进 idle，
        // 带 timeout 保证总会执行；无 requestIdleCallback 的环境退化为 setTimeout。
        function wbSmartSchedule(fn, minDelay, timeout) {
            var ric = window.requestIdleCallback || function(cb) {
                return setTimeout(function() { cb({ didTimeout: true }); }, 1);
            };
            setTimeout(function() {
                ric(fn, { timeout: timeout || 200 });
            }, minDelay || 0);
        }

        // 语言分包按需注入的页面侧负缓存：同一语言只问宿主一次（无论成败）
        var wbLangRequested = {};

        function wbLangOf(el) {
            var m = (el.className || '').match(/language-([A-Za-z0-9_+#-]+)/);
            return m ? m[1].toLowerCase() : '';
        }

        function wbBlocksOfLang(lang) {
            var alias = (lang || '').toLowerCase();
            var blocks = document.querySelectorAll('pre code:not(.hljs)');
            var hit = [];
            for (var i = 0; i < blocks.length; i++) {
                if (wbLangOf(blocks[i]) === alias) hit.push(blocks[i]);
            }
            return hit;
        }

        function wbHighlightBlock(el) {
            if (!el || el.classList.contains('hljs')) return;
            if (typeof hljs === 'undefined') return;
            // Mermaid 块走渲染管线而非 hljs（资产缺失时 wbMermaidMissing 置位，
            // 落回普通代码块高亮——源码保持可双击编辑）
            if (!wbMermaidMissing && wbLangOf(el) === 'mermaid') {
                var preM = el.closest('pre');
                if (preM && !preM.getAttribute('data-wb-mermaid')) {
                    preM.setAttribute('data-wb-mermaid', 'pending');
                }
                if (window.mermaid) wbRenderMermaid();
                else wbRequestMermaid();
                return;
            }
            var lang = wbLangOf(el);
            if (lang && !hljs.getLanguage(lang)) {
                // 未注册语言：请宿主从 ui/markdown_assets/hljs_langs/ 注入分包，
                // 命中后 wbApplyHljsLang 回来补亮；无此语言时
                // wbHljsLangUnavailable 回退自动检测（与旧版行为一致）。
                if (!wbLangRequested[lang]) {
                    wbLangRequested[lang] = true;
                    if (bridge && typeof bridge.requestHljsLang === 'function') {
                        try { bridge.requestHljsLang(lang); } catch (err) {}
                    }
                }
                return;
            }
            hljs.highlightElement(el);
        }

        // 宿主注入语言包后回调：把该语言的待高亮块补亮（含触发请求的那块）
        function wbApplyHljsLang(lang) {
            if (typeof hljs === 'undefined') return;
            wbBlocksOfLang(lang).forEach(function(el) {
                hljs.highlightElement(el);
            });
        }

        // 宿主无该语言分包：回退整块自动检测高亮（旧版 highlightAll 的行为）
        function wbHljsLangUnavailable(lang) {
            if (typeof hljs === 'undefined') return;
            wbBlocksOfLang(lang).forEach(function(el) {
                hljs.highlightElement(el);
            });
        }

        // ------------------------------------------------------------------
        // Mermaid 惰性渲染：```mermaid 保持普通代码块（不注册插件，源码双击
        // 可编辑），块进入视口才请宿主注入本地 mermaid.min.js。页面级负缓存：
        // 无论注入成败，每页只请求一次（对齐 wbLangRequested 思路）。
        // ------------------------------------------------------------------
        var wbMermaidRequested = false;
        var wbMermaidMissing = false;

        function wbRequestMermaid() {
            if (window.mermaid) { wbRenderMermaid(); return; }
            if (wbMermaidMissing || wbMermaidRequested) return;
            if (bridge && typeof bridge.requestMermaid === 'function') {
                wbMermaidRequested = true;
                try { bridge.requestMermaid(); }
                catch (err) { wbMermaidRequested = false; }
            }
        }

        // 宿主无 mermaid.min.js：pending 块回退普通代码块高亮（hljs 自动检测），
        // 之后发现的 mermaid 块也直接按普通块处理（不再请求）。
        function wbMermaidUnavailable() {
            wbMermaidMissing = true;
            var pend = document.querySelectorAll('pre[data-wb-mermaid="pending"]');
            for (var i = 0; i < pend.length; i++) {
                pend[i].setAttribute('data-wb-mermaid', 'plain');
                var code = pend[i].querySelector('code');
                if (code && typeof hljs !== 'undefined') hljs.highlightElement(code);
            }
        }

        // 宿主注入 mermaid + 初始化完成后回调：逐个渲染 pending 块。
        // 成功 = svg 装入 .wb-mermaid 容器 + data-wb-edit 从 pre 迁到容器
        //（双击渲染出的图仍走原就地编辑回路）+ 源码 pre 隐藏；
        // 失败 = 红提示块插在 pre 前，pre 保持原位可双击修语法（修复后随
        // 整页重渲重新走渲染管线）。
        function wbRenderMermaid() {
            // esbuild 打包的 mermaid 在个别时刻会出现「对象在、render 未挂上」的
            // 中间态（真机控制台报 Uncaught TypeError: window.mermaid.render is
            // not a function）：没加载→走请求；加载了但没有 render→按不可用降级
            // 普通代码块，绝不抛未捕获异常。
            if (!window.mermaid) { wbRequestMermaid(); return; }
            if (typeof window.mermaid.render !== 'function') { wbMermaidUnavailable(); return; }
            var pend = document.querySelectorAll('pre[data-wb-mermaid="pending"]');
            for (var i = 0; i < pend.length; i++) {
                (function(pre) {
                    // Claim the block before the asynchronous render; another visible
                    // diagram may re-enter this function while Mermaid is still busy.
                    pre.setAttribute('data-wb-mermaid', 'rendering');
                    var code = pre.querySelector('code');
                    var uid = 'wb-mermaid-' + Math.random().toString(36).slice(2, 10);
                    var source = code ? code.textContent : '';
                    // 先 parse 再 render：render 的拒绝只有通用「Syntax error in text」，
                    // parse 的异常带行号与期望记号（真机事故 2026-11-20：边标签未加引号
                    // 的括号导致整图不渲染，用户只能看到一句通用报错无从下手）。
                    var preflight = (typeof window.mermaid.parse === 'function')
                        ? window.mermaid.parse(source) : Promise.resolve(true);
                    preflight.then(function() {
                        return window.mermaid.render(uid, source);
                    }).then(function(result) {
                        var svg = (result && result.svg) ? result.svg : String(result);
                        var box = document.createElement('div');
                        box.className = 'wb-mermaid';
                        box.innerHTML = svg;
                        var editIdx = pre.getAttribute('data-wb-edit');
                        if (editIdx !== null && editIdx !== '') {
                            box.setAttribute('data-wb-edit', editIdx);
                            pre.removeAttribute('data-wb-edit');
                        }
                        pre.parentNode.insertBefore(box, pre);
                        pre.setAttribute('data-wb-mermaid', 'done');
                        pre.classList.add('wb-mermaid-source');
                    }).catch(function(error) {
                        pre.setAttribute('data-wb-mermaid', 'failed');
                        var err = document.createElement('div');
                        err.className = 'mermaid-error';
                        var detail = error && error.message ? String(error.message) : String(error);
                        detail = detail.split('\\n')[0].slice(0, 160);
                        err.textContent = '⚠️ Mermaid 渲染失败：' + detail
                            + '——双击源码修正后重试';
                        err.title = detail;
                        if (pre.parentNode) pre.parentNode.insertBefore(err, pre);
                    });
                })(pend[i]);
            }
        }

        // 高亮工作队列：每片 ≤8ms、滚动未静止时整队推迟、空闲续跑——
        // 首屏几十个可见块也不会产生一个长任务卡住交互。
        var wbHlQueue = [];
        var wbHlPumpArmed = false;

        function wbHlPump() {
            if (wbIsScrolling()) { setTimeout(wbHlPump, 60); return; }
            var t0 = Date.now();
            while (wbHlQueue.length && (Date.now() - t0) < 8) {
                wbHighlightBlock(wbHlQueue.shift());
            }
            if (wbHlQueue.length) { wbSmartSchedule(wbHlPump, 16, 200); }
            else { wbHlPumpArmed = false; }
        }

        function wbEnqueueHighlight(el) {
            wbHlQueue.push(el);
            if (!wbHlPumpArmed) {
                wbHlPumpArmed = true;
                wbSmartSchedule(wbHlPump, 0, 120);
            }
        }

        var wbHlObserver = null;
        if (typeof IntersectionObserver !== 'undefined') {
            wbHlObserver = new IntersectionObserver(function(entries) {
                entries.forEach(function(entry) {
                    if (!entry.isIntersecting) return;
                    wbHlObserver.unobserve(entry.target);
                    wbEnqueueHighlight(entry.target);
                });
            }, { rootMargin: '600px 0px' });
        }

        // 登记并装饰未高亮的代码块：整页渲染（DOMContentLoaded）与增量追加
        // （宿主 _inject_dom）共用入口。data-wb-hl 防重复登记；已带 hljs 类的
        // 差异块（tool_diff）被选择器天然排除，不会被二次高亮。
        function wbDecorateCode() {
            if (typeof hljs === 'undefined') return;
            var blocks = document.querySelectorAll(
                'pre code:not(.hljs):not([data-wb-hl])');
            if (!wbHlObserver) {
                // 无 IO 环境：直接高亮——走 wbHighlightBlock 单点（mermaid
                // 守卫同样生效），不走队列
                for (var i = 0; i < blocks.length; i++) {
                    wbHighlightBlock(blocks[i]);
                }
                return;
            }
            for (var j = 0; j < blocks.length; j++) {
                blocks[j].setAttribute('data-wb-hl', '1');
                wbHlObserver.observe(blocks[j]);
            }
        }

        // 首渲染遮罩揭开：<body> 初始带 wb-before-first-render（内容 opacity:0），
        // 宿主在 loadFinished + fonts.ready 后调它；CSS 里另有 1.6s 自动揭开的
        // 兜底动画，JS 全挂也不会永久空白。
        function wbReveal() {
            if (document.body && document.body.classList) {
                document.body.classList.remove('wb-before-first-render');
            }
        }

        // 输出页打开或首次追加时启用跟随；用户翻阅历史后暂停跟随。
        function wbEnableOutputFollow() {
            if (window._wb_listen) return;
            window._wb_listen = true;
            window._wb_follow = true;
            window.addEventListener('scroll', function() {
                var sh = document.body.scrollHeight || document.documentElement.scrollHeight;
                var st = window.pageYOffset || document.documentElement.scrollTop || document.body.scrollTop;
                var vh = window.innerHeight || document.documentElement.clientHeight;
                window._wb_follow = (st + vh) >= (sh - 200);
            }, { passive: true });
        }

        // 页面加载完成后装饰代码（视口感知，见 wbDecorateCode）
        document.addEventListener("DOMContentLoaded", function() {
            wbDecorateCode();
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
                // 优先 data-raw 原文（markdown 渲染/折叠后 innerText 与落盘记录
                // 必然失配，答复按 question 原文配对）；读不到再退 innerText
                var qtext = qtextEl ? (qtextEl.getAttribute('data-raw') || qtextEl.innerText) : '';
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
            // 非阻塞卡片：作答后当场点亮「▶ 立即处理」（此前是置灰的）
            var proc = block.querySelector('.pending-process');
            if (proc) proc.classList.remove('disabled');
        }

        // 非阻塞卡片：「▶ 立即处理」——把已确认的答复当场交给 AI（由宿主决定能否起 run）
        function onPendingProcess(btn) {
            var block = btn.closest('.ask-user-block');
            if (!block) return;
            if (btn.classList.contains('disabled')) return;
            if (bridge) { bridge.onPendingProcess(block.id.replace('ask-', '')); }
        }

        // 非阻塞卡片：「🗑 删除」——用户主动丢弃（宿主删记录 + 移除卡片）
        function onPendingIgnore(btn) {
            var block = btn.closest('.ask-user-block');
            if (block && bridge) bridge.onPendingIgnore(block.id.replace('ask-', ''));
        }

        function onPendingDelete(btn) {
            var block = btn.closest('.ask-user-block');
            if (!block) return;
            if (bridge) { bridge.onPendingDelete(block.id.replace('ask-', '')); }
        }

        // 非阻塞卡片：「🔄 复现」——resume 该卡片所在会话、把 AI 留下的复现
        // 指令发给 AI 重现该场景。不设守卫（镜像删除：作答前后都可再复现）。
        function onPendingRepro(btn) {
            var block = btn.closest('.ask-user-block');
            if (!block) return;
            if (bridge) { bridge.onPendingRepro(block.id.replace('ask-', '')); }
        }

        // 权限卡片：一键 允许/拒绝（可选「本次运行内全部允许」），就地锁定并回传 Python
        function onPermissionSelect(btn, allow) {
            var block = btn.closest('.permission-block');
            if (!block || block.classList.contains('answered')) return;
            var rid = block.id.replace('perm-', '');
            var cb = block.querySelector('.perm-always-check');
            var always = !!(cb && cb.checked);
            block.classList.add('answered');
            var note = document.createElement('div');
            note.className = 'perm-note';
            note.textContent = allow ? ('✅ 已允许' + (always ? '（本次运行内全部允许）' : '')) : '❌ 已拒绝';
            block.appendChild(note);
            if (bridge) {
                bridge.onPermissionAnswered(rid, JSON.stringify({allow: !!allow, always: always}));
            }
        }

        @@CHANGE_CARDS_JS@@
        @@FLOW_ROUTING_JS@@

        // 任务列表状态：下拉框直选目标状态（选项顺序与标签由 Python 注入，勿硬编码）
        var TASK_STATUS_ORDER = @@TASK_STATUS_ORDER@@;
        var TASK_STATUS_LABELS = @@TASK_STATUS_LABELS@@;
        window.TASK_STATUS_ORDER = TASK_STATUS_ORDER;
        window.TASK_STATUS_LABELS = TASK_STATUS_LABELS;
        function wbScrollAnchor(el) {
            return JSON.stringify({
                y: Math.round(window.scrollY || 0),
                idx: String((el && el.dataset && el.dataset.wbEdit) || ''),
                top: Math.round(el && el.getBoundingClientRect ? el.getBoundingClientRect().top : 0)
            });
        }
        @@PREVIEW_CONTEXT_MENU_JS@@

        function onTaskStatusChange(sel) {
            if (sel.getAttribute('data-instance-edit') === 'loop') { onLoopNodeStatus(sel); return; }
            if (sel.closest('[data-plugin-instance]') || sel.disabled) return;
            if (!bridge) return;
            var title = sel.getAttribute('data-title') || '';
            var status = sel.value || '';
            if (title && status) bridge.onTaskToggle(title, status);
        }

        // 流水线（flowchart_ai）节点状态：同样由 Python 注入选项顺序与标签
        var FLOW_STATUS_ORDER = @@FLOW_STATUS_ORDER@@;
        var FLOW_STATUS_LABELS = @@FLOW_STATUS_LABELS@@;
        var FLOW_NOT_SUBMITTED = @@FLOW_NOT_SUBMITTED@@;
        window.FLOW_STATUS_ORDER = FLOW_STATUS_ORDER;
        window.FLOW_STATUS_LABELS = FLOW_STATUS_LABELS;
        window.FLOW_NOT_SUBMITTED = FLOW_NOT_SUBMITTED;
        // 定位「这次调用」：状态按调用处存——同一条流水线被多个任务引用时，
        // 流水线名之外还必须带上归属任务标题，否则会改错那个调用处。
        // 元素自身先查（清单行/按钮都带 data-flow-*），再回退到最近的 .flow-block。
        function flowOwner(el) {
            var scope = (el && el.closest) ? el.closest('[data-flow-name]') : null;
            var src = (el && el.getAttribute && el.getAttribute('data-flow-name')) ? el : scope;
            if (!src || !src.getAttribute) return { name: '', task: '' };
            return {
                name: src.getAttribute('data-flow-name') || '',
                task: src.getAttribute('data-flow-task') || ''
            };
        }

        function onFlowStatusChange(sel) {
            if (sel.getAttribute('data-instance-edit') === 'loop') { onLoopNodeStatus(sel); return; }
            if (sel.closest('[data-plugin-instance]') || sel.disabled) return;
            if (!bridge) return;
            var nodeId = sel.getAttribute('data-node-id') || '';
            var status = sel.value || '';
            var owner = flowOwner(sel);
            if (nodeId && status) bridge.onFlowToggle(owner.name, owner.task, nodeId, status);
        }

        // 输出归属：同项目并发 AI run 共享本页面，每段输出要落进**自己那条 run**
        // 的分组体（.ai-run-body），没有分组（run 未开启分组 / 已收尾）则退回容器。
        // 与 flowOwner 同构：Python 侧按 data-run-id 定位，JS 侧一次查表。
        function wbAppendTarget(runId) {
            if (runId) {
                var body = document.querySelector(
                    '.ai-run-group[data-run-id="' + runId + '"] .ai-run-body');
                if (body) return body;
            }
            return document.getElementById('content-container');
        }

        // 阶段按 run 的容器独立维护；只合并相邻同阶段，保留分析/开发交替顺序。
        var AI_PHASE_TITLES = @@AI_PHASE_TITLES@@;
        function wbAppendPhaseNode(root, node) {
            if (!root._phaseBody && !root.dataset.outputPhase) {
                var tail = root.lastElementChild;
                if (tail && tail.classList.contains('ai-phase')) {
                    root._phaseBody = tail.querySelector('.ai-phase-body');
                    root.dataset.outputPhase = tail.classList.contains('ai-phase-analysis') ? 'analysis' :
                        (tail.classList.contains('ai-phase-development') ? 'development' : 'summary');
                }
            }
            var match = node.nodeType === 8 && node.nodeValue.trim().match(/^AI_PHASE:(analysis|development|summary|plain)$/);
            if (match) {
                var phase = match[1];
                if (root.dataset.outputPhase === phase) return;
                if (root._phaseBody && root.dataset.outputPhase === 'analysis')
                    root._phaseBody.parentElement.open = false;
                root.dataset.outputPhase = phase;
                root._phaseBody = null;
                if (phase === 'plain') return;
                var group = document.createElement(phase === 'analysis' ? 'details' : 'section');
                group.className = 'ai-phase ai-phase-' + phase;
                if (phase === 'analysis') group.open = true;
                if (AI_PHASE_TITLES[phase]) {
                    var heading = document.createElement(phase === 'analysis' ? 'summary' : 'h3');
                    heading.textContent = AI_PHASE_TITLES[phase];
                    group.appendChild(heading);
                }
                var body = document.createElement('div');
                body.className = 'ai-phase-body';
                group.appendChild(body);
                root.appendChild(group);
                root._phaseBody = body;
                return;
            }
            // 新 run 容器始终留在根层。
            if (node.nodeType === 1 && node.classList.contains('ai-run-group')) root.appendChild(node);
            else (root._phaseBody || root).appendChild(node);
        }

        // 「▶ 执行流程」：把流水线名 + 任务标题交回宿主，由宿主执行器按拓扑序逐节点跑
        // （两处按钮共用：调用处块头部 / 定义块头部 + 引用它的任务卡片）
        function onLoopActionClick(btn) {
            if (!btn) return;
            var key = btn.getAttribute('data-loop-key');
            if (!bridge || typeof bridge.onLoopAction !== 'function') {
                wbLoopFeedback(key, '执行通道尚未就绪，请等待页面加载完成；若持续出现，请刷新预览或重启应用。');
                return;
            }
            wbLoopFeedback(key, '已发送请求，等待宿主响应…');
            var block = btn.closest('[data-loop-preview]');
            block.dataset.loopAwaiting = 'true';
            try {
                bridge.onLoopAction(key, btn.getAttribute('data-loop-action'));
            } catch (error) {
                wbLoopFeedback(key, '无法发送执行请求：' + error.message);
            }
            setTimeout(function() {
                if (block.isConnected && block.dataset.loopAwaiting === 'true')
                    wbLoopFeedback(key, '宿主尚未响应，请检查当前项目和应用日志；未自动重复提交。');
            }, 10000);
        }
        // 循环块里每一项的执行内容（flowchart 的节点图）放在 <summary> 里，折叠时也直接看得到。
        // 点图里的节点不能顺带折叠这一项：<summary> 的折叠是这次点击的「默认动作」，stopPropagation 拦不住，
        // 只能取消默认动作；链接 / 按钮 / 下拉框不取消，它们自己的点击照常生效（它们本来也不会触发折叠）。
        function wbLoopGraphClick(event) {
            event.stopPropagation();
            var target = event.target;
            if (!target || !target.closest) return;
            var nearest = target.closest('a, button, input, select, textarea');
            // 图里自己带的折叠块（summary）：它该照常开合；循环项本身的 summary（.loop-item-heading）不算
            var fold = target.closest('summary');
            if (nearest || (fold && !fold.classList.contains('loop-item-heading'))) return;
            event.preventDefault();
        }
        // 循环块里每一项自己的图 / 任务清单上改节点状态：这一项的序号 + 节点名交给循环的宿主处理
        // （和标题上的入口走同一条通道；宿主写盘后就地刷新这一块）。名称前加 ~ 表示它是名字不是序号。
        function onLoopNodeStatus(sel) {
            var item = sel.closest('[data-loop-row]');
            var block = sel.closest('[data-loop-preview]');
            if (!item || !block) return;
            var status = sel.value || '';
            var name = sel.getAttribute('data-node-id') || sel.getAttribute('data-title') || '';
            // 宿主写完才生效：先把下拉框拨回原样，免得看着像已经存上
            sel.value = sel.dataset.savedState || sel.value;
            sel.dataset.loopKey = block.dataset.loopPreview;
            sel.dataset.loopAction = 'edit:' + item.dataset.loopRow + ':~' + encodeURIComponent(name) + ':' + status;
            onLoopActionClick(sel);
        }
        function wbCardAnalysis(button) {
            if (bridge) bridge.onCardAnalysis(button.closest('.ask-user-block').id.replace('ask-', ''));
        }
        function wbHumanTask(button) {
            if (bridge) bridge.onHumanTask(button.closest('.ask-user-block').id.replace('ask-', ''));
        }
        function wbLoopFeedback(key, text) {
            document.querySelectorAll('[data-loop-preview]').forEach(function(block) {
                if (block.dataset.loopPreview !== key) return;
                block.dataset.loopAwaiting = 'false';
                var label = block.querySelector('[data-loop-feedback]');
                if (label) label.textContent = text;
            });
        }
        function wbLoopSelect(btn, index) {
            var block = btn.closest('[data-loop-preview]');
            block.querySelectorAll('[data-loop-repository]').forEach(function(el) {
                el.style.display = Number(el.dataset.loopRepository) === index ? 'block' : 'none';
            });
        }
        function wbLoopProgress(key, rows, note) {
            var labels = {ai_done:'已完成', running:'执行中', failed:'失败', pending:'未开始', cancelled:'已停止'};
            document.querySelectorAll('[data-loop-preview]').forEach(function(block) {
                if (block.dataset.loopPreview !== key) return;
                // 块顶的说明行（已载入最近记录 / 提示词改过……）也就地更新
                if (note) {
                    var noteEl = block.querySelector('[data-loop-note]');
                    if (noteEl && noteEl.textContent !== note) noteEl.textContent = note;
                }
                rows.forEach(function(row, i) {
                    var tr = block.querySelector('[data-loop-row="'+i+'"]');
                    var graph = block.querySelector('[data-loop-repository="'+i+'"]');
                    if (!tr || !graph) return;
                    var inner = graph.querySelector('[data-loop-document]');
                    if (inner && row.document !== undefined && inner._lastHTML !== row.document) {
                        var expanded = Array.from(inner.querySelectorAll('details')).map(function(el) { return el.open; });
                        // 正开着某个节点的详情（用户对着它改状态）：内容换完把同一个节点的详情重新打开
                        var openDetail = inner.querySelector('.flow-detail[data-open]:not([hidden])');
                        var openNode = openDetail ? openDetail.getAttribute('data-open') : '';
                        inner.innerHTML = row.document;
                        inner.querySelectorAll('details').forEach(function(el, n) { if (n < expanded.length) el.open = expanded[n]; });
                        if (openNode && typeof onFlowNodeClick === 'function') {
                            var card = inner.querySelector('.flow-node[data-node-id="' + CSS.escape(openNode) + '"]');
                            if (card) onFlowNodeClick(card);
                        }
                        inner._lastHTML = row.document;
                    }
                    tr.querySelector('[data-loop-status]').textContent = row.status_label || labels[row.status] || row.status;
                    tr.querySelector('[data-loop-count]').textContent = row.step+'/'+row.states.length;
                    var completed = tr.querySelector('[data-loop-completed]');
                    if (completed) completed.textContent = '上次完成：' + (row.completed_at || '暂无记录');
                    var results = graph.querySelector('[data-loop-results]');
                    // 只在内容变了时重设：做完的项结论很长，每次轮询整块重设会让页面反复重排
                    if (row.results_html !== undefined) {
                        if (results._lastHTML !== row.results_html) {
                            results.innerHTML = row.results_html || '<p>暂无结论，执行后会显示在这里。</p>';
                            results._lastHTML = row.results_html;
                        }
                    }
                    else results.textContent = row.results;
                });
            });
        }
        setInterval(function() {
            if (typeof bridge === 'undefined' || !bridge) return;
            document.querySelectorAll('[data-loop-preview]').forEach(function(block) {
                bridge.onLoopAction(block.dataset.loopPreview, 'refresh');
            });
        }, 1500);
        function onFlowRunClick(btn, restart) {
            if (!btn) return;
            if (btn.closest('[data-plugin-instance]') || btn.disabled) return;
            var owner = flowOwner(btn);
            if (owner.name && bridge) {
                var viewport = wbScrollAnchor(btn.closest('[data-wb-edit]') || btn);
                if (restart) bridge.onFlowRestart(owner.name, owner.task, viewport);
                else bridge.onFlowRun(owner.name, owner.task, viewport);
            }
        }

        // 「▶ 本地执行」：本地执行任务的按钮（宿主直接跑任务正文里的命令围栏，
        // 不经 AI）；按钮带 data-task-title，交给宿主按标题定位任务
        function onTaskRunClick(btn) {
            if (!btn) return;
            if (btn.closest('[data-plugin-instance]') || btn.disabled) return;
            var title = btn.getAttribute('data-task-title') || '';
            if (title && bridge) bridge.onTaskRun(title);
        }

        // 「💬 追问」：点开就在任务卡下方展开内联输入框（2026-11-24 用户拍板
        // 「不要用弹窗，直接在下面展开一个输入框」），提交经宿主发起追问 run，
        // AI 处理后自动回填结论并更新状态。按 data-task-title 定位。
        function onTaskFollowupClick(btn) {
            if (!btn) return;
            if (btn.closest('[data-plugin-instance]') || btn.disabled) return;
            var item = btn.closest('.task-item');
            if (!item) return;
            var existing = item.nextElementSibling;
            if (existing && existing.classList && existing.classList.contains('task-followup-form')) {
                existing.remove();  // 再点一次 = 收起
                return;
            }
            document.querySelectorAll('.task-followup-form').forEach(function(n){ n.remove(); });
            var title = btn.getAttribute('data-task-title') || '';
            if (!title) return;
            var box = document.createElement('div');
            box.className = 'task-followup-form';
            box.setAttribute('contenteditable', 'false');
            ['click', 'dblclick', 'mousedown', 'keydown'].forEach(function(type) {
                box.addEventListener(type, function(e) { e.stopPropagation(); });
            });
            var head = document.createElement('div');
            head.className = 'task-followup-head';
            head.textContent = '💬 追问「' + title + '」';
            box.appendChild(head);
            var input = document.createElement('textarea');
            input.placeholder = '输入追问内容；保存后随下次「任务列表」分析一并带给 AI…';
            // 预填已保存的追问：只认按钮上的 data-followup（宿主按正文里的「💬 追问」
            // 引用块生成）。此前是扫正文里第一个引用块的文字，拿到的是「🤖 AI 结论」，
            // 把 AI 回复填进了追问框（2026-11-28 用户纠正：追问就是追问）。
            input.value = btn.getAttribute('data-followup') || '';
            box.appendChild(input);
            var actions = document.createElement('div');
            actions.className = 'task-followup-actions';
            var cancel = document.createElement('button');
            cancel.type = 'button'; cancel.textContent = '收起';
            cancel.onclick = function() { box.remove(); };
            var send = document.createElement('button');
            // 2026-11-24 语义修正（用户纠正）：追问**不直接发起 AI run**——仅保存
            // 到任务正文（引用块），随下次「勾选任务列表」的 AI 分析一并带入；
            // AI 回填结论时追问块自动清除。
            send.type = 'button'; send.textContent = '保存追问'; send.className = 'task-followup-send';
            send.onclick = function() {
                var question = (input.value || '').trim();
                if (!question) { input.focus(); return; }
                if (bridge) bridge.onTaskFollowupSave(title, question);
                box.remove();
            };
            actions.appendChild(cancel);
            actions.appendChild(send);
            box.appendChild(actions);
            item.after(box);
            input.focus();
        }

        // 「🖼 弹出」：archify 引用卡按钮（图已内嵌 iframe，这是弹出路径；
        // data-archify-path = 自包含 HTML 绝对路径），宿主在独立查看器窗口打开
        function onArchifyOpenClick(btn) {
            if (!btn) return;
            if (btn.closest('[data-plugin-instance]') || btn.disabled) return;
            var p = btn.getAttribute('data-archify-path') || '';
            if (p && bridge) bridge.onArchifyOpen(p);
        }

        // 流水线节点内容：**悬浮看浮层（只读）、点击固定在块下方详情区**
        // 内容本体是节点里 hidden 的 .flow-node-content 载荷；详情区是「移进去」（不是克隆），
        // 关掉时移回原节点——这样常驻 DOM 里的下拉框/队列任务始终只有一份，不会双写。
        var flowPopover = null;
        function flowPopoverEl() {
            if (!flowPopover || !flowPopover.parentNode) {
                flowPopover = document.createElement('div');
                flowPopover.className = 'flow-popover';
                document.body.appendChild(flowPopover);
            }
            return flowPopover;
        }
        function flowPayloadOf(node) {
            return node ? node.querySelector('.flow-node-content') : null;
        }
        function onFlowNodeEnter(node) {
            var payload = flowPayloadOf(node);
            if (!payload) return;  // 内容已被固定在详情区 → 不再弹浮层
            var pop = flowPopoverEl();
            pop.innerHTML = '';
            var clone = payload.cloneNode(true);
            // 浮层挂在 body 下，必须携带原调用处，状态修改才不会丢失归属。
            var owner = flowOwner(node);
            clone.setAttribute('data-flow-name', owner.name);
            clone.setAttribute('data-flow-task', owner.task);
            clone.removeAttribute('hidden');
            pop.appendChild(clone);
            pop.style.display = 'block';
            var rect = node.getBoundingClientRect();
            var w = pop.offsetWidth;
            var h = pop.offsetHeight;
            var left = rect.right + 12;
            if (left + w > window.innerWidth - 8) left = Math.max(8, rect.left - w - 12);
            var top = rect.top - 6;
            if (top + h > window.innerHeight - 8) top = Math.max(8, window.innerHeight - h - 8);
            pop.style.left = left + 'px';
            pop.style.top = top + 'px';
        }
        function onFlowNodeLeave(node) {
            if (!flowPopover) return;
            flowPopover.style.display = 'none';
            flowPopover.innerHTML = '';
        }
        function flowCloseDetail(block) {
            if (!block) return;
            var detail = block.querySelector('.flow-detail');
            if (!detail) return;
            var body = detail.querySelector('.flow-detail-body');
            var payload = body ? body.querySelector('.flow-node-content') : null;
            if (payload) {
                if (payload.__flowOwner) payload.__flowOwner.appendChild(payload);
                payload.setAttribute('hidden', 'hidden');
                payload.__flowOwner = null;
            }
            if (body) body.innerHTML = '';
            detail.setAttribute('data-open', '');
            detail.setAttribute('hidden', 'hidden');
            var pinned = block.querySelectorAll('.flow-node-pinned');
            for (var i = 0; i < pinned.length; i++) pinned[i].classList.remove('flow-node-pinned');
        }
        function onFlowDetailClose(el) {
            flowCloseDetail(el && el.closest ? el.closest('.flow-block') : null);
        }
        function onFlowNodeClick(node) {
            onFlowNodeLeave(node);  // 点开时先收掉跟随浮层（内容改由详情区承载）
            var block = node && node.closest ? node.closest('.flow-block') : null;
            var detail = block ? block.querySelector('.flow-detail') : null;
            if (!detail) return;
            var nodeId = node.getAttribute('data-node-id') || '';
            if (detail.getAttribute('data-open') === nodeId) {
                flowCloseDetail(block);  // 再点同一节点 = 收起
                return;
            }
            flowCloseDetail(block);
            var payload = flowPayloadOf(node);
            if (!payload) return;
            payload.__flowOwner = node;
            payload.removeAttribute('hidden');
            var body = detail.querySelector('.flow-detail-body');
            if (body) body.appendChild(payload);
            var titleEl = detail.querySelector('.flow-detail-title');
            var nameEl = node.querySelector('.flow-node-title');
            if (titleEl) {
                titleEl.textContent = (nodeId ? nodeId + ' · ' : '')
                    + (nameEl ? nameEl.textContent : '');
            }
            detail.setAttribute('data-open', nodeId);
            detail.removeAttribute('hidden');
            node.classList.add('flow-node-pinned');
        }

        function wbTestStep(button, delta, absolute) {
            var gallery = button.closest('.test-step-gallery');
            var slides = gallery.querySelectorAll('.test-step-slide');
            if (!slides.length) return;
            var current = Number(gallery.dataset.index || 0);
            var next = absolute === undefined ? (current + delta + slides.length) % slides.length : absolute;
            slides.forEach(function(slide, i) {
                slide.hidden = i !== next;
                if (i === next) {
                    var img = slide.querySelector('img[data-src]');
                    if (img && !img.getAttribute('src')) img.src = img.dataset.src;
                }
            });
            gallery.dataset.index = String(next);
            gallery.querySelector('.test-step-position').textContent = (next + 1) + ' / ' + slides.length;
            gallery.querySelector('select').value = String(next);
        }

        @@DOCUMENT_LINKS_JS@@
        @@PLUGIN_ACTIONS_JS@@
        @@PROSE_EDITOR_JS@@
@@INLINE_EDIT_JS@@
    </script>
    <style>
        /* 执行按钮样式 */
        .exec-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 4px 8px;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
        }
        .exec-label { color: #57606a; }
        /* ———— 执行按钮家族（exec 围栏 / 本地执行 / 执行流程）————
           统一「软底 + 彩色描边」胶囊按钮：终端类型只换强调色
           （wsl 紫 / powershell 蓝 / gitbash 绿），悬停加深 + 微投影，
           按下轻按回弹。替代旧的饱和色大块底（原生按钮 + 一层纯色，显脏）。
           gitbash 用绿（用户要求不用红系——橙红像报错；蓝/绿/紫里绿未被占） */
        .exec-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            padding: 2px 12px;
            border: 1px solid rgba(26, 127, 55, .45);
            border-radius: 999px;
            background: #eaf6ec;
            color: #1a7f37;
            font-size: 12px;
            font-weight: 700;
            font-family: 'Microsoft YaHei', sans-serif;
            line-height: 18px;
            cursor: pointer;
            transition: background-color .15s ease, border-color .15s ease,
                        box-shadow .15s ease, transform .05s ease;
        }
        .exec-btn:hover {
            background: #d9f0de;
            border-color: #1a7f37;
            color: #146729;
            box-shadow: 0 1px 4px rgba(26, 127, 55, .22);
        }
        .exec-btn:active { transform: translateY(1px); box-shadow: none; }
        /* 键盘可达性：动作元素仅在键盘导航时显示聚焦环（不扰鼠标点击） */
        .exec-btn:focus-visible, .local-run-btn:focus-visible, .flow-run-btn:focus-visible, .flow-restart-btn:focus-visible,
        .task-followup-btn:focus-visible, .chg-btn:focus-visible, .flow-node:focus-visible, .flow-detail-close:focus-visible {
            outline: 2px solid #2b93a6;
            outline-offset: 2px;
        }
        /* 围栏插件动作按钮 = 纯 icon 呈现（用户拍板「显示 icon 就行，功能名在悬浮提示」）；
           min-width 保住胶囊形状不塌成小方块；执行态文字（⏳ 2/5 等）可自由撑宽 */
        .exec-btn, .local-run-btn, .flow-run-btn, .flow-restart-btn, .archify-btn, .task-followup-btn {
            min-width: 34px;
            padding: 2px 10px;
        }
        /* 「💬 追问」按钮：靛蓝强调（问句动作，区别于执行的绿/流程的蓝） */
        .task-followup-btn {
            border: 1px solid rgba(79, 70, 229, .45);
            background: #eef0fe;
            color: #5ec7d7;
            border-radius: 999px;
            font-size: 14px;
            line-height: 18px;
            cursor: pointer;
            transition: background-color .15s ease, border-color .15s ease,
                        box-shadow .15s ease, transform .05s ease;
        }
        .task-followup-btn:hover {
            background: #dfe4fd;
            border-color: #2b93a6;
            color: #3730a3;
            box-shadow: 0 1px 4px rgba(79, 70, 229, .22);
        }
        .task-followup-btn:active { transform: translateY(1px); box-shadow: none; }
        /* 终端强调色（只换底/字/描边，形状与动效继承基类） */
        .exec-btn-wsl {
            border-color: rgba(111, 66, 193, .45);
            background: #f2ecfb;
            color: #6441b8;
        }
        .exec-btn-wsl:hover {
            background: #e6dbf6; border-color: #6f42c1;
            color: #6441b8; /* 钉住紫字：防 .exec-btn:hover(0,2,0) 特异度劫持 */
            box-shadow: 0 1px 4px rgba(111, 66, 193, .22);
        }
        .exec-btn-ps {
            border-color: rgba(0, 120, 212, .45);
            background: #e9f3fc;
            color: #006cbe;
        }
        .exec-btn-ps:hover {
            background: #d6e9f8; border-color: #0078d4;
            color: #0067b4; /* 钉住蓝字(加深到 4.69:1)：防劫持 + 过 AA */
            box-shadow: 0 1px 4px rgba(0, 120, 212, .22);
        }
        .exec-btn-gitbash {
            border-color: rgba(26, 127, 55, .45);
            background: #eaf6ec;
            color: #1a7f37;
        }
        .exec-btn-gitbash:hover {
            background: #d9f0de; border-color: #1a7f37;
            color: #146729; /* 悬停加深绿字(5.82:1)，其余终端同构 */
            box-shadow: 0 1px 4px rgba(26, 127, 55, .22);
        }
        /* web 围栏的发送按钮：琥珀强调（网络请求；紫 / 蓝 / 绿 / 青都被占了） */
        .exec-btn-web {
            border-color: rgba(180, 83, 9, .45);
            background: #fff4e0;
            color: #b45309;
        }
        .exec-btn-web:hover {
            background: #ffe7c2; border-color: #b45309;
            color: #92400e; /* 悬停加深（6.0:1），其余终端同构 */
            box-shadow: 0 1px 4px rgba(180, 83, 9, .22);
        }
        .code-block-wrapper {
            margin-top: 6px;
            margin-bottom: 6px;
        }
        .code-block-wrapper pre {
            margin: 0;
            background: #f6f8fa;
            padding: 8px;
            border-radius: 4px;
        }
        /* 双击就地编辑：可编辑块的悬停提示 + 编辑态 textarea */
        [data-wb-edit]:not([data-wb-document]):hover {
            outline: 1px dashed #a5b4fc;
            outline-offset: 2px;
        }
        /* Mermaid 渲染：渲染容器 / 失败提示 / 隐藏源码（双击渲染图可编辑源码） */
        .wb-mermaid {
            margin: 8px 0;
            padding: 8px;
            background: #fff;
            border: 1px solid #d0d7de;
            border-radius: 6px;
            overflow: auto;
            text-align: center;
        }
        .wb-mermaid svg { max-width: 100%; height: auto; }
        .wb-mermaid-source { display: none; }
        .mermaid-error {
            color: #c0392b;
            background: #fdf0ef;
            border: 1px solid #e6b0ae;
            border-radius: 6px;
            padding: 6px 10px;
            margin: 8px 0;
            font-size: 13px;
        }
        .wb-prose-gap:not(.wb-editing) {
            min-height: 20px;
            margin: 2px 0;
            border-radius: 4px;
            cursor: text;
            outline: none;
        }
        .wb-prose-gap:not(.wb-editing):hover,
        .wb-prose-gap:not(.wb-editing):focus { background: rgba(79, 70, 229, .04); }
        .wb-prose-tail:not(.wb-editing) { min-height: 80px; }
        .wb-prose-gap:not(.wb-editing)::before {
            content: '点击输入正文…';
            color: #8b949e;
            font-size: 13px;
            opacity: 0;
        }
        .wb-prose-tail:not(.wb-editing)::before,
        .wb-prose-gap:not(.wb-editing):hover::before,
        .wb-prose-gap:not(.wb-editing):focus::before { opacity: 1; }
        [data-wb-prose] { cursor: text; }
        .wb-editing {
            outline: 2px solid #2b93a6 !important;
            outline-offset: 2px;
        }
        .wb-edit-hint {
            font-size: 12px;
            opacity: .7;
            margin-top: 6px;
        }
        .test-step-gallery { border: 1px solid #8885; border-radius: 8px; padding: 12px; margin: 12px 0; }
        .test-step-controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
        .test-step-controls select { max-width: 65%; }
        .test-step-slide { margin: 12px 0; }
        .test-step-slide[hidden] { display: none !important; }
        .test-step-picture { overflow: auto; max-height: 70vh; background: #8881; }
        .test-step-picture img { display: block; max-height: 420px; max-width: 100%; margin: auto; cursor: zoom-in; }
        .test-step-picture img.zoomed { max-height: none; max-width: none; cursor: zoom-out; }
        .test-step-caption { padding-top: 10px; line-height: 1.7; }
        .test-step-error { color: #d35454; }
        .wb-edit-preview {
            border-top: 1px solid #a0a0a055;
            margin-top: 12px;
            padding: 12px 4px;
            white-space: normal;
            font-family: 'Microsoft YaHei', sans-serif;
        }
        .wb-edit-preview::before {
            content: '实时预览 · 点击其他位置自动保存';
            display: block;
            font-size: 11px;
            opacity: .55;
            margin-bottom: 8px;
        }
        .wb-edit-area {
            width: 100%;
            box-sizing: border-box;
            min-height: 60px;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 13px;
            line-height: 1.45;
            padding: 8px;
            border: 1px solid #2b93a6;
            border-radius: 4px;
            background: #fffdf5;
            color: #24292e;
            resize: vertical;
        }
@@PROSE_EDITOR_CSS@@
@@PLUGIN_ACTIONS_CSS@@
        /* LESSON 引用块样式 - 使用 details/summary */
        .lesson-block {
            margin: 8px 0;
            border: 1px solid #d0e8d0;
            border-radius: 6px;
            overflow: hidden;
        }
        .lesson-block > details {
            background: #f1f8e9;
        }
        .lesson-block > details > summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #e8f5e9;
            padding: 6px 12px;
            font-size: 13px;
            color: #1a7f37;
            cursor: pointer;
            user-select: none;
            list-style: none;
            flex-wrap: wrap;
            gap: 8px 12px;
        }
        .lesson-block > details > summary::-webkit-details-marker {
            display: none;
        }
        .lesson-block > details > summary:hover {
            background: #c8e6c9;
        }
        .lesson-title {
            font-weight: 700;
            font-size: 14px;
        }
        .lesson-commands {
            display: flex;
            align-items: center;
            flex: 1;
            flex-wrap: wrap;
            gap: 6px;
        }
        .lesson-command {
            display: inline-flex;
            align-items: center;
            gap: 4px;
            padding: 3px 9px;
            border: 1px solid #a5d6b0;
            border-radius: 12px;
            background: #fff;
            color: #176b35;
            font: inherit;
            font-size: 12px;
            line-height: 1.5;
            cursor: pointer;
        }
        .lesson-command:hover { background: #d8efdf; border-color: #70ac7d; }
        .lesson-command:focus-visible { outline: 2px solid #176b35; outline-offset: 2px; }
        /* lesson-toggle 已删（2026-11-23 精简：不显示「点击展开」） */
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
            background: #f6f8fa;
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
            border: 1px solid #d0d7de;
            border-radius: 6px;
            overflow: hidden;
        }
        .output-block details {
            background: #f6f8fa;
        }
        .output-block summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: #eef0fe;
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
            background: #e0e4fd;
        }
        .output-title {
            font-weight: bold;
            color: #5ec7d7;
        }
        .output-path {
            font-size: 11px;
            color: #57606a;
            margin-left: 8px;
        }
        .output-content {
            background: #f6f8fa;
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
        /* ```archify 交互图引用卡（图内嵌正文 iframe，自包含 HTML 隔离防样式污染）：
           配色沿用 .output-block 头部的靛蓝系；按钮与 .exec-btn/.flow-run-btn
           同一套软底描边胶囊语言。wrap 的 resize:vertical 给原生拖高手柄 */
        .archify-block {
            margin: 8px 0;
            border: 1px solid #d0d7de;
            border-radius: 6px;
            background: #f6f8fa;
            overflow: hidden;
        }
        .archify-head {
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
            background: #eef0fe;
            padding: 6px 12px;
        }
        .archify-title {
            font-weight: bold;
            font-size: 13px;
            color: #5ec7d7;
        }
        .archify-path {
            font-size: 11px;
            color: #57606a;
            word-break: break-all;
        }
        .archify-note {
            padding: 6px 12px;
            font-size: 12px;
            color: #57606a;
        }
        .archify-btn {
            flex-shrink: 0;
            margin-left: auto;
            display: inline-flex;
            align-items: center;
            padding: 2px 12px;
            border: 1px solid rgba(67, 56, 202, .45);
            border-radius: 999px;
            background: #ffffff;
            color: #5ec7d7;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            font-family: 'Microsoft YaHei', sans-serif;
            transition: background-color .15s ease, border-color .15s ease,
                        box-shadow .15s ease;
        }
        .archify-btn:hover {
            background: #e0e4fd;
            border-color: #5ec7d7;
            color: #3730a3;
            box-shadow: 0 1px 4px rgba(67, 56, 202, .22);
        }
        .archify-btn[disabled] { opacity: .75; cursor: default; }
        .archify-frame-wrap {
            height: 480px;
            min-height: 240px;
            max-height: 85vh;
            resize: vertical;
            overflow: hidden;
            border-top: 1px solid #d0d7de;
            background: #ffffff;
        }
        .archify-frame {
            width: 100%;
            height: 100%;
            border: 0;
            display: block;
            background: #ffffff;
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
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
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
            background: #f6f8fa;
            padding: 8px;
            border-radius: 0 0 4px 4px;
        }
        /* 可编辑代码块：hover/focus 时高亮边框，提示可编辑 */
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
            border-color: #a5b4fc;
        }
        .collapsible-code-block code[contenteditable]:focus {
            border-color: #2b93a6;
            border-style: solid;
            background: #ffffff;
        }
        /* web 围栏（请求块）：请求头 / 解析 / 选项 几行说明 + 可编辑的请求体
           （请求体就是 code-<序号>：点 ▶ 前可以直接改，结果块也靠它找落点） */
        .collapsible-code-block .web-meta {
            padding: 6px 8px 0;
            border-bottom: 1px dashed #d0d7de;
        }
        .collapsible-code-block .web-meta-row {
            display: flex;
            gap: 8px;
            padding: 2px 0;
            font-size: 12px;
        }
        .collapsible-code-block .web-meta-key {
            flex: 0 0 44px;
            color: #57606a;
        }
        .collapsible-code-block pre.web-meta-value {
            flex: 1;
            margin: 0;
            padding: 0;
            background: transparent;
            border-radius: 0;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .collapsible-code-block .web-body-label {
            padding: 6px 8px 0;
            font-size: 12px;
            color: #57606a;
        }
        .collapsible-code-block .web-body code {
            display: block;
            min-height: 22px;
        }
        /* 预览内部执行结果块（▶ 一次性执行：插在来源代码块下方，见 wbExecResult） */
        .exec-result {
            margin: 6px 0;
            border: 1px solid #e0e0e0;
            border-left-width: 3px;
            border-radius: 6px;
            overflow: hidden;
        }
        .exec-result > summary {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 4px 8px;
            font-size: 12px;
            cursor: pointer;
            user-select: none;
            list-style: none;
            background: #f8f9fa;
        }
        .exec-result > summary::-webkit-details-marker { display: none; }
        .exec-result .exec-status {
            font-weight: 700;
            flex-shrink: 0;
            max-width: 60%;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .exec-result .exec-stop-btn {
            border: 1px solid rgba(207, 34, 46, .45);
            border-radius: 999px;
            padding: 0 10px;
            font-size: 11px;
            font-weight: 700;
            color: #c0392b;
            background: #ffebe9;
            cursor: pointer;
        }
        .exec-result .exec-stop-btn:hover {
            background: #ffdfd9;
            border-color: #c0392b;
        }
        .exec-result .exec-delete-btn {
            border: 1px solid #d0d7de;
            border-radius: 6px;
            padding: 0 8px;
            color: #57606a;
            background: transparent;
            cursor: pointer;
        }
        .exec-result .exec-delete-btn:hover:not(:disabled) { color: #c0392b; border-color: #c0392b; }
        .exec-result .exec-delete-btn:disabled { opacity: .45; cursor: default; }
        /* 结果块的「📋 复制输出」：复制块里显示的输出全文（与落盘文件同一份） */
        .exec-result .exec-copy-btn {
            border: 1px solid #d0d7de;
            border-radius: 6px;
            padding: 0 8px;
            color: #57606a;
            background: transparent;
            cursor: pointer;
        }
        .exec-result .exec-copy-btn:hover:not(:disabled) { color: #0969da; border-color: #0969da; }
        .exec-result .exec-copy-btn:disabled { opacity: .45; cursor: default; }
        .exec-result .exec-path {
            font-size: 11px;
            color: #57606a;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        .exec-result pre {
            margin: 0;
            background: #f6f8fa;
            padding: 8px;
            border-radius: 0 0 4px 4px;
            max-height: 420px;
            overflow: auto;
        }
        .exec-result pre code {
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .exec-result.exec-running { border-left-color: #0969da; }
        .exec-result.exec-running .exec-status { color: #0969da; }
        .exec-result.exec-ok { border-left-color: #1a7f37; }
        .exec-result.exec-ok .exec-status { color: #1a7f37; }
        .exec-result.exec-err { border-left-color: #c0392b; }
        .exec-result.exec-err .exec-status { color: #c0392b; }
        .exec-result.exec-stopped { border-left-color: #6c757d; }
        .exec-result.exec-stopped .exec-status { color: #6c757d; }
        /* 任务看板样式（TaskQueue 驱动；固定容器在页面顶部、内容流之外，
           整页重渲后由 loadFinished 用 _last_task_items 补注入） */
        #task-board-container:empty { display: none; }
        .task-board {
            margin: 0 0 12px 0;
            border: 1px solid #b0c4de;
            border-radius: 8px;
            overflow: hidden;
            background: #f8fafd;
        }
        .task-board-header {
            background: #e3ecf7;
            padding: 8px 12px;
            font-size: 14px;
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
        .task-row .task-status-label { flex-shrink: 0; font-size: 11px; color: #57606a; }
        .task-row.task-status-running .task-subject { color: #8a5a00; font-weight: 700; }
        .task-row.task-status-running .task-status-label { color: #8a5a00; font-weight: bold; }
        .task-row.task-status-done .task-subject { color: #57606a; text-decoration: line-through; }
        .task-row.task-status-done .task-status-label { color: #1a7f37; }
        .task-row.task-status-failed .task-subject { color: #c0392b; }
        .task-row.task-status-failed .task-status-label { color: #c0392b; }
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
            font-size: 14px;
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
        .task-list-body { padding: 8px 12px; container: wb-task / inline-size; }
        .task-item { padding: 6px 0; border-bottom: 1px dashed #e4ecf4; }
        .task-item:last-child { border-bottom: none; }
        .task-item-head {
            display: grid;
            grid-template-columns: 86px minmax(0, 1fr) 240px;
            align-items: center;
            gap: 8px;
            font-size: 13px;
        }
        .task-toggle {
            height: 22px; cursor: pointer; flex-shrink: 0;
            border: 1px solid #d0d7de; border-radius: 4px;
            background: #fff; color: #57606a;
            font-size: 12px; padding: 0 2px;
            font-family: 'Microsoft YaHei', sans-serif;
        }
        .task-toggle:hover { border-color: #8c959f; }
        .task-item.task-status-in_progress .task-toggle { color: #0969da; border-color: #54aeff; background: #ddf4ff; }
        .task-item.task-status-ai_done .task-toggle { color: #8250df; border-color: #b083f0; background: #f0e7fb; }
        .task-item.task-status-done .task-toggle { color: #1a7f37; border-color: #4ac26b; background: #e6f5e6; }
        .task-item.task-status-blocked .task-toggle { color: #c0392b; border-color: #ff818266; background: #ffebe9; }
        /* 本地执行任务：卡片上的「▶ 本地执行」按钮与「💻 本地」徽章
           （宿主直接跑，不提交给 AI；任务本体经 core 侧整体剔除）
           按钮与 .exec-btn 家族同一套胶囊语言（青色强调、软底描边） */
        .local-run-btn {
            flex-shrink: 0;
            margin-left: auto;
            display: inline-flex;
            align-items: center;
            padding: 2px 12px;
            border: 1px solid rgba(15, 118, 110, .45);
            border-radius: 999px;
            background: #e8f5f3;
            color: #0f766e;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            font-family: 'Microsoft YaHei', sans-serif;
            transition: background-color .15s ease, border-color .15s ease,
                        box-shadow .15s ease;
        }
        .local-run-btn:hover {
            background: #d7edea;
            border-color: #0f766e;
            color: #0c5f57; /* 悬停加深青字(6.16:1) */
            box-shadow: 0 1px 4px rgba(15, 118, 110, .22);
        }
        .task-local-badge {
            flex-shrink: 0;
            font-size: 11px;
            color: #0f766e;
            border: 1px solid #5eead466;
            border-radius: 8px;
            background: #f0fdfa;
            padding: 0 8px;
        }
        .task-item-title { min-width: 0; font-weight: 700; color: #333; overflow-wrap: anywhere; }
        /* 动作区按内容收缩 + 靠右（2026-11-24 用户反馈「追加太占空间」：固定
           240px 双列网格在只有一颗按钮时也占一整块，把标题挤窄）。按钮沿
           flex 排布、间距 6px；空态整行让位给标题（下方 :empty 规则）。 */
        .task-item-actions {
            display: flex; align-items: center; justify-content: flex-end;
            gap: 6px; margin-left: auto; width: auto;
        }
        .task-item-actions > button {
            width: auto; min-height: 30px; box-sizing: border-box;
            margin: 0 !important; padding: 4px 10px; justify-content: center;
            white-space: nowrap;
        }
        .task-item-actions:empty { display: none; }
        .task-item-head:has(> .task-item-actions:empty) > .task-item-title { grid-column: 2 / -1; }
        .task-item.task-status-done .task-item-title { color: #57606a; text-decoration: line-through; }
        @@LOOP_CARDS_CSS@@
        @container wb-task (max-width: 580px) {
            .task-item-head { grid-template-columns: 86px minmax(0, 1fr); }
            .task-item-head > .task-item-actions { grid-column: 1 / -1; width: 100%; justify-content: flex-end; }
        }
        .task-item-body { margin-top: 6px; font-size: 13px; }
        /* 任务正文里已保存的「💬 追问」引用块：由宿主单独渲染成块（不并进 AI 结论的
           引用块），带 class 供回填结论时就地撤下；配色同追问输入框 */
        blockquote.task-followup-quote {
            margin: 8px 0 2px; padding: 6px 10px;
            border-left: 3px solid #2b93a6; border-radius: 4px; background: #eef7fa;
        }
        /* 💬 追问内联输入框（2026-11-24 用户拍板「不要弹窗，直接在下面展开」）：
           展开在该任务卡正下方，事件全截停（不触发就地编辑/状态切换） */
        .task-followup-form {
            margin: 4px 0 10px; padding: 10px 12px;
            border: 1px solid #b5dbe7; border-left: 3px solid #2b93a6;
            border-radius: 6px; background: #eef7fa;
            font-size: 13px;
        }
        .task-followup-head { font-weight: 600; color: #0a5a74; margin-bottom: 6px;
            overflow-wrap: anywhere; }
        .task-followup-form textarea {
            width: 100%; box-sizing: border-box; min-height: 72px; resize: vertical;
            border: 1px solid #b5cdd6; border-radius: 5px; padding: 8px;
            font: inherit; background: #fff; color: #233242;
        }
        .task-followup-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 8px; }
        .task-followup-actions button {
            border: 1px solid #b5cdd6; border-radius: 999px; background: #fff;
            color: #33475e; padding: 4px 14px; cursor: pointer; font-size: 13px;
        }
        .task-followup-actions button:hover { background: #dfeef4; }
        .task-followup-actions .task-followup-send {
            background: #2b93a6; border-color: #2b93a6; color: #fff; font-weight: 600;
        }
        .task-followup-actions .task-followup-send:hover { background: #0a5a74; }
        .task-ai-conclusion {
            margin: 8px 0 2px;
            padding: 8px 10px;
            border-left: 3px solid #8250df;
            border-radius: 4px;
            background: #f7f2ff;
            color: #3f2b63;
        }
        .task-ai-conclusion > :first-child { margin-top: 0; }
        .task-ai-conclusion > :last-child { margin-bottom: 0; }
        .task-item-body summary {
            cursor: pointer;
            color: #4a6a8e;
            font-size: 12px;
            user-select: none;
        }
        /* 流水线（flowchart_ai）样式：左→右节点图（圆 + 加粗标题 + 灰状态行 + 曲线连线）；
           节点内容在 hidden 载荷里，悬浮出浮层、点击固定在块下方详情区（勿回退为常驻卡片） */
        .flow-block {
            margin: 12px 0;
            border: 1px solid #c9d6e8;
            border-radius: 8px;
            overflow: hidden;
            background: #fbfcfe;
        }
        .flow-header {
            background: #e8eff9;
            padding: 8px 12px;
            font-size: 14px;
            font-weight: bold;
            color: #2c4a6e;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .flow-header .flow-title { flex: 1; }
        .flow-header .flow-meta { font-weight: normal; font-size: 11px; color: #57606a; }
        .flow-header .flow-owner {
            font-weight: normal; font-size: 11px; color: #2c4a6e;
            background: #ffffff; border-radius: 10px; padding: 1px 8px;
        }
        /* 调用处块（@FLOW 所在的任务里）与定义块（```flowchart_ai 围栏）在视觉上分开 */
        .flow-block.flow-call-site { background: #ffffff; border-color: #b7cdea; }
        .flow-block.flow-definition { background: #fafafa; border-style: dashed; border-color: #d6dde6; }
        .flow-block.flow-definition .flow-header { background: #f0f2f5; color: #55606e; }
        /* 调用处的状态清单：与任务列表同一套勾选语义（图上节点状态的第二视图） */
        .flow-status-fold {
            margin: 4px 0; border: 1px solid #d6dde6; border-radius: 6px;
            background: rgba(129, 139, 152, .06);
        }
        .flow-status-fold > summary {
            cursor: pointer; padding: 3px 12px; font-size: 12px;
            color: #57606a; user-select: none; list-style: revert;
        }
        .flow-status-fold[open] > summary { border-bottom: 1px solid #d6dde6; }
        .flow-status-fold .flow-status-list { padding: 4px 12px 6px 12px; }
        .flow-status-list {
            list-style: none; margin: 0; padding: 4px 12px 10px 12px;
            display: flex; flex-direction: column; gap: 4px;
        }
        .flow-status-item {
            display: flex; align-items: center; gap: 8px;
            font-size: 12px; color: #34495e;
            border-left: 3px solid #d6dde6; padding: 3px 0 3px 8px;
        }
        .flow-status-item .flow-status-name { font-weight: 700; }
        .flow-status-item .flow-status-label { font-size: 11px; color: #57606a; }
        .flow-status-item .flow-toggle { font-size: 11px; padding: 1px 4px; }
        .flow-status-item.flow-status-in_progress { border-left-color: #0969da; }
        .flow-status-item.flow-status-blocked { border-left-color: #c0392b; }
        .flow-status-item.flow-status-ai_done { border-left-color: #8250df; }
        .flow-status-item.flow-status-done { border-left-color: #1a7f37; }
        .flow-call-hint, .flow-definition-hint {
            padding: 0 12px 10px 12px; font-size: 12px; color: #8a5a00;
        }
        .flow-definition-body { padding: 6px 12px 10px 12px; }
        .flow-definition-body summary { cursor: pointer; font-size: 12px; color: #55606e; }
        .flow-definition-list { list-style: none; margin: 6px 0 0 0; padding: 0; }
        .flow-definition-item {
            display: flex; align-items: baseline; gap: 8px;
            font-size: 12px; color: #55606e; padding: 2px 0;
        }
        .flow-definition-item .flow-definition-state {
            font-size: 11px; color: #57606a; min-width: 48px;
        }
        .flow-definition-item .flow-definition-name { font-weight: 700; color: #34495e; }
        .flow-definition-item .flow-definition-desc { font-size: 11px; color: #57606a; }
        .flow-definition-note { margin-top: 6px; font-size: 11px; color: #57606a; }
        .flow-count {
            font-weight: normal;
            font-size: 12px;
            color: #4a6a8e;
            background: #ffffff;
            border-radius: 10px;
            padding: 1px 10px;
        }
        .flow-body { padding: 10px 12px; }
        /* 图区：横向可滚（层多时），画布尺寸由 layout_flowchart 给定 */
        .flow-graph { overflow-x: auto; overflow-y: hidden; margin-bottom: 4px; }
        .flow-canvas { position: relative; }
        .flow-edges { position: absolute; left: 0; top: 0; pointer-events: none; }
        .flow-edge { fill: none; stroke: #aab4c0; stroke-width: 1.8; }
        .flow-edge.edge-style-dashed { stroke-dasharray: 5 4; }
        .flow-edge.edge-style-thick { stroke-width: 3; }
        /* 目标节点「不提交 AI」（已完成/AI完成）→ 连线转绿，呼应绿色 ✓ */
        .flow-edge.edge-to-done { stroke: #2da44e; }
        /* 节点卡片：绝对定位在画布上，圆在上、标题居中、状态行在底 */
        .flow-node {
            position: absolute;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: var(--flow-content-gap);
            padding: 0;
            cursor: pointer;
            text-align: center;
            user-select: none;
        }
        @@FLOW_NODES_CSS@@
        /* 节点内容载荷：常驻 DOM 但隐藏，悬浮克隆进浮层 / 点击移进详情区 */
        .flow-node-content[hidden] { display: none; }
        .flow-node-head {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            font-size: 13px;
        }
        .flow-toggle {
            height: 22px; cursor: pointer; flex-shrink: 0;
            border: 1px solid #d0d7de; border-radius: 4px;
            background: #fff; color: #57606a;
            font-size: 12px; padding: 0 2px;
            font-family: 'Microsoft YaHei', sans-serif;
        }
        .flow-toggle:hover { border-color: #8c959f; }
        /* 裸引用节点（围栏里写作 A --> B，没写过括号）文件里无处可写状态 → 禁用 */
        .flow-toggle:disabled { opacity: .5; cursor: not-allowed; background: #f6f8fa; }
        .flow-node-id {
            flex-shrink: 0;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 12px;
            color: #57606a;
            background: #eef2f6;
            border-radius: 3px;
            padding: 1px 5px;
        }
        .flow-badge {
            flex-shrink: 0;
            font-size: 11px;
            border-radius: 3px;
            padding: 1px 6px;
            border: 1px solid transparent;
        }
        .flow-badge-local { background: #fff2e8; color: #8a5a00; border-color: #ffd0aa; }
        .flow-badge-ai { background: #f0e7fb; color: #8250df; border-color: #dcc7f7; }
        .flow-badge-skip { background: #e6f5e6; color: #1a7f37; border-color: #b8e0b8; }
        .flow-node-meta { margin-top: 4px; font-size: 11px; color: #57606a; }
        .flow-meta-item { margin-right: 10px; }
        .flow-node-body { margin-top: 8px; font-size: 13px; }
        /* 悬浮浮层：只读预览（pointer-events: none，交互一律走点击固定的详情区） */
        .flow-popover {
            position: fixed;
            display: none;
            z-index: 40;
            max-width: 420px;
            max-height: 480px;
            overflow: hidden;
            padding: 10px 12px;
            border: 1px solid #c9d6e8;
            border-radius: 8px;
            background: #ffffff;
            pointer-events: none;
            font-size: 13px;
        }
        /* 点击固定的详情区（在流水线块下方，不压图） */
        .flow-detail {
            border: 1px solid #c9d6e8;
            border-radius: 8px;
            background: #ffffff;
            overflow: hidden;
        }
        .flow-detail[hidden] { display: none; }
        .flow-detail-head {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 10px;
            background: #eef3fa;
            font-size: 12px;
            font-weight: bold;
            color: #2c4a6e;
        }
        .flow-detail-title { flex: 1; }
        .flow-detail-close {
            border: none;
            background: transparent;
            cursor: pointer;
            font-size: 12px;
            color: #57606a;
            padding: 0 4px;
        }
        .flow-detail-close:hover { color: #c0392b; }
        .flow-detail-body { padding: 10px 12px; }
        /* 「▶ 执行流程」：流水线块头部 + 引用它的任务卡片共用（宿主执行器入口）
           与 .exec-btn 家族同一套胶囊语言（绿色强调、软底描边） */
        .flow-run-btn, .flow-restart-btn {
            flex-shrink: 0;
            margin-left: auto;
            display: inline-flex;
            align-items: center;
            padding: 2px 12px;
            border: 1px solid rgba(26, 127, 55, .45);
            border-radius: 999px;
            background: #eaf6ec;
            color: #1a7f37;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            font-family: 'Microsoft YaHei', sans-serif;
            transition: background-color .15s ease, border-color .15s ease,
                        box-shadow .15s ease;
        }
        .flow-restart-btn { margin-left: 6px; }
        .flow-run-btn:hover, .flow-restart-btn:hover {
            background: #d9f0de;
            border-color: #1a7f37;
            color: #146729; /* 悬停加深绿字(5.82:1)，与 .exec-btn 家族同构 */
            box-shadow: 0 1px 4px rgba(26, 127, 55, .22);
        }
        /* 运行态由宿主经 update_flow_pipeline_state 就地切换（不整页重渲） */
        .flow-run-btn.flow-running {
            background: #0969da; border-color: #0969da; cursor: progress;
        }
        .flow-run-btn.flow-done { background: #e6f5e6; color: #1a7f37; border-color: #b8e0b8; cursor: default; }
        .flow-run-btn.flow-warn { background: #fff8e6; color: #9a6700; border-color: #f0d98c; cursor: default; }
        .flow-run-btn.flow-halted { background: #fff7f6; color: #c0392b; border-color: #ffc9c4; cursor: default; }
        .flow-run-btn[disabled], .flow-restart-btn[disabled] { opacity: .75; cursor: default; }
        /* ```flowref 引用 chip（@FLOW 的围栏版，任意位置可用）：软底描边胶囊，
           与 .exec-btn/.flow-run-btn 同一套语言；▶ 首触后状态清单物化在其位置 */
        .flow-block.flow-ref {
            display: flex;
            flex-wrap: wrap;   /* 私有提示词 .flow-ref-note 换行独占（flowref 正文） */
            align-items: center;
            gap: 8px;
            padding: 6px 12px;
            border: 1px solid #c9d6e8;
            border-radius: 8px;
            background: #f4f7fb;
            font-size: 13px;
        }
        .flow-ref-title { font-weight: 700; color: #2c4a6e; }
        .flow-ref-task { font-size: 12px; color: #57606a; }
        .flow-block.flow-ref .flow-run-btn { margin-left: auto; }
        /* flowref 围栏正文 = 私有提示词（执行时作为「本次目标」，只归这个引用） */
        .flow-ref-note {
            flex-basis: 100%;
            font-size: 12px;
            color: #55657a;
            border-top: 1px dashed #dbe4f0;
            padding-top: 5px;
            white-space: pre-wrap;
        }
        .flow-ref-empty {
            padding: 6px 12px;
            font-size: 12px;
            color: #8a5a00;
            background: #fff8e6;
            border-color: #ecd9a0;
        }
        /* 边行之后不属于任何节点的散文字（不丢，挂在块尾） */
        .flow-loose { padding: 0 12px 10px 12px; font-size: 12px; color: #57606a; }
        @keyframes flowSlide {
            0%   { background-position: 0% 0; }
            100% { background-position: 200% 0; }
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
            font-weight: 700;
        }
        /* statement 的 markdown 渲染产物：首尾段落不吃卡片的下边距 */
        .ask-md p:first-child { margin-top: 0; }
        .ask-md p:last-child { margin-bottom: 0; }
        .ask-md pre { margin: 6px 0; }
        /* 长说明折叠：AI 失控写长文时卡片不被淹没 */
        .ask-fold {
            border: 1px dashed #d0d0d0;
            border-radius: 6px;
            padding: 4px 10px;
            background: #fafafa;
        }
        .ask-fold summary {
            cursor: pointer;
            font-size: 12px;
            color: #6c757d;
            user-select: none;
        }
        .ask-fold[open] summary { margin-bottom: 4px; }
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
        .ask-option:hover { border-color: #a5b4fc; background: #eef0fe; }
        .ask-option.selected {
            border-color: #1a7f37;
            background: #e8f5e9;
            color: #1a7f37;
            font-weight: 700;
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
        .ask-opt-label { font-weight: 400; color: #333; }
        .ask-opt-desc { display: block; font-size: 11px; color: #57606a; margin-top: 2px; }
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
            background: #e8f5e9;
            color: #1a7f37;
            border: 1px solid rgba(26, 127, 55, .45);
            border-radius: 999px;
            padding: 8px;
            font-size: 14px;
            font-weight: bold;
            cursor: pointer;
            margin: 8px 12px;
            width: calc(100% - 24px);
            box-sizing: border-box;
        }
        .ask-submit:hover {
            background: #c8e6c9;
            border-color: #1a7f37;
            color: #146729;
            box-shadow: 0 1px 4px rgba(26, 127, 55, .22);
        }
        .ask-user-block.answered .ask-submit {
            background: #f3f4f6;
            border-color: #d0d7de;
            color: #57606a;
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
            color: #1a7f37;
            background: #e8f5e9;
            border-top: 1px solid #c8e6c9;
        }
        /* 非阻塞卡片：截图 + 「立即处理 / 删除」动作行 */
        .ask-img {
            display: block;
            max-width: calc(100% - 24px);
            max-height: 360px;
            margin: 8px 12px;
            border: 1px solid #ddd;
            border-radius: 4px;
        }
        .ask-img-path {
            margin: 6px 12px;
            font-size: 12px;
            color: #57606a;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            word-break: break-all;
        }
        .ask-user-block.pending {
            border-color: #7e57c2;
            background: #faf7ff;
        }
        .ask-user-block.pending .ask-user-title { background: #ede7f6; color: #4527a0; }
        .pending-actions {
            display: flex;
            gap: 8px;
            margin: 0 12px 10px;
        }
        .pending-btn {
            flex: 1;
            border: 1px solid #bbb;
            border-radius: 999px;
            padding: 7px;
            font-size: 13px;
            cursor: pointer;
            background: #f5f5f5;
        }
        .pending-btn.pending-process { background: #eef0fe; border-color: rgba(79, 70, 229, .45); color: #5ec7d7; }
        .pending-btn.pending-process:hover { background: #e0e4fd; border-color: #2b93a6; color: #3730a3; }
        .pending-btn.pending-repro { background: #fff8e1; border-color: #f9a825; color: #795548; }
        .pending-btn.pending-repro:hover { background: #ffecb3; }
        .pending-btn.pending-delete { color: #b71c1c; }
        .pending-btn.pending-delete:hover { background: #ffebee; }
        .pending-btn.disabled {
            opacity: 0.45;
            cursor: not-allowed;
        }
        .ask-status-note {
            padding: 6px 12px;
            font-size: 12px;
            color: #4527a0;
            background: #ede7f6;
            border-top: 1px solid #d1c4e9;
        }
        /* 权限确认卡片样式（与 ask-user 同构，安全色系） */
        .permission-block {
            margin: 12px 0;
            border: 1px solid #f0a020;
            border-radius: 8px;
            overflow: hidden;
            background: #fffaf0;
        }
        .perm-title {
            background: #fdeecd;
            padding: 8px 12px;
            font-size: 14px;
            font-weight: bold;
            color: #8a5a00;
        }
        .perm-desc {
            padding: 6px 12px 0 12px;
            font-size: 13px;
            color: #555;
        }
        .perm-meta {
            padding: 2px 12px;
            font-size: 11px;
            color: #57606a;
        }
        .perm-input {
            margin: 6px 12px;
            border: 1px dashed #e0c890;
            border-radius: 4px;
        }
        .perm-input summary {
            padding: 4px 8px;
            font-size: 12px;
            color: #4a6a8e;
            cursor: pointer;
            user-select: none;
        }
        .perm-input pre {
            margin: 0 8px 8px 8px;
            padding: 6px;
            background: #fafafa;
            border-radius: 4px;
            font-size: 12px;
            overflow-x: auto;
        }
        .perm-always {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            font-size: 12px;
            color: #57606a;
            cursor: pointer;
            user-select: none;
        }
        .perm-actions {
            display: flex;
            gap: 8px;
            padding: 8px 12px;
        }
        .perm-btn {
            flex: 1;
            border: 1px solid;
            border-radius: 999px;
            padding: 8px;
            font-size: 14px;
            font-weight: bold;
            cursor: pointer;
        }
        .perm-allow { background: #e8f5e9; border-color: rgba(26, 127, 55, .45); color: #1a7f37; }
        .perm-allow:hover { background: #c8e6c9; border-color: #1a7f37; color: #146729; box-shadow: 0 1px 4px rgba(26, 127, 55, .22); }
        .perm-deny { background: #ffebee; border-color: rgba(192, 57, 43, .45); color: #c0392b; }
        .perm-deny:hover { background: #f6cfcc; border-color: #c0392b; color: #a93226; box-shadow: 0 1px 4px rgba(192, 57, 43, .22); }
        .permission-block.answered .perm-btn,
        .permission-block.answered .perm-always {
            opacity: 0.5;
            pointer-events: none;
        }
        .permission-block.answered .perm-btn {
            background: #f3f4f6;
            border-color: #d0d7de;
            color: #57606a;
            cursor: not-allowed;
        }
        .perm-note {
            padding: 6px 12px;
            font-size: 12px;
            color: #8a5a00;
            background: #fdf3e0;
            border-top: 1px solid #f0dcc0;
        }
        /* 代码修改审阅卡（类 PR）：按原因分卡、卡内按文件接受/拒绝 */
        .ai-phase { margin: 12px 0; }
        .ai-phase > h3 { margin: 8px 0; font-size: 14px; }
        .ai-phase-analysis { color: #7a818c; border-left: 2px solid #a8afb9; padding-left: 12px; }
        .ai-phase-analysis > summary { cursor: pointer; padding: 6px 0; font-size: 13px; }
        .ai-phase-analysis .ai-phase-body { color: #7a818c; font-size: 13px; }
        .ai-phase-analysis p, .ai-phase-analysis pre, .ai-phase-analysis code,
        .ai-phase-analysis blockquote { color: inherit; }
        .chg-reason { padding: 8px 0; line-height: 1.65; white-space: pre-wrap; }
        .change-card {
            margin: 10px 0;
            border: none;
            background: transparent;
        }
        .chg-btn {
            border: 1px solid #d0d7de;
            border-radius: 999px;
            background: #ffffff;
            color: #57606a;
            padding: 3px 12px;
            font-size: 12px;
            cursor: pointer;
        }
        .chg-btn:hover { background: #f3f4f6; }
        .chg-accept { border-color: rgba(79, 70, 229, .45); background: #eef0fe; color: #5ec7d7; }
        .chg-accept:hover { background: #e0e4fd; border-color: #2b93a6; color: #3730a3; box-shadow: 0 1px 4px rgba(79, 70, 229, .22); }
        .chg-reject { border-color: #d0d7de; color: #57606a; }
        /* 每文件一行（details 本体即差异框）：summary 行 = 路径 + 增删 + 接受/拒绝，
           点行展开 diff；按钮 stopPropagation 后不会顺带翻转折叠 */
        .change-files { display: flex; flex-direction: column; gap: 6px; }
        .change-file {
            padding: 6px 12px;
            border: 1px solid rgba(79, 70, 229, .30);
            border-radius: 6px;
            background: #f6f8fa;
            overflow-x: auto;
        }
        .markdown-body .chg-file-head {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            cursor: pointer;
            list-style: none;
        }
        .chg-file-head::before { content: '▸'; color: #5ec7d7; font-size: 12px; }
        .change-file[open] > .chg-file-head::before { content: '▾'; }
        .chg-file-head code {
            font-size: 12px;
            background: #eef0fe;
            padding: 2px 6px;
            border-radius: 4px;
            max-width: 100%;
            overflow-wrap: anywhere;
        }
        .chg-stat { font-size: 12px; color: #57606a; }
        .chg-added { color: #1a7f37; }
        .chg-removed { color: #c0392b; }
        .chg-actions { display: flex; align-items: center; gap: 6px; margin-left: auto; flex-shrink: 0; }
        .chg-actions .chg-btn { white-space: nowrap; }
        .change-file.answered .chg-accept, .change-file.answered .chg-reject { opacity: 0.5; pointer-events: none; }
        .chg-copy:disabled { opacity: 0.5; cursor: default; }
        .chg-note { margin: 0; font-size: 12px; color: #8a5a00; }
        .change-file pre {
            white-space: pre-wrap;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
            font-size: 13px;
            line-height: 1.45;
            margin: 4px 0;
        }
        .transient-line {
            padding: 2px 0;
            font-size: 12px;
            color: #8a8f98;
            font-style: normal;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace;
        }
        /* 等后台任务的进度块（原地刷新、不持久化）：概况一行 + 最近几行任务输出 */
        .wb-wait {
            margin: 6px 0; padding: 6px 10px; border-left: 3px solid #d0d7de; border-radius: 6px;
            background: #f6f8fa; color: #57606a; font-size: 12px; line-height: 1.5;
        }
        .wb-wait-tail {
            margin: 4px 0 0; padding: 4px 8px; max-height: 4.6em; overflow: hidden;
            white-space: pre-wrap; word-break: break-all;
            font-family: 'Consolas', 'Courier New', 'Microsoft YaHei', monospace; font-size: 11px; color: #6e7781;
        }
        /* AI 输出分组（同项目并发 run 各自一组）。配色按 [data-color="N"] 由
           Python 从 core/ai_run_group.RUN_COLORS 生成，勿在此硬编码下标配色。 */
        .ai-run-group {
            margin: 10px 0;
            border: 1px solid #d8dee4;
            border-radius: 6px;
            overflow: hidden;
            background: #ffffff;
        }
        .ai-run-group > .ai-run-head {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 6px 12px;
            font-size: 13px;
            cursor: pointer;
            user-select: none;
            list-style: none;
            background: #f6f8fa;
            border-bottom: 1px solid #d8dee4;
        }
        .ai-run-group > .ai-run-head::-webkit-details-marker { display: none; }
        .ai-run-group > .ai-run-head:hover { background: #eaeef2; }
        /* 原生展开箭头已隐藏：已结束的分组默认折叠，表头自己画一个箭头表明可以展开 */
        .ai-run-group > .ai-run-head::before {
            content: '▸'; flex: 0 0 auto; width: 10px; color: #6e7781; font-size: 11px;
        }
        .ai-run-group[open] > .ai-run-head::before { content: '▾'; }
        .ai-run-prefix { font-size: 13px; }
        .ai-run-label { font-weight: bold; color: #24292f; word-break: break-word; }
        .ai-run-status { margin-left: auto; font-size: 11px; color: #6e7781; }
        .ai-run-append { margin-left: 8px; padding: 2px 8px; border: 1px solid #8c959f;
            border-radius: 5px; background: transparent; color: inherit; cursor: pointer; font-size: 11px; }
        .ai-run-group[data-state="done"] > .ai-run-head > .ai-run-append,
        .ai-run-group[data-state="halted"] > .ai-run-head > .ai-run-append { display: none; }
        .ai-run-status[data-busy="true"]::before {
            content: ''; display: inline-block; width: 10px; height: 10px;
            margin-right: 6px; border: 2px solid #cbd5e1; border-top-color: #3bb0c4;
            border-radius: 50%; animation: wb-status-spin 0.8s linear infinite;
        }
        @keyframes wb-status-spin { to { transform: rotate(360deg); } }
        .ai-run-body { padding: 2px 12px 6px 12px; }
        .ai-run-body > :first-child { margin-top: 6px; }
        /* 已收尾的分组：表头显示状态字、不再有「进行中」的暗示 */
        .ai-run-group[data-state="done"] > .ai-run-head { background: #f0fff4; }
        .ai-run-group[data-state="done"] > .ai-run-head .ai-run-status::after { content: '✅ 已完成'; }
        .ai-run-group[data-state="halted"] > .ai-run-head { background: #fff5f5; }
        .ai-run-group[data-state="halted"] > .ai-run-head .ai-run-status::after { content: '⛔ 已中断'; }
        /* 首渲染遮罩（Typora ty-before-first-render 同款思路）：整页重渲的
           字体与样式就绪前隐藏内容，防切换步骤时的白屏闪烁；宿主
           loadFinished + fonts.ready 后调 wbReveal 揭开；下面的 forwards
           动画是 JS 全挂时的兜底（1.6s 后自动显示，不会永久空白）。 */
        body.wb-before-first-render #content-container {
            opacity: 0;
            animation: wb-auto-reveal 0s linear 1.6s forwards;
        }
        @keyframes wb-auto-reveal { to { opacity: 1; } }
@@AI_RUN_COLOR_CSS@@
    </style>
</head>
<body class="markdown-body wb-before-first-render">
<div id="task-board-container"></div>
<div id="content-container">
{content}
</div>
</body>
</html>"""
            .replace("@@GITHUB_MARKDOWN_CSS@@", _read_asset("github-markdown.min.css"))
            .replace("@@HIGHLIGHT_GITHUB_CSS@@", _read_asset("highlight-github.min.css"))
            .replace("@@MARKDOWN_BASE_CSS@@", _read_asset("markdown_base.css"))
            .replace("@@LOOP_CARDS_CSS@@", _read_asset("loop_cards.css"))
            .replace("@@USER_CSS@@", _read_user_css())
            .replace("@@HIGHLIGHT_JS@@", _read_asset("highlight.min.js"))
            .replace("@@INLINE_EDIT_JS@@", _read_asset("inline_edit.js"))
            .replace("@@EXEC_RESULTS_JS@@", _read_asset("exec_results.js"))
            .replace("@@DOCUMENT_LINKS_JS@@", _read_asset("document_links.js"))
            .replace("@@PLUGIN_ACTIONS_JS@@", _read_asset("plugin_actions.js"))
            .replace("@@PREVIEW_CONTEXT_MENU_JS@@", _read_asset("preview_context_menu.js"))
            .replace("@@PLUGIN_ACTIONS_CSS@@", _read_asset("plugin_actions.css"))
            .replace("@@PROSE_EDITOR_JS@@", _read_asset("prose_selection.js") + "\n" + _read_asset("marked.min.js") + "\n" + _read_asset("prose_model.js")
                     + "\n" + _read_asset("prose_boundary.js") + "\n" + _read_asset("prose_input.js") + "\n" + _read_asset("prose_editor.js")
                     + "\n" + _read_asset("image_paste.js"))
            .replace("@@PROSE_EDITOR_CSS@@", _read_asset("prose_editor.css"))
            .replace("@@FLOW_NODES_CSS@@", _read_asset("flow_nodes.css"))
            .replace("@@CHANGE_CARDS_JS@@", _read_asset("change_cards.js"))
            .replace("@@FLOW_ROUTING_JS@@", _read_asset("flow_routing.js"))
            .replace("@@AI_PHASE_TITLES@@", json.dumps(PHASE_TITLES, ensure_ascii=False))
            .replace("@@TASK_STATUS_ORDER@@", json.dumps(list(STATUS_ALL)))
            .replace(
                "@@TASK_STATUS_LABELS@@",
                json.dumps({s: status_label(s) for s in STATUS_ALL}),
            )
            .replace("@@FLOW_STATUS_ORDER@@", json.dumps(list(FLOW_STATUS_ALL)))
            .replace(
                "@@FLOW_STATUS_LABELS@@",
                json.dumps({s: flow_status_label(s) for s in FLOW_STATUS_ALL}),
            )
            .replace("@@FLOW_NOT_SUBMITTED@@", json.dumps(list(NOT_SUBMITTED_STATUSES)))
            .replace("@@AI_RUN_COLOR_CSS@@", build_run_color_css())
        )

    def _view_source_analysis(self, owner):
        from ui.source_analysis import manager_for
        try:
            parts = json.loads(owner)
            if not isinstance(parts, list) or not parts or not all(isinstance(p, str) for p in parts):
                raise ValueError('分析记录标识无效')
            from core.analysis_owner import owner_key
            scope = getattr(self, '_analysis_source_scope', '')
            if parts[0] == 'task' and len(parts) == 2:
                owner = owner_key(*parts, scope)
            elif parts[0] == 'flow' and len(parts) == 3:
                owner = owner_key(*parts, scope if not parts[2] else '')
            root = self._project_path
            if isinstance(parts, list) and len(parts) == 2 and parts[0] == 'card':
                from core.ai_module.pending_questions import card_project
                root = card_project(parts[1]) or root
            if not root:
                raise ValueError('请先打开所属项目')
            manager_for(root).show(owner)
        except (ValueError, OSError) as exc:
            QMessageBox.information(self, '查看AI分析', str(exc))

    def _on_task_edit(self, idx, raw, row, scroll, occurrence=0):
        if not self._inline_edit:
            return
        from core.md_plugins.tasklist_edit import tasklist_item_text, edit_tasklist
        from core.md_plugins.nesting import replace_nested
        from ui.components.task_input_dialog import TaskEditDialog
        try:
            entry = self.editable_source(int(idx))
            if not entry or entry.get('kind') != 'plugin':
                return
            # Validate the DOM source before opening; no stale task can be edited.
            replace_nested(entry['raw'], raw, raw, occurrence)
            title, body = tasklist_item_text(raw, row)
        except ValueError as exc:
            QMessageBox.information(self, '无法修改任务', str(exc))
            return
        token = self._last_render_token
        def save(text):
            if self._last_render_token != token or self.editable_source(int(idx)) != entry:
                raise ValueError('任务已在编辑期间变化，请保留输入并基于最新任务重新打开编辑')
            updated = edit_tasklist(raw, 'edit', row, text)
            from core.md_plugins.task_list import parse_tasklist_fences
            if len(parse_tasklist_fences(updated)) != len(parse_tasklist_fences(raw)):
                raise ValueError('正文包含新的任务行，请使用普通列表或将示例放在代码块内')
            updated = replace_nested(entry['raw'], raw, updated, occurrence)
            if updated != entry['raw']:
                MarkdownPreview._commit_source_edit(self, idx, updated, scroll)
        dialog = TaskEditDialog(title, body, save, self)
        dialog.exec()

    def _on_task_context(self, idx: str, row: int, scroll: str, target_raw=None, occurrence=0) -> None:
        """Compatibility entry for task/blank-area events from older previews."""
        MarkdownPreview._on_plugin_context(self, idx, target_raw, row, scroll, occurrence)

    def _commit_source_edit(self, idx: str, value: str, scroll: str):
        """Native editing dialogs close only after the owning editor saves."""
        handler = self.__dict__.get('_edit_commit_handler')
        if handler is not None:
            if handler(idx, value, scroll) is False:
                raise ValueError('修改未能保存，请检查文档状态和保存提示后重试。')
        else:
            self.edit_block_committed.emit(idx, value, scroll)

    def _on_plugin_context(self, idx: str, target_raw, row: int, scroll: str, occurrence=0, copy_raw=None) -> None:
        """Shared context menu for every registered plugin, independent of tasklists."""
        from PyQt6.QtWidgets import QApplication
        from ui.components.plugin_menu import copy_plugin_content, plugin_context_actions
        if not self._inline_edit:
            from core.md_plugins.editing import plugin_source
            try:
                match = plugin_source(target_raw or '')
            except ValueError:
                return
            menu = QMenu(self)
            common = plugin_context_actions(menu, match['info'], editable=False)
            chosen = menu.exec(QCursor.pos())
            if chosen is common['copy']:
                QApplication.clipboard().setText(target_raw)
            elif chosen is common['copy_content']:
                copy_plugin_content(copy_raw or target_raw)
            return
        try:
            entry = self.editable_source(int(idx))
        except ValueError:
            return
        if not entry or entry.get('kind') != 'plugin':
            if entry and entry.get('kind') in ('document', 'prose-gap', 'prose', 'heading'):
                self._on_document_context(idx, entry, scroll)
            return
        entry = dict(entry)
        from core.md_plugins.tasklist_edit import edit_tasklist
        source = entry.get('plugin_source', entry['raw'])
        raw = target_raw or source
        from core.md_plugins.nesting import compatible_children, insert_child, replace_nested, inside_loop
        from core.md_plugins.fences import match_plugin_fence
        match = match_plugin_fence(raw.strip())
        if not match:
            return
        token = self._last_render_token
        menu = QMenu(self)
        from core.md_plugins.clipboard import paste_plugins, paste_placements
        clipboard = QApplication.clipboard().text()
        try:
            pasteable = paste_placements(source, raw, clipboard, occurrence)
        except ValueError:
            pasteable = set()
        children = compatible_children(raw, inside_loop=inside_loop(source, raw, occurrence))
        common = plugin_context_actions(menu, match['info'], children=children, row=row,
                                        paste_enabled='after' in pasteable, paste_inside='inside' in pasteable)
        settings, edit_plugin = common['settings'], common['edit']
        prompt, content = common.get('prompt'), common.get('content')
        add, edit_task, delete = (common.get(key) for key in ('add_task', 'edit_task', 'delete_task'))
        delete_plugin, actions = common['delete'], common['children']
        chosen = menu.exec(QCursor.pos())
        if chosen is None:
            return
        if chosen is common['copy']:
            QApplication.clipboard().setText(raw)
            return
        if chosen is common['copy_content']:
            copy_plugin_content(copy_raw or raw)
            return
        for placement in pasteable:
            if chosen is common.get('paste_' + placement):
                if self._last_render_token != token or self.editable_source(int(idx)) != entry:
                    QMessageBox.information(self, '任务已变化', '请在当前插件上重新打开右键菜单。')
                    return
                try:
                    updated = paste_plugins(source, raw, clipboard, placement, occurrence=occurrence,
                                            row=row, original=entry['raw'])
                    MarkdownPreview._commit_source_edit(self, idx, updated, scroll)
                except ValueError as exc:
                    QMessageBox.information(self, '无法粘贴插件', str(exc))
                return
        if chosen in (settings, edit_plugin, edit_task, prompt, content):
            if self._last_render_token != token or self.editable_source(int(idx)) != entry:
                QMessageBox.information(self, "任务已变化", "请在当前插件上重新打开右键菜单。")
                return
            try:
                replace_nested(source, raw, raw, occurrence)
                if chosen is edit_task:
                    self._on_task_edit(idx, raw, row, scroll, occurrence)
                    return
                from ui.components.plugin_dialogs import create_plugin_edit_dialog as PluginEditDialog
                def save(updated):
                    if self._last_render_token != token or self.editable_source(int(idx)) != entry:
                        raise ValueError('插件已在编辑期间变化，请保留输入并基于最新插件重新打开设置')
                    updated = replace_nested(source, raw, updated, occurrence)
                    if updated != source:
                        MarkdownPreview._commit_source_edit(self, idx, updated, scroll)
                section = 'prompt' if chosen is prompt else 'content' if chosen is content else ''
                dialog = PluginEditDialog(raw, save, self, edit_content=chosen in (edit_plugin, content), section=section,
                                          lesson_path=load_settings().lesson_path)
                dialog.exec()
            except ValueError as exc:
                QMessageBox.information(self, "无法修改插件", str(exc))
            return
        title = ""
        local = False
        if chosen in actions:
            from ui.components.plugin_dialogs import create_plugin_insert_dialog as PluginInsertDialog
            dlg = PluginInsertDialog(self, plugin_name=actions[chosen], allowed_plugins=children)
            if not dlg.exec():
                return
            child, _ = dlg.result_fence()
        elif chosen is add:
            title, local, accepted = ask_task_text(self)
            if not accepted or not title.strip():
                return
            self._pending_task_input = (title, local)
        elif chosen not in (delete, delete_plugin):
            return
        # 菜单/输入框开启期间可能有状态回写或步骤切换；过期菜单不写新文档。
        if self._last_render_token != token or self.editable_source(int(idx)) != entry:
            QMessageBox.information(self, "任务已变化", "请在当前列表上重新打开右键菜单。新增内容已保留，再次新增时可继续编辑。" if chosen is add else "请在当前列表上重新打开右键菜单。")
            return
        try:
            updated = ('' if chosen is delete_plugin else
                       insert_child(raw, child, row) if chosen in actions else
                       edit_tasklist(raw, 'add' if chosen is add else 'delete', row, title, local=local))
            updated = replace_nested(source, raw, updated, occurrence)
        except ValueError as exc:
            QMessageBox.information(self, "无法修改任务", str(exc) + ('\n新增内容已保留，再次新增时可继续编辑。' if chosen is add else ''))
            return
        self.edit_block_committed.emit(idx, updated, scroll)
        if chosen is add:
            self._pending_task_input = None

    def _on_document_context(self, idx: str, entry: dict, scroll: str) -> None:
        """Insert at the captured prose caret or source gap through the host save."""
        from ui.components.preview_insertion_menu import show_insertion_menu
        show_insertion_menu(self, idx, entry, scroll,
                            lambda value: MarkdownPreview._commit_source_edit(self, idx, value, scroll))

    def _on_flow_inspect_view(self, name: str, task_title: str) -> None:
        if self.receivers(self.flow_inspect_requested):
            self.flow_inspect_requested.emit(name, task_title)
            return
        from ui.components.flowchart_run_dialog import FlowchartRunDialog
        try:
            dialog = FlowchartRunDialog(self, provider=lambda: (self._buffer, self._lookup_document(self._buffer)),
                project_dir=self._project_path, name=name, task=task_title, include_project=False)
            dialog.exec()
        except ValueError as exc:
            QMessageBox.information(self, '无法查看流程', str(exc))

    def _on_flow_run_view(self, name: str, task_title: str, viewport: str, *, restart: bool = False) -> None:
        self._flow_start_scroll = self.decode_scroll_restore(viewport) if viewport else None
        try:
            signal = self.flow_restart_requested if restart else self.flow_run_requested
            signal.emit(name, task_title)
        finally:
            self._flow_start_scroll = None

    def set_markdown(self, text: str, restore_scroll: float | dict | None = None) -> None:
        """设置 Markdown 文本并渲染。

        restore_scroll：渲染完成后要恢复的页面滚动位置（就地编辑提交后的
        整页重渲用它滚回原处，否则每次提交都被打回顶部）。
        """
        from ui.markdown_prose_patch import apply_prose_commit
        if apply_prose_commit(self, text, restore_scroll):
            return
        # Old DOM events must not refer to commands or edit ranges from another
        # document while its replacement is waiting for a visible render slot.
        self._code_blocks = []
        self._edit_sources = []
        self._last_render_token += 1
        self._buffer = text
        self._render_recovery_attempts = 0
        self._lesson_cache.clear()
        self._rendered_buffer = text
        self._append_log = [("md", text)]
        self._needs_render = False
        self._restore_scroll_y = restore_scroll
        # 清掉上一个项目的任务看板快照，避免新项目加载完成后把旧看板
        # 注入到新页面（update_task_list 在 loadFinished 时用 _last_task_items 补齐）
        self._last_task_items = []
        self._last_pipeline_states = {}
        # 换文档后旧的 run 归属不能残留（上一份文档的 run_id 在新文档里没有
        # 对应分组，留着会让第一批输出落进「找不到分组」的回退路径）。
        # 标记归属一并复位：新文档里的第一条输出必须自带标记行，否则重渲时
        # 它会挂到文档末尾那个（上一个项目的）分组名下。
        self._active_run_id = ""
        self._run_labels = {}
        self._run_statuses = {}
        self._running_phase_runs = set()
        self._last_marker_run_id = ""
        self._render()
        self._page_initialized = True

    def append_markdown(self, text: str) -> None:
        """追加 Markdown 文本：页面就绪时增量追加；未就绪（如项目切换后 setHtml
        异步加载期间）只累积并标记，待加载完成统一重渲一次——避免每个追加块都
        整文档重渲（大文档 + 加载期间持续流式输出会把 UI 线程冻结几十秒）。"""
        if not text:
            return
        # 归属切换时先补一行标记（调用方未必每次都经 set_active_run，如
        # start_work / 待确认窗口直接 append；此处兜底，去重后无副作用）。
        self._switch_run_marker(self._active_run_id)
        self._buffer += text
        self._append_log.append(("md", text))
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None and scheduler.defer_append():
            self._page_initialized = True
            return
        # 首次调用：页面从未初始化，直接全量渲染
        if not self._page_initialized:
            self._needs_render = False
            self._render()
            self._page_initialized = True
            return
        # 页面仍在加载（如项目切换后 setHtml 异步加载期间）：只累积标记
        if not self._page_ready:
            self._needs_render = True
            return
        # 增量追加：只将新文本转换为 HTML 并追加到现有页面（已记日志，避免重复回放）
        self._inject_dom(self._markdown_to_html(text))
        self._rendered_buffer = self._buffer

    def clear(self) -> None:
        """清空内容"""
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None:
            scheduler.cancel()
        self._buffer = ""
        self._render_recovery_attempts = 0
        self._force_file_render = False
        self._code_blocks.clear()
        self._edit_sources = []
        self._restore_scroll_y = None
        self._lesson_cache.clear()
        self._action_placeholders.clear()
        self._last_task_items = []
        self._last_pipeline_states = {}
        self._active_run_id = ""
        self._run_labels = {}
        self._run_statuses = {}
        self._running_phase_runs = set()
        self._last_marker_run_id = ""
        self._page_initialized = False
        self._page_ready = True
        self._dom_render_token = None
        self._load_count = 0
        self._needs_render = False
        self._rendered_buffer = ""
        self._append_log = []
        self._last_render_token += 1  # 使未触发的看门狗失效
        old = self._temp_html_path
        if old:
            try:
                os.unlink(old)
            except OSError:
                pass
            self._temp_html_path = None
        self.web.setHtml("")

    # ------------------------------------------------------------------
    # AI 输出分组（同项目并发 run 共享本页面，各自成组）
    # ------------------------------------------------------------------
    def set_active_run(self, run_id: str = "") -> str:
        """设置「紧接着这次 append 归属哪个 run」；空串 = 未分组。

        单值字段足够的原因：Qt 信号槽在 UI 线程**串行**投递，调用方在同一个槽里
        先 ``set_active_run`` 再 append，中间不可能插进另一条 run 的输出槽。
        故无需给十余个 ``append_*`` 各加一个 run 形参（那会扩散到全部调用点）。

        Returns:
            本次切换**需要补写**的标记行文本（不需要则空串）。调用方（MainWindow）
            据此把同一行也写进 ``ai_out.md``——标记是「从这一行起归属该 run」的
            **切换**声明，盘上文本与内存 ``_buffer`` 必须逐字同源，否则重开项目
            时分组会错位（见 :meth:`_switch_run_marker`）。
        """
        self._active_run_id = run_id or ""
        return self._switch_run_marker(self._active_run_id)

    def _switch_run_marker(self, run_id: str) -> str:
        """内容归属切换时补写一行标记；同一条 run 连续输出只写一次。

        **标记是「切换」声明而非「开场」声明**：``wrap_run_groups`` 把标记之后、
        下一个标记之前的内容都归给该 run（同 id 的多次出现合并成一个分组）。并发
        run 的交错输出（A1 B1 A2）若只在各自起跑时写一行标记，文本里就无从判断
        A2 属于 A——重渲/重开项目会把 A2 归到 B 组里去。故每次归属变化都补一行，
        文本自身即可复原分组。

        Returns:
            写进 ``_buffer``/``_append_log`` 的标记行（无需切换时空串）。
        """
        if not run_id or run_id == self._last_marker_run_id:
            return ""
        label, color_idx = self._run_labels.get(run_id, ("", 0))
        marker = build_run_marker(run_id, label, color_idx)
        self._buffer += marker
        self._append_log.append(("md", marker))
        self._last_marker_run_id = run_id
        return marker

    def begin_run_group(self, run_id: str, label: str = "", color_idx: int = 0) -> None:
        """开一个 run 的输出分组：标记进累积区，容器注入页面末尾。

        标记（HTML 注释）写进 ``_buffer``/``_append_log`` 是为了**重渲与重开 Tab
        后能复原分组**——``ai_out.md`` 里也是同一行标记，``_render`` 末尾经
        ``wrap_run_groups`` 一次性包回 ``<details class="ai-run-group">``。

        ⚠️ 实时路径**不能**走 ``append_markdown(marker)``：那会把注释本身也注入
        实时 DOM，留下一个多余的 ``<p><!-- AI_RUN… --></p>`` 空段落，而重渲路径
        是把注释**吃掉**的——两条路径就不一致了。这里只注入分组容器。
        """
        if not run_id:
            return
        self._run_labels[run_id] = (label, color_idx)
        self._running_phase_runs.add(run_id)
        marker = build_run_marker(run_id, label, color_idx)
        self._buffer += marker
        self._append_log.append(("md", marker))
        self._last_marker_run_id = run_id
        self._active_run_id = run_id
        if not self._page_initialized:
            self._needs_render = False
            self._render()
            self._page_initialized = True
            return
        if not self._page_ready:
            self._needs_render = True
            return
        # 只注入容器的开标签（+ 立刻闭合，等 append 往里塞内容时由 JS 定位到 body）
        self._inject_dom(
            build_run_group_open(run_id, label, color_idx) + "</div>\n</details>\n"
        )

    def update_run_status(self, run_id: str, text: str) -> None:
        """Replace a run's header status without appending or persisting output."""
        if text:
            self._run_statuses[run_id] = text
        else:
            self._run_statuses.pop(run_id, None)
        if not self._page_ready:
            return
        self.web.page().runJavaScript(f"""
        (function() {{
            var group = Array.from(document.querySelectorAll('.ai-run-group')).find(
                function(el) {{ return el.dataset.runId === {json.dumps(run_id)}; }});
            if (!group || group.dataset.state === 'done' || group.dataset.state === 'halted') return;
            var status = group.querySelector('.ai-run-head > .ai-run-status');
            if (!status) return;
            status.textContent = {json.dumps(text)};
            status.dataset.busy = {json.dumps('true' if text else 'false')};
        }})();
        """)

    def end_run_group(self, run_id: str, state: str = "done") -> None:
        """收尾一个 run 的分组：补结束标记，并把页面里那个分组标成已结束。

        结束标记同样进 ``_buffer``/``_append_log``（重渲时靠它闭合分组、回填
        ``data-state``）。运行被强杀时也会走这里（``state="halted"``），故文件里
        的分组总是闭合的，不会留下「看起来还在跑」的孤儿。
        """
        if not run_id:
            return
        self.update_run_status(run_id, '')
        self._running_phase_runs.discard(run_id)
        if self._active_run_id == run_id:
            self._active_run_id = ""
        # 结束标记 = 「此后不归属任何 run」；下一次输出（哪怕还是这条 run 的迟到
        # 输出）会因归属已复位而重新补一行标记，内容仍归回同一个分组。
        self._last_marker_run_id = ""
        marker = build_run_end_marker(state)
        self._buffer += marker
        self._append_log.append(("md", marker))
        if not self._page_ready:
            self._needs_render = True
            return
        self._set_run_group_state(run_id, state)

    def _set_run_group_state(self, run_id: str, state: str) -> None:
        """就地给页面里的分组开标签补 ``data-state``（不整页重渲，勿回退）。

        已结束的分组默认折叠：分组本身和组内的「思考与分析」一起收起，只留表头
        （与重渲路径 ``build_run_group_open`` 的默认态一致——用户拍板「当前任务也
        默认折叠，跟思考和分析一样结束了就折叠」）。
        """
        js = f"""
        (function() {{
            var group = document.querySelector(
                '.ai-run-group[data-run-id="' + {json.dumps(run_id)} + '"]');
            if (!group) return;
            group.setAttribute('data-state', {json.dumps(state)});
            group.open = false;
            group.querySelectorAll('details.ai-phase-analysis').forEach(function(el) {{ el.open = false; }});
        }})();
        """
        self.web.page().runJavaScript(js)

    def append_action_placeholder(self, action_id: str, summary: str) -> None:
        """追加操作调用占位符：一行「🔧 工具: 入参摘要」；入参有多行时原文折叠在它下面。

        ⚠️ 占位符按转义好的 HTML 发，不按 Markdown 发（勿回退成 ``append_markdown(f"\\n🔧 {summary}\\n")``）：
        摘要来自模型的工具入参，走 Markdown 时里面的标签会原样进页面——``<s>`` 让后面的文字
        全带删除线（见 :func:`_summary_html`），``<img onerror>`` 会执行脚本，多行命令里的 ``#``
        还会被当成标题。完整的多行入参（整份计划、多行命令）用折叠块按原文显示，和会话文件里
        的留痕（``fenced_output``）一致。
        """
        self._action_placeholders[action_id] = summary
        text = str(summary or "")
        html_block = f'<p>🔧 {_html.escape(_summary_text(text))}</p>\n'
        if len([line for line in text.splitlines() if line.strip()]) > 1:
            html_block += (
                f'<div class="action-result-block">\n'
                f'<details>\n'
                + _summary_html("📄", f"完整入参（{len(text.splitlines())} 行）") +
                f'<pre><code>{_html.escape(text)}</code></pre>\n'
                f'</details>\n'
                f'</div>\n'
            )
        self._append_html(html_block)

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
            + _summary_html(status_icon, cached_summary) +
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
        body = _format_diff_spans(diff_text)
        html_block = (
            f'<div class="action-result-block">\n'
            f'<details open>\n'
            + _summary_html("📝", cached_summary) +
            f'<pre style="white-space:pre-wrap;font-family:\'Consolas\', \'Courier New\', \'Microsoft YaHei\', monospace;'
            f'font-size:13px;line-height:1.45;margin:4px 0;">'
            f'<code class="hljs">{body}</code></pre>\n'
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
            + _summary_html(status_icon, summary) +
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
            + _summary_html("📥", title) +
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

    def append_ask_user(
        self,
        question_id: str,
        payload: dict,
        *,
        pending: bool = False,
        status: str = "",
        resolved_images: dict | None = None,
        answered: bool = False,
    ) -> None:
        """渲染 AskUserQuestion 提问卡片。

        Args:
            question_id: 问题唯一标识（与回传答案配对）
            payload: ``{"questions": [...]}``，每个 question 含 question/header/options/multiSelect，
                可另带 ``images``（本问题截图）与顶层 ``images``（卡片顶部共享截图）
            pending: True = 非阻塞卡片（待确认窗口里那张），多出「▶ 立即处理 / 🗑 删除」动作行
            status: 非阻塞卡片的状态注记（如「✅ 已确认，等待 AI 处理」）
            resolved_images: 图片引用 → 内联渲染用的 data URL/路径 的映射
                （读文件由调用方负责，本方法只做纯字符串构造）；
                未提供的引用按原样渲染为一行路径文字
            answered: 该卡片用户已经作答过（从盘上重渲的 answered/consumed 卡片）——
                块带 ``answered`` 类（选项锁定 + JS ``onPendingProcess`` 的守卫放行）
        """
        questions = payload.get("questions") if isinstance(payload, dict) else None
        if not isinstance(questions, list) or not questions:
            # 没有结构化选项时，退化为纯文本提示
            self.append_markdown("\n> ❓ AI 有问题需要您确认，但未提供可选选项。\n")
            return
        top_images = payload.get("images") if isinstance(payload, dict) else None
        html = self._build_ask_user_html(
            question_id,
            questions,
            pending=pending,
            status=status,
            top_images=top_images if isinstance(top_images, list) else None,
            resolved_images=resolved_images,
            answered=answered,
            queue_paused=bool(payload.get('queue_paused', False)),
        )
        self._append_html(html)

    def _render_images(self, images: list | None, resolved: dict | None) -> list[str]:
        """把一组图片引用渲染成 ``<img>``（能内联时）或一行路径文字（降级）。"""
        parts: list[str] = []
        for img in images or []:
            if not isinstance(img, str) or not img.strip():
                continue
            raw = img.strip()
            src = (resolved or {}).get(raw) or raw
            if src.startswith("data:image/"):
                parts.append(f'<img class="ask-img" src="{_html.escape(src, quote=True)}">')
            elif src.startswith(("http://", "https://", "file://")) or os.path.isabs(src):
                parts.append(f'<img class="ask-img" src="{_html.escape(src, quote=True)}">')
            else:
                # 读不回来（不存在 / 超限 / 非图片）→ 至少让用户看到路径
                parts.append(f'<div class="ask-img-path">🖼 {_html.escape(src)}</div>')
        return parts

    def _build_test_gallery(self, case: dict, resolved: dict | None) -> str:
        steps = case.get("steps") or []
        if not steps:
            return ""
        parts = ['<div class="test-step-gallery" data-index="0">']
        if case.get("preconditions"):
            parts.append('<div><b>前置条件</b>' + _ask_md_html(str(case['preconditions'])) + '</div>')
        parts.append('<div class="test-step-controls"><button onclick="wbTestStep(this,-1)">上一张</button>'
                     f'<span class="test-step-position">1 / {len(steps)}</span>'
                     '<button onclick="wbTestStep(this,1)">下一张</button>'
                     '<select aria-label="选择测试步骤" onchange="wbTestStep(this,0,Number(this.value))">')
        for index, step in enumerate(steps):
            parts.append(f'<option value="{index}">步骤 {index + 1}：{_html.escape(str(step.get("description", ""))[:60])}</option>')
        parts.append('</select></div>')
        labels = {"executed": "操作已执行，截图待人工检查", "failed": "执行失败", "not_run": "未执行"}
        for index, step in enumerate(steps):
            parts.append('<figure class="test-step-slide"' + (' hidden' if index else '') + '>')
            ref = str(step.get("image") or "")
            src = (resolved or {}).get(ref)
            if src:
                attr = 'src' if index == 0 else 'data-src'
                parts.append(f'<div class="test-step-picture"><img {attr}="{_html.escape(src, quote=True)}" '
                             f'alt="步骤 {index + 1} 截图" onclick="this.classList.toggle(\'zoomed\')" '
                             'onerror="this.alt=\'截图无法加载，请检查证据文件是否仍存在\'"></div>')
            else:
                if step.get('status') == 'not_run':
                    reason = '本步骤未执行，因此没有截图'
                elif step.get('screenshot') == 'none':
                    reason = '本步骤不要求截图，仅记录操作结果'
                elif ref:
                    reason = '截图文件不存在或已移走'
                else:
                    reason = '本步骤未生成截图'
                parts.append(
                    '<div class="test-step-error">' + _html.escape(reason) + '</div>'
                )
            parts.append('<figcaption class="test-step-caption">'
                         f'<b>步骤 {index + 1} · 操作内容</b>' + _ask_md_html(str(step.get('description', ''))) +
                         '<b>检测点</b>' + _ask_md_html(str(step.get('check', ''))) +
                         '<div>' + _html.escape(labels.get(step.get('status'), '待人工检查')) + '</div>')
            if step.get('error'):
                parts.append('<div class="test-step-error">' + _html.escape(str(step['error'])) + '</div>')
            parts.append('</figcaption></figure>')
        parts.append('<div><b>最终检测点</b>' + _ask_md_html(str(case.get('final_check', ''))) + '</div>')
        parts.append('<small>点击截图可查看原始尺寸；最终通过/失败由人工在下方确认。</small></div>')
        return ''.join(parts)

    def _build_ask_user_html(
        self,
        question_id: str,
        questions: list,
        *,
        pending: bool = False,
        status: str = "",
        top_images: list | None = None,
        resolved_images: dict | None = None,
        answered: bool = False,
        queue_paused: bool = False,
    ) -> str:
        """构建提问卡片的 HTML（含截图 + 选项按钮/复选框 + 自定义文本 + 提交按钮）。"""
        qid_attr = _html.escape(question_id, quote=True)
        cls = "ask-user-block pending" if pending else "ask-user-block"
        if pending and answered:
            # 已作答过的卡片从盘上重渲也要带 answered 类：JS onPendingProcess 的
            # 守卫（block.classList.contains('answered')）靠它放行「▶ 立即处理」，
            # 缺了它重开窗口后点 ▶ 会静默无反应（真机报过「点击没反应」）。
            cls += " answered"
        parts = [f'<div class="{cls}" id="ask-{qid_attr}">']
        from core.ai_module.human_tasks import needs_ai_followup
        continue_ai = needs_ai_followup({'questions': questions})
        if pending:
            parts.append('<p>' + ('提交后，需要 AI 续办的事项进入任务队列。' if continue_ai
                                  else '提交后保存人工结论并直接完成，不启动 AI。') + '</p>')
        if pending and any(q.get('work_items') for q in questions if isinstance(q, dict)):
            for question in questions:
                parts.append('<div class="ask-user-title">' + _html.escape(str(question.get('header') or '人工处理')) + '</div>')
                parts.append(_ask_md_html(str(question.get('question') or '')))
                parts.append(f"<p>{len(question.get('work_items', []))} 项检查 / 填写事项</p>")
            parts.append('<div class="ask-status-note">' + _html.escape(status) + '</div>')
            parts.append('<button class="pending-btn" onclick="wbHumanTask(this)">打开人工处理面板</button>')
            parts.append('<button class="pending-btn" onclick="wbCardAnalysis(this)">查看AI分析</button>')
            if not answered:
                parts.append('<button class="pending-btn" onclick="onPendingIgnore(this)">忽略</button>')
            queue_label = '恢复执行' if queue_paused else '暂不执行'
            if continue_ai:
                parts.append(f'<button class="pending-btn pending-process" onclick="onPendingProcess(this)">{queue_label}</button>')
            parts.append('<button class="pending-btn" onclick="onPendingDelete(this)">删除</button></div>')
            return ''.join(parts)

        if pending:
            parts.append(
                '<div class="ask-user-title">⏸️ AI 的非阻塞确认（AI 已继续，未在此等待）'
                '，请选择后点击「提交回答」</div>'
            )
        else:
            parts.append('<div class="ask-user-title">❓ AI 需要您的确认，请选择后点击「提交回答」继续</div>')

        parts.extend(self._render_images(top_images, resolved_images))

        for qidx, q in enumerate(questions):
            if not isinstance(q, dict):
                continue
            raw = str(q.get("question", ""))
            header = str(q.get("header", "")).strip()
            multi = bool(q.get("multiSelect", False))
            options = q.get("options") or []

            parts.append(f'<div class="ask-user-question" data-qidx="{qidx}">')
            if header:
                parts.append(f'<div class="ask-q-header">{_html.escape(header)}</div>')
            # statement 按 markdown 渲染（卡片本就在 WebEngine 里）；data-raw 存
            # 三段转义后的原文，onAskSubmit 优先读它回传——折叠（ask-fold）后
            # innerText 不再完整，data-raw 是原文唯一可靠来源。
            qtext_html = _ask_md_html(raw)
            if len(raw) > _ASK_FOLD_CHARS:
                qtext_html = (
                    f'<details class="ask-fold">'
                    f'<summary>📋 说明较长（{len(raw)} 字），点击展开</summary>'
                    f'{qtext_html}</details>'
                )
            parts.append(
                f'<div class="ask-q-text ask-md" data-raw="{_ask_raw_attr(raw)}">{qtext_html}</div>'
            )
            q_images = q.get("images")
            if isinstance(q.get("test_case"), dict):
                parts.append(self._build_test_gallery(q["test_case"], resolved_images))
            if isinstance(q_images, list):
                parts.extend(self._render_images(q_images, resolved_images))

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
        if status:
            parts.append(f'<div class="ask-status-note">{_html.escape(status)}</div>')
        if pending:
            # 「▶ 立即处理」渲染恒可点：作答前点击由宿主提示先作答，
            # 提交后由 mark_ask_user_state(lock_process=True) 就地置灰
            queue_label = '恢复执行' if queue_paused else '暂不执行'
            # 「🔄 复现」：AI 调 confirm 时留了 repro 复现指令（questions 里任一
            # repro 非空）才渲染；排首位（复现→作答→处理 的自然流）。不随作答态
            # 门控（镜像 🗑 删除：pending/answered/consumed 都可再复现），
            # mark_ask_user_state 只碰 .pending-process，天然不波及。
            repro_btn = ""
            repro_label = "▶ 立即执行（真机复现）" if any(isinstance(q, dict) and q.get("test_case") for q in questions) else "🔄 复现"
            if any(isinstance(q, dict) and str(q.get("repro") or "").strip() for q in questions):
                repro_btn = (
                    '<button class="pending-btn pending-repro" '
                    f'onclick="onPendingRepro(this)">{repro_label}</button>'
                )
            ignore_btn = (
                '<button class="pending-btn pending-ignore" '
                'onclick="onPendingIgnore(this)">忽略</button>'
            ) if not answered else ""
            parts.append(
                '<div class="pending-actions">'
                f'{repro_btn}'
                f'{ignore_btn}'
                f'<button {"" if continue_ai else "hidden"} class="pending-btn pending-process" '
                f'onclick="onPendingProcess(this)">{queue_label}</button>'
                '<button class="pending-btn pending-delete" '
                'onclick="onPendingDelete(this)">🗑 删除</button>'
                '</div>'
            )
        parts.append('<button class="pending-btn" onclick="wbCardAnalysis(this)">查看AI分析</button>')
        parts.append('</div>')
        return "".join(parts)

    def _refresh_card_analysis(self, question_id: str) -> None:
        from core.analysis_owner import owner_key
        self._view_source_analysis(owner_key('card', question_id))

    def _open_human_task(self, question_id: str) -> None:
        self._open_card_window(question_id, analysis=False)

    def _open_card_window(self, question_id: str, *, analysis: bool):
        from core.ai_module.pending_questions import card_project
        from ui.human_task_dialog import CardAnalysisDialog, HumanTaskDialog
        from PyQt6.QtWidgets import QMessageBox
        project_dir = card_project(question_id)
        if not project_dir:
            QMessageBox.information(self, '卡片记录', '没有找到持久化记录，请先打开所属项目。')
            return
        windows = self.__dict__.setdefault('_card_windows', {})
        key = (question_id, analysis)
        dialog = windows.get(key)
        if dialog is None or not dialog.isVisible():
            if dialog is not None:
                dialog.deleteLater()
            dialog = (CardAnalysisDialog(project_dir, question_id, self) if analysis else
                      HumanTaskDialog(project_dir, question_id, self.ask_user_answered.emit, self))
            windows[key] = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def append_permission(self, request_id: str, payload: dict) -> None:
        """渲染 can_use_tool 权限确认卡片（与 AskUserQuestion 卡片同构，替代原模态弹窗）。

        Args:
            request_id: 请求唯一标识（与回传决定配对）
            payload: permission_tool.PermissionBridge.ask 组装的请求字段
                （tool_name/title/description/blocked_path/decision_reason），
                另含 main_window 预格式化的 ``input_preview``（工具输入可读文本）
        """
        html = self._build_permission_html(request_id, payload)
        self._append_html(html)

    def _build_permission_html(self, request_id: str, payload: dict) -> str:
        """命令请求直接展示描述与原始命令；其他工具保留输入预览。"""
        parts = [f'<div class="permission-block" id="perm-{_html.escape(request_id, quote=True)}">']
        title = str(payload.get("title") or f"AI 想使用 {payload.get('tool_name', '工具')}")
        parts.append(f'<div class="perm-title">🔐 权限确认 · {_html.escape(title)}</div>')

        tool_input = payload.get("input")
        if not isinstance(tool_input, dict):
            try:
                tool_input = json.loads(tool_input if isinstance(tool_input, str)
                                        else payload.get("input_preview") or "{}")
            except (ValueError, TypeError):
                tool_input = {}
        if not isinstance(tool_input, dict):
            tool_input = {}
        command = tool_input.get("command")
        is_command = isinstance(command, str) and bool(command.strip())
        description = str((tool_input.get("description") if is_command else None)
                          or payload.get("description") or "").strip()
        if description:
            parts.append(f'<div class="perm-desc">{_html.escape(description)}</div>')
        if is_command:
            parts.append('<div class="perm-input"><div class="perm-meta">执行命令</div>'
                         f'<pre><code>{_html.escape(command)}</code></pre></div>')
        blocked_path = str(payload.get("blocked_path") or "").strip()
        if blocked_path:
            parts.append(f'<div class="perm-meta">涉及路径：{_html.escape(blocked_path)}</div>')
        decision_reason = str(payload.get("decision_reason") or "").strip()
        if decision_reason:
            parts.append(f'<div class="perm-meta">触发原因：{_html.escape(decision_reason)}</div>')

        input_preview = str(payload.get("input_preview") or "").strip()
        if input_preview and not is_command:
            parts.append(
                '<details class="perm-input"><summary>工具输入详情</summary>'
                f'<pre><code>{_html.escape(input_preview)}</code></pre></details>'
            )

        parts.append(
            '<label class="perm-always"><input type="checkbox" class="perm-always-check">'
            '本次运行内全部允许（不再询问）</label>'
        )
        parts.append(
            '<div class="perm-actions">'
            '<button class="perm-btn perm-allow" onclick="onPermissionSelect(this, true)">✅ 允许</button>'
            '<button class="perm-btn perm-deny" onclick="onPermissionSelect(this, false)">❌ 拒绝</button>'
            '</div>'
        )
        parts.append('</div>')
        return "".join(parts)

    def mark_permission_state(self, request_id: str, note: str) -> None:
        """同步权限卡片的已决状态，重绘后仍不可重复作答。"""
        self._mark_card_state(f'perm-{request_id}', note, 'perm-note')

    def _update_card_html(self, card_id: str, update: Callable[[str], str]) -> None:
        """Keep card mutations in the replay source, including during page loading."""
        marker = f'id="{_html.escape(card_id, quote=True)}"'
        for index, (kind, html) in enumerate(self._append_log):
            if kind != 'html' or marker not in html:
                continue
            updated = update(html)
            if updated:
                self._append_log[index] = ('html', updated)
            else:
                self._append_log.pop(index)
            if not self._page_ready:
                self._needs_render = True
            break

    def mark_ask_user_state(self, question_id: str, note: str,
                            *, lock_process: bool = False) -> None:
        """同步回放记录并就地标记已决/更新状态注记，不整页重渲。

        已决卡片的注记文本**就地更新**（answered → consumed 两段状态都用它翻，
        此前二次调用早退、文字永远停在第一次的「已确认」上）。非阻塞卡片上
        顺带点亮「▶ 立即处理」（作答可能来自另一个界面（如待确认窗口回填
        状态），不能只靠卡内 JS 的 ``onAskSubmit``）；``lock_process=True``
        则反过来置灰（答复已提交给 AI 后再点没有意义）。
        """
        self._mark_card_state(f'ask-{question_id}', note, 'ask-answered-note', lock_process=lock_process)

    def _mark_card_state(self, card_id: str, note: str, note_class: str,
                         *, lock_process: bool = False) -> None:
        """Questions and permissions share one replay-safe resolved-state update."""
        def update(html):
            classes = html.split('"', 2)[1]
            if 'answered' not in classes.split():
                html = html.replace(f'class="{classes}"', f'class="{classes} answered"', 1)
            html = re.sub(r'<div class="(?:ask-status-note|' + re.escape(note_class) + r')">.*?</div>',
                          '', html, flags=re.S)
            html = re.sub(r'(<(?:button|input)\b[^>]*\bclass="(?:ask-submit|perm-btn [^"]+|perm-always-check)"'
                          r'[^>]*?)(?: disabled)?(>)', r'\1 disabled\2', html)
            process_class = 'class="pending-btn pending-process"'
            html = html.replace('class="pending-btn pending-process disabled" disabled', process_class)
            html = html.replace('class="pending-btn pending-process disabled"', process_class)
            if lock_process:
                html = html.replace(process_class, 'class="pending-btn pending-process disabled" disabled')
            return html.removesuffix('</div>') + f'<div class="{note_class}">{_html.escape(note)}</div></div>'

        # DOM-only updates are lost when a later append reloads the page.
        self._update_card_html(card_id, update)
        if not self._page_ready:
            return
        id_json = json.dumps(card_id)
        note_json = json.dumps(note)
        note_class_json = json.dumps(note_class)
        toggle = "add" if lock_process else "remove"
        js = (
            "(function(){"
            f"var b=document.getElementById({id_json});"
            "if(!b)return;"
            "b.classList.add('answered');"
            "b.querySelectorAll('.ask-submit,.perm-btn,.perm-always-check').forEach(function(el){el.disabled=true;});"
            # 渲染期带下来的 .ask-status-note 被 answered-note 取代，撤下防两行并排
            "var s=b.querySelector('.ask-status-note');"
            "if(s)s.parentNode.removeChild(s);"
            f"var n=b.querySelector({json.dumps('.' + note_class)});"
            f"if(!n){{n=document.createElement('div');n.className={note_class_json};b.appendChild(n);}}"
            f"n.textContent={note_json};"
            f"var p=b.querySelector('.pending-process');"
            f"if(p){{p.classList.{toggle}('disabled');p.disabled={json.dumps(lock_process)};}}"
            "})();"
        )
        self.web.page().runJavaScript(js)

    def remove_ask_card(self, question_id: str) -> None:
        """从页面及回放记录移除一张提问卡片，不整页重渲。

        与 ``mark_ask_user_state`` 的区别：那个是就地锁定，这个是整块拿掉。
        仅用于待确认窗口（那页卡片少、不会被流式输出打散），避免重渲打回滚动位置。
        """
        self._update_card_html(f'ask-{question_id}', lambda html: '')
        if not self._page_ready:
            return
        id_json = json.dumps(f"ask-{question_id}")
        js = (
            "(function(){"
            f"var b=document.getElementById({id_json});"
            "if(b&&b.parentNode)b.parentNode.removeChild(b);})();"
        )
        self.web.page().runJavaScript(js)

    # ── 代码修改审阅卡（类 PR：按原因分卡、按文件接受/拒绝）──────────────────

    def _build_change_card_html(self, group_id: str, run_id: str,
                                reason: str, files: list) -> str:
        """构建审阅卡 HTML（纯构建，不发 JS、不写 log）。

        files 是宿主（main_window）备好的展示 dict 列表：
        ``{change_id, path(展示名), abs_path, diff, added, removed, state?, note?}``；
        ``state="answered"`` 的行按已决渲染（update 重建时保留既有作答态）。
        """
        def esc(s) -> str:
            return _html.escape(str(s), quote=True)

        explanation = str(reason or "").strip()
        parts = [
            f'<div class="change-card" id="chg-{esc(group_id)}" data-run-id="{esc(run_id)}">',
            (f'<div class="chg-reason">{esc(explanation)}</div>' if explanation else ''),
            '<div class="change-files">',
        ]
        for f in files:
            cid = esc(f.get("change_id", ""))
            diff_text = str(f.get("diff") or "")
            answered = f.get("state") == "answered"
            state = "answered" if answered else "pending"
            # 每文件一行：路径 + 增删统计 + 接受/拒绝按钮（行末），行本身即差异
            # 折叠开关（点行展开 diff）。按钮 onclick 里的 stopPropagation 防止
            # 点按钮顺带翻转 details。
            parts.append(
                f'<details class="change-file{" answered" if answered else ""}" '
                f'id="chgfile-{cid}" data-change-id="{cid}" data-state="{state}">'
            )
            parts.append('<summary class="chg-file-head">')
            parts.append(format_diff_file_summary(f.get('path', ''), f.get('added'), f.get('removed'), f.get('abs_path', '')))
            if f.get("note"):
                parts.append(f'<span class="chg-note">{esc(f["note"])}</span>')
            parts.append('<span class="chg-actions">')
            parts.append('<button class="chg-btn chg-accept" title="保留该文件的修改" onclick="event.stopPropagation();onChangeFileAnswer(this, true)">✅ 接受</button>')
            parts.append('<button class="chg-btn chg-reject" title="把该文件回退到修改前；新建文件先备份到 .worknode/review_rejects/ 再删除" onclick="event.stopPropagation();onChangeFileAnswer(this, false)">❌ 拒绝</button>')
            parts.append('<button class="chg-btn chg-copy" title="复制该文件的修改差异" '
                         'onclick="onChangeFileCopy(event, this)"' + ('' if diff_text else ' disabled') + '>复制</button>')
            parts.append('</span>')
            parts.append('</summary>')
            if diff_text:
                parts.append(f'<pre class="chg-diff"><code class="hljs">{_format_diff_spans(diff_text)}</code></pre>')
            parts.append('</details>')
        parts.append('</div>')
        parts.append('</div>')
        return "".join(parts)

    def append_change_card(self, group_id: str, run_id: str,
                           reason: str, files: list) -> None:
        """追加一张代码修改审阅卡（经 _append_html 落进当前 run 的分组）。"""
        self._append_html(self._build_change_card_html(group_id, run_id, reason, files))

    def update_change_card(self, group_id: str, run_id: str,
                           reason: str, files: list) -> None:
        """同组新文件并入：重建整卡 HTML，双写更新（live DOM + _append_log 条目）。

        正确性核心：_append_log 里按 ``id="chg-{group_id}"`` 定位唯一条目**原地
        替换**（保序），看门狗重渲/整页回放时看到的已是最新内容——只改 live DOM
        的话，任何一次重渲都会把并入的文件行丢掉。页面未就绪只改 log + 置
        ``_needs_render``（加载完成统一重渲一次，对齐 _append_html 的防冻结策略）。
        """
        html = self._build_change_card_html(group_id, run_id, reason, files)
        marker = f'id="chg-{group_id}"'
        for i, (kind, payload) in enumerate(self._append_log):
            if kind == "html" and marker in payload:
                self._append_log[i] = ("html", html)
                break
        else:
            # log 里没有（异常时序）：退化为追加，绝不静默丢并入的文件行
            self._append_html(html)
            return
        if not (self._page_initialized and self._page_ready):
            self._needs_render = True
            return
        id_json = json.dumps(f"chg-{group_id}")
        html_json = json.dumps(html)
        js = (
            "(function(){"
            f"var old=document.getElementById({id_json});"
            "if(!old)return;"
            "var t=document.createElement('div');"
            f"t.innerHTML={html_json};"
            "if(t.firstChild)old.parentNode.replaceChild(t.firstChild,old);"
            "})();"
        )
        self.web.page().runJavaScript(js)

    def mark_change_state(self, change_id: str, note: str, state: str = "answered") -> None:
        """把审阅卡的某文件行就地翻成已决/复位为待决，不整页重渲。

        ``state="answered"``：置 data-state、加 answered 类（CSS 置灰按钮）、
        更新 ``.chg-note``（没有则创建；可重复更新，对齐 mark_ask_user_state）。
        注记落在 ``summary`` 行里（那行折叠时也可见——已决结论不该要求展开）。
        ``state="pending"``：复位——conflict 弹窗用户选「不回退」后可重新选择。
        """
        id_json = json.dumps(f"chgfile-{change_id}")
        note_json = json.dumps(note)
        js = (
            "(function(){"
            f"var b=document.getElementById({id_json});"
            "if(!b)return;"
            f"b.dataset.state={'\"answered\"' if state == 'answered' else '\"pending\"'};"
            f"b.classList.{'add' if state == 'answered' else 'remove'}('answered');"
            "var n=b.querySelector('.chg-note');"
            "if(!n){n=document.createElement('span');n.className='chg-note';"
            "var h=b.querySelector('.chg-file-head');"
            "if(h)h.insertBefore(n,h.querySelector('.chg-actions'));else b.appendChild(n);}"
            f"n.textContent={note_json};"
            "})();"
        )
        self.web.page().runJavaScript(js)

    def _replay_append_log(self) -> str:
        """按原始类型回放累积块，HTML 块不再经过 Markdown 预处理。"""
        parts = []
        for kind, payload in self._append_log:
            # append_ask_user 等已经给出完整 HTML。全量回放时若再次送进
            # _markdown_to_html，自动链接会把 img 的 file:///... src 改成
            # Markdown 链接文本，导致 second 项目批量卡片的截图全部加载失败。
            parts.append(payload if kind == "html" else self._markdown_to_html(payload))
        return "".join(parts)

    def _render(self) -> None:
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None:
            scheduler.request()
            return
        # Lightweight rendering harnesses may deliberately omit Qt initialization.
        MarkdownPreview._render_now(self)

    def _render_now(self) -> None:
        """将累积内容（markdown + HTML 块，按追加顺序）渲染为 HTML 并显示"""
        self._needs_render = False  # 本次渲染覆盖当前全部累积内容
        self._code_blocks = []
        # 可编辑块登记表随文档重建（data-wb-edit 索引从 0 重新分配；
        # 增量 append 路径不经这里，只追加不重建）
        self._edit_sources = []
        html = self._replay_append_log()
        self._prose_join_backups = {}
        # 分组复原：把标记之间的顶层片段包回 <details class="ai-run-group">。
        # **单次正则切片**（见 core/ai_run_group 的性能约束），无标记时逐字节不变。
        # 分组只由 _buffer/_append_log 里的标记决定，不靠实时 DOM 记忆——故看门狗
        # 重渲、切 Tab 重载、甚至 _append_log 被塌成单条，都能照样还原分组。
        html = wrap_run_groups(html, body_transform=wrap_output_phases)
        if self._inline_edit:
            from core.markdown.prose import add_prose_gaps
            html = add_prose_gaps(html, self._buffer, self._edit_sources, self._register_prose_gap)
            # Prose/headers also support double-click editing; specialized blocks
            # keep their narrower source range through closest('[data-wb-edit]').
            idx = self._register_edit_source("document", self._buffer, self._buffer, 0)
            html = f'<div data-wb-document data-wb-edit="{idx}">{html}</div>'
        full_html = self._html_template.replace("{content}", html)
        self._rendered_buffer = self._buffer
        self._page_ready = False
        # 看门狗：loadFinished 丢失（导航被顶掉/失败）时强制恢复就绪，
        # 避免 _page_ready 永久 False 导致后续 append 全部被延迟、页面看似卡死。
        self._last_render_token += 1
        token = self._last_render_token
        self._dom_render_token = token
        full_html = full_html.replace('<head>', '<head><meta name="worknode-render-token" content="' + str(token) + '">', 1)
        self._load_html(full_html)
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None:
            scheduler.arm_watchdog(token, self._LOAD_WATCHDOG_MS)
        else:
            QTimer.singleShot(self._LOAD_WATCHDOG_MS, lambda: self._on_render_watchdog(token))

    def _load_html(self, full_html: str) -> None:
        """把完整 HTML 加载到 WebEngine。

        小文档用 setHtml（data URL，简单可靠）；大文档写临时文件后用
        setUrl(file://) 加载，规避 setHtml 内部 data URL 的长度限制
        （大 HTML 会导航静默失败 → 页面空白 + loadFinished 不触发）。
        file:// 加载同样触发 loadStarted/loadFinished，状态机不变。
        """
        # 普通页面和临时 HTML 页面均以 Markdown 所在目录解析资源。
        # 临时文件的目录不是文档目录；用 base 保证两种加载路径一致。
        base_url = None
        asset_dir = os.path.dirname(getattr(self, '_document_path', '')) or self._project_path
        if asset_dir:
            document_path = getattr(self, '_document_path', '')
            base_url = QUrl.fromLocalFile(os.path.abspath(document_path) if document_path else os.path.abspath(asset_dir) + os.sep)
            base_tag = '<base href="' + _html.escape(base_url.toString(), quote=True) + '">'
            full_html = full_html.replace('<head>', '<head>' + base_tag, 1)
        if (not self._force_file_render and 'class="test-step-gallery"' not in full_html
                and len(full_html.encode("utf-8", errors="replace")) < self._LARGE_HTML_BYTES
                and len(QUrl.toPercentEncoding(full_html)) < 2 * 1024 * 1024 - 1024):
            self._local_evidence_page = False
            if base_url is not None:
                self.web.setHtml(full_html, base_url)
            else:
                self.web.setHtml(full_html)
            self._cleanup_temp_html()
            return
        import tempfile
        fd, path = tempfile.mkstemp(suffix=".html", prefix="worknode_aiout_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(full_html)
        except Exception:
            try:
                os.unlink(path)
            except OSError:
                pass
            raise
        # 新文件已写好，旧临时文件不再被引用 → 清理
        self._cleanup_temp_html()
        self._temp_html_path = path
        self._local_evidence_page = True
        self.web.setUrl(QUrl.fromLocalFile(path))

    def _cleanup_temp_html(self) -> None:
        """删除当前大文档临时文件并复位指针（页面已加载，DOM 已在内存）。"""
        old = self._temp_html_path
        if old:
            try:
                os.unlink(old)
            except OSError:
                pass
            self._temp_html_path = None

    def _on_render_watchdog(self, token: int) -> None:
        """渲染看门狗：超时页面仍未就绪 → 视为 loadFinished 丢失，强制恢复。

        从保留的追加日志重建页面；连续失败最多自动重试两次，随后提示手动恢复。
        不把未成功加载的页面强制标记为就绪，否则后续输出会继续送往空白页面。
        """
        if token != self._last_render_token or self._page_ready:
            return  # 已有更新的渲染或已就绪
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None:
            scheduler.watchdog(token)
            return
        self._recover_render("页面加载超时")

    def _recover_render(self, reason: str) -> None:
        """Replay retained output/cards after browser failure; never clear model data."""
        self._page_ready = False
        self._load_count = 0
        logging.getLogger(__name__).warning(
            "Markdown preview recovery: %s; chunks=%d, chars=%d, tasks=%d, attempt=%d",
            reason, len(self._append_log), len(self._buffer), len(self._last_task_items),
            self._render_recovery_attempts,
        )
        if self._render_recovery_attempts >= 2:
            bar = self.__dict__.get('_render_error_bar')
            if bar is not None:
                self._render_error_label.setText("预览暂时无法显示，输出和任务内容已保留。" + reason)
                bar.show()
            return
        self._render_recovery_attempts += 1
        self._force_file_render = True
        self._render()

    def _retry_render(self) -> None:
        self._render_recovery_attempts = 0
        self._recover_render("用户重新显示")

    def _on_render_process_terminated(self, status, exit_code) -> None:
        self._recover_render(f"渲染进程退出：{status} ({exit_code})")

    def showEvent(self, event) -> None:
        super().showEvent(event)
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None and scheduler.pending:
            scheduler.shown()
            return
        if self._page_initialized and self._page_ready:
            token = self._last_render_token
            def checked(ok):
                if token == self._last_render_token and self._page_ready and not ok:
                    self._recover_render("重新显示时页面内容丢失")
            self.web.page().runJavaScript(
                "Boolean(document.getElementById('content-container') && "
                "document.getElementById('task-board-container') && typeof wbAppendTarget === 'function')",
                checked,
            )

    def scroll_to_bottom(self) -> None:
        """Scroll after the current page is ready, including deferred hidden renders."""
        self._restore_scroll_y = {'bottom': True}
        if self._page_initialized and self._page_ready:
            self._apply_pending_scroll()

    def _apply_pending_scroll(self) -> None:
        """重渲后定位输出末尾或恢复编辑块锚点；也兼容绝对滚动高度。"""
        restore = self._restore_scroll_y
        if restore is None:
            return
        self._restore_scroll_y = None
        if isinstance(restore, dict):
            idx = str(restore.get("idx", ""))
            top = int(restore.get("top", 0) or 0)
            y = int(restore.get("y", 0) or 0)
            selector = f'[data-wb-edit="{idx}"]'
            script = """
                (function() {
                    var el = document.querySelector(%s);
                    function align() {
                        if (%s) {
                            if (typeof wbEnableOutputFollow === 'function') wbEnableOutputFollow();
                            window.scrollTo(0, document.documentElement.scrollHeight);
                        } else if (el && el.isConnected) {
                            window.scrollBy(0, Math.round(el.getBoundingClientRect().top - %d));
                        } else {
                            window.scrollTo(0, %d);
                        }
                    }
                    align();
                    requestAnimationFrame(function() { align(); requestAnimationFrame(align); });
                    setTimeout(align, 80);
                })();
            """ % (json.dumps(selector), json.dumps(bool(restore.get('bottom'))), top, y)
            self.web.page().runJavaScript(script)
            if isinstance(restore.get('proseFocus'), dict):
                self.web.page().runJavaScript(
                    'wbResumeProseEdit(' + json.dumps(restore['proseFocus'], ensure_ascii=False) + ')'
                )
        elif restore > 0:
            self.web.page().runJavaScript(f"window.scrollTo(0, {int(restore)})")

    @staticmethod
    def decode_scroll_restore(value: str) -> float | dict:
        """Decode a block anchor, with compatibility for old numeric scroll values."""
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict) and {"idx", "top"} <= parsed.keys():
                return parsed
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _on_web_load_started(self) -> None:
        """页面开始加载：加载期间增量 runJavaScript 会丢，禁增量路径"""
        self._load_count += 1
        self._page_ready = False

    def _on_web_load_finished(self, ok: bool) -> None:
        """页面加载完成（含被新 setHtml 顶掉的旧加载）。恢复增量路径；
        若加载期间有过追加（_needs_render），统一重渲一次，不再逐块重渲；
        任务看板快照在页面真正就绪后补齐（重渲已开始新加载时其 runJavaScript
        会落在旧页面被顶掉，须等下一次 loadFinished）。"""
        if not ok:
            rejected_link = getattr(self.web.page(), 'consume_rejected_link_load', None)
            if rejected_link is not None and rejected_link():
                ok = True  # Qt reports loadFinished(false) for an intercepted navigation.
        self._load_count = max(0, self._load_count - 1)
        if self._load_count == 0:
            if not ok:
                self._recover_render("页面加载失败")
                return
            self._render_recovery_attempts = 0
            bar = self.__dict__.get('_render_error_bar')
            if bar is not None:
                bar.hide()
            self._page_ready = True
            if self._needs_render:
                self._render()
                return  # 新加载已开始，任务看板由下一次 loadFinished 补齐
            # 整页就绪的唯一出口（评审覆盖层等靠它同步）。只有真构造过的实例才发：验证脚本用
            # MarkdownPreview.__new__ 壳调本方法，壳上 getattr 类属性信号会落到 PyQt 元对象直接
            # RuntimeError，SimpleNamespace 壳则没有这个属性——_render_scheduler 只在 __init__ 里建
            if '_render_scheduler' in self.__dict__:
                self.page_ready.emit()
            # 首渲染遮罩揭开（Typora ty-before-first-render 思路）：等字体就绪
            # 再显示内容，消灭整页重渲时的白屏闪烁；页面另有 1.6s CSS 兜底动画。
            self.web.page().runJavaScript(
                "(function() {"
                " var reveal = function() {"
                "  if (typeof wbReveal === 'function') wbReveal();"
                " };"
                " if (document.fonts && document.fonts.ready"
                "     && document.fonts.ready.then) {"
                "  document.fonts.ready.then(reveal);"
                "  setTimeout(reveal, 300);"
                " } else { reveal(); }"
                "})();"
            )
            if self._last_task_items:
                self.update_task_list(self._last_task_items)
            self._repush_pipeline_states()
            self._restore_exec_results()
            for run_id, text in list(self._run_statuses.items()):
                self.update_run_status(run_id, text)
            running = list(getattr(self, '_running_phase_runs', ()))
            if running:
                self.web.page().runJavaScript("""
                (function(ids) {
                    ids.forEach(function(id) {
                        var root = wbAppendTarget(id);
                        var tail = root && root.lastElementChild;
                        if (tail && tail.matches('details.ai-phase-analysis')) tail.open = true;
                    });
                })(""" + json.dumps(running) + ");")
            self._apply_pending_scroll()

    def _repush_pipeline_states(self) -> None:
        """整页重渲后补推流水线按钮态（否则按钮看起来卡在「▶ 执行流程」）。

        ``_last_pipeline_states`` 的键是 ``(流水线名, 任务标题)``——状态按调用处记，
        补推时也要按调用处还原（同一条流水线的两个调用处按钮态各自独立）。
        """
        for (name, task_title), (state, detail) in list(self._last_pipeline_states.items()):
            self.update_flow_pipeline_state(name, state, detail, task_title)

    # ------------------------------------------------------------------
    # 任务看板 UI 方法（TaskQueue 快照驱动）
    # ------------------------------------------------------------------
    def update_task_list(self, items: list[dict]) -> None:
        """渲染/更新完整任务看板。

        看板渲染在页面**顶部的固定容器**（``#task-board-container``，内容流之外、
        不随输出追加移动）；已存在时原位重渲染看板主体，不追加新块，保证始终
        展示整个任务列表的全量状态。整页重渲（模板重建）后容器是空的，
        ``_on_web_load_finished`` 会用 ``_last_task_items`` 补注入。
        勿改成「内容流末尾创建」——看板会常驻最下面，用户已否决该形态。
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
            var area = document.getElementById('task-board-container');
            if (area) area.innerHTML = {board_json};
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
        """追加已组装的 HTML 块（操作结果/差异/提问卡片等）到页面末尾。

        记入追加日志（供未就绪时的全量重放）；页面未就绪时只累积标记、
        由加载完成统一重渲，避免每个块都整文档重渲导致 UI 冻结。
        """
        if not text:
            return
        # 同上：卡片等 HTML 块也属于当前 run 的分组，切归属时补标记，
        # 否则重渲会把它甩到分组外面去（实时 DOM 里它是落进分组体的）。
        self._switch_run_marker(self._active_run_id)
        self._append_log.append(("html", text))
        scheduler = self.__dict__.get('_render_scheduler')
        if scheduler is not None and scheduler.defer_append():
            self._page_initialized = True
            return
        # 步骤原图从本地文件惰性加载；从 data URL 页面切换到 file URL 页面。
        if ('class="test-step-gallery"' in text and self._page_initialized and self._page_ready
                and not getattr(self, '_local_evidence_page', False)):
            self._needs_render = False
            self._render()
            return
        # 首次调用：页面从未初始化，直接全量渲染
        if not self._page_initialized:
            self._needs_render = False
            self._render()
            self._page_initialized = True
            return
        # 页面仍在加载：只累积标记
        if not self._page_ready:
            self._needs_render = True
            return
        # 转换新文本为 HTML（_code_blocks 会增量追加，保留原有索引）
        html = self._markdown_to_html(text)
        self._inject_dom(html)

    def _inject_dom(self, html: str) -> None:
        """把一段 HTML 通过 runJavaScript 追加到页面（页面已就绪时调用）。

        归属由 ``_active_run_id`` 决定：该 run 的分组已存在则追加进它的
        ``.ai-run-body``，否则退回 ``#content-container`` 末尾（``wbAppendTarget``）。
        这样并发 run 的交错输出各自落进自己的分组，同一 run 内部的块序不变。

        使用 JSON 编码确保正确的 JS 字符串转义。
        """
        html = _lazy_img_attrs(html)
        # 使用 JSON 编码确保正确的 JS 字符串转义
        html_json = json.dumps(html)
        run_json = json.dumps(self._active_run_id)
        # 使用 JS 追加到页面
        js = f"""
        (function() {{
            wbEnableOutputFollow();

            var container = wbAppendTarget({run_json});
            if (!container) {{
                // 首次追加，创建容器
                document.body.innerHTML += '<div id="content-container">' + {html_json} + '</div>';
            }} else {{
                // 追加到目标末尾（该 run 的分组体，或 #content-container）
                var temp = document.createElement('div');
                temp.innerHTML = {html_json};
                while (temp.firstChild) {{
                    var node = temp.removeChild(temp.firstChild);
                    wbAppendPhaseNode(container, node);
                }}
            }}
            // 视口感知地登记/高亮新代码块（首屏立即、屏外滚到再亮，见模板
            // wbDecorateCode）。旧的全量循环在几百块的大页上每追加一段就扫
            // 全页，流式输出时会把追加拖成长任务。
            if (typeof wbDecorateCode === 'function') {{
                wbDecorateCode();
            }}
            // 跟随输出（用户未刻意翻上去时）滚动到底部显示新内容
            if (window._wb_follow) {{
                window.scrollTo(0, document.body.scrollHeight);
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def _on_hljs_lang_requested(self, lang: str) -> None:
        """页面发现未注册的 highlight.js 语言，按需注入本地语言分包。

        语言定义放 ``ui/markdown_assets/hljs_langs/<lang>.js``（内容须自调
        ``hljs.registerLanguage``，与官方语言包同格式）。命中 → 注入源码并让
        页面回补该语言的代码块（``wbApplyHljsLang``）；未命中/名字非法 → 通知
        页面回退自动检测（``wbHljsLangUnavailable``，与旧版行为一致）。页面侧
        负缓存保证同一语言只问一次。离线约束不破：只读本地文件、绝不联网。
        """
        name = (lang or "").strip().lower()
        src = _hljs_lang_src(name) if name else None
        if src:
            js = (
                "(function() {\n"
                + src
                + "\nif (typeof wbApplyHljsLang === 'function')"
                " wbApplyHljsLang("
                + json.dumps(name)
                + ");\n})();"
            )
        else:
            js = (
                "if (typeof wbHljsLangUnavailable === 'function')"
                " wbHljsLangUnavailable(" + json.dumps(name) + ");"
            )
        self.web.page().runJavaScript(js)

    def show_diagram_examples(self):
        from ui.components.diagram_examples_dialog import DiagramExamplesDialog
        dialog = DiagramExamplesDialog(self)
        dialog.exec()
        dialog.deleteLater()

    def _on_mermaid_requested(self) -> None:
        """页面发现 ```mermaid 块，惰性注入本地 mermaid.min.js。

        对齐 ``_on_hljs_lang_requested`` 的惰性注入思路：命中 → 注入源码 +
        初始化（``startOnLoad:false`` 手动渲染、``securityLevel:'strict'``
        消毒、固定默认主题）+ 让页面渲染 pending 块（``wbRenderMermaid``）；
        未命中 → ``wbMermaidUnavailable`` 降级普通代码块（双击源码编辑仍
        可用）。资产走 ``runJavaScript`` 注入而非哨兵内联——模板体积不变，
        无 mermaid 的页面零开销。页面侧负缓存保证每页只请求一次。离线
        约束不破：只读 ``ui/markdown_assets/mermaid.min.js``、绝不联网。

        内置 Mermaid 12.4.1（MIT，许可见同目录 mermaid.LICENSE，2026-12-02 从 11.4.1 升级）：
        12 起流程图 / 状态图 / ER 图等默认走 ELK 分层布局，引擎打在同一个包里，不用另挂
        ``@mermaid-js/layout-elk``。用户报过文档里的图「松垮、表达乱」——同一份源码，
        dagre 会把并列的两组上下堆成细高条、把分支摊成一大片，ELK 排成分层对齐的紧凑图
        （用用户文档里的 5 张图离线对比过，见 scripts/scripts_verify_inline_assets.py）。
        """
        src = _read_asset("mermaid.min.js")
        if src:
            try:
                icons = json.loads(_read_asset('diagram_icons.json'))
            except (OSError,ValueError):
                icons = None  # Ordinary diagrams still render without the optional device icons.
            registration = ("\nif (window.mermaid && mermaid.registerIconPacks) mermaid.registerIconPacks(["
                "{name:'lucide',icons:"+json.dumps(icons)+"}]);\n") if icons else ''
            # The bundle exports through globalThis.__esbuild_esm_mermaid_nm (Mermaid 12;
            # 11 was __esbuild_esm_mermaid) and ends by assigning globalThis["mermaid"].
            # A function wrapper would make its var declaration local and break
            # that export, leaving every diagram waiting for an undefined library.
            # look:'classic' = 11 的扁平观感（12 默认带投影）；wrappingWidth:260 = 12 把标签
            # 换行宽度默认收到 120px，中文标签会竖着切、图又高又窄；nodeSpacing/rankSpacing
            # 是 dagre 的参数，12 默认的 ELK 布局不读它们（留给显式 layout: dagre 的图）。
            js = (
                src
                + registration
                + "\nif (window.mermaid) mermaid.initialize("
                "{ startOnLoad: false, securityLevel: 'strict', theme: 'base', look: 'classic',"
                " fontFamily: 'Microsoft YaHei, Segoe UI, sans-serif', fontSize: 14,"
                " themeVariables: {primaryColor:'#eef2ff',primaryTextColor:'#233047',primaryBorderColor:'#818cf8',"
                " lineColor:'#64748b',secondaryColor:'#f0fdf4',tertiaryColor:'#f8fafc',edgeLabelBackground:'#ffffff'},"
                " flowchart: {curve:'basis',nodeSpacing:24,rankSpacing:40,diagramPadding:16,wrappingWidth:260} });\n"
                "if (typeof wbRenderMermaid === 'function') wbRenderMermaid();"
            )
        else:
            js = (
                "if (typeof wbMermaidUnavailable === 'function')"
                " wbMermaidUnavailable();"
            )
        self.web.page().runJavaScript(js)

    def update_wait_status(self, run_id: str, headline: str, tail: str = '') -> None:
        """等后台任务时的进度块：概况一行 + 最近几行任务输出，原地更新、不持久化。

        ``headline`` 为空 = 移除（等到了消息 / 运行结束）。key 带 run 前缀，两条并发 run
        各有一块；整页重渲后块会消失，下一个刷新周期（几秒）由后台等待自己补回来。
        """
        key = f"{run_id}:system:waiting"
        if not self._page_ready:
            return
        if not headline:
            self.remove_transient(key)
            return
        html = (f'<div class="wb-wait" data-transient-key="{_html.escape(key, quote=True)}">'
                f'<div class="wb-wait-head">{_html.escape(headline)}</div>')
        if tail:
            html += f'<pre class="wb-wait-tail">{_html.escape(tail)}</pre>'
        self._inject_transient(key, html + '</div>')

    def update_transient(self, key: str, text: str) -> None:
        """原地更新（停留式）一行内容：页面中已存在相同 key 的元素只替换其内容，
        保持滚动位置、不换行追加；不存在则追加到末尾。key 标识同一逻辑行
        （如 "<run_id>:system:thinking_tokens"），高频遥测/状态消息用它在同一位置
        更新，避免每个消息都往后堆积新行。瞬态内容不进入 _buffer/_append_log，不持久化。

        key 必须自带 run 归属（调用方拼 `f"{run_id}:system:{sub}"`）：两条并发
        run 的同一子类型若同 key，会互相覆盖对方的行、且覆盖发生在对方的位置上。
        """
        if not text or not text.strip():
            return
        html = f'<div class="transient-line" data-transient-key="{key}">{_html.escape(text)}</div>'
        self._inject_transient(key, html)

    def update_stream(self, key: str, text: str) -> None:
        """Display a temporary streaming message; the completed message is committed once."""
        html = (f'<div class="stream-preview" style="white-space:pre-wrap" '
                f'data-transient-key="{_html.escape(key, quote=True)}">{_html.escape(text)}</div>')
        self._inject_transient(key, html)

    def remove_transient(self, key: str) -> None:
        key_json = json.dumps(key)
        self.web.page().runJavaScript(f"""
            document.querySelectorAll('[data-transient-key]').forEach(function(el) {{
                if (el.getAttribute('data-transient-key') === {key_json}) el.remove();
            }});
        """)

    def _inject_transient(self, key: str, html: str) -> None:
        """通过 runJavaScript 把瞬态行插入页面：同 key 已存在则原地替换 outerHTML，
        否则追加到本 run 的分组体（无分组则 #content-container）末尾。仅在页面就绪时
        执行；页面加载中丢弃（瞬态行不记日志，下一消息会重建，无需未就绪时累积）。"""
        html_json = json.dumps(html)
        key_json = json.dumps(key)
        run_json = json.dumps(self._active_run_id)
        js = f"""
        (function() {{
            var container = wbAppendTarget({run_json});
            if (!container) return;
            var sel = '[data-transient-key="' + {key_json} + '"]';
            var el = container.querySelector(sel);
            if (el) {{
                // 同 key 已存在：原地替换内容（元素位置不动，滚动不变）
                el.outerHTML = {html_json};
            }} else {{
                // 首次出现：追加到末尾；用户原本在底部时跟随到新行
                var nearBottom = (window.pageYOffset || document.documentElement.scrollTop)
                    + window.innerHeight >= (document.body.scrollHeight - 100);
                var temp = document.createElement('div');
                temp.innerHTML = {html_json};
                while (temp.firstChild) {{
                    container.appendChild(temp.firstChild);
                }}
                if (nearBottom) {{
                    window.scrollTo(0, document.body.scrollHeight);
                }}
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def _on_execute_clicked(self, index: int, terminal_type: str, code: str) -> None:
        """处理 JS 传来的代码块执行请求：预览内部一次性执行（编辑后内容优先）"""
        if 0 <= index < len(self._code_blocks):
            # 优先使用 JS 传回的编辑后内容；为空则回退到缓存
            cmd = code if code else self._code_blocks[index]["code"]
            self.run_exec_internal(terminal_type, cmd, source_index=index)

    # ------------------------------------------------------------------
    # 预览内部一次性执行（▶ 按钮 / 本地任务链共用，runner 见 ui/preview_exec.py）
    # ------------------------------------------------------------------

    def run_exec_internal(self, terminal_key: str, command: str,
                          on_finished: Callable | None = None,
                          source_index: int | None = None,
                          context: tuple | None = None) -> bool:
        """在本预览内部一次性执行一条命令（隐藏 PTY，进程退出=完成）。

        - 结果块渲染在来源代码块（``source_index``）下方；``source_index=None``
          （本地任务链）挂容器末尾。状态 ⏳/✅/❌/⏹、输出正文、落盘文件名。
        - ``on_finished(exit_code, output_path)`` 在作业完成时回调（UI 线程）；
          ``exit_code``：0=成功，非零=失败，-1=用户停止，路径空串=未落盘。
        - 返回是否受理（未知终端类型 / 空命令 = False，任务链按发送失败中断）。
        - 同一围栏保留一个结果；运行中重复执行复用当前作业，结束后重跑更新原结果。
          同一页面里带 tag 的 lesson 命令共用一个结果区，新执行覆盖旧内容。
        - 任务链可冻结 ``context``，切换步骤后继续把后续结果归到原步骤。
        - 登记了执行器的类型（web 围栏的 ``'web'``）同样从这里进：来源围栏带的
          执行器参数（请求规格）随作业交给执行器，``command`` 是（预览里改过的）请求体。
        """
        block = (self._code_blocks[source_index]
                 if source_index is not None and 0 <= source_index < len(self._code_blocks) else {})
        return self._exec_results.run(
            self.execution_context() if context is None else context,
            self._code_blocks, terminal_key, command,
            source_index=source_index, on_finished=on_finished, payload=block.get("payload"))

    def execution_context(self) -> tuple:
        """Snapshot the project/document/section owning a command chain's output."""
        return (os.path.normcase(os.path.abspath(self._project_path)) if self._project_path else '',
                self._document_path or self._document_url, self._execution_scope)

    def _on_exec_stop_requested(self, job_id: str) -> None:
        if job_id and job_id == self._exec_runner.current_job_id():
            self._exec_runner.stop_current()

    def _on_exec_delete_requested(self, result_id: str) -> None:
        self._exec_results.delete(result_id, self.execution_context())

    def _on_exec_job_output(self, job_id: str, snapshot: str) -> None:
        self._exec_results.output(job_id, _clip_for_display(snapshot))

    def _on_exec_job_finished(self, job_id: str, code: int, path: str) -> None:
        self._exec_results.finish(job_id, code, path)

    def _on_exec_job_outcome(self, job_id: str, status: str) -> None:
        """执行器给出的状态行（如「✅ HTTP 200」）：先于 job_finished 到达，收尾时沿用。"""
        results = self.__dict__.get('_exec_results')
        if results is not None:
            results.set_status(job_id, status)

    def _display_exec_result(self, result) -> None:
        if not self._page_ready or not self._page_initialized:
            return
        payload = self._exec_results.payload(result, self.execution_context(), self._code_blocks)
        if payload is not None:
            self.web.page().runJavaScript(
                'if (typeof wbExecResult === "function") wbExecResult.apply(null, ' + json.dumps(payload) + ');')

    def _restore_exec_results(self) -> None:
        results = self.__dict__.get('_exec_results')
        if results is not None and self._page_initialized:
            payloads = results.replay(self.execution_context(), self._code_blocks)
            self.web.page().runJavaScript(
                '(function(items) { if (typeof wbExecResult !== "function") return; '
                'items.forEach(function(p) { wbExecResult.apply(null, p); }); })('
                + json.dumps(payloads) + ');')

    def _remove_exec_result(self, result_id: str) -> None:
        if self._page_ready:
            self.web.page().runJavaScript(
                'if (typeof wbExecRemove === "function") wbExecRemove(' + json.dumps(result_id) + ');')

    def eventFilter(self, obj, event):
        """拦截键盘事件，处理 Ctrl+S 保存快捷键"""
        if obj is self.web and event.type() == event.Type.KeyPress:
            key_event = event
            key = key_event.key()
            modifiers = key_event.modifiers()

            # Ctrl+S: 保存
            if key == Qt.Key.Key_S and modifiers == Qt.KeyboardModifier.ControlModifier:
                if self._inline_edit:
                    # Qt consumes the native shortcut before Chromium's keydown.
                    # Let the active prose/source editor run its normal save path.
                    def saved(active):
                        from PyQt6 import sip
                        if not active and not sip.isdeleted(self):
                            self.save_requested.emit()
                    self.web.page().runJavaScript(
                        'typeof wbSaveCurrentEdit === "function" && wbSaveCurrentEdit()',saved)
                else:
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

    # 代码块保护占位符（用于预处理阶段隔离代码块内容）
    _CODE_BLOCK_PLACEHOLDER_RE = re.compile(r'CODE_BLOCK_\d+')
    # 普通围栏代码块的成对配平（```/~~~ 开行 + 裸的等长同种闭行，均锚定行首）——
    # 插件已在此前由共享扫描器提取；这里仅保护普通代码。旧的 ```[\s\S]*?``` 不锚定
    # 行首，正文里**行中出现** ```（如 `cd x // 见```备注` 的注释）会被误当闭合、
    # 把代码块从中间截断，截断后的剩余部分暴露给预处理（# 标题被当文档结构）。
    _FENCED_BLOCK_PROTECT_RE = re.compile(
        r"^[ \t]*(?P<mark>`{3,}|~{3,})[^\r\n]*\r?\n"
        r"[\s\S]*?"
        r"^[ \t]*(?P=mark)[ \t]*(?![^\r\n])",
        re.MULTILINE,
    )

    def _protect_code_blocks(self, text: str) -> tuple[str, dict[str, str]]:
        """保护 fenced code blocks 和 inline code，返回 (处理后的文本, 占位符映射)。

        在预处理阶段将代码块内容替换为占位符，避免 # 标题等 Markdown 语法
        在代码块内被误解析为文档结构的一部分。围栏按成对规则配平（见
        _FENCED_BLOCK_PROTECT_RE），行中的 ``` 不再截断代码块。
        """
        placeholders: dict[str, str] = {}

        def _replace_codeblock(match):
            placeholder = f"CODE_BLOCK_{len(placeholders)}"
            placeholders[placeholder] = match.group(0)
            return placeholder

        # 匹配 fenced code blocks (```...``` 或 ~~~...~~~，开/闭行锚定行首)
        text = self._FENCED_BLOCK_PROTECT_RE.sub(_replace_codeblock, text)
        # 匹配 inline code (`...`)：内容不允许跨换行（`[^`\n]+`）。
        #   ai_out.md 等大文档常含零散单反引号（表格单元、命令、工具输出），若允许换行，
        #   前一行的单反引号会与几十万字符之外的下一个反引号配对成一个巨大的 inline code
        #   占位符；restore 后把原始 markdown 源（带反引号）注入已渲染 HTML → 大段「混乱」。
        #   限制单行后最多覆盖一行，横跨多个文档的大段吞并被消除；跨行 inline code 极罕见，可接受。
        text = re.sub(r'(?<!`)(?P<ticks>`+)(?!`)[^\r\n]+?(?<!`)(?P=ticks)(?!`)',
                      _replace_codeblock, text)

        return text, placeholders

    def _restore_code_blocks(self, text: str, placeholders: dict[str, str]) -> str:
        """将占位符替换回原始的代码块内容。

        用单次正则扫描替换全部占位符，避免逐项 .replace() 造成 O(K·N)
        平方复杂度（大文本 + 大量代码块时会卡死 UI 线程几十秒）。单次
        sub 同时更正确：逐项 replace 会把后恢复代码里恰好含有的
        `CODE_BLOCK_N` 字样也误替换掉，而单次 sub 不会重扫替换结果。
        """
        if not placeholders:
            return text

        def _repl(match: re.Match) -> str:
            return placeholders.get(match.group(0), match.group(0))

        return self._CODE_BLOCK_PLACEHOLDER_RE.sub(_repl, text)

    # ------------------------------------------------------------------
    # 就地编辑的渲染标记（全部只在 _inline_edit 开启时才被调用）
    # ------------------------------------------------------------------

    # 顶层围栏行（3+ 反引号/波浪线，最多缩进 3 空格）
    _FENCE_LINE_RE = re.compile(r"^ {0,3}(?P<mark>(?:`{3,}|~{3,}))(?P<rest>.*)$")
    # md_lib 渲染普通围栏产出的顶层代码块形状
    _PRE_CODE_RE = re.compile(
        r"<pre(?P<pre>[^>]*)><code(?P<code>[^>]*)>(?P<body>[\s\S]*?)</code></pre>"
    )
    _FIRST_TAG_RE = re.compile(r"\s*<([A-Za-z][\w-]*)")

    def _register_edit_source(self, kind: str, raw: str, original: str, offset: int) -> int:
        """登记一个可编辑块，返回分配的索引（即 DOM data-wb-edit 的值）。

        ``nth`` 记录该源文在原文里是**第几次出现**——两个任务里嵌了一模一样
        的围栏时，提交写回按 nth 定位，不会改到第一个同文块上。
        """
        idx = len(self._edit_sources)
        self._edit_sources.append(
            {"kind": kind, "raw": raw, "nth": original[:offset].count(raw), "offset": offset}
        )
        return idx

    def _register_prose_gap(self, start: int, end: int) -> int:
        idx = len(self._edit_sources)
        self._edit_sources.append(dict(kind='prose-gap', raw=self._buffer[start:end], nth=0,
                                       offset=start, end=end, document=self._buffer))
        return idx

    def _mark_editable(self, html: str, idx: int) -> str:
        """把 data-wb-edit 注入 html 片段的第一个标签（插件块/任务卡片根）"""
        m = self._FIRST_TAG_RE.match(html)
        if m is None:
            return html
        if "data-wb-edit" in html[: m.end() + 60]:
            return html  # 已带标记（重复渲染幂等），不重复注入
        return f'{html[: m.end()]} data-wb-edit="{idx}"{html[m.end():]}'

    def _scan_plain_code_fences(self, text: str) -> list[dict]:
        """扫描**顶层**普通代码围栏（未注册 info / 无 info / ~~~ 围栏）。

        与插件扫描器的分工对齐：只有「反引号 + 已注册 info」的围栏是
        插件块（登记走 token_spans 那条路）；其余围栏由 `_protect_code_blocks`
        保护、md_lib 渲染成顶层 <pre><code>，就是这里的 code 单元。闭合判定与
        ``core.md_plugins.task_list._FenceState`` 同规则：裸的、等长同种的闭合行。

        任务列表章节（#### 章节整体是一个 "task" 单元）内部跳过：章节 html 在
        标记时还是 TASK_LIST 占位 token，其内部代码块不会出现在 10.5 步的 html
        里，若仍产出单元会造成指针错位。
        """
        from core.md_plugins.fences import fence_end
        units: list[dict] = []
        lines = text.splitlines(keepends=True)
        offsets: list[int] = []
        total = 0
        for ln in lines:
            offsets.append(total)
            total += len(ln)
        ranges = sorted(split_task_sections(text))
        ri = 0
        i, n = 0, len(lines)
        while i < n:
            while ri < len(ranges) and ranges[ri][1] <= i:
                ri += 1
            if ri < len(ranges) and ranges[ri][0] <= i < ranges[ri][1]:
                i = ranges[ri][1]  # 任务章节整体一个可编辑单元，内部不再细分
                continue
            m = self._FENCE_LINE_RE.match(lines[i])
            if not m:
                i += 1
                continue
            mark, rest = m.group("mark"), m.group("rest").strip()
            close = fence_end(lines, i)
            if close == n:
                break  # 未闭合围栏不会被渲染成代码块，之后的行也一并放弃
            info = rest.split()[0] if rest.split() else ""
            is_plugin = mark.startswith("`") and bool(info) and plugin_get(info) is not None
            if not is_plugin:
                units.append(
                    {
                        "raw": "".join(lines[i : close + 1]),
                        "body": "".join(lines[i + 1 : close]),
                        "offset": offsets[i],
                    }
                )
            i = close + 1
        return units

    def _mark_plain_code_blocks(self, html: str, original: str, units: list[dict]) -> str:
        """给顶层普通代码块的 <pre> 注入 data-wb-edit（按内容与扫描单元对应）。

        在任务/插件 token 还原之前调用（见 _markdown_to_html 步骤 10.5）。
        pre 与单元都按文档序排列：指针逐个推进，内容（实体解码后）一致才标，
        对不上就不标——保守取舍，宁可不编辑也不把索引挂到错误的块上。
        """
        out: list[str] = []
        last = 0
        ptr = 0
        for m in self._PRE_CODE_RE.finditer(html):
            content = _html.unescape(m.group("body")).strip("\n")
            unit = None
            while ptr < len(units):
                if units[ptr]["body"].strip("\n") == content:
                    unit = units[ptr]
                    break
                ptr += 1
            if unit is None:
                break
            idx = self._register_edit_source("code", unit["raw"], original, unit["offset"])
            out.append(html[last : m.start()])
            out.append(f'<pre data-wb-edit="{idx}"{m.group("pre")}')
            out.append(html[m.end("pre") : m.end()])
            last = m.end()
            ptr += 1
        out.append(html[last:])
        return "".join(out)

    def _extract_plugin_references(self, text, original, context, token_offset):
        """Give existing @ references the same source-bound UI as fence plugins."""
        from core.md_plugins.references import legacy_plugin_sources

        sources = list(legacy_plugin_sources(original))
        references = list(legacy_plugin_sources(text))
        if [item[2] for item in sources] != [item[2] for item in references]:
            return text, []
        parts, tokens, cursor = [], [], 0
        for (start, end, fence), (source_start, source_end, _) in zip(references, sources):
            _, rendered = extract_plugin_fences(fence, context)
            if not rendered:
                continue
            raw = original[source_start:source_end]
            idx = self._register_edit_source('plugin', raw, original, source_start)
            self._edit_sources[idx]['plugin_source'] = fence
            html = self._mark_editable(rendered[0][1], idx)
            token = f'<!-- MDPLUGIN_{token_offset + len(tokens)} -->'
            parts.extend((text[cursor:start], token))
            tokens.append((token, html))
            cursor = end
        parts.append(text[cursor:])
        return ''.join(parts), tokens

    def _markdown_to_html(self, text: str) -> str:
        """Markdown 转 HTML，处理 @LESSON 指令并添加执行按钮"""
        if self._standard_document:
            from core.markdown.documents import render_document_markdown
            return _lazy_img_attrs(render_document_markdown(text, self._document_url))
        # 就地编辑登记一律以**原始文本**的字符偏移为准（提交时要在编辑区原文里
        # find-and-splice）：extract / protect 都会改行号，先留底。
        original = text
        code_units: list[dict] = []
        prose_tokens = {}
        # 0. 提取插件围栏（wsl/tasklist/lesson/output/inout/action 等标准围栏）。
        #    必须抢占在 _protect_code_blocks 之前：插件围栏内容交给各插件 render
        #    处理，不能被当成普通代码块保护起来。已注册围栏被替换成 HTML 注释
        #    token（<!-- MDPLUGIN_N -->），末段统一还原为插件 HTML。
        #    就地编辑开启时同步收集每个产 token 围栏的原始 span（与 tokens 同源，
        #    空渲染围栏两边都缺席不会错位），并给插件 HTML 注入 data-wb-edit。
        spans: list[tuple[int, int]] = []
        plugin_context = PluginContext(
            project_path=self._project_path,
            lesson_path=load_settings().lesson_path,
            code_blocks=self._code_blocks,
            # 定义回查使用整篇当前文档；渲染范围仍为传入的步骤文本。
            document=self._lookup_document(text),
        )
        text, plugin_tokens = extract_plugin_fences(
            text, plugin_context,
            token_spans=spans if self._inline_edit else None,
        )
        if self._inline_edit:
            marked_tokens: list[tuple[str, str]] = []
            for (token, plugin_html), (s, e) in zip(plugin_tokens, spans):
                idx = self._register_edit_source("plugin", original[s:e], original, s)
                marked_tokens.append((token, self._mark_editable(plugin_html, idx)))
            plugin_tokens = marked_tokens
            text, reference_tokens = self._extract_plugin_references(
                text, original, plugin_context, len(plugin_tokens))
            plugin_tokens.extend(reference_tokens)
            code_units = self._scan_plain_code_fences(original)

        # 1. 保护代码块：将 fenced code blocks 和 inline code 替换为占位符，
        #    避免预处理步骤误改代码块内的内容（先于任务章节剥离，避免代码块内
        #    出现 `#### 任务列表` 之类的行被误识别为任务章节）
        text, code_placeholders = self._protect_code_blocks(text)

        # 2. 处理任务列表章节：剥离为 token，单独渲染为交互式任务列表 HTML。
        #    此时正文中的代码已是 CODE_BLOCK_N 占位符，渲染任务正文时用同一份
        #    占位符映射恢复，保证代码块内容不被丢弃。original 始终传入：就地编辑
        #    登记（_inline_edit 开启才生效）与本地执行按钮的围栏判定都要原文
        text, task_tokens = self._process_task_sections(
            text, code_placeholders, original=original
        )

        if self._inline_edit:
            from itertools import accumulate
            from core.markdown.prose import mark_prose
            from core.md_plugins.references import legacy_plugin_sources
            offsets = [0, *accumulate(map(len, original.splitlines(keepends=True)))]
            protected = [*spans, *((start, end) for start, end, _ in legacy_plugin_sources(original))]
            protected.extend((offsets[start], offsets[end]) for start, end in split_task_sections(original))
            first_line = original.splitlines()[0] if original.splitlines() else ''
            if re.match(r'^(#{1,6})[ \t]+\S', first_line):
                protected.append((0, len(first_line)))
            text, prose_tokens = mark_prose(text, original, code_placeholders, protected,
                lambda raw, offset: self._register_edit_source('prose', raw, original, offset))

        # 3. 自动将纯文本中的 URL 转换为 Markdown 链接语法（必须在 @LESSON 展开前执行，
        #    避免 LESSON 内容生成 HTML 后再次匹配到 <a> 标签内的 URL）
        text = self._auto_link_urls(text)

        # 4. 处理 @LESSON 指令：加载外部 .md 文件并替换变量
        text = self._expand_lessons(text)

        # 5. 处理 @OUTPUT 指令：渲染为可折叠块
        text = self._expand_output_blocks(text)

        # 6. 处理 <!-- @OUTPUT_SHOW path --> 指令：手动显示输出文件
        text = self._expand_output_show(text)

        # 7. 处理操作调用和结果标记（[ACTION_USE:id] 和 [ACTION_RESULT:id]）
        text = self._expand_action_markers(text)

        # 8. 处理 IN/OUT 折叠块
        text = self._expand_inout_blocks(text)

        # 9. 恢复代码块占位符（任务正文占位符已随章节剥离并恢复，这里只恢复剩余的主文本占位符）
        text = self._restore_code_blocks(text, code_placeholders)

        # 10. 单次换行也保留为可见换行，与源码编辑和就地编辑的分行一致。
        html = markdown_to_html(text, extensions=["extra", "tables", "fenced_code", "toc", "sane_lists", "nl2br"])

        # 步骤页的首行标题是任务树标题的唯一右侧呈现。给标题自身标记
        # 精确的源码范围，双击时只编辑标题行，而不是整篇文档。
        if self._inline_edit:
            first_line = original.splitlines()[0] if original.splitlines() else ""
            heading = re.match(r"^(#{1,6})[ \t]+\S.*$", first_line)
            rendered = re.match(r"<h([1-6])\b[^>]*>", html)
            if heading and rendered and len(heading.group(1)) == int(rendered.group(1)):
                import base64
                idx = self._register_edit_source("heading", first_line, original, 0)
                opening = self._mark_editable(html[rendered.start():rendered.end()], idx)
                encoded = base64.b64encode(first_line.encode('utf-8')).decode('ascii')
                opening = opening[:-1] + f' data-wb-prose-heading data-wb-prose-source="{encoded}">'
                html = (html[:rendered.start()]
                        + opening
                        + html[rendered.end():])

        # 10.5 就地编辑标记（仅开启时）——普通代码块的 <pre> 注入 data-wb-edit。
        #     必须在任务/插件 token 还原之前：那时 html 里的顶层 <pre><code> 只
        #     来自普通围栏（任务正文与插件 HTML 还是占位 token），按内容与扫描
        #     出的 code 单元对应，内容对不上就跳过不标（宁可不编辑，不可标错）。
        if self._inline_edit and code_units:
            html = self._mark_plain_code_blocks(html, original, code_units)

        # 11. 还原任务列表 HTML（token 可能被 md_lib 包进 <p> 标签）
        for token, task_html in task_tokens:
            html = html.replace(f"<p>{token}</p>", task_html)
            html = html.replace(token, task_html)

        # 12. 还原插件围栏 HTML（单次正则扫描，勿回退为逐项 replace）。
        #     在任务 token 恢复之后执行：任务正文里内嵌的插件围栏 token 已在第 11 步
        #     并入全文，这里统一还原；若 md_lib 已把注释包进 <p>，同一条正则一并处理。
        html = restore_plugin_tokens(html, plugin_tokens)
        if prose_tokens:
            from core.markdown.prose import restore_prose
            html = restore_prose(html, prose_tokens)

        if self._inline_edit and 'task-item-body' in html:
            from core.markdown.task_prose import mark_task_prose
            from ui.markdown_fragments import render_prose_fragment
            html = mark_task_prose(html, original, self._edit_sources,
                lambda raw: render_prose_fragment(self, raw),
                lambda raw, offset: self._register_edit_source('prose', raw, original, offset))

        # 13. 图片懒加载（Typora 同款）：渲染产物里的 <img> 统一补
        #     loading="lazy" decoding="async"，首渲染不再同步解码全部截图。
        #     放最后一步：任务 token / 插件围栏还原之后的完整 HTML 一次过，
        #     单遍正则、幂等（增量路径 _inject_dom 会再过一遍，无重复）。
        return _lazy_img_attrs(html)

    def _process_task_sections(
        self,
        text: str,
        code_placeholders: dict[str, str],
        original: str | None = None,
    ) -> tuple[str, list[tuple[str, str]]]:
        """剥离所有任务列表章节，渲染为交互式任务列表 HTML token。

        章节判定与 core.md_plugins.task_list.split_task_sections 一致：任何 `####`（4 级）
        标题、内容中带 `- [ ]` / `- [✓]` 勾选列表项的即视为任务列表（标题文字不限）。

        返回 (tokenized_text, [(token, task_html), ...])。token 为 HTML 注释
        `<!-- TASK_LIST_N -->`，md_lib 转换后由调用方替换回 task_html。

        code_placeholders 是调用方（_markdown_to_html）对全文做代码块保护后的
        占位符映射，任务正文中引用的占位符需要它来恢复代码内容。

        original 是**保护替换之前**的原文：就地编辑登记（仅 _inline_edit 开启时
        生效）与本地执行按钮的围栏判定都要原文（占位替换不改变章节划分，两个
        范围表按序一一对应；token 化后的正文里 exec 围栏只剩 MDPLUGIN 注释，
        看不出有没有命令可跑）。
        """
        lines = text.splitlines(keepends=True)
        out: list[str] = []
        tokens: list[tuple[str, str]] = []
        idx = 0
        cursor = 0
        # 就地编辑登记与本地执行按钮共用的原文本框架
        orig_lines = original.splitlines(keepends=True) if original is not None else []
        orig_ranges = split_task_sections(original) if original is not None else []
        for k, (start, end) in enumerate(split_task_sections(text)):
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
                raw_section = ""
                if original is not None and k < len(orig_ranges):
                    o_start, o_end = orig_ranges[k]
                    raw_section = "".join(orig_lines[o_start:o_end])
                task_html = self._build_task_list_html(
                    tasks, code_placeholders, heading_text, raw_section=raw_section
                )
                if self._inline_edit and raw_section:
                    offset = len("".join(orig_lines[:o_start]))
                    ei = self._register_edit_source(
                        "task", raw_section, original, offset
                    )
                    task_html = self._mark_editable(task_html, ei)
                tokens.append((token, task_html))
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
        raw_section: str = "",
    ) -> str:
        """把任务列表渲染为交互式 HTML（状态下拉框 + 标题 + 可折叠正文）。

        头部标题用章节的实际 `####` 标题文字（如 `任务清单`/`PF review问题:`），
        而不是固定「任务列表」；无标题时回退到「📋 任务列表」。
        每个任务左侧是状态下拉框（未解决/进行中/AI完成/已完成/阻塞），
        直选目标状态——不用循环点击多次。已完成/AI完成任务默认折叠正文。
        `.task-item` 上的 data-title/data-status 供 update_task_item_status
        就地更新定位使用。raw_section 是**原文**章节文本：本地执行任务的
        「▶ 本地执行」按钮要判定正文里有没有 exec 围栏，而传入的 tasks 是
        token 化文本解析的（围栏只剩 MDPLUGIN_N 注释）；解析序与 tasks 一致。
        """
        if not tasks:
            return ""
        counts = [
            f"{sum(1 for t in tasks if t.status == s)} {status_label(s)}"
            for s in STATUS_ALL
            if any(t.status == s for t in tasks)
        ]
        count = " · ".join(counts) or "无任务"
        header = heading_text or "📋 任务列表"

        raw_tasks = parse_task_sections(raw_section) if raw_section else []
        rows: list[str] = []
        for idx, t in enumerate(tasks):
            collapse = (
                t.status in (STATUS_DONE, STATUS_AI_DONE)
                and '<!-- wb-ai-conclusion:start -->' not in t.body
            )
            open_attr = "" if collapse else " open"
            title = _html.escape(t.title, quote=True)
            options = "".join(
                f'<option value="{s}"{" selected" if s == t.status else ""}>'
                f"{status_label(s)}</option>"
                for s in STATUS_ALL
            )
            # 任务正文里写了 `@FLOW <流水线名>` → 卡片上挂「▶ 执行流程」，并把那一行
            # 从正文里剥掉（它是指令不是内容）；状态清单块 ```flow_status 紧随其后，
            # 渲染成调用处的图 + 清单。（与 builtins.build_tasklist_html 同款）
            flow_name = parse_flow_ref(t.body)
            body_md = strip_flow_ref(t.body) if flow_name else t.body
            body_html = self._render_task_body(body_md, code_placeholders) if body_md else ""
            run_btn = build_flow_run_button(flow_name, t.title) if flow_name else ""
            # 本地执行（小括号）任务：标题旁「💻 本地执行」徽章；正文里有 exec 围栏
            # 才挂「▶ 本地执行」按钮（判定用 raw_section 解析出的原文正文）
            raw_body = raw_tasks[idx].body if idx < len(raw_tasks) else ""
            local_badge = '<span class="task-local-badge">💻 本地执行</span>' if t.local else ""
            local_btn = (
                build_local_run_button(t.title)
                if (t.local and extract_exec_fences(raw_body))
                else ""
            )
            rows.append(
                f'<div class="task-item task-status-{t.status}" '
                f'data-title="{title}" data-status="{t.status}">'
                f'<div class="task-item-head">'
                f'<select class="task-toggle" data-title="{title}" '
                f'aria-label="任务状态" onchange="onTaskStatusChange(this)">{options}</select>'
                f'<span class="task-item-title">{title} {local_badge}</span>'
                f'<span class="task-item-actions">{run_btn}{local_btn}</span>'
                f"</div>"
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
        这里先做 auto_link，再恢复占位符，最后 md 转换。插件围栏（wsl/tasklist 等）
        已在 _markdown_to_html 首步提取为 MDPLUGIN_N 注释 token，会原样留在正文里，
        由 _markdown_to_html 末段的 restore_plugin_tokens 统一还原，无需在此处理。

        正文在源文件里是列表项下的缩进内容，恢复代码块后先 dedent 去掉公共缩进，
        使其作为独立 markdown 文档正常渲染（表格、围栏代码等需在行首）。
        """
        body = self._auto_link_urls(body)
        body = self._restore_code_blocks(body, code_placeholders)
        body = dedent(body)
        return markdown_to_html(
            body,
            extensions=["extra", "tables", "fenced_code", "toc", "sane_lists", "nl2br"],
        )

    def _sync_incremental_markdown(self, updated_markdown: str) -> None:
        """Rebase editable source blocks while their existing DOM IDs stay in place."""
        from difflib import SequenceMatcher

        original = self._buffer
        entries = getattr(self, "_edit_sources", [])
        if entries and original != updated_markdown:
            # Match complete lines: character matching can align the closing
            # fence with backticks inside a quoted AI conclusion and drop its tail.
            old_lines, new_lines = original.splitlines(keepends=True), updated_markdown.splitlines(keepends=True)
            from itertools import accumulate
            old_offsets = [0, *accumulate(map(len, old_lines))]
            new_offsets = [0, *accumulate(map(len, new_lines))]
            changes = [(tag, old_offsets[i], old_offsets[j], new_offsets[a], new_offsets[b])
                       for tag, i, j, a, b in SequenceMatcher(
                           None, old_lines, new_lines, autojunk=False).get_opcodes() if tag != 'equal']
            rebased = []
            for entry in entries:
                if entry.get('kind') == 'document':
                    rebased.append({**entry, 'raw': updated_markdown, 'offset': 0, 'nth': 0})
                    continue
                if entry.get('kind') == 'prose-gap':
                    start, end = entry['offset'], entry['end']
                    shift, valid = 0, entry['document'] == original
                    for _, i, j, a, b in changes:
                        if j <= start:
                            shift += (b - a) - (j - i)
                        elif i < end:
                            valid = False
                    new_start, new_end = start + shift, end + shift
                    if valid and updated_markdown[new_start:new_end] == entry['raw']:
                        entry = {**entry, 'offset': new_start, 'end': new_end, 'document': updated_markdown}
                    rebased.append(entry)
                    continue
                raw = entry["raw"]
                start = -1
                offset = 0
                for _ in range(entry.get("nth", 0) + 1):
                    start = original.find(raw, offset) if raw else -1
                    if start < 0:
                        break
                    offset = start + len(raw)
                if start < 0:
                    rebased.append({**entry, "raw": ""})
                    continue
                end = start + len(raw)
                edits = []
                shift = 0
                valid = True
                for _, i, j, a, b in changes:
                    if j <= start:
                        shift += (b - a) - (j - i)
                    elif i >= end:
                        continue
                    elif i < start or j > end:
                        valid = False
                        break
                    else:
                        edits.append((i - start, j - start, updated_markdown[a:b]))
                if not valid:
                    rebased.append({**entry, "raw": ""})
                    continue
                for i, j, replacement in reversed(edits):
                    raw = raw[:i] + replacement + raw[j:]
                new_start = start + shift
                if updated_markdown[new_start:new_start + len(raw)] != raw:
                    raw = ""
                rebased.append({**entry, "raw": raw,
                                "offset": new_start,
                                "nth": updated_markdown[:new_start].count(raw) if raw else 0})
            self._edit_sources = rebased
            # The context menu reads these DOM attributes, not _edit_sources.
            # Keep both copies in sync after AI conclusions/status patches.
            if self._page_ready:
                import base64
                from core.markdown.source_updates import plugin_source_updates
                patches = plugin_source_updates(entries, rebased)
                prose_sources = [[index, base64.b64encode(entry['raw'].encode('utf-8')).decode('ascii')]
                                 for index, entry in enumerate(rebased) if entry.get('kind') == 'prose']
                self.web.page().runJavaScript('''(function(patches, proseSources) {
                    patches.forEach(function(patch) {
                        var block = document.querySelector('[data-wb-edit="' + patch[0] + '"]');
                        if (!block) return;
                        var nodes = [block].concat(Array.from(block.querySelectorAll('[data-wb-plugin-source]')));
                        var used = new Set();
                        nodes.forEach(function(node) {
                            var source = node.getAttribute('data-wb-plugin-source');
                            for (var i = 0; i < patch[1].length; i++) {
                                if (!used.has(i) && source === patch[1][i][0]) {
                                    node.setAttribute('data-wb-plugin-source', patch[1][i][1]);
                                    used.add(i);
                                    break;
                                }
                            }
                        });
                    });
                    proseSources.forEach(function(patch) {
                        var block = document.querySelector('[data-wb-edit="' + patch[0] + '"]');
                        if (block) block.dataset.wbProseSource = patch[1];
                    });
                })(''' + json.dumps(patches) + ', ' + json.dumps(prose_sources) + ');')
        self._buffer = updated_markdown
        self._append_log = [("md", updated_markdown)]
        self._rendered_buffer = updated_markdown

    def update_task_item_status(
        self,
        title: str,
        new_status: str,
        updated_markdown: str | None = None,
    ) -> None:
        """任务状态切换后**就地更新**对应任务的 DOM，不整页重渲。

        整页重渲（set_markdown/_render → setHtml）会重建文档，把滚动位置打回
        顶部——用户每次切换状态都得重新往下翻。此方法只通过 runJavaScript
        修补匹配 data-title 的任务项（状态类/下拉框值/折叠状态）并按当前
        DOM 重算统计行，页面其余部分与滚动位置原样保留。

        Args:
            title: 任务标题（与 .task-item 的 data-title 匹配）
            new_status: 新状态（core.md_plugins.task_list.STATUS_ALL 之一）
            updated_markdown: 切换后的完整 markdown；传入时同步 _buffer/_append_log，
                保证后续全量重渲（如再次进入预览页）与新状态一致
        """
        if updated_markdown is not None:
            self._sync_incremental_markdown(updated_markdown)
        if not self._page_ready:
            # 页面加载中：JS 修补会落在旧页面被顶掉，改为标记待重渲（回放已同步）
            self._needs_render = True
            return
        title_json = json.dumps(title)
        status_json = json.dumps(new_status)
        js = f"""
        (function() {{
            var title = {title_json};
            var newStatus = {status_json};
            var order = window.TASK_STATUS_ORDER || [];
            var labels = window.TASK_STATUS_LABELS || {{}};
            var collapse = (newStatus === 'done' || newStatus === 'ai_done');
            var touched = [];
            var items = document.querySelectorAll('.task-list-block .task-item');
            for (var i = 0; i < items.length; i++) {{
                var it = items[i];
                if (it.closest('[data-plugin-instance]')) continue;
                if (it.getAttribute('data-title') !== title) continue;
                touched.push(it);
                // 状态类替换 task-status-*（保留其余类）
                var rm = [];
                for (var j = 0; j < it.classList.length; j++) {{
                    if (it.classList[j].indexOf('task-status-') === 0) rm.push(it.classList[j]);
                }}
                for (var k = 0; k < rm.length; k++) it.classList.remove(rm[k]);
                it.classList.add('task-status-' + newStatus);
                it.setAttribute('data-status', newStatus);
                var sel = it.querySelector('select.task-toggle');
                if (sel) sel.value = newStatus;
                var details = it.querySelector('details.task-item-body');
                if (details) {{
                    if (collapse) details.removeAttribute('open');
                    else details.setAttribute('open', 'open');
                }}
            }}
            // 所在块的统计行按当前 DOM 重新计数（只列非零分组，与渲染时一致）
            var seen = [];
            for (var m = 0; m < touched.length; m++) {{
                var block = touched[m].closest('.task-list-block');
                if (!block || seen.indexOf(block) >= 0) continue;
                seen.push(block);
                var counts = {{}};
                var rows = block.querySelectorAll('.task-item');
                for (var p = 0; p < rows.length; p++) {{
                    var s = rows[p].getAttribute('data-status') || 'pending';
                    counts[s] = (counts[s] || 0) + 1;
                }}
                var parts = [];
                for (var q = 0; q < order.length; q++) {{
                    var st = order[q];
                    if (counts[st]) parts.push(counts[st] + ' ' + (labels[st] || st));
                }}
                var countEl = block.querySelector('.task-list-count');
                if (countEl) countEl.textContent = parts.join(' · ') || '无任务';
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def update_task_ai_result(
        self,
        title: str,
        conclusion: str,
        updated_markdown: str,
    ) -> None:
        """Update AI-done status and show its conclusion without rebuilding the page."""
        self.update_task_item_status(title, STATUS_AI_DONE, updated_markdown)
        if not self._page_ready:
            return
        rendered = markdown_to_html(
            conclusion,
            extensions=["extra", "tables", "fenced_code", "sane_lists", "nl2br"],
        )
        js = f"""
        (function() {{
            var title = {json.dumps(title)};
            var html = {json.dumps(rendered, ensure_ascii=False)};
            var items = document.querySelectorAll('.task-list-block .task-item');
            for (var i = 0; i < items.length; i++) {{
                var item = items[i];
                if (item.closest('[data-plugin-instance]')) continue;
                if (item.getAttribute('data-title') !== title) continue;
                var details = item.querySelector('details.task-item-body');
                if (!details) continue;
                details.setAttribute('open', 'open');
                // 回填结论时文档里的追问块已被清除（内容并入结论）：卡片就地同步——
                // 撤下追问引用块、清掉追问按钮上预填用的 data-followup，否则下次点
                // 「💬 追问」还会带出已处理过的旧追问。
                details.querySelectorAll('blockquote.task-followup-quote').forEach(function(q) {{ q.remove(); }});
                var followBtn = item.querySelector('.task-followup-btn');
                if (followBtn) followBtn.removeAttribute('data-followup');
                var box = details.querySelector('.task-ai-conclusion');
                if (!box) {{
                    box = document.createElement('div');
                    box.className = 'task-ai-conclusion';
                    details.appendChild(box);
                }}
                box.innerHTML = '<strong>🤖 AI 结论</strong>' + html;
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def update_flow_node_status(
        self,
        node_id: str,
        new_status: str,
        *,
        chart_name: str = "",
        task_title: str = "",
        updated_markdown: str | None = None,
    ) -> None:
        """流水线节点状态切换后**就地更新** DOM，不整页重渲。

        与 update_task_item_status 同款：整页重渲会把滚动位置打回顶部。这里只通过
        runJavaScript 修补匹配 data-node-id 的节点卡片（状态类 + 灰色状态行文字；圆与 ✓
        由 node-status-* 的 CSS 决定，不必重画），并**按块级**同步：

        - 节点内容载荷里的下拉框与「提交 AI / 不提交 AI」徽章——载荷可能已被移到块下方的
          详情区（点击固定），此时它不在节点里，只有块级选择器才找得到；
        - **调用处的状态清单行**（``.flow-status-item`` 的 ``flow-status-*`` 类、
          ``select.flow-toggle`` 的值、状态文字）——图与清单是同一份状态的两个视图；
        - 所在块的统计行（**只数 ``.flow-node``**，清单行不是 ``.flow-node`` 故不重复计数）。

        **选择范围必须收窄到「这次调用」**（``data-flow-name`` + ``data-flow-task``）：
        同一条流水线被多个任务引用时状态各自独立，按节点 id 全局找会连别的调用处一起改。

        哪些状态不提交给 AI（故徽章改「✅ 不提交 AI」）由 Python 侧的
        ``core.md_plugins.flowchart_ai.NOT_SUBMITTED_STATUSES`` 经哨兵注入 JS，勿在 JS 硬编码。

        Args:
            node_id: 节点 id（与 .flow-node 的 data-node-id 匹配）
            new_status: 新状态（core.md_plugins.flowchart_ai.FLOW_STATUS_ALL 之一）
            chart_name: 流水线名（空 = 全部块，兼容旧调用）
            task_title: 归属任务标题（空 = 不区分调用处）
            updated_markdown: 切换后的完整 markdown；传入时同步 _buffer/_append_log，
                保证后续全量重渲与新状态一致
        """
        if updated_markdown is not None:
            self._sync_incremental_markdown(updated_markdown)
        if not self._page_ready:
            self._needs_render = True
            return
        node_json = json.dumps(node_id)
        status_json = json.dumps(new_status)
        name_json = json.dumps(chart_name)
        task_json = json.dumps(task_title)
        js = f"""
        (function() {{
            var nodeId = {node_json};
            var newStatus = {status_json};
            var wantName = {name_json};
            var wantTask = {task_json};
            var order = window.FLOW_STATUS_ORDER || [];
            var labels = window.FLOW_STATUS_LABELS || {{}};
            var notSubmitted = window.FLOW_NOT_SUBMITTED || [];
            var submitted = notSubmitted.indexOf(newStatus) < 0;

            // 只改「这次调用」的块；两个维度都给定时必须同时匹配
            function inScope(block) {{
                if (!block) return false;
                if (block.closest('[data-plugin-instance]')) return false;
                if (wantName && (block.getAttribute('data-flow-name') || '') !== wantName) return false;
                if (wantTask && (block.getAttribute('data-flow-task') || '') !== wantTask) return false;
                return true;
            }}

            var touched = [];
            var nodes = document.querySelectorAll('.flow-block .flow-node');
            for (var i = 0; i < nodes.length; i++) {{
                var nd = nodes[i];
                if (nd.getAttribute('data-node-id') !== nodeId) continue;
                if (!inScope(nd.closest('.flow-block'))) continue;
                touched.push(nd);
                var rm = [];
                for (var j = 0; j < nd.classList.length; j++) {{
                    if (nd.classList[j].indexOf('node-status-') === 0) rm.push(nd.classList[j]);
                }}
                for (var k = 0; k < rm.length; k++) nd.classList.remove(rm[k]);
                nd.classList.add('node-status-' + newStatus);
                nd.setAttribute('data-status', newStatus);
                var statusEl = nd.querySelector('.flow-node-status');
                if (statusEl) statusEl.textContent = labels[newStatus] || newStatus;
            }}
            // 块级同步：内容载荷（hidden 的 / 被移到详情区的）+ **调用处状态清单行**
            var seen = [];
            for (var m = 0; m < touched.length; m++) {{
                var block = touched[m].closest('.flow-block');
                if (!block || seen.indexOf(block) >= 0) continue;
                seen.push(block);
                var payloads = block.querySelectorAll('.flow-node-content');
                for (var n = 0; n < payloads.length; n++) {{
                    var pl = payloads[n];
                    if (pl.getAttribute('data-node-id') !== nodeId) continue;
                    var sel = pl.querySelector('select.flow-toggle');
                    if (sel) sel.value = newStatus;
                    // 徽章：提交 AI ↔ 不提交 AI（「本地执行」等其他徽章不动）
                    var badge = pl.querySelector('.flow-badge-ai, .flow-badge-skip');
                    if (badge) {{
                        badge.className = 'flow-badge '
                            + (submitted ? 'flow-badge-ai' : 'flow-badge-skip');
                        badge.textContent = submitted ? '🤖 提交 AI' : '✅ 不提交 AI';
                    }}
                }}
                // 状态清单行：类后缀 / 下拉框值 / 状态文字三处同步
                var items = block.querySelectorAll('.flow-status-item');
                for (var s = 0; s < items.length; s++) {{
                    var it = items[s];
                    if (it.getAttribute('data-node-id') !== nodeId) continue;
                    var rm2 = [];
                    for (var t = 0; t < it.classList.length; t++) {{
                        if (it.classList[t].indexOf('flow-status-') === 0) rm2.push(it.classList[t]);
                    }}
                    for (var u = 0; u < rm2.length; u++) it.classList.remove(rm2[u]);
                    it.classList.add('flow-status-' + newStatus);
                    var rowSel = it.querySelector('select.flow-toggle');
                    if (rowSel) rowSel.value = newStatus;
                    var rowLabel = it.querySelector('.flow-status-label');
                    if (rowLabel) rowLabel.textContent = labels[newStatus] || newStatus;
                }}
                // 所在块的统计行按当前 DOM 重新计数（只数节点卡片，清单行不参与）
                var counts = {{}};
                var rows = block.querySelectorAll('.flow-node');
                for (var p = 0; p < rows.length; p++) {{
                    var st2 = rows[p].getAttribute('data-status') || 'pending';
                    counts[st2] = (counts[st2] || 0) + 1;
                }}
                var parts = [];
                for (var q = 0; q < order.length; q++) {{
                    var st = order[q];
                    if (counts[st]) parts.push(counts[st] + ' ' + (labels[st] || st));
                }}
                var countEl = block.querySelector('.flow-count');
                if (countEl) countEl.textContent = parts.join(' · ') || '无节点';
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

    def update_flow_pipeline_state(
        self, name: str, state: str, detail: str = "", task_title: str = ""
    ) -> None:
        """流水线执行态 → **就地更新**「▶ 执行流程」按钮（不整页重渲，滚动位置不动）。

        Args:
            name: 流水线名（对应 ``.flow-block[data-flow-name]`` 与按钮的 data-flow-name）
            state: ``running`` / ``done`` / ``warn`` / ``halted`` / ``idle``（见
                ui/pipeline_runner.py；``warn`` = 已执行完毕但有节点未通过验收）
            detail: 按钮文字后缀（如 ``2/5`` 或中断原因），空则用默认文案。
            task_title: 归属任务标题；给定时**只切这次调用**的按钮（同一条流水线被多个
                任务引用时，另一个调用处的按钮不该跟着变）。

        按钮在**两处**（调用处块头部 / 任务卡片），故按 data-flow-name（+ 任务标题）
        全局选择器定位、一起切。切到编辑页再切回来会 ``_refresh_preview`` 重建整页，
        按钮态会回到默认 —— 状态记进 ``_last_pipeline_states``，由 loadFinished 自动补推。
        """
        # 先记住最终态：整页重渲（切页/刷新）后由 _on_web_load_finished 重新应用
        self._last_pipeline_states[(name, task_title)] = (state, detail)
        if not self._page_ready:
            self._needs_render = True
            return
        name_json = json.dumps(name)
        state_json = json.dumps(state)
        detail_json = json.dumps(detail)
        task_json = json.dumps(task_title)
        js = f"""
        (function() {{
            var name = {name_json};
            var state = {state_json};
            var detail = {detail_json};
            var wantTask = {task_json};
            var labels = {{
                running: '⏳',
                done: '✅',
                warn: '⚠️',
                halted: '⛔',
                idle: '▶'
            }};
            // 纯 icon 按钮：执行态/中断原因放 title，悬停可见（功能名打头）
            var titles = {{
                running: '执行流程 · 执行中',
                done: '执行流程 · 已完成',
                warn: '执行流程 · 已执行完毕（有节点未通过验收）',
                halted: '执行流程 · 已中断',
                idle: '执行流程：由宿主逐节点依次执行该流水线（每个节点一次 AI 调用，共享同一会话）'
            }};
            var btns = document.querySelectorAll('.flow-run-btn, .flow-restart-btn');
            for (var i = 0; i < btns.length; i++) {{
                var b = btns[i];
                if (b.closest('[data-plugin-instance]')) continue;
                if (b.getAttribute('data-flow-name') !== name) continue;
                // 给了任务标题就只切这次调用——同一条流水线被两个任务引用时，
                // 另一个调用处的按钮不该跟着变
                if ((b.getAttribute('data-flow-task') || '') !== wantTask) continue;
                if (b.classList.contains('flow-restart-btn')) {{
                    b.disabled = state === 'running';
                    continue;
                }}
                b.classList.remove('flow-running', 'flow-done', 'flow-warn', 'flow-halted');
                if (state === 'running') b.classList.add('flow-running');
                else if (state === 'done') b.classList.add('flow-done');
                else if (state === 'warn') b.classList.add('flow-warn');
                else if (state === 'halted') b.classList.add('flow-halted');
                var text = labels[state] || labels.idle;
                var title = titles[state] || titles.idle;
                if (detail) {{ text += ' ' + detail; title += '：' + detail; }}
                b.textContent = text;
                b.title = title;
                if (state === 'running') b.setAttribute('disabled', 'disabled');
                else b.removeAttribute('disabled');
            }}
        }})();
        """
        self.web.page().runJavaScript(js)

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
                + _summary_html(status_icon, action_name) +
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
                + _summary_html("📥", title) +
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

            file_path = lesson_entry(lesson_path, name_part)
            if not os.path.isfile(file_path):
                return f"\n> [⚠️ 找不到 LESSON 文件: {file_path}（{LESSON_ENTRY_HINT}）]\n"

            # 缓存键：文件名 + 参数（不同参数产生不同内容）
            cache_key = file_path
            if cache_key in self._lesson_cache:
                content = self._lesson_cache[cache_key]
            else:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except Exception as e:
                    return f"\n> [⚠️ 读取 LESSON 文件失败: {e}]\n"

                # 只缓存源文件；每个引用都要重新登记命令，避免按钮索引复用。
                self._lesson_cache[cache_key] = content

            if "param" in params and "project" not in params:
                params["project"] = params.pop("param")
            content = expand_lesson_template(
                content, lesson_file=file_path, lesson_path=lesson_path,
                project_path=self._project_path, parameters=params,
            )
            return render_lesson_content(
                name_part, self._auto_link_urls(content),
                PluginContext(
                    project_path=self._project_path, lesson_path=lesson_path,
                    code_blocks=self._code_blocks, document=self._lookup_document(text),
                ),
            )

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
            # 文件内容按文字显示：必须转义（和折叠块标题同一个坑）——产出文件里的 `<s>`、`</div>`
            # 原样进页面会破坏后面的排版，<img onerror> 这类还会执行脚本
            f'<div class="output-content"><pre><code>{_html.escape(content)}</code></pre></div>\n'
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
        <!-- @OUTPUT_SHOW .worknode/results/20250101_1234_5678.md -->
        """
        def _replace_show(match):
            filepath = match.group(1).strip()
            import os
            filename = os.path.basename(filepath)
            return self._build_output_block_html(filepath, title=f"📄 输出: {filename}")

        return self._OUTPUT_SHOW_RE.sub(_replace_show, text)

    def _auto_link_urls(self, text: str) -> str:
        """Link bare URLs without rewriting references, HTML or existing links."""
        from core.markdown.linkify import auto_link_urls
        return auto_link_urls(text)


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

        # HTML 模板：引入 marked.js 和 highlight.js，前端实时渲染（资源内联，见 _read_asset）
        self._html_template = (
            """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>@@GITHUB_MARKDOWN_CSS@@</style>
    <style>@@HIGHLIGHT_GITHUB_CSS@@</style>
    <style>@@MARKDOWN_BASE_CSS@@</style>
    <style id="wb-user-css">@@USER_CSS@@</style>
    <script>@@HIGHLIGHT_JS@@</script>
    <script>@@MARKED_JS@@</script>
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

            // 图片懒加载（与 MarkdownPreview 的 _lazy_img_attrs 同款）
            html = html.replace(/<img(?![^>]*loading=)/g,
                '<img loading="lazy" decoding="async"');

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
</head>
<body class="markdown-body wb-streaming">
<div id="content-container"></div>
</body>
</html>"""
            .replace("@@GITHUB_MARKDOWN_CSS@@", _read_asset("github-markdown.min.css"))
            .replace("@@HIGHLIGHT_GITHUB_CSS@@", _read_asset("highlight-github.min.css"))
            .replace("@@MARKDOWN_BASE_CSS@@", _read_asset("markdown_base.css"))
            .replace("@@USER_CSS@@", _read_user_css())
            .replace("@@HIGHLIGHT_JS@@", _read_asset("highlight.min.js"))
            .replace("@@MARKED_JS@@", _read_asset("marked.min.js"))
        )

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
