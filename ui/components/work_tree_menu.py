"""任务树右键菜单 — 动作清单 + 菜单构建（零业务逻辑）。

菜单**只做即时动作、保持简易**（用户明确的原则）：插件收进**子菜单**只列名称，
技能列表是多选对话框（一次勾选/取消多个）；完整内容（插件模板全文）在
「设置」页里看，不占菜单。

``CONTEXT_ACTIONS`` 固定顺序与中文标签，``build_menu(parent, handlers, submenus)``
按清单建 ``QMenu``：有子菜单构建器的项挂 ``setMenu``，其余接到对应 handler。
具体做什么在 ``ui/start_work.py``（那里才有项目/AI 配置/编辑器）。

菜单不硬编码任何颜色——跟随全局主题 QSS（见 CLAUDE.md Key Design #11）。
"""

from __future__ import annotations

from typing import Callable

from PyQt6.QtGui import QAction
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMenu, QStyle

from core.md_plugins.templates import TEMPLATES


# (动作键, 菜单标签)。顺序即菜单从上到下的顺序。
CONTEXT_ACTIONS: list[tuple[str, str]] = [
    ("add_task", "添加任务"),
    ("insert_task", "插入任务"),
    ("delete_task", "删除任务"),
    ("create_subproject", "创建子项目"),
    ("add_plugin", "🧩 添加插件"),
    ("predefined_tasks", "预定义工作流"),
    ("view_task", "👁 查看任务"),
    ("skill_list", "📋 技能列表"),
    ("add_dir", "📁 添加附加目录"),
    ("usage", "💰 token消费"),
]

# 动作键 → 悬停说明（讲清楚「点了会发生什么」）
CONTEXT_HINTS: dict[str, str] = {
    "add_task": "在当前标题的子级末尾添加任务（最多三级标题）",
    "predefined_tasks": "引用本项目 AI 配置中的共享工作流",
    "insert_task": "在当前任务标题前插入同级任务",
    "delete_task": "删除当前任务及全部正文、插件和下级任务",
    "create_subproject": "选择基准目录，创建两个一级任务：1. 了解项目、2. 开始工作；仅复制当前任务正文（含下级内容，不含当前任务标题），项目根节点复制整份计划",
    "add_plugin": "展开插件清单，点名称弹出引导式填写对话框；顶部「❓ 插件使用帮助」看每个插件的写法与参数",
    "view_task": "只看当前这一步骤发给 AI 的内容（正文 / 任务列表 / 流水线）",
    "skill_list": "打开多选对话框：勾选 = 本次运行是否注入（可一次勾/取消多个，临时不落盘）",
    "add_dir": "选择目录并加入本项目「附加目录」，立即保存",
    "usage": "查看本项目累计 token 消费（跨运行）+ 每次运行明细",
}


def build_menu(
    parent,
    handlers: dict[str, Callable[[], None]],
    submenus: dict[str, Callable[[QMenu], None]] | None = None,
) -> QMenu:
    """按 ``CONTEXT_ACTIONS`` 建右键菜单。

    Args:
        parent: 菜单父对象（一般传触发右键的控件）。
        handlers: ``{动作键: 无参回调}``；缺某键时该项**置灰禁用**（而不是消失），
            这样菜单结构恒定、也便于验证脚本断言。
        submenus: ``{动作键: 填充函数}``，函数收到一个空的 ``QMenu`` 自行往里加项。
            命中的项改为**子菜单**（此时不看 handlers，也不会因缺 handler 被置灰）。

    Returns:
        建好并已连接信号的 QMenu（调用方负责 ``exec``）。
    """
    submenus = submenus or {}
    menu = QMenu(parent)
    # QMenu 默认不显示 action 的 tooltip（Qt 自有开关，默认 False）——不打开
    # 它，CONTEXT_HINTS / 插件说明全部不可见。空 tooltip 的项不弹（Qt 判空）。
    menu.setToolTipsVisible(True)
    for key, label in CONTEXT_ACTIONS:
        action = QAction(label, menu)
        if key == 'create_subproject':
            action.setIcon(menu.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        hint = CONTEXT_HINTS.get(key, "")
        if hint:
            action.setToolTip(hint)
            action.setStatusTip(hint)
        filler = submenus.get(key)
        if filler is not None:
            sub = QMenu(label, menu)
            filler(sub)
            action.setMenu(sub)
        else:
            handler = handlers.get(key)
            if handler is None:
                action.setEnabled(False)
            else:
                action.triggered.connect(handler)
        action.setData(key)
        menu.addAction(action)
    return menu


def add_subproject_menu(menu, projects, on_open, on_link=None):
    """Show linked directories as individual actions; keep project creation separate."""
    if not projects and on_link is None:
        return
    label = f'子项目（{len(projects)}）' if projects else '子项目'
    sub = QMenu(label, menu)
    sub.setToolTipsVisible(True)
    screen = menu.screen()
    text_width = max(160, min(760, screen.availableGeometry().width() - 140)) if screen else 760
    metrics = sub.fontMetrics()
    icon = menu.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon)
    sub.setIcon(icon)
    for project in projects:
        directory = project['directory']
        title = f'{project["name"]} · {directory}'
        if not project['available']:
            title += '（' + project['reason'] + '）'
        action = sub.addAction(icon, metrics.elidedText(title, Qt.TextElideMode.ElideMiddle, text_width))
        action.setData(directory)
        action.setToolTip('打开已有子项目：' + directory)
        action.setEnabled(project['available'])
        action.triggered.connect(lambda checked=False, path=directory: on_open(path))
    if on_link is not None:
        if projects:
            sub.addSeparator()
        action = sub.addAction(icon, '关联已有子项目…')
        action.setToolTip('选择此前创建的子项目目录并关联到当前任务；不复制或覆盖任务内容')
        action.triggered.connect(lambda checked=False: on_link())
    sub.menuAction().setData('subprojects')
    # Account for global menu padding so Qt does not clip the path at the right edge.
    sub.setMinimumWidth(max(metrics.horizontalAdvance(action.text()) for action in sub.actions()) + 96)
    actions = menu.actions()
    index = next((i for i, action in enumerate(actions) if action.data() == 'create_subproject'), len(actions) - 1)
    menu.insertMenu(actions[index + 1] if index + 1 < len(actions) else None, sub)
    return sub


def build_plugin_submenu(
    menu: QMenu,
    on_pick: Callable[[str], None],
    on_help: Callable[[], None] | None = None,
) -> QMenu:
    """填充「添加插件」子菜单：**只列插件名称**，点了直接插入（模板细节走 tooltip）。

    顶部一条「❓ 插件使用帮助…」打开用法帮助对话框（与「帮助」菜单同一份），
    入口位对齐技能多选对话框（SkillsPickerDialog）的「⚙️ 在 AI 配置中编辑…」。
    悬停各插件名可见「一句话说明 + 用法」（QMenu 默认不显示 tooltip，须显式打开）。

    Args:
        menu: 要填充的子菜单。
        on_pick: ``on_pick(模板规范名)``；由宿主按名取模板并插到编辑器光标处。
        on_help: ``on_help()`` 打开插件使用帮助；None 时该项置灰（结构恒定）。
    """
    menu.setToolTipsVisible(True)
    help_action = QAction("❓ 插件使用帮助…", menu)
    help_action.setToolTip("每个插件的写法、参数与兼容旧形式")
    help_action.setStatusTip(help_action.toolTip())
    if on_help is None:
        help_action.setEnabled(False)
    else:
        # 零参语义同下：triggered 会带 checked，默认参数吃掉它
        help_action.triggered.connect(lambda _checked=False: on_help())
    help_action.setData("plugin_help")
    menu.addAction(help_action)
    menu.addSeparator()
    for tpl in TEMPLATES:
        action = QAction(tpl.name, menu)
        action.setToolTip(f"{tpl.summary}\n\n{tpl.usage}" if tpl.usage else tpl.summary)
        action.setStatusTip(tpl.summary)
        # 零参语义：triggered 会带 checked，名前加默认参数把它吃掉（否则键值错乱）
        action.triggered.connect(lambda _checked=False, name=tpl.name: on_pick(name))
        action.setData(tpl.name)
        menu.addAction(action)
    return menu
