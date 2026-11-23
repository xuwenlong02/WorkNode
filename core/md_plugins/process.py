"""围栏插件的提取 / 恢复 / 端到端渲染。

工作流程（与 MarkdownPreview._markdown_to_html 一致的三段式，但只针对围栏插件）：

    prose, tokens = extract_plugin_fences(md, ctx)   # 把插件围栏替换成 HTML 注释 token
    html = markdown_to_html(prose, ...)              # 剩余标准 markdown 照常渲染
    html = restore_plugin_tokens(html, tokens)       # token 替换回插件 HTML

性能约束（勿回退）：extract / restore 均单次扫描，不逐项 .replace()——
大文档（实测 ai_out.md 可达 1.7MB）+ 大量插件围栏时逐项替换是 O(K·N) 平方级，
会把 UI 线程冻结几十秒（对齐 _restore_code_blocks 的已修复问题）。

兼容性：token 用唯一前缀 ``MDPLUGIN_N`` 的 HTML 注释；在 _restore_code_blocks 之后
才恢复，普通代码块里字面写的 ``MDPLUGIN_N`` 不会被误替换。
"""

import re
from dataclasses import replace
from html import escape

from core.markdown.rendering import markdown_to_html

from .params import parse_info_rest
from .plugin import PluginContext, get
from .fences import iter_plugin_fences, validate_nested_fences
from .presentation import render_plugin_body, wrap_plugin_html

_DEFAULT_EXTENSIONS = ["extra", "tables", "fenced_code", "toc", "sane_lists", "nl2br"]


def extract_plugin_fences(
    md: str, ctx: PluginContext, token_spans: list | None = None
) -> tuple[str, list[tuple[str, str]]]:
    """把已注册的插件围栏提取成 token。

    Args:
        md: 原始 markdown。
        ctx: 渲染上下文（传给插件 render）。
        token_spans: 可选收集器；传入列表时，对**每个产出 token 的围栏**追加
            ``(start, end)`` 字符偏移（md 里的原始围栏全文，含首尾标记行）。
            与 tokens 一一对应——插件渲染为空的围栏不产 token、也不进 spans
            （预览的「双击就地编辑」靠它把 DOM 块对回源码，空渲染围栏会
            错位，故必须同源收集）。None（默认）完全不收集，行为不变。

    Returns:
        (prose, [(token, html), ...])。prose 中插件围栏被替换为 ``<!-- MDPLUGIN_N -->``；
        未注册的围栏（如 ```python```）原样保留，交给后续正常处理。
    """
    tokens: list[tuple[str, str]] = []

    def _repl(m) -> str:
        info = m.group("info")
        plugin = get(info)
        if plugin is None:
            return m.group(0)  # 未注册：留给标准代码块处理
        content = m.group("body")
        # 去掉首尾换行（围栏内容天然带一个前导换行与一个尾随换行）
        content = content.strip("\n")
        # 每个插件独立上下文；共享 code_blocks/state，但不污染父级 args。
        # 参数区由框架统一解析：`{key: value}` → ctx.args（dict）；非参数区形态
        # 的裸文本视为语法错误。
        try:
            if ctx.render_depth >= 16:
                raise ValueError('插件渲染嵌套超过 16 层')
            validate_nested_fences(m)
            args, raw = parse_info_rest(m.group("args"))
            child = replace(ctx, args=args, raw_args=raw, render_depth=ctx.render_depth+1,
                            instance_path=ctx.instance_path+(str(m.start()),) if ctx.instance_path else (),
                            instance_plan={}, instance_states={})
            html = render_plugin_body(plugin, content, child)
        except ValueError as exc:
            html = ('<div class="plugin-syntax-error" role="alert" '
                    'style="color:#dc2626;border:1px solid #dc2626;padding:12px;border-radius:6px">'
                    f'<strong>围栏插件语法错误：{escape(info)}</strong>'
                    f'<p>{escape(str(exc))}</p><pre>{escape(m.group(0))}</pre></div>')
        if not html:
            return ""  # 插件渲染为空（无内容）则不占位
        html = wrap_plugin_html(m.group(0), html, container=plugin.container)
        token = f"<!-- MDPLUGIN_{len(tokens)} -->"
        tokens.append((token, html))
        if token_spans is not None:
            token_spans.append((m.start(), m.end()))
        return token

    parts, cursor = [], 0
    for match in iter_plugin_fences(md):
        parts.extend((md[cursor:match.start()], _repl(match)))
        cursor = match.end()
    parts.append(md[cursor:])
    return ''.join(parts), tokens


def restore_plugin_tokens(html: str, tokens: list[tuple[str, str]]) -> str:
    """把 token 还原成插件 HTML（单次 sub，避免平方级）。

    md_lib 可能把行级 HTML 注释包进 ``<p>``，也可能保持块级原状；两种都替换。
    """
    if not tokens:
        return html
    mapping = dict(tokens)

    def _repl(m: re.Match) -> str:
        return mapping.get(m.group(1), m.group(0))

    return re.sub(
        r"(?:\s*<p>\s*)?(<!-- MDPLUGIN_\d+ -->)(?:\s*</p>\s*)?",
        _repl,
        html,
    )


def render_markdown(md: str, ctx: PluginContext, extensions: list[str] | None = None) -> str:
    """端到端：提取插件围栏 → 标准 markdown → 还原插件 HTML。"""
    prose, tokens = extract_plugin_fences(md, replace(ctx, document=ctx.document or md))
    html = markdown_to_html(prose, extensions=extensions or _DEFAULT_EXTENSIONS)
    return restore_plugin_tokens(html, tokens)
