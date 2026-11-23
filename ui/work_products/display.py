"""Temporary dock expansion for the whole work-products panel."""
from contextlib import contextmanager

from PyQt6 import sip
from PyQt6.QtCore import QObject, QEvent, QTimer, Qt, pyqtSignal
from PyQt6.QtWidgets import QDockWidget, QMainWindow, QSplitter, QToolBar


@contextmanager
def dock_visibility_guard(window):
    present = hasattr(window, '_dock_vis_guard')
    previous = getattr(window, '_dock_vis_guard', False)
    if present:
        window._dock_vis_guard = True
    try:
        yield
    finally:
        if present:
            window._dock_vis_guard = previous


class ProductsDisplay(QObject):
    changed = pyqtSignal(bool)

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.fill = True
        self._window = None
        self._state = None
        self._docks = []
        self._splitters = []
        self._revision = 0
        self._restoring = False
        panel.installEventFilter(self)

    @property
    def active(self):
        return self._window is not None

    def set_fill(self, fill):
        self.fill = bool(fill)
        self.panel._layout_cards()
        if self.fill and self.panel.isVisible():
            self.apply()
        else:
            self.restore()
        self.changed.emit(self.fill)

    def apply(self):
        if self.active or not self.fill or not self.panel.isVisible():
            return
        window = self.panel.window()
        if not isinstance(window, QMainWindow):
            return
        owner = self.panel.parentWidget()
        while owner is not None and not isinstance(owner, QDockWidget):
            owner = owner.parentWidget()
        if owner is not None and owner.isFloating():
            return  # A floating work-products window already owns its available area.
        docks = window.findChildren(QDockWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
        self._revision += 1
        self._window, self._state = window, window.saveState()
        self._docks = [(dock, not dock.isHidden()) for dock in docks if dock is not owner]
        self._splitters = [(splitter, splitter.sizes()) for splitter in self.panel.findChildren(QSplitter)]
        with dock_visibility_guard(window):
            for dock, _visible in self._docks:
                dock.hide()

    def restore(self):
        if not self.active or self._restoring:
            return
        self._restoring = True
        self._revision += 1
        revision = self._revision
        window, state = self._window, self._state
        self._window = self._state = None
        if not sip.isdeleted(window):
            # saveState also contains toolbars. Only restore docks here: vertical
            # reading owns the current toolbar visibility and can coexist with fill.
            toolbars = [(bar, not bar.isHidden()) for bar in window.findChildren(
                QToolBar, options=Qt.FindChildOption.FindDirectChildrenOnly)]
            with dock_visibility_guard(window):
                window.restoreState(state)
                for bar, visible in toolbars:
                    bar.setVisible(visible)
                for dock, visible in self._docks:
                    if not sip.isdeleted(dock):
                        dock.setVisible(visible)
        self._docks = []
        splitters, self._splitters = self._splitters, []
        def restore_columns():
            if not self.active and revision == self._revision:
                for splitter, sizes in splitters:
                    if not sip.isdeleted(splitter):
                        splitter.setSizes(sizes)
        restore_columns()
        QTimer.singleShot(0, restore_columns)
        self._restoring = False

    def eventFilter(self, watched, event):
        # Hide/HideToParent：面板被直接隐藏或随祖先（项目 Tab/主视图 Dock）隐藏
        # 都要退出铺满——编辑器面板嵌得深，祖先隐藏只发 HideToParent
        if watched is self.panel and not self._restoring:
            if event.type() in (QEvent.Type.Show, QEvent.Type.ShowToParent):
                QTimer.singleShot(0, self.apply)
            elif event.type() in (QEvent.Type.Hide, QEvent.Type.HideToParent):
                self.panel.restore_file_view()
                self.restore()
        return super().eventFilter(watched, event)
