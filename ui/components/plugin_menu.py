"""Shared plugin context actions and insertion menu descriptions."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QLabel, QStyle, QWidgetAction


def plugin_context_actions(menu, info, *, children=(), row=-1):
    """Every plugin gets common actions before its own editing/container tools."""
    from core.md_plugins.plugin import get
    from core.md_plugins.templates import template_for

    actions = {}
    for key, label in (('copy', '复制插件源码'), ('delete', '删除当前插件')):
        actions[key] = menu.addAction(label)
        actions[key].setData(key)
    actions['delete'].setIcon(menu.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
    menu.addSeparator()
    for key, label in (('settings', '插件设置'), ('edit', '修改插件内容')):
        actions[key] = menu.addAction(label)
        actions[key].setData(key)

    plugin = get(info)
    if plugin and plugin.name == 'tasklist':
        menu.addSeparator()
        actions['add_task'] = menu.addAction('新增任务' if row < 0 else '在此任务后新增')
        if row >= 0:
            actions['edit_task'] = menu.addAction('修改此任务')
            actions['delete_task'] = menu.addAction('删除此任务（含正文）')
    actions['children'] = {}
    if children:
        menu.addSeparator()
        submenu = menu.addMenu('🧩 添加插件')
        submenu.setToolTipsVisible(True)
        actions['children'] = {add_plugin_menu_item(submenu, template_for(name)): name for name in children}
    return actions


def add_plugin_menu_item(menu, template):
    action = QAction(template.name, menu)
    action.setData(template.name)
    action.setToolTip(f"{template.summary}\n\n{template.usage}" if template.usage else template.summary)
    action.setStatusTip(template.summary)
    menu.addAction(action)

    description = getattr(template, 'menu_description', '') or template.summary
    label = QLabel(description, menu)
    label.setObjectName('mutedText')
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setContentsMargins(24, 0, 24, 6)
    note = QWidgetAction(menu)
    note.setText(description)
    note.setProperty('pluginMenuDescription', True)
    note.setDefaultWidget(label)
    # Keyboard navigation and clicks only select the actual plugin action.
    note.setEnabled(False)
    menu.addAction(note)
    return action
