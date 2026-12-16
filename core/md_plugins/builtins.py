"""内置 Markdown 围栏插件（纯渲染，无 Qt）。

每个插件一个 ``render(content, ctx) -> html``：从围栏正文解析出参数，产出一段
HTML 片段。渲染规则与 WorkNode MarkdownPreview 旧的增强语法**逐字一致**——

- exec（``wsl``/``powershell``/``gitbash``/``bash`` 等）：可折叠 + 执行按钮 + 输出文件
- web：网络请求（协议 / 地址 / 方法 / 解析配置在参数区，正文是请求体）+ 发送按钮；当前实现 http / https
- tasklist：交互式任务列表（状态下拉框 + 可折叠正文）
- lesson：加载经验目录外部 .md，可折叠
- output / output_show：把文件内容渲染成可折叠块（output_show 已合并进 output）
- inout：IN/OUT 可折叠块
- action：操作结果可折叠块
- flowchart（别名 flowchart_ai）：流水线**定义**（折叠只读节点列表）
- flowref：流水线**引用** chip（替代 @FLOW，任意位置可用）
- flow_status：调用处的节点图 + 状态清单（状态跟随调用）

交互（执行按钮→宿主信号、任务状态→宿主信号、ask/permission 卡片）不在本包——
由 UI 桥接层负责（WorkNode 走 QWebChannel _JsBridge）。
"""

import html as _html
import os
import re
import urllib.parse

from core.markdown.rendering import markdown_to_html
from core.markdown.resources import check_document_resource
from core.md_plugins.exec_fences import (
    EXEC_TERMINAL_ALIASES,
    extract_exec_fences,
    strip_out_lines,
)
from core.md_plugins.flowchart_ai import (
    FLOW_STATUS_ALL,
    FlowChart,
    FlowState,
    apply_flow_state,
    chart_label,
    extract_flow_states,
    find_flowchart_by_name,
    find_flow_state,
    flow_state_selector,
    flow_status_label,
    parse_flow_state_content,
    parse_flowchart_content,
    runnable_nodes,
    reset_flow_progress,
)
from core.md_plugins.flowchart_layout import GEOMETRY_STYLE, NODE_R, NODE_W, oriented_layout
from core.md_plugins.task_list import (
    STATUS_ALL,
    STATUS_AI_DONE,
    STATUS_DONE,
    document_flow_refs,
    find_task_flow_ref,
    parse_tasklist_content,
    status_label,
    strip_task_flow_refs,
)

from .plugin import MarkdownPlugin, PluginContext
from .process import render_markdown
from .lesson import LESSON_ENTRY_HINT, expand_lesson_template, lesson_entry
from .tasklist_edit import followup_blockquote, split_task_followup
from .web import render_web


# ———— 通用渲染辅助 ————
_MD_EXTENSIONS = ["extra", "tables", "fenced_code", "toc", "sane_lists", "nl2br"]


def md_to_html(text: str) -> str:
    """用统一扩展集把 markdown 转 HTML（插件正文 / 任务正文 / LESSON 内容共用）。"""
    return markdown_to_html(text, extensions=_MD_EXTENSIONS)


def _esc(s: str, quote: bool = True) -> str:
    return _html.escape(s, quote=quote)


def _field_html(s: str, cls: str) -> str:
    """拼一个 `<div class=cls>s</div>`，内容被视为原始 HTML（如需转义先做）。"""
    return f'<div class="{cls}">{s}</div>'


# ———— 各插件 HTML builder（纯函数，供围栏插件与旧 @ 形式共用） ————
def build_exec_html(
    code: str,
    lang: str,
    terminal_type: str,
    index: int,
    first_line: str,
    out_html: str = "",
    tag: str = "",
) -> str:
    """exec 可执行代码块 HTML（与旧 _add_execute_buttons 输出一致）。"""
    # 类 = 基类 ``exec-btn``（形状/字重/动效，见模板 CSS）+ 终端强调色修饰类；
    # 只发修饰类会让基类样式全部失配 → 渲染成原生按钮 + 一层饱和底色（显丑）
    btn = {
        "powershell": ('exec-btn exec-btn-ps', "powershell"),
        "gitbash": ('exec-btn exec-btn-gitbash', "git bash"),
        "wsl": ('exec-btn exec-btn-wsl', "wsl"),
    }.get(terminal_type, ('exec-btn exec-btn-wsl', "wsl"))
    btn_class, display_lang = btn
    return (
        f'<div class="collapsible-code-block">\n'
        f'<details>\n'
        f'<summary>\n'
        f'<div class="exec-bar">\n'
        f'<button class="{btn_class}" title="执行（{_esc(display_lang)}）" '
        f'onclick="event.stopPropagation(); '
        f'onExecClicked({index}, \'{terminal_type}\')">▶</button>\n'
        f'<span class="exec-label">{_esc(display_lang)} — {_esc(first_line)}</span>\n'
        f'</div>\n'
        f'</summary>\n'
        f'<pre><code id="code-{index}" class="language-{_esc(lang)}" data-command-tag="{_esc(tag)}" '
        f'contenteditable="plaintext-only" spellcheck="false">{_esc(code)}</code></pre>\n'
        f'</details>\n'
        f'</div>\n'
        + out_html
    )


def build_lesson_html(name: str, content_html: str, block_id: str, commands=()) -> str:
    """LESSON 可折叠块 HTML。

    标题 = 📚 + 名称（2026-11-23 用户拍板精简：不显示 @LESSON 字样、不显示
    「点击展开」提示——summary 本身可点，icon 即语义）；命令快捷按钮保留。
    """
    buttons = ''.join(
        f'<button type="button" class="lesson-command" data-command-index="{index}" '
        f'title="{_esc(block["terminal"] + ": " + block["code"])}" '
        f'onclick="event.stopPropagation(); event.preventDefault(); '
        f'onExecClicked({index}, \'{block["terminal"]}\')">'
        f'<span aria-hidden="true">▶</span> {_esc(block["tag"])}</button>'
        for index, block in commands)
    shortcuts = f'<span class="lesson-commands">{buttons}</span>\n' if buttons else ''
    return (
        f'\n<div class="lesson-block">\n'
        f'  <details id="{_esc(block_id)}">\n'
        f'    <summary>\n'
        f'      <span class="lesson-title">📚 {_esc(name)}</span>\n'
        f'      {shortcuts}'
        f'    </summary>\n'
        f'    <div class="lesson-content" id="content_{_esc(block_id)}">\n'
        f'{content_html}\n'
        f'    </div>\n'
        f'  </details>\n'
        f'</div>\n'
    )


def render_lesson_content(name: str, content: str, ctx: PluginContext) -> str:
    """One renderer for fence and legacy references, including shortcut ownership."""
    from dataclasses import replace
    from uuid import uuid4
    block_id = 'lesson_' + uuid4().hex
    start = len(ctx.code_blocks)
    content_html = render_markdown(content, replace(ctx, lesson_owner=block_id))
    commands = [(index, block) for index, block in enumerate(ctx.code_blocks[start:], start)
                if block.get('lesson_owner') == block_id and block.get('tag')]
    return build_lesson_html(name, content_html, block_id, commands)


def build_output_html(filepath: str, project_path: str = "", title: str = "") -> str:
    """输出文件内容可折叠块 HTML（@OUTPUT / ```output``` / ```output_show``` 共用）。"""
    abs_path = filepath
    if project_path and not os.path.isabs(filepath):
        abs_path = os.path.join(project_path, filepath)
    if os.path.exists(abs_path):
        try:
            check_document_resource(abs_path)
            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read()
            filepath = abs_path
        except Exception as e:  # noqa: BLE001
            content = f"[读取文件失败: {e}]"
    else:
        content = "[文件尚未生成或路径不存在]"
    filename = os.path.basename(filepath)
    title_text = title if title else f"📄 {filename}"
    return (
        f'\n<div class="output-block">\n'
        f'<details>\n'
        f'<summary><span class="output-title">{_esc(title_text)}</span>'
        f'<span class="output-path">{_esc(filepath)}</span></summary>\n'
        f'<div class="output-content"><pre><code>{_esc(content)}</code></pre></div>\n'
        f'</details>\n'
        f'</div>\n'
    )


def _archify_file_url(path: str) -> str:
    """绝对路径 → file:// URL（反斜杠归一正斜杠 + 百分号编码，供内嵌 iframe src）。"""
    return "file:///" + urllib.parse.quote(
        os.path.abspath(path).replace("\\", "/"), safe="/:")


def build_archify_html(filepath: str, project_path: str = "", title: str = "") -> str:
    """archify 交互图引用块（```archify``` 围栏）。

    围栏只做**引用**：交互图本体是 archify CLI 产出的自包含 HTML 落在
    ``.worknode/diagrams/<名>.html``。存在 → 图**内嵌正文**——自包含 HTML
    自带 ``<html>/<style>/<script>``，直接拼进 markdown 流会污染页面样式，
    故经 iframe 隔离嵌入（``.archify-frame-wrap`` 可拖高；图页拿不到宿主
    QWebChannel transport，桥不外泄）+ 头部「🖼 弹出」按钮带
    ``data-archify-path``（绝对路径，宿主 ``open_archify_viewer`` 消费，
    大图/分屏用）；不存在 → 「交互图尚未生成」占位 + 禁用按钮（IR 已入库
    但 deliver 未跑的中间态很常见，占位提示比红错误块温和且语义准确）。
    """
    abs_path = filepath
    if project_path and not os.path.isabs(filepath):
        abs_path = os.path.join(project_path, filepath)
    exists = os.path.exists(abs_path)
    title_text = f"🖼 {_esc(title)}" if title else "🖼 交互图"
    frame = ""
    if exists:
        note = ""
        btn = (
            f'<button type="button" class="archify-btn" '
            f'data-archify-path="{_esc(abs_path, quote=True)}" '
            f'onclick="event.stopPropagation(); onArchifyOpenClick(this)" '
            f'title="弹出：独立窗口查看（大图 / 分屏对照）">🖼</button>'
        )
        frame = (
            f'<div class="archify-frame-wrap">'
            f'<iframe class="archify-frame" loading="lazy"'
            f' src="{_esc(_archify_file_url(abs_path), quote=True)}"'
            f' title="{_esc(title) if title else "交互图"}"></iframe></div>'
        )
    else:
        note = (
            '<div class="archify-note">交互图尚未生成——IR 写入 .worknode/diagrams/ 后'
            '由 archify CLI deliver 产出 .html，届时本按钮自动可用</div>'
        )
        btn = (
            '<button type="button" class="archify-btn" disabled '
            'title="交互图尚未生成（先跑 archify deliver 生成）">🖼</button>'
        )
    return (
        f'\n<div class="archify-block">\n'
        f'<div class="archify-head">\n'
        f'<span class="archify-title">{title_text}</span>\n'
        f'<span class="archify-path">{_esc(filepath)}</span>\n'
        f'{btn}\n'
        f'</div>\n'
        f'{frame}{note}\n'
        f'</div>\n'
    )


def _content_html(content: str, ctx: PluginContext | None = None) -> str:
    """Keep plain output literal; render explicitly fenced Markdown as blocks."""
    from .fences import iter_fences
    if ctx and any(block.closed for block in iter_fences(content)):
        return render_markdown(content, ctx)
    return f'<pre><code>{_esc(content)}</code></pre>'


def build_inout_html(title: str, in_content: str, out_content: str, ctx=None) -> str:
    """IN/OUT 可折叠块 HTML。"""
    return (
        f'\n<div class="inout-block">\n'
        f'<details open>\n'
        f'<summary>📥 {_esc(title)}</summary>\n'
        f'<div class="inout-content">\n'
        f'<div class="inout-section">\n'
        f'<div class="inout-label">📥 IN</div>\n'
        f'{_content_html(in_content, ctx)}\n'
        f'</div>\n'
        f'<div class="inout-section">\n'
        f'<div class="inout-label">📤 OUT</div>\n'
        f'{_content_html(out_content, ctx)}\n'
        f'</div>\n'
        f'</div>\n'
        f'</details>\n'
        f'</div>\n'
    )


def build_action_html(
    summary: str,
    content: str,
    is_error: bool = False,
    expanded: bool = False,
    ctx: PluginContext | None = None,
) -> str:
    """操作结果可折叠块 HTML（[ACTION_RESULT:x] / ```action``` 共用）。"""
    status_icon = "❌" if is_error else "✅"
    details_attr = " open" if expanded else ""
    return (
        f'\n<div class="action-result-block">\n'
        f'<details{details_attr}>\n'
        f'<summary>{status_icon} {_esc(summary)}</summary>\n'
        f'{_content_html(content, ctx)}\n'
        f'</details>\n'
        f'</div>\n'
    )


def build_flow_run_button(name: str, task_title: str = "", *, can_run: bool = True) -> str:
    """「▶ 执行流程」按钮（调用处块头部 + 引用它的任务卡片**共用同一份**）。

    点击走宿主桥（``onFlowRunClick`` → ``MarkdownPreview.flow_run_requested`` →
    ``StartWorkPanel._on_flow_run_requested``），由宿主的执行器逐节点串行跑。
    ``data-flow-name`` + ``data-flow-task`` 是宿主定位**这次调用**的依据——同一条
    流水线被多个任务引用时状态各自独立，只按名字找会改错调用处（重名流水线由
    执行器拒绝，不在此处判）。
    """
    from core.analysis_owner import analysis_button
    run_button = (
        f'<button type="button" class="flow-run-btn" data-flow-name="{_esc(name, quote=True)}" '
        f'data-flow-task="{_esc(task_title, quote=True)}" '
        f'onclick="event.stopPropagation(); onFlowRunClick(this)" '
        f'title="执行流程：由宿主逐节点依次执行该流水线（每个节点一次 AI 调用，共享同一会话）">'
        f"▶</button>"
    ) if can_run else ""
    return analysis_button('flow', name, task_title) + run_button + (
        f'<button type="button" class="flow-restart-btn" data-flow-name="{_esc(name, quote=True)}" '
        f'data-flow-task="{_esc(task_title, quote=True)}" '
        f'onclick="event.stopPropagation(); onFlowRunClick(this, true)" '
        f'title="重新执行：重置本调用处的节点进度，使用新会话从头执行；上次记录保留">'
        '↻</button>'
    )


def _followup_attr(text: str) -> str:
    """已保存的追问编进 ``data-followup``：转义引号/尖括号，换行写成数字字符引用。"""
    return _esc(text, quote=True).replace('\r', '').replace('\n', '&#10;').replace('://', '&#58;//')


def _followup_quote_html(followup: str, ctx: PluginContext | None) -> str:
    """已保存的追问单独渲染成一个带 class 的引用块（与 AI 结论的引用块分开）。"""
    source = followup_blockquote(followup)
    rendered = render_markdown(source, ctx) if ctx else md_to_html(source)
    return rendered.replace('<blockquote>', '<blockquote class="task-followup-quote">', 1)


def build_task_followup_button(title: str, followup: str = "") -> str:
    """任务卡「💬 追问」按钮：对此任务继续提问，AI 处理后自动回填结论+更新状态。

    纯 icon 呈现（对齐 exec/本地执行/流程按钮家族）；点击经宿主桥
    ``onTaskFollowupClick`` → ``task_followup_requested(str)`` → 面板发起追问 run。

    ``followup``：任务正文里已保存的追问（:func:`split_task_followup` 取出的那份），
    编进 ``data-followup`` 供点击时预填。页面**只认这个 data 属性**，不扫正文里的
    引用块——那样会拿到「🤖 AI 结论」并把它填进追问框（2026-11-28 用户纠正：
    追问就是追问）。
    """
    saved = (followup or "").strip()
    data = f' data-followup="{_followup_attr(saved)}"' if saved else ""
    return (
        f'<button type="button" class="task-followup-btn" '
        f'data-task-title="{_esc(title, quote=True)}"{data} '
        f'onclick="event.stopPropagation(); onTaskFollowupClick(this)" '
        f'title="💬 追问：对此任务继续提问，AI 处理后自动更新回复和状态">'
        f'💬</button>'
    )


def build_local_run_button(task_title: str) -> str:
    """本地执行任务卡片的「▶ 本地执行」按钮（宿主串行跑任务正文里的 exec 围栏）。

    点击走宿主桥（``onTaskRunClick`` → ``MarkdownPreview.task_run_requested`` →
    ``StartWorkPanel._on_task_run_requested``）：按出现顺序**逐条**执行任务正文里
    嵌套的 exec 围栏（``core.md_plugins.exec_fences.extract_exec_fences``，上一条完成才发
    下一条），全部跑完把任务写回 ``-(✓)``。**类名用 ``local-run-btn``，勿复用
    ``flow-run-btn``**——``update_flow_pipeline_state`` 按 data-flow-name 查它会误碰。
    """
    return (
        f'<button type="button" class="local-run-btn" data-task-title="{_esc(task_title, quote=True)}" '
        f'onclick="event.stopPropagation(); onTaskRunClick(this)" '
        f'title="本地执行：按顺序执行本任务正文里的命令围栏（gitbash/wsl/powershell），全部跑完自动标记完成">'
        f"▶</button>"
    )


def build_tasklist_html(tasks, heading_text: str = "", ctx: PluginContext | None = None, *, allow_empty=False, body_renderer=None) -> str:
    """交互式任务列表 HTML（与旧 _build_task_list_html 输出一致）。

    Args:
        tasks: core.md_plugins.task_list.TaskEntry 列表。
        heading_text: 标题文字（围栏首行 / 章节 #### 标题），空则回退「📋 任务列表」。
        ctx: 渲染上下文；提供时任务正文用 render_markdown 递归渲染嵌套插件围栏，
            缺省（复用旧 @/章节调用）回落标准 markdown_to_html，避免破坏旧路径。
    """
    if not tasks and not allow_empty:
        return ""
    counts = [
        f"{sum(1 for t in tasks if t.status == s)} {status_label(s)}"
        for s in STATUS_ALL
        if any(t.status == s for t in tasks)
    ]
    count = " · ".join(counts) or "无任务"
    header = heading_text or "📋 任务列表"

    rows: list[str] = []
    for task_index, t in enumerate(tasks):
        collapse = (
            t.status in (STATUS_DONE, STATUS_AI_DONE)
            and '<!-- wb-ai-conclusion:start -->' not in t.body
        )
        open_attr = "" if collapse else " open"
        title = _esc(t.title, quote=True)
        options = "".join(
            f'<option value="{s}"{" selected" if s == t.status else ""}>'
            f"{status_label(s)}</option>"
            for s in STATUS_ALL
        )
        # 任务正文里写了流水线引用（```flowref 围栏或旧 `@FLOW 行）→ 卡片上挂
        # 「▶ 执行流程」，并**把引用整块剥掉**——那是指令不是内容，卡片头已有按钮；
        # 状态清单块（```flow_status）就写在它下面，会由插件系统渲染成调用处的图 + 清单。
        # 按钮的 task = flowref 显式 task 参数（跨任务引用时的状态归属）or 卡片标题。
        flow_ref = find_task_flow_ref(t.body)
        body_md = strip_task_flow_refs(t.body) if flow_ref else t.body
        # 已保存的「💬 追问」不混在正文里渲染：markdown 会把它并进紧挨着的「🤖 AI 结论」
        # 引用块（同一块里多出几段，页面上分不出哪句是追问）。这里拆开——正文照常
        # 渲染，追问单独成一个带 class 的引用块（宿主回填 AI 结论时就地把它撤下），
        # 追问全文随按钮带走（点击时预填）。
        kept_body, followup = split_task_followup(body_md)
        if body_renderer is not None:
            body_html = body_renderer(task_index)
        else:
            kept_body = kept_body.rstrip()
            body_html = (
                render_markdown(kept_body, ctx) if (kept_body and ctx)
                else (md_to_html(kept_body) if kept_body else "")
            )
            if followup:
                body_html += _followup_quote_html(followup, ctx)
        run_btn = (
            build_flow_run_button(flow_ref[0], flow_ref[1] or t.title) if flow_ref else ""
        )
        # 本地执行（小括号）任务：标题旁「💻 本地执行」徽章；正文里有 exec 围栏
        # 才挂「▶ 本地执行」按钮（宿主按顺序串行跑，全部完成写回 -(✓)）
        local_badge = '<span class="task-local-badge">💻 本地执行</span>' if t.local else ""
        local_btn = (
            build_local_run_button(t.title) if (t.local and extract_exec_fences(body_md)) else ""
        )
        # 💬 追问：AI 任务都可追问（含已有回复的 ai_done——一个任务往往要
        # 多轮才能完成；2026-11-21 用户诉求）；已完成/本地执行任务不挂。
        follow_btn = (
            "" if (t.local or t.status == STATUS_DONE)
            else build_task_followup_button(t.title, followup)
        )
        if ctx and ctx.instance_path:
            run_btn = local_btn = follow_btn = ''
        readonly_attr = _instance_status_attrs(ctx, t.status)
        rows.append(
            f'<div class="task-item task-status-{t.status}" '
            f'data-title="{title}" data-status="{t.status}">'
            f'<div class="task-item-head">'
            f'<select class="task-toggle" data-title="{title}" '
            f'aria-label="任务状态" onchange="onTaskStatusChange(this)"{readonly_attr}>{options}</select>'
            f'<span class="task-item-title">{title} {local_badge}</span>'
            f'<span class="task-item-actions">{run_btn}{local_btn}{follow_btn}</span>'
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
        f'<div class="task-list-header">{_esc(header)}'
        f'<span class="task-list-count">{_esc(count)}</span>'
        "</div>"
        f'<div class="task-list-body">{body}</div>'
        "</div>"
    )


def _status_options(status: str) -> str:
    """状态下拉框选项（顺序/标签来自 core.md_plugins.flowchart_ai，勿在 JS 硬编码）。"""
    return "".join(
        f'<option value="{s}"{" selected" if s == status else ""}>{flow_status_label(s)}</option>'
        for s in FLOW_STATUS_ALL
    )


def _body_html(body: str, ctx: PluginContext | None) -> str:
    """节点/任务正文：有 ctx 走 render_markdown（嵌套插件围栏继续渲染），否则纯 md。"""
    if not body:
        return ""
    return render_markdown(body, ctx) if ctx else md_to_html(body)


def _flow_edge_style_class(style: str) -> str:
    """边操作符 → CSS class 后缀（`-.->` 虚线 / `==>` 粗线 / 其余实线）。"""
    if "-." in style:
        return "dashed"
    if "=" in style:
        return "thick"
    return "solid"


def _flow_badges(node) -> list[str]:
    """节点徽章（本地执行 / 提交 AI）。"""
    from .node_execution import node_execution
    try:
        execution = node_execution(node.body)
    except ValueError as error:
        return [f'<span class="flow-badge">{_esc(str(error))}</span>']
    badges: list[str] = []
    if execution.kind != 'ai':
        label = '用户 · 手动确认' if execution.kind == 'user' else '脚本 · ' + execution.terminal
        return [f'<span class="flow-badge flow-badge-local">{label}</span>']
    if node.is_local:
        badges.append('<span class="flow-badge flow-badge-local">💻 本地执行</span>')
    if node.submitted:
        badges.append('<span class="flow-badge flow-badge-ai">🤖 提交 AI</span>')
    else:
        badges.append('<span class="flow-badge flow-badge-skip">✅ 不提交 AI</span>')
    return badges


def _flow_node_meta(node, next_of: dict[str, list[str]]) -> list[str]:
    """节点元信息（依赖 ← / 下一步 →）。"""
    meta: list[str] = []
    if node.deps:
        meta.append(f'<span class="flow-meta-item">依赖 ← {_esc(", ".join(node.deps))}</span>')
    nxt = next_of.get(node.id)
    if nxt:
        meta.append(f'<span class="flow-meta-item">下一步 → {_esc(", ".join(nxt))}</span>')
    return meta


def _flow_node_body(node, ctx: PluginContext | None) -> str:
    """节点载荷正文 = **任务描述全文**。

    节点图上只显示名称，故这里给的是 ``node.description``（冒号之后的全部内容），
    **不是** ``node.detail``（那个把首行切出去当标题了，用在这里会丢描述首行）。
    """
    from .node_execution import node_execution
    try:
        execution = node_execution(node.description)
    except ValueError as error:
        return _esc(str(error))
    params = execution.parameters
    rows = []
    for item in params.get('inputs', ()):
        value = item['source'] + '.' + item['output'] if 'source' in item else item['value']
        rows.append(f'输入 · {item["name"]} ← {value}')
    if params.get('outputs'):
        rows.append('输出 · ' + '、'.join(params['outputs']))
    meta = ''.join('<div class="flow-meta-item">' + _esc(row) + '</div>' for row in rows)
    if execution.kind == 'script':
        return meta + '<pre><code>' + _esc(execution.body) + '</code></pre>'
    return meta + _body_html(execution.body, ctx)


def _instance_status_attrs(ctx: PluginContext | None, status: str) -> str:
    """实例内（循环的某一项里渲染出来的图 / 任务清单）状态下拉框的属性。

    实例的归属者允许在实例上改状态（``ctx.instance_edit`` 非空，循环传 ``loop``）时下拉框
    可用，并记下当前状态——宿主写盘后就地刷新，在那之前页面把它拨回这个值；其余实例只读：
    实例状态由执行器维护，不改共享定义。
    """
    if not (ctx and ctx.instance_path):
        return ""
    if ctx.instance_edit:
        return (f' data-instance-edit="{_esc(ctx.instance_edit, quote=True)}" '
                f'data-saved-state="{_esc(status)}"')
    return ' disabled title="实例状态由执行器维护，不修改共享定义"'


def build_flow_node_payload(
    node,
    ctx: PluginContext | None,
    next_of: dict[str, list[str]],
    body_renderer=None,
) -> str:
    """节点内容的**惰性载荷**：常驻 DOM 但 ``hidden``，悬浮克隆进浮层 / 点击移进详情区。

    刻意用 ``hidden`` 的 ``div`` 而**不是** ``<template>``：`<template>` 内容不在 DOM 查询树里，
    宿主既有的就地修补（``select.flow-toggle`` 定位，见
    ``ui/markdown_preview.update_flow_node_status``）会全部失配。载荷带 ``data-node-id``，
    故**被移到详情区之后**仍能按块级选择器定位同步（下拉框值 / 徽章）。
    """
    # 只在边里出现过、没有定义行的节点在文件里无处写状态 → 下拉禁用
    toggle_attr = "" if node.defined else (
        ' disabled title="该节点只在边里出现，先写成 A: 内容 定义后才能改状态"'
    )
    if ctx and ctx.instance_path:
        toggle_attr = _instance_status_attrs(ctx, node.status)
    meta = _flow_node_meta(node, next_of)
    body_html = body_renderer(node) if body_renderer else _flow_node_body(node, ctx)
    return (
        f'<div class="flow-node-content" hidden data-node-id="{_esc(node.id, quote=True)}">'
        f'<div class="flow-node-head">'
        f'<select class="flow-toggle" data-node-id="{_esc(node.id, quote=True)}" '
        f'aria-label="节点状态" onchange="onFlowStatusChange(this)"{toggle_attr}>'
        f"{_status_options(node.status)}</select>"
        f'<span class="flow-node-id">{_esc(node.id)}</span>'
        + "".join(_flow_badges(node))
        + "</div>"
        + (f'<div class="flow-node-meta">{"".join(meta)}</div>' if meta else "")
        + (f'<div class="flow-node-body">{body_html}</div>' if body_html else "")
        + "</div>"
    )


def build_flow_node_card(node, layout_node, ctx: PluginContext | None, next_of, body_renderer=None) -> str:
    """节点卡片：**圆 + 加粗标题 + 灰色状态行**（内容不在卡上，见 ``build_flow_node_payload``）。

    圆与选中态全由 ``node-status-*`` / ``flow-node-pinned`` class 驱动（UI 侧 CSS 出配色与
    ✓ 字形），故状态切换时的**就地修补**只需换 class、改状态行文字，不必重画。
    """
    left = layout_node.x - NODE_W // 2
    top = layout_node.y - NODE_R
    return (
        f'<div class="flow-node node-status-{_esc(node.status)}" '
        f'data-node-id="{_esc(node.id, quote=True)}" data-status="{_esc(node.status)}" '
        f'style="left:{left}px;top:{top}px;width:{NODE_W}px" '
        f'tabindex="0" role="button" aria-label="流程节点 {_esc(node.id)}：{_esc(flow_status_label(node.status))}" '
        f'onclick="onFlowNodeClick(this)" '
        f'onmouseenter="onFlowNodeEnter(this)" onmouseleave="onFlowNodeLeave(this)">'
        f'<span class="flow-node-circle"></span>'
        # 节点上只显示**名称**（`[状态] 名称: 任务描述` 里冒号前那段）；任务描述太长，
        # 一律放进载荷，悬浮/点击才看（见 build_flow_node_payload）。
        f'<span class="flow-node-title">{_esc(node.id)}</span>'
        f'<span class="flow-node-status">{_esc(flow_status_label(node.status))}</span>'
        + build_flow_node_payload(node, ctx, next_of, body_renderer)
        + "</div>"
    )


def _flow_count_text(chart: FlowChart) -> str:
    """块头部计数文字：五态计数 + 「本地执行 N」（都没有则「无节点」）。"""
    counts = [
        f"{sum(1 for n in chart.nodes if n.status == s)} {flow_status_label(s)}"
        for s in FLOW_STATUS_ALL
        if any(n.status == s for n in chart.nodes)
    ]
    kind: list[str] = []
    n_local = sum(1 for n in chart.nodes if n.is_local)
    if n_local:
        kind.append(f"本地执行 {n_local}")
    text = " · ".join(counts) or "无节点"
    return text + ((" · " + " · ".join(kind)) if kind else "")


def build_flow_graph_html(chart: FlowChart, ctx: PluginContext | None = None, *, body_renderer=None) -> str:
    """流水线节点图 HTML（按定义方向布局 + libavoid 避障连线 + 详情区）。

    纯函数 ``oriented_layout`` 给出种子圆心坐标；浏览器与编辑器共用 Dagre 进行平衡布局，
    再按实际节点与文字轮廓计算避障路由。每个节点是绝对定位的卡片——**圆（状态色 + ✓）
    + 加粗标题 + 灰色状态行**（不做耗时：没有计时数据）。

    **节点内容不在卡上常驻**（勿回退）：正文 / 状态下拉框装在 ``hidden`` 的
    ``.flow-node-content`` 载荷里，**悬浮**克隆进跟随浮层、**点击**移进块下方的 ``.flow-detail``
    详情区。节点正文用 render_markdown 递归渲染，因此嵌套的 ```gitbash``` 仍是带 ▶ 执行按钮的
    真实代码块（由宿主本地执行）。
    """
    if not chart.nodes:
        return ""
    next_of: dict[str, list[str]] = {}
    for src, dst, _style in chart.edges:
        next_of.setdefault(src, []).append(dst)

    layout = oriented_layout(chart)
    by_id = {n.id: n for n in chart.nodes}
    # 箭头 marker 的 id 每块唯一（同页多张流水线 / 同一条流水线的多个调用处都不撞 id）
    arrow_id = "flowArrowHead"
    if ctx is not None:
        seq = ctx.state.setdefault("flow_counter", 0) + 1
        ctx.state["flow_counter"] = seq
        arrow_id = f"flowArrowHead{seq}"
        if ctx.instance_path:
            from hashlib import sha256
            arrow_id = 'flowArrowHead-' + sha256('/'.join(ctx.instance_path).encode()).hexdigest()[:20]

    paths: list[str] = []
    for edge in layout.edges:
        target = by_id.get(edge.dst)
        done_cls = " edge-to-done" if target is not None and not target.submitted else ""
        paths.append(
            f'<path class="flow-edge edge-style-{_flow_edge_style_class(edge.style)}'
            f'{done_cls}" data-flow-source="{_esc(edge.src, quote=True)}" data-flow-target="{_esc(edge.dst, quote=True)}" '
            f'd="" marker-end="url(#{arrow_id})"></path>'
        )
    cards = [
        build_flow_node_card(by_id[ln.id], ln, ctx, next_of, body_renderer)
        for ln in layout.nodes
        if ln.id in by_id
    ]
    return (
        '<div class="flow-graph">'
        f'<div class="flow-canvas" data-flow-routing="pending" data-flow-layout="dagre" data-flow-direction="{_esc(chart.direction, quote=True)}" style="width:{layout.width}px;height:{layout.height}px;{GEOMETRY_STYLE}">'
        f'<div class="flow-route-content" style="position:relative;width:{layout.width}px;height:{layout.height}px">'
        f'<svg class="flow-edges" width="{layout.width}" height="{layout.height}" '
        f'viewBox="0 0 {layout.width} {layout.height}" aria-hidden="true">'
        "<defs>"
        f'<marker id="{arrow_id}" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#aab4c0"></path>'
        "</marker>"
        "</defs>"
        + "".join(paths)
        + "</svg>"
        + "".join(cards)
        + "</div>"
        + "</div>"
        "</div>"
        + '<div class="flow-detail" hidden>'
        '<div class="flow-detail-head">'
        '<span class="flow-detail-title"></span>'
        '<button type="button" class="flow-detail-close" aria-label="关闭" '
        'onclick="onFlowDetailClose(this)">✕</button>'
        "</div>"
        '<div class="flow-detail-body"></div>'
        "</div>"
    )


def build_flow_header_html(
    chart: FlowChart, *, task_title: str = "", run_btn: str = ""
) -> str:
    """调用处块头部：标题 + 归属任务 + 方向 + 计数 + ▶ 按钮。"""
    owner = (
        f'<span class="flow-owner">任务：{_esc(task_title)}</span>' if task_title else ""
    )
    return (
        '<div class="flow-header">🔀 '
        f'<span class="flow-title">{_esc(chart_label(chart))}</span>'
        f"{owner}"
        f'<span class="flow-meta">方向 {_esc(chart.direction)}</span>'
        f'<span class="flow-count">{_esc(_flow_count_text(chart))}</span>'
        f"{run_btn}"
        "</div>"
    )


def build_flow_status_checklist_html(
    chart: FlowChart | None, state: FlowState, *, collapsed: bool = False
) -> str:
    """调用处的**节点勾选清单**（状态就存在这里，可手改、带下拉框）。

    勾选行与任务列表共用一套写法（``- [▶] 节点名``），故既能在预览里改，也能直接
    编辑 markdown。**绝不带 ``.flow-node`` 类**——图上节点的计数与就地补丁都按那个类
    找元素，带上会被重复计数。``data-node-id`` 是宿主同步图/清单两份下拉框的依据。

    清单**按图渲染**（``chart.ordered()``）而不是按文件里已有的行：定义里新加一个节点
    时，清单立刻显示它（状态取定义默认值），第一次写状态时由 ``update_flow_state_in_text``
    的 R2 规则补进文件。

    ``collapsed=True`` 时清单包一层 ``<details class="flow-status-fold">`` **默认折叠**
    （用户原话「流程图已经展示了状态，下面的 flow_status 部分其实可以折叠，默认折叠，
    一般没必要展开，占空间」）——只在**有图**的调用处用；降级块（无定义、清单是唯一
    内容）不折，折了块就空了。宿主的就地补丁按类查询（``querySelectorAll``）不依赖
    层级，折叠（display 收起）状态下照常同步下拉框与状态文字。
    """
    rows: list[str] = []
    if chart is not None and chart.nodes:
        marks = {e.title: e.status for e in state.entries}
        for node in chart.ordered():
            rows.append((node.id, marks.get(node.id, node.status)))
    else:
        rows.extend((e.title, e.status) for e in state.entries)
    items = "".join(
        f'<li class="flow-status-item flow-status-{_esc(status)}" '
        f'data-node-id="{_esc(node_id, quote=True)}">'
        f'<select class="flow-toggle" data-node-id="{_esc(node_id, quote=True)}" '
        f'aria-label="节点状态" onchange="onFlowStatusChange(this)">'
        f"{_status_options(status)}</select>"
        f'<span class="flow-status-name">{_esc(node_id)}</span>'
        f'<span class="flow-status-label">{_esc(flow_status_label(status))}</span>'
        "</li>"
        for node_id, status in rows
    )
    body = f'<ul class="flow-status-list" aria-live="polite">{items}</ul>'
    if not collapsed:
        return body
    return (
        '<details class="flow-status-fold">'
        f'<summary>📋 状态清单（{len(rows)} 项）</summary>'
        f"{body}"
        "</details>"
    )


def build_flow_call_site_html(
    chart: FlowChart | None,
    state: FlowState | None,
    ctx: PluginContext | None,
    name: str,
    task_title: str,
    *, body_renderer=None,
) -> str:
    """``@FLOW`` **调用处**的块：节点图 + 状态清单都渲染在这里。

    状态**跟随调用**——同一条流水线被两个任务引用时，各调用处一份清单、互不串扰，
    图上的状态也按本调用处的清单覆盖定义里的默认值（``apply_flow_state``）。

    ``chart`` 为 None（定义还没写、或名字对不上）时**优雅降级**为「只有清单」：
    先写块后写定义是真实使用顺序，降级输出仍带 ``flow-call-site`` / ``data-flow-*``，
    宿主的就地补丁与写回照常工作。**清单默认折叠仅限有图的块**（图已展示状态，清单
    展开占地方）；降级块清单是唯一内容，保持展开。
    """
    display_name = (name or "").strip()
    instance = bool(ctx and ctx.instance_path)
    plan = apply_flow_state(chart, state) if chart is not None else None
    run_btn = (
        build_flow_run_button(display_name, task_title, can_run=bool(runnable_nodes(plan)))
        if (not instance and plan is not None and display_name and runnable_nodes(reset_flow_progress(plan)))
        else ""
    )
    if plan is not None:
        run_btn += ('' if instance else '<button type="button" class="flow-run-btn" '
                    'onclick="if(bridge){var b=this.closest(\'.flow-block\');'
                    'bridge.onFlowInspect(b.dataset.flowName,b.dataset.flowTask||\'\');}">展开流程</button>')
        header = build_flow_header_html(plan, task_title=task_title, run_btn=run_btn)
        graph = build_flow_graph_html(plan, ctx, body_renderer=body_renderer)
        hint = ""
    else:
        header = (
            '<div class="flow-header">🔀 '
            f'<span class="flow-title">{_esc(display_name or "（未命名）")}</span>'
            + (f'<span class="flow-owner">任务：{_esc(task_title)}</span>' if task_title else "")
            + '<span class="flow-meta">未找到定义</span>'
            + '<span class="flow-count">'
            + _esc(f"{len(state.entries) if state else 0} 个节点")
            + "</span></div>"
        )
        graph = ""
        hint = (
            '<div class="flow-call-hint">⚠️ 没找到名为 '
            f"「{_esc(display_name)}」的流水线定义——请先写一个 "
            f"flowchart_ai {_esc(display_name)} 围栏（节点状态仍可照常记录）。</div>"
        )
    selector = '' if instance else (f' data-flow-name="{_esc(display_name, quote=True)}" '
                                    f'data-flow-task="{_esc(task_title, quote=True)}"')
    return (
        f'<div class="flow-block flow-call-site"{selector}>'
        f"{header}"
        + (f'<div class="flow-body">{graph}</div>' if graph else "")
        + (build_flow_status_checklist_html(plan, state, collapsed=plan is not None) if state is not None and not instance else '')
        + hint
        + (
            f'<div class="flow-loose">{_body_html("\n".join(plan.loose).strip(), ctx)}</div>'
            if (plan is not None and "\n".join(plan.loose).strip())
            else ""
        )
        + "</div>"
    )


def _flow_has_call_site(ctx: PluginContext | None, name: str) -> bool:
    """整篇文档里是否有地方引用了这条流水线。

    两类都算调用处：```flowref 围栏 / 旧 ``@FLOW`` 行（引用声明），以及已物化的
    ``flow_status`` 清单块（▶ 触发后的落地形态）——后者存在时提示「还没有引用」
    就是误报。
    """
    if not (ctx is not None and ctx.document and name):
        return False
    if any(ref_name == name for ref_name, _task in document_flow_refs(ctx.document)):
        return True
    return any(state.name == name for state in extract_flow_states(ctx.document))


def build_flow_definition_html(chart: FlowChart, ctx: PluginContext | None = None) -> str:
    """```flowchart_ai``` **定义围栏**的只读渲染（**不再画图，只有折叠的节点定义**）。

    状态属于「每次调用」而不是定义——所以定义处既没有下拉框、也没有 ▶ 按钮，只有一个
    折叠的只读节点列表（括号里的状态标为「默认值」）。图与清单都在 ``@FLOW`` 调用处。
    没有任务引用它时补一行提示，否则用户会以为流水线坏了。
    """
    if not chart.nodes:
        return ""
    rows = "".join(
        f'<li class="flow-definition-item flow-status-{_esc(n.status)}" '
        f'data-node-id="{_esc(n.id, quote=True)}">'
        f'<span class="flow-definition-state">{_esc(flow_status_label(n.status))}</span>'
        f'<span class="flow-definition-name">{_esc(n.id)}</span>'
        f'<span class="flow-definition-desc">{_esc(n.headline)}</span>'
        "</li>"
        for n in chart.ordered()
    )
    name = (chart.name or "").strip()
    hint = (
        ""
        if _flow_has_call_site(ctx, name)
        else '<div class="flow-definition-hint">还没有地方引用这条流水线——在任意位置写 '
        f'<code>```flowref {{ name: "{_esc(name or chart_label(chart))}" }}</code>，'
        "那里才会出现节点图和状态清单。</div>"
    )
    loose = "\n".join(chart.loose).strip()
    return (
        f'<div class="flow-block flow-definition" data-flow-name="{_esc(name, quote=True)}">'
        '<div class="flow-header">📄 '
        f'<span class="flow-title">{_esc(chart_label(chart))}</span>'
        '<span class="flow-meta">定义</span>'
        f'<span class="flow-count">{len(chart.nodes)} 个节点</span>'
        "</div>"
        '<details class="flow-definition-body">'
        "<summary>节点定义（只读）</summary>"
        f'<ul class="flow-definition-list">{rows}</ul>'
        '<div class="flow-definition-note">括号里的状态只是<strong>默认值</strong>——'
        "实际进度看各调用处（<code>@FLOW</code>）的状态清单。</div>"
        "</details>"
        f"{hint}"
        + (f'<div class="flow-loose">{_body_html(loose, ctx)}</div>' if loose else "")
        + "</div>"
    )


# ———— 各插件 render（fence 形式） ————
# exec 的终端类型依赖 info string，而 render 只拿 content，无法从 content 判断。
# 因此每个终端别名注册成一个独立插件（wsl/powershell/ps/pwsh/gitbash/git_bash/bash），
# 各自 render 用闭包固定 terminal_type 与 lang，共用 _exec_internal 实现。
def _exec_internal(content: str, ctx: PluginContext, terminal_type: str, lang: str) -> str:
    code = content.strip("\n")
    if not code.strip():
        return ""
    # 输出路径仅来自结构化参数，拒绝旧正文元数据。
    out_paths = _coerce_path_list(ctx.args.get("output"))
    if re.search(r"^[ \t]*OUT:", code, re.MULTILINE):
        raise ValueError('不支持正文 OUT: 旧写法，请使用 { output: "文件路径" }')
    tag = ctx.args.get('tag')
    if tag is not None and (not isinstance(tag, str) or not tag.strip()):
        raise ValueError('命令 tag 必须是非空名称字符串')
    index = len(ctx.code_blocks or [])
    block = {"code": code, "lang": lang, "terminal": terminal_type}
    if tag is not None:
        block['tag'] = tag.strip()
    if ctx.lesson_owner:
        block['lesson_owner'] = ctx.lesson_owner
    ctx.code_blocks.append(block)
    first_line = code.strip().split("\n")[0][:50] if code.strip() else ""
    if len(first_line) >= 50:
        first_line += "..."
    out_html = "".join(build_output_html(p, ctx.project_path) for p in out_paths)
    return build_exec_html(code, lang, terminal_type, index, first_line, out_html, tag=tag.strip() if tag else '')


def _coerce_path_list(value) -> list[str]:
    """参数区的路径值归一为 list[str]（str → 单元素；list → 逐项转 str；其余空）。"""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    return [text] if text else []


def render_tasklist(content: str, ctx: PluginContext) -> str:
    """渲染 tasklist，标题从 name 参数获取，正文仅包含任务内容。"""
    name = str(ctx.args.get("name") or "").strip()
    heading, tasks = parse_tasklist_content(content, name)
    from .instance_render import bind_tasklist
    body_renderer = bind_tasklist(tasks, ctx) if ctx.instance_plan else None
    return build_tasklist_html(tasks, heading, ctx, allow_empty=True, body_renderer=body_renderer)


def render_flowchart(content: str, ctx: PluginContext) -> str:
    """渲染 flowchart，名称与方向从结构化参数获取。"""
    name = str(ctx.args.get("name") or "").strip()
    direction = str(ctx.args.get("direction") or "").strip()
    chart = parse_flowchart_content(content, name=name, direction=direction)
    if ctx.instance_path:
        from .instance_render import node_status, render_children
        if ctx.instance_plan:
            for node in chart.nodes:
                node.status = node_status(ctx, node.id)
        return build_flow_call_site_html(chart, None, ctx, name, '',
            body_renderer=(lambda node: render_children(ctx, node.id) or _flow_node_body(node, ctx)) if ctx.instance_plan else None)
    return build_flow_definition_html(chart, ctx)


def render_flow_status(content: str, ctx: PluginContext) -> str:
    """渲染 flow_status，归属由 name/task 参数指定。"""
    name, task_title = flow_state_selector(ctx.args, ctx.raw_args)
    chart = find_flowchart_by_name(ctx.document or "", name) if name else None
    # 清单以**围栏自己的正文**为准（不必回头再扫全文；文档里还没物化时也能渲染）
    state = parse_flow_state_content(name, task_title, content)
    if not state.entries and chart is not None:
        state = find_flow_state(ctx.document or "", name, task_title) or state
    return build_flow_call_site_html(chart, state, ctx, name, task_title)


def build_flowref_html(name: str, task_title: str = "", prompt: str = "") -> str:
    """```flowref``` 引用 chip：轻量占位块 + 「▶ 执行流程」按钮。

    只做「绑定关系的可视面」：图与状态清单在 ▶ 首次触发后物化成 flow_status
    围栏、由 flow_status 插件渲染在引用位置。块根带
    ``data-flow-name``/``data-flow-task``，宿主的 ``onFlowRunClick``/``flowOwner``/
    ``update_flow_pipeline_state`` 全按 data 属性工作，零 JS 改动。
    ``prompt`` = 围栏正文（私有提示词）：展示在本块（执行时作为该调用处的
    「本次目标」，见 `flowchart_ai.flowref_private_prompt`），空则不渲染。
    """
    name = (name or "").strip()
    if not name:
        return (
            '<div class="flow-block flow-ref flow-ref-empty">'
            "⚠️ flowref 缺少 name 参数——应写成 "
            '<code>```flowref { name: "流程名" }</code> 形式的围栏。</div>'
        )
    owner = (
        f'<span class="flow-ref-task">任务：{_esc(task_title)}</span>' if task_title else ""
    )
    note = (
        f'<div class="flow-ref-note">📝 {_esc(prompt)}</div>' if (prompt or "").strip() else ""
    )
    return (
        f'<div class="flow-block flow-ref" data-flow-name="{_esc(name, quote=True)}" '
        f'data-flow-task="{_esc(task_title, quote=True)}">'
        f'<span class="flow-ref-title">🔀 {_esc(name)}</span>'
        f"{owner}"
        f"{build_flow_run_button(name, task_title)}"
        f"{note}"
        "</div>"
    )


def render_flowref(content: str, ctx: PluginContext) -> str:
    """渲染 flowref，name 指定流程，task 可选。"""
    name = str(ctx.args.get("name") or "").strip()
    task = str(ctx.args.get("task") or "").strip()
    if ctx.instance_path:
        if ctx.instance_plan:
            from .instance_render import render_children
            return render_children(ctx)
        chart = find_flowchart_by_name(ctx.document, name)
        return build_flow_call_site_html(chart, None, ctx, name, task)
    return build_flowref_html(name, task, prompt=(content or "").strip())


def render_lesson(content: str, ctx: PluginContext) -> str:
    """渲染 lesson，name/param 均来自结构化参数。"""
    args = ctx.args
    if args.get("name"):
        name_part = str(args["name"]).strip()
    else:
        raise ValueError('lesson 缺少 name，请使用 lesson { name: "经验名" }')
    if not ctx.lesson_path:
        return f"\n> [⚠️ 未配置经验路径，无法加载 LESSON: {name_part}]\n"
    file_path = lesson_entry(ctx.lesson_path, name_part)
    if not os.path.isfile(file_path):
        return f"\n> [⚠️ 找不到 LESSON 文件: {file_path}（{LESSON_ENTRY_HINT}）]\n"
    try:
        check_document_resource(file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            content_md = f.read()
    except Exception as e:  # noqa: BLE001
        return f"\n> [⚠️ 读取 LESSON 文件失败: {e}]\n"
    # 路径由宿主提供，经验中的命令无需猜测安装位置或依赖之前运行的代码块。
    parameters = {key: value for key, value in args.items() if key not in ('name', 'param')}
    if args.get('param') is not None:
        parameters['project'] = args['param']
    content_md = expand_lesson_template(
        content_md, lesson_file=file_path, lesson_path=ctx.lesson_path,
        project_path=ctx.project_path, parameters=parameters,
    )
    # 用 render_markdown（而非纯 md_lib）：LESSON 内容里若嵌套插件围栏（```action 等）
    # 也能递归渲染，而非退化为普通代码块。
    return render_lesson_content(name_part, content_md, ctx)


def _output_internal(
    content: str, ctx: PluginContext, *, force_show_title: bool = False
) -> str:
    """渲染 output，path/show_title 均来自结构化参数。"""
    path = str(ctx.args.get("path") or "").strip()
    if not path:
        raise ValueError('output 缺少 path，请使用 output { path: "文件路径" }')
    if content.strip():
        raise ValueError('output 路径只能写在参数区，正文应留空')
    if force_show_title:
        show_title = True
    elif ctx.args:
        value = ctx.args.get("show_title", True)
        show_title = not (value is False or str(value).strip().lower() == "false")
    else:
        show_title = False
    filename = os.path.basename(path)
    title = f"📄 输出: {filename}" if show_title else ""
    return build_output_html(path, ctx.project_path, title=title)


def render_output(content: str, ctx: PluginContext) -> str:
    """```output { path, show_title }``` 输出文件内容可折叠块（合并原 output_show）。"""
    return _output_internal(content, ctx)


def render_output_show(content: str, ctx: PluginContext) -> str:
    """```output_show``` —— 已合并进 output（``show_title`` 默认 true），注册名保留。"""
    return _output_internal(content, ctx, force_show_title=True)


def render_archify(content: str, ctx: PluginContext) -> str:
    """```archify { path, title }``` 交互图引用卡片（正文须空，path 必填）。"""
    path = str(ctx.args.get("path") or "").strip()
    if not path:
        raise ValueError('archify 缺少 path，请使用 archify { path: "图路径.html" }')
    if content.strip():
        raise ValueError('archify 图路径只能写在参数区，正文应留空')
    title = str(ctx.args.get("title") or "").strip()
    return build_archify_html(path, ctx.project_path, title=title)


def render_inout(content: str, ctx: PluginContext) -> str:
    """```inout`` IN/OUT 可折叠块。支持 `IN:`/`OUT:` 标记。"""
    body = content.strip()
    if not body:
        return ""
    title = body.split("\n", 1)[0].strip() or "IN/OUT"
    rest = "\n".join(body.split("\n", 1)[1:])
    in_content, out_content = _parse_inout(rest)
    return build_inout_html(title, in_content, out_content, ctx)


def render_action(content: str, ctx: PluginContext) -> str:
    """```action`` 操作结果可折叠块。首行 = 摘要，可带 ✅/❌ 前缀，余下为内容。"""
    body = content.strip()
    if not body:
        return ""
    lines = body.split("\n")
    summary = lines[0].strip()
    content_body = "\n".join(lines[1:]).strip()
    is_error = summary.startswith("❌")
    if summary.startswith("✅") or summary.startswith("❌"):
        summary = summary[1:].strip()
    if not content_body:
        return f"\n> {('❌' if is_error else '✅')} 操作结果 (`{_esc(summary)}`)\n"
    return build_action_html(summary, content_body, is_error=is_error, ctx=ctx)


# ———— 解析辅助 ————
def _parse_name_params(head: str) -> tuple[str, str]:
    """从 `name(params)` 或 `name` 提取 (name, params_str)。"""
    head = head.strip()
    m = re.match(r"^(\S+?)\s*\(([^)]*)\)\s*$", head)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return head, ""


def _parse_params(params_str: str) -> dict[str, str]:
    params: dict[str, str] = {}
    if not params_str:
        return params
    for pair in params_str.split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            params[k.strip()] = v.strip()
    return params


def _parse_inout(body: str) -> tuple[str, str]:
    """从 IN: / OUT: 标记提取输入输出。"""
    from .fences import FenceState
    state, current, sections = FenceState(), None, {'IN': [], 'OUT': []}
    for line in body.splitlines():
        boundary = state.update(line)
        marker = re.fullmatch(r'(?:[📥📤]\s*)?(IN|OUT):[ \t]*(.*)', line.strip()) if not boundary and not state.in_fence else None
        if marker:
            current = marker[1]
            if marker[2]:
                sections[current].append(marker[2])
        elif current:
            sections[current].append(line)
    if current is None:
        return '', body
    return tuple('\n'.join(sections[key]).strip() for key in ('IN', 'OUT'))


# ———— 内置插件登记 ————
def _exec_plugin(lang: str, terminal_type: str) -> MarkdownPlugin:
    return MarkdownPlugin(
        name=lang,
        render=lambda content, ctx, tt=terminal_type: _exec_internal(content, ctx, tt, lang),
        compile=lambda content, ctx, tt=terminal_type: compile_command(content, ctx, tt),
    )


# exec 每终端别名一个插件（render 拿不到 info string，闭包固定 terminal_type/lang，
# 共用 _exec_internal）；别名清单**唯一事实源**在 core.md_plugins.exec_fences.EXEC_TERMINAL_ALIASES
# （flowchart_ai 本地节点判定、任务卡片的本地执行按钮共用同一份，勿再抄写）。
from .loop import render_loop
from .loop_reference import render_reference
from .executable_builtins import compile_flow, compile_ref, compile_tasks, compile_command, compile_nested_loop

BUILTIN_PLUGINS: list[MarkdownPlugin] = [
    MarkdownPlugin(name="loop", render=render_loop, compile=compile_nested_loop, container=True),
    MarkdownPlugin(name="loopref", render=render_reference, compile=compile_nested_loop, nested_fences=True),
    *(_exec_plugin(alias, terminal) for alias, terminal in EXEC_TERMINAL_ALIASES.items()),
    # web：网络请求（参数区 = 协议 / 地址 / 方法 / 解析配置，正文 = 请求体；当前实现 http / https）。
    # 只负责渲染和登记请求规格，发送在宿主（ui/preview_web.py）；不登记 compile——与 exec 围栏
    # 一样由用户点 ▶ 执行，不作为 AI 的可执行步骤
    MarkdownPlugin(name="web", render=render_web),
    MarkdownPlugin(name="tasklist", render=render_tasklist, compile=compile_tasks, container=True),
    MarkdownPlugin(name="flowchart", render=render_flowchart, aliases=("flowchart_ai",), compile=compile_flow, container=True),
    MarkdownPlugin(name="flowref", render=render_flowref, compile=compile_ref, nested_fences=True),
    MarkdownPlugin(name="flow_status", render=render_flow_status, nested_fences=True),
    MarkdownPlugin(name="lesson", render=render_lesson),
    MarkdownPlugin(name="output", render=render_output),
    MarkdownPlugin(name="output_show", render=render_output_show),
    MarkdownPlugin(name="archify", render=render_archify),
    MarkdownPlugin(name="inout", render=render_inout, container=True),
    MarkdownPlugin(name="action", render=render_action, container=True),
]


def register_builtins() -> None:
    """把内置插件一次性登记到全局注册表（import 时调用）。"""
    from .plugin import register

    for p in BUILTIN_PLUGINS:
        register(p)
