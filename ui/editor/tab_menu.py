"""Context menus target tab widgets, independently of current selection or order."""
import weakref

from PyQt6.QtCore import QObject, Qt


class EditorTabMenu(QObject):
    def __init__(self, panel):
        super().__init__(panel)
        self._panel = weakref.ref(panel)
        self.bar = panel.tab_widget.tabBar()
        self.bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.bar.customContextMenuRequested.connect(self.show_menu)

    @property
    def panel(self):
        return self._panel()

    def show_menu(self, position):
        menu = self.build_menu(self.bar.tabAt(position))
        if menu is not None:
            try:
                menu.exec(self.bar.mapToGlobal(position))
            finally:
                menu.deleteLater()

    def build_menu(self, index):
        panel, tabs = self.panel, self.panel.tab_widget
        widget = tabs.widget(index)
        if widget is None:
            return None
        menu = panel._build_tab_context_menu(widget)

        menu.addSeparator()
        for title, side, enabled in (
            ("关闭当前标签", "current", True),
            ("关闭左侧标签", "left", index > 0),
            ("关闭右侧标签", "right", index < tabs.count() - 1),
            ("关闭所有打开标签", "all", True),
        ):
            action = menu.addAction(title)
            action.setEnabled(enabled)
            action.triggered.connect(
                lambda checked=False, side=side: self.close(widget, side))
        return menu

    def close(self, widget, side):
        tabs = self.panel.tab_widget
        index = self.panel._tab_index_of(widget)
        if index < 0:
            return
        indices = {
            "current": range(index, index + 1),
            "left": range(index),
            "right": range(index + 1, tabs.count()),
            "all": range(tabs.count()),
        }[side]
        self.panel._close_tabs([tabs.widget(i) for i in indices])
