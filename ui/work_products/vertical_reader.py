"""Temporarily reclaim vertical chrome without moving viewers or changing column widths."""
from PyQt6 import sip
from PyQt6.QtCore import QObject,QEvent,Qt,QTimer,pyqtSignal
from PyQt6.QtGui import QKeySequence,QShortcut
from PyQt6.QtWidgets import QMainWindow,QToolBar


class VerticalReader(QObject):
    changed = pyqtSignal(bool)

    def __init__(self,panel):
        super().__init__(panel)
        self.panel = panel
        self.owner = self.target = None
        self._widgets = []
        self._layouts = []
        self._splitters = []
        self._restoring = False
        self._revision = 0
        self.escape = None

    @property
    def active(self):
        return self.owner is not None

    def enter(self,owner,target,*,hide=(),layouts=(),splitters=()):
        if self.active:
            self.restore()
        self.owner,self.target = owner,target
        self._revision += 1
        revision = self._revision
        window = self.panel.window()
        widgets = list(hide)
        if isinstance(window,QMainWindow):
            widgets += [window.menuBar(),window.statusBar()]
            widgets += [bar for bar in window.findChildren(QToolBar,options=Qt.FindChildOption.FindDirectChildrenOnly)
                        if window.toolBarArea(bar) in (Qt.ToolBarArea.TopToolBarArea,Qt.ToolBarArea.BottomToolBarArea)]
        self._widgets = [(widget,not widget.isHidden()) for widget in dict.fromkeys(widgets)]
        self._layouts = [(layout,layout.contentsMargins()) for layout in dict.fromkeys(layouts)]
        self._splitters = [(splitter,splitter.sizes()) for splitter in splitters]
        for widget,_ in self._widgets:
            widget.hide()
        for layout,margins in self._layouts:
            layout.setContentsMargins(margins.left(),0,margins.right(),0)
        owner.installEventFilter(self)
        self.escape = QShortcut(QKeySequence(Qt.Key.Key_Escape),window)
        self.escape.activated.connect(self.restore)
        def settled():
            if self.active and self._revision==revision:
                self._preserve_columns()
        QTimer.singleShot(0,settled)
        self.changed.emit(True)

    def _preserve_columns(self):
        for splitter,sizes in self._splitters:
            if not sip.isdeleted(splitter):
                splitter.setSizes(sizes)

    def eventFilter(self,watched,event):
        if not self._restoring and self.active:
            # HideToParent：owner 随祖先（项目 Tab/主视图 Dock）隐藏也退出纵向全屏
            if watched is self.owner and event.type() in (QEvent.Type.Hide,QEvent.Type.HideToParent):
                # Restoring the horizontal dock layout briefly hides its children.
                # Leave vertical mode only if this page remains hidden afterwards.
                QTimer.singleShot(0, self._restore_if_hidden)
        return super().eventFilter(watched,event)

    def _restore_if_hidden(self):
        if self.active and (sip.isdeleted(self.owner) or not self.owner.isVisible()):
            self.restore()

    def restore(self):
        if not self.active or self._restoring:
            return
        self._restoring = True
        self._revision += 1
        if not sip.isdeleted(self.owner):
            self.owner.removeEventFilter(self)
        if self.escape is not None:
            self.escape.setEnabled(False)
            self.escape.deleteLater()
            self.escape = None
        for layout,margins in self._layouts:
            if not sip.isdeleted(layout):
                layout.setContentsMargins(margins)
        for widget,visible in self._widgets:
            if not sip.isdeleted(widget):
                widget.setVisible(visible)
        self._preserve_columns()
        self.owner = self.target = None
        self._widgets,self._layouts,self._splitters = [],[],[]
        self._restoring = False
        self.changed.emit(False)
