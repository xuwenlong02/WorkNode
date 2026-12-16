"""Source-bound insertion menus for prose, gaps and empty preview documents."""
from ui.i18n import tr
import json

from PyQt6.QtGui import QCursor
from ui.widgets.qt import QApplication, QMenu, QMessageBox

from core.md_plugins.clipboard import insert_plugins
from core.md_plugins.templates import TEMPLATES
from .plugin_menu import add_plugin_menu_item


def show_insertion_menu(preview, idx, entry, scroll, commit):
    entry = dict(entry)
    token = preview._last_render_token
    try:
        anchor = json.loads(scroll)
    except (ValueError, TypeError):
        anchor = {}
    point = anchor.get('insertion') if isinstance(anchor, dict) else None
    source = '' if entry['kind'] == 'prose-gap' else entry['raw']
    if point is not None:
        if not isinstance(point, dict) or not all(isinstance(point.get(k), str) for k in ('before', 'after')):
            return
        source, offset = point['before'] + point['after'], len(point['before'])
    else:
        offset = len(source)  # Compatibility with older document-menu events.

    menu = QMenu(preview)
    submenu = menu.addMenu(tr('🧩 添加插件'))
    submenu.setToolTipsVisible(True)
    actions = {add_plugin_menu_item(submenu, template): template.name for template in TEMPLATES}
    diagram = menu.addAction(tr('插入图表 / 示意图…'))
    paste = menu.addAction(tr('粘贴插件'))
    try:
        pasted = insert_plugins(source, QApplication.clipboard().text(), offset)
    except ValueError:
        pasted = None
    paste.setEnabled(pasted is not None)
    if point and point.get('editing') and getattr(preview, 'web', None):
        # Keep the usual editing tools beside the plugin actions in live prose.
        from PyQt6.QtWebEngineCore import QWebEnginePage
        menu.addSeparator()
        for name in ('Undo', 'Redo', 'Cut', 'Copy', 'Paste', 'SelectAll'):
            menu.addAction(preview.web.page().action(getattr(QWebEnginePage.WebAction, name)))
    chosen = menu.exec(QCursor.pos())
    if chosen is paste and pasted is not None:
        updated = pasted
    elif chosen is diagram:
        from core.markdown.insertion import insert_markdown_block
        from .diagram_examples_dialog import DiagramExamplesDialog
        dialog = DiagramExamplesDialog(preview,can_insert=True)
        if not dialog.exec() or not dialog.selected_markdown:
            dialog.deleteLater()
            return
        updated = insert_markdown_block(source,dialog.selected_markdown,offset)
        dialog.deleteLater()
    elif chosen in actions:
        from .plugin_dialogs import create_plugin_insert_dialog
        dialog = create_plugin_insert_dialog(preview, plugin_name=actions[chosen])
        if not dialog.exec():
            return
        child, _ = dialog.result_fence()
        if not child:
            return
        updated = insert_plugins(source, child, offset)
    else:
        return
    if preview._last_render_token != token or preview.editable_source(int(idx)) != entry:
        QMessageBox.information(preview, tr('内容已变化'), tr('请在当前位置重新打开右键菜单。'))
        return
    try:
        commit(updated)
    except ValueError as exc:
        QMessageBox.information(preview, tr('无法插入插件'), str(exc))
