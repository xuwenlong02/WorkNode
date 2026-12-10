"""Hover-only display icons, owned by the window so native editors cannot cover them."""
from PyQt6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QIcon, QPainter
from PyQt6.QtWidgets import QApplication, QGraphicsDropShadowEffect, QHBoxLayout, QToolButton, QWidget

from ui.components.menu_icons import menu_icon


class _IconButton(QToolButton):
    def __init__(self, parent):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.setIconSize(QSize(20, 20))
        self.setFixedSize(34, 34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # A contrasting halo keeps the glyph visible on both light and dark files.
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(6)
        shadow.setOffset(0, 0)
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        painter = QPainter(self)
        # Windows passes clicks through alpha-zero pixels of a layered window.
        # Keep the entire button clickable with a visually transparent hit area.
        painter.fillRect(self.rect(), QColor(0, 0, 0, 1))
        inset = 8 if self.isDown() else 7
        self.icon().paint(painter, self.rect().adjusted(inset, inset, -inset, -inset),
                          mode=QIcon.Mode.Normal)


class DisplayControls(QWidget):
    HIDE_DELAY_MS = 15_000

    def __init__(self, panel):
        super().__init__(panel, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.panel = panel
        self.setObjectName('workProductsDisplayOverlay')
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setStyleSheet('QToolButton { background: transparent; border: none; padding: 0; }')
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)
        self.fill_button = _IconButton(self)
        self.vertical_button = _IconButton(self)
        layout.addWidget(self.fill_button)
        layout.addWidget(self.vertical_button)
        self.fill_button.clicked.connect(panel.display.set_fill)
        self.vertical_button.clicked.connect(panel._toggle_vertical)
        panel.display.changed.connect(self.sync)
        panel.vertical_reader.changed.connect(self.sync)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.hide_timer.setInterval(self.HIDE_DELAY_MS)
        self.hide_timer.timeout.connect(self.hide)
        # Native Office/CEF receives its own mouse events; Qt cursor polling also
        # covers those surfaces without hooks or changes to editor plugins.
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(100)
        self.poll_timer.timeout.connect(self._poll)
        panel.installEventFilter(self)
        self.sync()
        self.adjustSize()
        self.hide()

    def sync(self, *_args):
        fill = self.panel.display.fill
        vertical = self.panel.vertical_reader.active
        for button, checked, icon, title in (
            (self.fill_button, fill, 'restore' if fill else 'expand', '原窗口' if fill else '铺满'),
            (self.vertical_button, vertical, 'vertical_restore' if vertical else 'vertical_expand',
             '退出纵向全屏' if vertical else '纵向全屏'),
        ):
            button.setChecked(checked)
            button.setIcon(menu_icon(icon))
            button.setToolTip(title)
            button.setAccessibleName(title)
            dark_text = self.palette().windowText().color().lightness() < 128
            button.graphicsEffect().setColor(QColor('white' if dark_text else 'black'))

    def _bounds(self):
        target = self.panel._display_target()
        if not target.isVisible():
            return QRect()
        bounds = QRect(target.mapToGlobal(QPoint()), target.size())
        parent = target.parentWidget()
        while parent is not None:
            bounds = bounds.intersected(QRect(parent.mapToGlobal(QPoint()), parent.size()))
            parent = parent.parentWidget()
        screen = QApplication.screenAt(bounds.bottomRight()) or target.screen()
        if screen is not None:
            bounds = bounds.intersected(screen.availableGeometry())
        return bounds

    def hotspot(self):
        bounds = self._bounds()
        if bounds.width() < self.width() + 24 or bounds.height() < self.height() + 24:
            return QRect()
        position = bounds.bottomRight() - QPoint(self.width() + 11, self.height() + 11)
        if self.pos() != position:
            self.move(position)
        return QRect(position, self.size()).adjusted(-12, -12, 12, 12).intersected(bounds)

    def _poll(self):
        window = self.panel.window()
        if (not self.panel.isVisible() or window.isMinimized()
                or not (window.isActiveWindow() or self.isActiveWindow())
                or QApplication.activeModalWidget() or QApplication.activePopupWidget()):
            self.dismiss()
            return
        hotspot = self.hotspot()
        if hotspot.isEmpty():
            self.dismiss()
        elif hotspot.contains(QCursor.pos()):
            self.hide_timer.stop()
            if not self.isVisible():
                self.show()
                self.raise_()
        elif self.isVisible() and not self.hide_timer.isActive():
            self.hide_timer.start()

    def dismiss(self):
        self.hide_timer.stop()
        self.hide()

    def eventFilter(self, watched, event):
        if watched is self.panel:
            # ToParent 变体：面板随祖先隐藏/再现（深嵌套面板收不到直接的 Hide/Show）
            if event.type() in (QEvent.Type.Show, QEvent.Type.ShowToParent):
                self.poll_timer.start()
            elif event.type() in (QEvent.Type.Hide, QEvent.Type.HideToParent):
                self.poll_timer.stop()
                self.dismiss()
        return super().eventFilter(watched, event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if (hasattr(self, 'vertical_button')
                and event.type() in (QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange)):
            self.sync()
