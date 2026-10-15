"""围栏插件的提取 / 恢复 / 端到端渲染。

工作流程（与 MarkdownPreview._markdown_to_html 一致的三段式，但只针对围栏插件）：

    prose, tokens = extract_plugin_fences(md, ctx)   # 把插件围栏替换成 HTML 注释 token
    html = md_lib.markdown(prose, ...)               # 剩余标准 markdown 照常渲染
    html = restore_plugin_tokens(html, tokens)       # token 替换回插件 HTML

性能约束（勿回退）：extract / restore 均**单次正则扫描**，不逐项 .replace()——
大文档（实测 ai_out.md 可达 1.7MB）+ 大量插件围栏时逐项替换是 O(K·N) 平方级，
会把 UI 线程冻结几十秒（对齐 _restore_code_blocks 的已修复问题）。

兼容性：token 用唯一前缀 ``MDPLUGIN_N`` 的 HTML 注释；在 _restore_code_blocks 之后
才恢复，普通代码块里字面写的 ``MDPLUGIN_N`` 不会被误替换。
"""

import re
import base64
from dataclasses import replace
from html import escape

import markdown as md_lib

from .params import parse_info_rest
from .plugin import PluginContext, get

# 匹配围栏：```info [参数区或裸参数] \n content ```。info 只允许 [A-Za-z0-9_]，匹配注册
# 插件才处理；info 之后、换行之前的剩余部分由 params.parse_info_rest 统一切分：
# `{key: value}` 参数区 → ctx.args（dict），裸参数会报错。
# 支持变长反引号（外层 >=3，闭合与开口同长），让「外层围栏内嵌套另一个围栏」能正确
# 切分：外层用更多反引号（如 `` ````` ``），内层用更少（ ```
# ），外层 body 完整包含内层，不提前截断。
# **开行与闭行都锚定行首（MULTILINE `^[ \t]*`），闭行必须是「裸的、等长的、整行只有
# 反引号」（`(?![^\r\n])` = 行尾即止）**——与 _FenceState / task_list 扫描器同一条规则。
# 此前闭行不锚定行首，正文里**行中出现** ``` （如 `cd x // 见```备注` 的注释）会被
# 当成闭合、把围栏从中间截断（用户报过「// 也导致被截断」）；开行同理，行中的
# `` ```word `` 不再被误当插件开行。闭合候选后跟反引号/其他字符时同样拒绝——更长
# 反引号串（5 个）不会被拆成 4+1 误判闭合。
# 非贪婪（[\s\S]*?），但遇到嵌套内层围栏（数量少于外层）时仍完整归属外层 body。
# args **排除换行**：参数永远不可能吞掉嵌套围栏的边界。`\r?\n` 让 CRLF 文档
# 也能提取（旧写法 `[ \t]*\n` 匹配不了 `\r\n`）。
_PLUGIN_FENCE_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})(?P<info>[A-Za-z0-9_-]+)(?P<args>[^\r\n]*)\r?\n"
    r"(?P<body>[\s\S]*?)"
    r"^[ \t]*(?P=mark)[ \t]*(?![^\r\n])",
    re.MULTILINE,
)

_DEFAULT_EXTENSIONS = ["extra", "tables", "fenced_code", "toc", "sane_lists"]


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

    def _repl(m: re.Match) -> str:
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
            args, raw = parse_info_rest(m.group("args"))
            child = replace(ctx, args=args, raw_args=raw, render_depth=ctx.render_depth+1,
                            instance_path=ctx.instance_path+(str(m.start()),) if ctx.instance_path else ())
            html = plugin.render(content, child)
        except ValueError as exc:
            html = ('<div class="plugin-syntax-error" role="alert" '
                    'style="color:#dc2626;border:1px solid #dc2626;padding:12px;border-radius:6px">'
                    f'<strong>围栏插件语法错误：{escape(info)}</strong>'
                    f'<p>{escape(str(exc))}</p><pre>{escape(m.group(0))}</pre></div>')
        if not html:
            return ""  # 插件渲染为空（无内容）则不占位
        source = base64.b64encode(m.group(0).encode('utf-8')).decode('ascii')
        container = 'true' if plugin.container else 'false'
        html = f'<div data-wb-plugin-source="{source}" data-wb-plugin-container="{container}">{html}</div>'
        token = f"<!-- MDPLUGIN_{len(tokens)} -->"
        tokens.append((token, html))
        if token_spans is not None:
            token_spans.append((m.start(), m.end()))
        return token

    prose = _PLUGIN_FENCE_RE.sub(_repl, md)
    return prose, tokens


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
    html = md_lib.markdown(prose, extensions=extensions or _DEFAULT_EXTENSIONS)
    return restore_plugin_tokens(html, tokens)
