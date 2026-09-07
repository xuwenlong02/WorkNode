"""内置 Markdown 围栏插件（纯渲染，无 Qt）。

每个插件一个 ``render(content, ctx) -> html``：从围栏正文解析出参数，产出一段
HTML 片段。渲染规则与 WorkBuddy MarkdownPreview 旧的增强语法**逐字一致**——

- exec（``wsl``/``powershell``/``gitbash``/``bash`` 等）：可折叠 + 执行按钮 + ``OUT:`` 行
- tasklist：交互式任务列表（状态下拉框 + 可折叠正文）
- lesson：加载经验目录外部 .md，可折叠
- output / output_show：把文件内容渲染成可折叠块
- inout：IN/OUT 可折叠块
- action：操作结果可折叠块

交互（执行按钮→宿主信号、任务状态→宿主信号、ask/permission 卡片）不在本包——
由 UI 桥接层负责（WorkBuddy 走 QWebChannel _JsBridge）。
"""

import html as _html
import os
import re

import markdown as md_lib
from core.task_list import (
    STATUS_ALL,
    STATUS_AI_DONE,
    STATUS_DONE,
    parse_tasklist_content,
    status_label,
)

from .plugin import MarkdownPlugin, PluginContext
from .process import render_markdown


# ———— 通用渲染辅助 ————
_MD_EXTENSIONS = ["extra", "tables", "fenced_code", "toc", "sane_lists"]


def md_to_html(text: str) -> str:
    """用统一扩展集把 markdown 转 HTML（插件正文 / 任务正文 / LESSON 内容共用）。"""
    return md_lib.markdown(text, extensions=_MD_EXTENSIONS)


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
) -> str:
    """exec 可执行代码块 HTML（与旧 _add_execute_buttons 输出一致）。"""
    btn = {
        "powershell": ('exec-btn-ps', "powershell"),
        "gitbash": ('exec-btn-gitbash', "git bash"),
        "wsl": ('exec-btn-wsl', "wsl"),
    }.get(terminal_type, ('exec-btn-wsl', "wsl"))
    btn_class, display_lang = btn
    return (
        f'<div class="collapsible-code-block">\n'
        f'<details>\n'
        f'<summary>\n'
        f'<div class="exec-bar">\n'
        f'<button class="{btn_class}" onclick="event.stopPropagation(); '
        f'onExecClicked({index}, \'{terminal_type}\')">▶ 执行</button>\n'
        f'<span class="exec-label">{_esc(display_lang)} — {_esc(first_line)}</span>\n'
        f'</div>\n'
        f'</summary>\n'
        f'<pre><code id="code-{index}" class="language-{_esc(lang)}" '
        f'contenteditable="plaintext-only" spellcheck="false">{_esc(code)}</code></pre>\n'
        f'</details>\n'
        f'</div>\n'
        + out_html
    )


def build_lesson_html(name: str, content_html: str, block_id: str) -> str:
    """LESSON 可折叠块 HTML（保留 @LESSON 标签）。"""
    return (
        f'\n<div class="lesson-block">\n'
        f'  <details id="{_esc(block_id)}">\n'
        f'    <summary>\n'
        f'      <span class="lesson-title">📚 @LESSON {_esc(name)}</span>\n'
        f'      <span class="lesson-toggle">▶ 点击展开</span>\n'
        f'    </summary>\n'
        f'    <div class="lesson-content" id="content_{_esc(block_id)}">\n'
        f'{content_html}\n'
        f'    </div>\n'
        f'  </details>\n'
        f'</div>\n'
    )


def build_output_html(filepath: str, project_path: str = "", title: str = "") -> str:
    """输出文件内容可折叠块 HTML（@OUTPUT / ```output``` / ```output_show``` 共用）。"""
    abs_path = filepath
    if project_path and not os.path.isabs(filepath):
        abs_path = os.path.join(project_path, filepath)
    if os.path.exists(abs_path):
        try:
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


def build_inout_html(title: str, in_content: str, out_content: str) -> str:
    """IN/OUT 可折叠块 HTML。"""
    return (
        f'\n<div class="inout-block">\n'
        f'<details open>\n'
        f'<summary>📥 {_esc(title)}</summary>\n'
        f'<div class="inout-content">\n'
        f'<div class="inout-section">\n'
        f'<div class="inout-label">📥 IN</div>\n'
        f'<pre><code>{_esc(in_content)}</code></pre>\n'
        f'</div>\n'
        f'<div class="inout-section">\n'
        f'<div class="inout-label">📤 OUT</div>\n'
        f'<pre><code>{_esc(out_content)}</code></pre>\n'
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
) -> str:
    """操作结果可折叠块 HTML（[ACTION_RESULT:x] / ```action``` 共用）。"""
    status_icon = "❌" if is_error else "✅"
    details_attr = " open" if expanded else ""
    return (
        f'\n<div class="action-result-block">\n'
        f'<details{details_attr}>\n'
        f'<summary>{status_icon} {_esc(summary)}</summary>\n'
        f'<pre><code>{_esc(content)}</code></pre>\n'
        f'</details>\n'
        f'</div>\n'
    )


def build_tasklist_html(tasks, heading_text: str = "", ctx: PluginContext | None = None) -> str:
    """交互式任务列表 HTML（与旧 _build_task_list_html 输出一致）。

    Args:
        tasks: core.task_list.TaskEntry 列表。
        heading_text: 标题文字（围栏首行 / 章节 #### 标题），空则回退「📋 任务列表」。
        ctx: 渲染上下文；提供时任务正文用 render_markdown 递归渲染嵌套插件围栏，
            缺省（复用旧 @/章节调用）回落纯 md_lib.markdown，避免破坏旧路径。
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

    rows: list[str] = []
    for t in tasks:
        collapse = t.status in (STATUS_DONE, STATUS_AI_DONE)
        open_attr = "" if collapse else " open"
        title = _esc(t.title, quote=True)
        options = "".join(
            f'<option value="{s}"{" selected" if s == t.status else ""}>'
            f"{status_label(s)}</option>"
            for s in STATUS_ALL
        )
        body_html = render_markdown(t.body, ctx) if (t.body and ctx) else (md_to_html(t.body) if t.body else "")
        rows.append(
            f'<div class="task-item task-status-{t.status}" '
            f'data-title="{title}" data-status="{t.status}">'
            f'<div class="task-item-head">'
            f'<select class="task-toggle" data-title="{title}" '
            f'aria-label="任务状态" onchange="onTaskStatusChange(this)">{options}</select>'
            f'<span class="task-item-title">{title}</span>'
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


# ———— 各插件 render（fence 形式） ————
# exec 的终端类型依赖 info string，而 render 只拿 content，无法从 content 判断。
# 因此每个终端别名注册成一个独立插件（wsl/powershell/ps/pwsh/gitbash/git_bash/bash），
# 各自 render 用闭包固定 terminal_type 与 lang，共用 _exec_internal 实现。
def _exec_internal(content: str, ctx: PluginContext, terminal_type: str, lang: str) -> str:
    code = content.strip("\n")
    if not code.strip():
        return ""
    # OUT: 行声明结果文件路径（不当作命令执行）
    out_paths = [m.strip() for m in re.findall(r"^[ \t]*OUT:[ \t]*(.+?)[ \t]*$", code, re.MULTILINE)]
    if out_paths:
        code = re.sub(r"^[ \t]*OUT:[ \t]*(.+?)[ \t]*$", "", code, flags=re.MULTILINE)
        code = re.sub(r"\n{3,}", "\n\n", code).strip()
    index = len(ctx.code_blocks or [])
    ctx.code_blocks.append({"code": code, "lang": lang, "terminal": terminal_type})
    first_line = code.strip().split("\n")[0][:50] if code.strip() else ""
    if len(first_line) >= 50:
        first_line += "..."
    out_html = "".join(build_output_html(p, ctx.project_path) for p in out_paths)
    return build_exec_html(code, lang, terminal_type, index, first_line, out_html)


def render_tasklist(content: str, ctx: PluginContext) -> str:
    """```tasklist``` 交互式任务列表。首非空行 = 标题，余下按任务列表解析。

    与 AI 提示词注入共用 task_list.parse_tasklist_content，保证同一份解析逻辑。
    """
    heading, tasks = parse_tasklist_content(content)
    return build_tasklist_html(tasks, heading, ctx)


def render_lesson(content: str, ctx: PluginContext) -> str:
    """```lesson`` 加载经验目录外部 .md，可折叠。"""
    head = content.strip()
    name_part, params_str = _parse_name_params(head)
    if not name_part:
        return ""
    if not ctx.lesson_path:
        return f"\n> [⚠️ 未配置经验路径，无法加载 LESSON: {name_part}]\n"
    file_path = os.path.join(ctx.lesson_path, f"{name_part}.md")
    if not os.path.exists(file_path):
        return f"\n> [⚠️ 找不到 LESSON 文件: {file_path}]\n"
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content_md = f.read()
    except Exception as e:  # noqa: BLE001
        return f"\n> [⚠️ 读取 LESSON 文件失败: {e}]\n"
    params = _parse_params(params_str)
    for k, v in params.items():
        content_md = content_md.replace(f"{{{k}}}", v)
    # 用 render_markdown（而非纯 md_lib）：LESSON 内容里若嵌套插件围栏（```action 等）
    # 也能递归渲染，而非退化为普通代码块。
    content_html = render_markdown(content_md, ctx)
    counter = ctx.state.setdefault("lesson_counter", 0) + 1
    ctx.state["lesson_counter"] = counter
    block_id = f"lesson_fence_{counter}"
    return build_lesson_html(name_part, content_html, block_id)


def render_output(content: str, ctx: PluginContext) -> str:
    """```output`` 输出文件内容可折叠块。"""
    path = content.strip()
    if not path:
        return ""
    return build_output_html(path, ctx.project_path)


def render_output_show(content: str, ctx: PluginContext) -> str:
    """```output_show`` 手动显示输出文件内容。"""
    path = content.strip()
    if not path:
        return ""
    filename = os.path.basename(path)
    return build_output_html(path, ctx.project_path, title=f"📄 输出: {filename}")


def render_inout(content: str, ctx: PluginContext) -> str:
    """```inout`` IN/OUT 可折叠块。支持 `IN:`/`OUT:` 标记。"""
    body = content.strip()
    if not body:
        return ""
    title = body.split("\n", 1)[0].strip() or "IN/OUT"
    rest = "\n".join(body.split("\n", 1)[1:])
    in_content, out_content = _parse_inout(rest)
    return build_inout_html(title, in_content, out_content)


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
    return build_action_html(summary, content_body, is_error=is_error)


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
    in_match = re.search(r"(?:📥\s*)?IN:\s*\n?(.*?)\n?(?:📤\s*)?OUT:", body, re.DOTALL)
    if in_match:
        in_content = in_match.group(1).strip()
    else:
        in_code = re.search(r"```\n?(.*?)```", body, re.DOTALL)
        in_content = in_code.group(1).strip() if in_code else ""
    out_match = re.search(r"(?:📤\s*)?OUT:\s*\n?(.*)", body, re.DOTALL)
    out_content = out_match.group(1).strip() if out_match else body
    return in_content, out_content


# ———— 内置插件登记 ————
def _exec_plugin(lang: str, terminal_type: str) -> MarkdownPlugin:
    return MarkdownPlugin(
        name=lang,
        render=lambda content, ctx, tt=terminal_type: _exec_internal(content, ctx, tt, lang),
    )


BUILTIN_PLUGINS: list[MarkdownPlugin] = [
    _exec_plugin("wsl", "wsl"),
    _exec_plugin("powershell", "powershell"),
    _exec_plugin("ps", "powershell"),
    _exec_plugin("pwsh", "powershell"),
    _exec_plugin("gitbash", "gitbash"),
    _exec_plugin("git_bash", "gitbash"),
    _exec_plugin("bash", "gitbash"),  # bash 归 gitbash 终端（旧行为一致）
    MarkdownPlugin(name="tasklist", render=render_tasklist),
    MarkdownPlugin(name="lesson", render=render_lesson),
    MarkdownPlugin(name="output", render=render_output),
    MarkdownPlugin(name="output_show", render=render_output_show),
    MarkdownPlugin(name="inout", render=render_inout),
    MarkdownPlugin(name="action", render=render_action),
]


def register_builtins() -> None:
    """把内置插件一次性登记到全局注册表（import 时调用）。"""
    from .plugin import register

    for p in BUILTIN_PLUGINS:
        register(p)
