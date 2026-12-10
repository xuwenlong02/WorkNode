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
  负责（WorkNode 走 QWebChannel 的 _JsBridge）。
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
    # Optional pure execution-plan compiler. Containers
    # dispatch through these capabilities, never through plugin-name switches.
    compile: Optional[Callable] = None
    # Discovery can descend into any registered container without name switches.
    container: bool = False
    # Content-bearing plugins can nest code fences without compiling children.
    nested_fences: bool = False


@dataclass
class PluginContext:
    """渲染上下文（宿主传入；缺省值让插件可独立 py 运行）。

    Attributes:
        project_path: 项目根目录（解析 output/lesson 相对路径）。
        lesson_path: 经验教训目录（lesson 插件加载外部 .md）。
        code_blocks: 跨 render 共享的可执行代码登记表（exec 插件按序 append），
            WorkNode 传其 MarkdownPreview._code_blocks 活引用，保证执行按钮
            索引与 _on_execute_clicked 对齐。
        state: 每次 render_markdown 共享的文档级计数与状态。
        args: 围栏 info string 的**参数区**（``{key: value}``）经框架解析成的 dict：
            ```` ```flow_status { name: "X", task: "T" } ```` → ``{"name": "X", "task": "T"}``。
            每个围栏使用独立的子上下文；嵌套渲染不会覆盖父级参数。
            解析见 ``params.parse_params``（唯一事实源）。
        raw_args: 保留的内部上下文字段；新语法解析始终置为空串。
        document: **整篇 markdown 原文**（**非 transient**：一次 ``render_markdown``
            从头到尾是同一个值，嵌套渲染传的也是同一个 ctx 对象，故始终可读）。
            调用处插件（``flow_status``）要按名回查定义围栏——`@FLOW` 调用点只写了
            流水线名，图与节点得去定义处取。
    """

    project_path: str = ""
    lesson_path: str = ""
    code_blocks: Optional[list] = field(default_factory=list)
    # 每次 render_markdown 共享的文档级计数与状态
    state: dict = field(default_factory=dict)
    # 围栏 info string 参数区解析结果（见类文档的 transient 约定）
    args: dict = field(default_factory=dict)
    # 内部保留字段（不再解析旧裸参数）
    raw_args: str = ""
    # 整篇 markdown 原文（非 transient；供调用处插件回查定义）
    document: str = ""
    instance_path: tuple[str, ...] = ()
    variables: dict = field(default_factory=dict)
    instance_states: dict = field(default_factory=dict)
    reference_stack: tuple[str, ...] = ()
    instance_plan: dict = field(default_factory=dict)
    render_depth: int = 0
    # 实例（循环的某一项等）里改节点 / 任务状态的去处：非空时实例内的状态下拉框可用并带上
    # ``data-instance-edit=<该值>``，宿主的页面脚本据此把修改交给实例的归属者（如循环块），
    # 而不是去改共享定义；空 = 只读（实例状态由执行器维护）。
    instance_edit: str = ""
    # Innermost lesson owns its tagged command shortcuts; nested lessons stay separate.
    lesson_owner: str = ""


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
