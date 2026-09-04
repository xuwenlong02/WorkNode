"""Markdown 围栏插件系统 - 核心数据模型与注册表。

本包把 MarkdownPreview 里散落的「非标准扩展语法」（wsl/powershell 可执行代码、
任务列表、@LESSON/@OUTPUT/@INOUT、操作结果等）统一成**标准围栏代码块**形式：

    ```插件名
    内容
    ```

任何标准 markdown 工具（无插件）都会把它当普通代码块优雅降级；只有加载对应
插件时才做特殊渲染。本包**零 Qt / WebEngine 依赖**，可被外部项目（如 Typora
插件）import 复用。

约定：
- info string = 插件名（或别名），一个插件可有多个别名。
- 每个插件一个 ``render(content, ctx) -> html`` 纯函数：只产出一段 HTML 片段，
  不触碰页面/信号/JS 桥——交互（执行按钮→信号、任务状态→信号）由宿主的桥接层
  负责（WorkBuddy 走 QWebChannel 的 _JsBridge）。
- ``PluginContext`` 携带渲染所需上下文（项目根/经验路径、跨 render 共享的
  code_blocks 列表），默认值让本包可独立运行，无需宿主。
"""

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass(frozen=True)
class MarkdownPlugin:
    """一个围栏插件的定义。

    Attributes:
        name: 规范 info string（如 ``wsl`` / ``lesson``）。
        aliases: 额外 info string（如 ``powershell``/``gitbash`` 之于 exec）。
        render: 纯函数 ``(content, ctx) -> html``，产出 HTML 片段。
        css: 该插件需要的额外 CSS（宿主按需拼接进模板），可空。
        js: 该插件需要的额外 JS 函数定义（宿主按需注入），可空。
    """

    name: str
    render: Callable[[str, "PluginContext"], str]
    aliases: tuple[str, ...] = ()
    css: str = ""
    js: str = ""


@dataclass
class PluginContext:
    """渲染上下文（宿主传入；缺省值让插件可独立 py 运行）。

    Attributes:
        project_path: 项目根目录（解析 output/lesson 相对路径）。
        lesson_path: 经验教训目录（lesson 插件加载外部 .md）。
        code_blocks: 跨 render 共享的可执行代码登记表（exec 插件按序 append），
            WorkBuddy 传其 MarkdownPreview._code_blocks 活引用，保证执行按钮
            索引与 _on_execute_clicked 对齐。
        html_escape: 是否对产出做 HTML 转义（约定 true）。
    """

    project_path: str = ""
    lesson_path: str = ""
    code_blocks: Optional[list] = field(default_factory=list)
    # 每次 render_markdown 共享的文档级可变状态（如 lesson 唯一 id 计数器）
    state: dict = field(default_factory=dict)


# ———— 注册表 ————
PLUGINS: dict[str, MarkdownPlugin] = {}


def register(plugin: MarkdownPlugin) -> None:
    """注册一个插件：用其 name + 所有 aliases 作为键。重复注册覆盖旧键。"""
    PLUGINS[plugin.name] = plugin
    for alias in plugin.aliases:
        PLUGINS[alias] = plugin


def get(info: str) -> Optional[MarkdownPlugin]:
    """按 info string 取插件；未注册返回 None。"""
    return PLUGINS.get(info)


def registered_names() -> list[str]:
    """返回所有已注册的 info string（含别名），用于调试/枚举。"""
    return list(PLUGINS.keys())
