"""Temporarily reclaim vertical chrome without moving viewers or changing column widths."""
from PyQt6 import sip
from PyQt6.QtCore import QObject,QEvent,QPoint,QRect,Qt,QTimer
from PyQt6.QtGui import QKeySequence,QShortcut
from PyQt6.QtWidgets import QMainWindow,QPushButton,QToolBar


class VerticalReader(QObject):
    def __init__(self,panel):
        super().__init__(panel)
        self.panel = panel
        self.owner = self.target = None
        self._widgets = []
        self._layouts = []
        self._splitters = []
        self._restoring = False
        self._revision = 0
        self.restore_button = None
        self.escape = None
        self._window = None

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
        self._window = window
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
        self.restore_button = QPushButton('还原 · Esc',target)
        self.restore_button.setObjectName('verticalReaderRestore')
        self.restore_button.setToolTip('退出纵向全屏，恢复原来的布局')
        self.restore_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.restore_button.clicked.connect(self.restore)
        self.restore_button.adjustSize()
        self.restore_button.show()
        target.installEventFilter(self)
        owner.installEventFilter(self)
        window.installEventFilter(self)
        self.escape = QShortcut(QKeySequence(Qt.Key.Key_Escape),window)
        self.escape.activated.connect(self.restore)
        self._position_restore()
        def settled():
            if self.active and self._revision==revision:
                self._preserve_columns()
                self._position_restore()
        QTimer.singleShot(0,settled)

    def _preserve_columns(self):
        for splitter,sizes in self._splitters:
            if not sip.isdeleted(splitter):
                splitter.setSizes(sizes)

    def _position_restore(self):
        if (self.restore_button is not None and self.target is not None
                and not sip.isdeleted(self.target) and not sip.isdeleted(self.restore_button)):
            visible = QRect(self.target.rect())
            parent = self.target.parentWidget()
            while parent is not None:
                visible = visible.intersected(QRect(parent.mapTo(self.target,QPoint()),parent.size()))
                parent = parent.parentWidget()
            self.restore_button.move(max(visible.left()+4,visible.right()-self.restore_button.width()-10),visible.top()+8)
            self.restore_button.raise_()

    def eventFilter(self,watched,event):
        if not self._restoring and self.active:
            if watched is self.owner and event.type()==QEvent.Type.Hide:
                self.restore()
            elif watched in (self.target,self._window) and event.type()==QEvent.Type.Resize:
                self._position_restore()
                QTimer.singleShot(0,self._position_restore)
        return super().eventFilter(watched,event)

    def restore(self):
        if not self.active or self._restoring:
            return
        self._restoring = True
        self._revision += 1
        if not sip.isdeleted(self.owner):
            self.owner.removeEventFilter(self)
        if not sip.isdeleted(self.target):
            self.target.removeEventFilter(self)
        if self._window is not None and not sip.isdeleted(self._window):
            self._window.removeEventFilter(self)
        if self.escape is not None:
            self.escape.setEnabled(False)
            self.escape.deleteLater()
            self.escape = None
        if self.restore_button is not None:
            self.restore_button.hide()
            self.restore_button.deleteLater()
            self.restore_button = None
        for layout,margins in self._layouts:
            if not sip.isdeleted(layout):
                layout.setContentsMargins(margins)
        for widget,visible in self._widgets:
            if not sip.isdeleted(widget):
                widget.setVisible(visible)
        self._preserve_columns()
        self.owner = self.target = None
        self._window = None
        self._widgets,self._layouts,self._splitters = [],[],[]
        self._restoring = False
