"""Non-modal desktop shell around the same device panel used inside WorkNode."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
from ui.widgets.qt import QMainWindow, QPushButton

from ui.components.device_mirror_panel import DeviceMirrorPanel
from ui.settings_store import app_settings
from ui.window_placement import restore_window_geometry, save_window_geometry


class MirrorWindow(QMainWindow):
    def __init__(self, project='', *, panel_factory=DeviceMirrorPanel, settings=None):
        super().__init__()
        self.setWindowTitle(tr('WorkNode Mirror · 设备投屏'))
        self.resize(590, 820)
        self._closing = False
        self.settings = settings if settings is not None else app_settings('MirrorWindow')
        self.panel = panel_factory(self)
        self.setCentralWidget(self.panel)
        self.panel.set_workspace(project)
        bar = self.addToolBar('窗口')
        self.bar = bar
        bar.setMovable(False)
        # 工具栏放同步副本：面板的启动投屏按钮永远留在「更多操作」侧栏里
        # （此前把面板按钮抢进工具栏，侧栏网格留了个空白洞，2026-11-21 用户报）
        bar_mirror = QPushButton(self.panel.mirror_button.text())
        bar_mirror.clicked.connect(self.panel.toggle_mirror)
        bar_mirror.setEnabled(self.panel.mirror_button.isEnabled())
        self.panel.mirror_button_extra = bar_mirror
        bar.addWidget(bar_mirror)
        connect = bar.addAction(tr('连接 / 配对'))
        connect.triggered.connect(lambda: self.panel.connect_device())
        self.more = QAction(tr('更多操作'), self, checkable=True)
        self.more.setToolTip(tr('展开截屏、录屏、设备详情和终端面板'))
        self.more.toggled.connect(self._more)
        bar.addAction(self.more)
        self.panel.controls_panel.hide()
        self.pin = QAction(tr('窗口置顶'), self, checkable=True)
        self.pin.setToolTip(tr('保持投屏窗口在其他窗口上方；默认不置顶，投屏不遮挡/不阻塞主窗口操作'))
        self.pin.toggled.connect(self._pin)
        bar.addAction(self.pin)
        # 默认不置顶（2026-11-21 用户拍板「不要遮挡当前界面」）；持久化换新键
        # pin_on_top——旧键 pinned 每次关闭都被写入默认 true，沿用会让存量用户
        # 永远困在置顶态，新键让所有人回到「不置顶」默认。
        pinned = self.settings.value('pin_on_top', False)
        self.pin.setChecked(pinned is True or str(pinned).lower() == 'true')
        self._maximized = restore_window_geometry(self, self.settings)

    def _more(self, visible):
        self.panel.controls_panel.setVisible(visible)
        if visible:
            self.resize(max(980, self.width()), self.height())
        elif not self.isMaximized():
            self.resize(590, self.height())

    def _pin(self, enabled):
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        if visible:
            self.show()

    def activate(self, project=''):
        if self._closing:
            return
        # An already running mirror/terminal retains its original owner and paths.
        if project and not self.panel.service.leases():
            self.panel.set_workspace(project)
        if self.isMinimized():
            self.showNormal()
        elif self._maximized and not self.isVisible():
            self.showMaximized()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self._closing = True
        self.bar.setEnabled(False)
        if not self.panel.shutdown():
            event.ignore()
            self.panel.status.setText(tr('正在结束本窗口的录屏、设备操作和投屏会话…'))
            QTimer.singleShot(100, self.close)
            return
        save_window_geometry(self, self.settings)
        self.settings.setValue('pin_on_top', self.pin.isChecked())
        self.settings.sync()
        event.accept()
