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

import markdown as md_lib

from .plugin import PluginContext, get

# 匹配围栏：```info \n content ```。info 只允许 [A-Za-z0-9_]，匹配注册插件才处理。
# 支持变长反引号（外层 >=3，闭合与开口同长），让「外层围栏内嵌套另一个围栏」能正确
# 切分：外层用更多反引号（如 `` ````` ``），内层用更少（ ```
# ），外层 body 完整包含内层，不提前截断。闭合候选后跟反引号时（(?!\x60)）跳过，
# 避免把更长反引号串的前几字符误判成闭合（如 5 反引号被拆成 4+1）。
# 非贪婪（[\s\S]*?），但遇到嵌套内层围栏（数量少于外层）时仍完整归属外层 body。
_PLUGIN_FENCE_RE = re.compile(
    r"(?P<mark>`{3,})(?P<info>[A-Za-z0-9_]+)[ \t]*\n(?P<body>[\s\S]*?)(?P=mark)(?!\x60)"
)

_DEFAULT_EXTENSIONS = ["extra", "tables", "fenced_code", "toc", "sane_lists"]


def extract_plugin_fences(md: str, ctx: PluginContext) -> tuple[str, list[tuple[str, str]]]:
    """把已注册的插件围栏提取成 token。

    Args:
        md: 原始 markdown。
        ctx: 渲染上下文（传给插件 render）。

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
        html = plugin.render(content, ctx)
        if not html:
            return ""  # 插件渲染为空（无内容）则不占位
        token = f"<!-- MDPLUGIN_{len(tokens)} -->"
        tokens.append((token, html))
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
    prose, tokens = extract_plugin_fences(md, ctx)
    html = md_lib.markdown(prose, extensions=extensions or _DEFAULT_EXTENSIONS)
    return restore_plugin_tokens(html, tokens)
