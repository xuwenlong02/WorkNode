"""Markdown 围栏插件系统。

把 WorkNode 自定义的 markdown 扩展语法统一成**标准围栏代码块**形式，并提供
纯 Python（无 Qt/WebEngine）的插件注册表，可在外部项目复用。

    from core.md_plugins import render_markdown, PluginContext

    ctx = PluginContext(project_path=".", lesson_path="./lessons")
    html = render_markdown(md_text, ctx)   # ```wsl```/```tasklist```/```lesson``` 等被解析

在 MarkdownPreview 里，插件围栏在进入 `_markdown_to_html` 的首步被提取，
渲染成 HTML 后合并进页面；执行按钮/任务状态等交互由预览的 QWebChannel 桥接层负责。
"""

from .plugin import (
    PLUGINS,
    MarkdownPlugin,
    PluginContext,
    get,
    register,
    registered_names,
)
from .params import (
    format_params,
    format_fence_info,
    parse_info_rest,
    parse_params,
)
from .builtins import BUILTIN_PLUGINS, register_builtins
from .process import (
    extract_plugin_fences,
    render_markdown,
    restore_plugin_tokens,
)

# import 即注册内置（幂等）
register_builtins()

__all__ = [
    "PLUGINS",
    "MarkdownPlugin",
    "PluginContext",
    "register",
    "get",
    "registered_names",
    "format_params",
    "format_fence_info",
    "parse_info_rest",
    "parse_params",
    "BUILTIN_PLUGINS",
    "register_builtins",
    "extract_plugin_fences",
    "restore_plugin_tokens",
    "render_markdown",
]
