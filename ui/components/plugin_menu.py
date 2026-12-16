"""Shared plugin context actions and insertion menu descriptions."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from ui.widgets.qt import QLabel, QWidgetAction

from ui.widgets.popup_menu_style import LABEL_LEFT


def copy_plugin_content(raw):
    """Shared clipboard action for both the rendered icon and native menu."""
    from ui.widgets.qt import QApplication
    from core.md_plugins.editing import plugin_body
    try:
        content = plugin_body(raw)
    except ValueError:
        return False
    QApplication.clipboard().setText(content)
    return True


def plugin_context_actions(menu, info, *, children=(), row=-1, editable=True, paste_enabled=False, paste_inside=False):
    """Every plugin gets common actions before its own editing/container tools."""
    from core.md_plugins.plugin import get
    from core.md_plugins.templates import template_for

    actions = {}
    actions['copy'] = menu.addAction(tr('复制插件源码'))
    actions['copy'].setData('copy')
    actions['copy_content'] = menu.addAction(tr('复制内容'))
    actions['copy_content'].setData('copy_content')
    if not editable:
        return actions
    for key, label in (('paste_before', '在此插件前粘贴'), ('paste_after', '在此插件后粘贴')):
        actions[key] = menu.addAction(label)
        actions[key].setData(key)
        actions[key].setEnabled(paste_enabled)
        if not paste_enabled:
            actions[key].setToolTip(tr('请复制完整的围栏插件源码；嵌套类型需符合目标容器要求'))
    if get(info) and get(info).container:
        actions['paste_inside'] = menu.addAction(tr('粘贴到插件内部'))
        actions['paste_inside'].setEnabled(paste_inside)
        actions['paste_inside'].setToolTip(tr('将剪贴板中的插件加入当前容器；任务列表会粘贴到所选任务正文中'))
    actions['delete'] = menu.addAction(tr('删除当前插件'))
    actions['delete'].setProperty('menuIconKind', 'delete')
    menu.addSeparator()
    for key, label in (('settings', '插件设置'), ('edit', '修改插件内容')):
        if key == 'edit' and info in ('flowchart', 'flowchart_ai'):
            label = '可视化编辑流程'
        elif key == 'edit' and info == 'loop':
            label = '可视化编排循环'
        actions[key] = menu.addAction(label)
        actions[key].setData(key)
    from core.md_plugins.content_parameters import content_parameter_names
    if 'prompt' in content_parameter_names(info):
        actions['prompt'] = menu.addAction(tr('设置提示词'))
        actions['prompt'].setData('prompt')
        actions['prompt'].setToolTip(tr('编辑当前循环的每项提示词，或当前引用的私有目标'))
    if info in ('flowchart', 'flowchart_ai', 'loop'):
        actions['content'] = menu.addAction(tr('修改插件内容'))
        actions['content'].setData('content')
    actions['settings'].setToolTip(tr('设置插件参数；循环可设置队列元素、容器类型和并发数'))

    plugin = get(info)
    if plugin and plugin.name == 'tasklist':
        menu.addSeparator()
        actions['add_task'] = menu.addAction(tr('新增任务') if row < 0 else tr('在此任务后新增'))
        if row >= 0:
            actions['edit_task'] = menu.addAction(tr('修改此任务'))
            actions['delete_task'] = menu.addAction(tr('删除此任务（含正文）'))
    actions['children'] = {}
    if children:
        menu.addSeparator()
        submenu = menu.addMenu(tr('🧩 添加插件'))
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
    label.setContentsMargins(LABEL_LEFT, 0, 16, 6)
    note = QWidgetAction(menu)
    note.setText(description)
    note.setProperty('pluginMenuDescription', True)
    note.setDefaultWidget(label)
    # Keyboard navigation and clicks only select the actual plugin action.
    note.setEnabled(False)
    menu.addAction(note)
    return action
