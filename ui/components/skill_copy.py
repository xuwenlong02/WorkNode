"""Copy names without changing the skill's enabled state."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from ui.widgets.qt import QApplication, QMenu


def copy_skill_name(name):
    if name:
        QApplication.clipboard().setText(name)


def attach_skill_copy(widget, name):
    widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def menu_at(pos):
        menu = QMenu(widget)
        menu.addAction(tr('复制技能名称'), lambda: copy_skill_name(name))
        menu.exec(widget.mapToGlobal(pos))

    widget.customContextMenuRequested.connect(menu_at)
    shortcut = QShortcut(QKeySequence.StandardKey.Copy, widget)
    shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
    shortcut.activated.connect(lambda: copy_skill_name(name))


def attach_skill_list_copy(widget):
    def name_of(item):
        return item.text() if item and item.flags() & Qt.ItemFlag.ItemIsUserCheckable else ''

    def menu_at(pos):
        name = name_of(widget.itemAt(pos))
        if not name:
            return
        menu = QMenu(widget)
        menu.addAction(tr('复制技能名称'), lambda: copy_skill_name(name))
        menu.exec(widget.viewport().mapToGlobal(pos))

    widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    widget.customContextMenuRequested.connect(menu_at)
    shortcut = QShortcut(QKeySequence.StandardKey.Copy, widget)
    shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
    shortcut.activated.connect(lambda: copy_skill_name(name_of(widget.currentItem())))
