"""Bind durable native icons after Qt has finished creating a top-level HWND.

任务栏取图标的顺序（2026-12-07 真机取证）：先问窗口（WM_GETICON，要窗口自己的界面线程应答），
问不到就用窗口类的图标（GetClassLongPtr，不用惊动对方线程）。Qt 给顶层窗口注册的类默认挂着
Windows 的通用「空白应用」图标。WorkNode 启动时主窗口一显示，界面线程立刻忙着恢复项目标签，
期间顶层窗口的原生句柄还会被 Qt 重建一次（把已初始化的 WebEngine 页面搬进已显示的窗口就会这样）：
任务栏来问图标时没人应答，就退回成了空白图标，之后也不再刷新——所以时有时无。
只给窗口设图标（WM_SETICON）挡不住这一条：窗口类的图标也得换成自己的。
"""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import weakref

from PyQt6 import sip
from PyQt6.QtCore import QObject, QEvent, QTimer, Qt
from PyQt6.QtWidgets import QWidget


GCLP_ATOM, GCLP_HICON, GCLP_HICONSM = -32, -14, -34


class WindowsTaskbarIcon(QObject):
    def __init__(self, app, icon_path, logger=None):
        super().__init__(app)
        self.path = str(Path(icon_path).resolve())
        self.logger = logger
        self.pending = weakref.WeakSet()
        self.windows = weakref.WeakSet()
        self.handles = {}
        self.classes = set()  # 已换过类图标的窗口类（按类原子记）
        self._stopping = False
        self.user32 = ctypes.WinDLL('user32', use_last_error=True)
        self.user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR,
                                          wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.user32.LoadImageW.restype = wintypes.HANDLE
        self.user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT,
                                            ctypes.c_size_t, ctypes.c_ssize_t]
        self.user32.SendMessageW.restype = ctypes.c_ssize_t
        self.user32.GetDpiForWindow.argtypes = [wintypes.HWND]
        self.user32.GetDpiForWindow.restype = wintypes.UINT
        self.user32.GetClassLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        self.user32.GetClassLongPtrW.restype = ctypes.c_ssize_t
        # 64 位 user32 导出 SetClassLongPtrW；32 位进程里只有 SetClassLongW
        self.set_class_long = getattr(self.user32, 'SetClassLongPtrW', None) or self.user32.SetClassLongW
        self.set_class_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        self.set_class_long.restype = ctypes.c_ssize_t
        app.aboutToQuit.connect(self.shutdown)

    def watch(self, window):
        self.windows.add(window)
        window.installEventFilter(self)

    def shutdown(self):
        self._stopping = True
        self.pending.clear()
        for window in list(self.windows):
            if not sip.isdeleted(window):
                window.removeEventFilter(self)
        self.windows.clear()

    def _icon(self, size):
        if size not in self.handles:
            # LR_LOADFROMFILE: handles remain alive for the process lifetime.
            # Never destroy WM_SETICON's previous handle: it may belong to Qt.
            handle = self.user32.LoadImageW(None, self.path, 1, size, size, 0x10)
            if not handle:
                raise ctypes.WinError(ctypes.get_last_error())
            self.handles[size] = handle
        return self.handles[size]

    def _bind_class(self, hwnd, dpi):
        """窗口类的图标换成我们的（每个类只做一次）：任务栏问不到窗口图标时用的就是它。"""
        atom = self.user32.GetClassLongPtrW(hwnd, GCLP_ATOM)
        if not atom or atom in self.classes:
            return
        for index, base in ((GCLP_HICON, 32), (GCLP_HICONSM, 16)):
            self.set_class_long(hwnd, index, self._icon(round(base * dpi / 96)))
        self.classes.add(atom)

    def prepare(self):
        """在主窗口出现之前，先把 Qt 顶层窗口类（Qt<版本>QWindowIcon）的图标换成自己的。

        用一个从不显示的空顶层窗口让 Qt 把类注册出来；主窗口、对话框、投屏窗口用的都是这一个类，
        之后它被 Qt 重建出来的句柄也就都带着这个类图标。"""
        probe = QWidget()
        try:
            hwnd = int(probe.winId())
            dpi = self.user32.GetDpiForWindow(hwnd) or 96
            self._bind_class(hwnd, dpi)
            if self.logger:
                self.logger.info('taskbar_class_icon_bound dpi=%s classes=%s', dpi, sorted(self.classes))
        finally:
            probe.deleteLater()

    def eventFilter(self, obj, event):
        if self._stopping:
            return False
        if (event.type() in (QEvent.Type.Show, QEvent.Type.WinIdChange,
                             QEvent.Type.WindowStateChange)
                and isinstance(obj, QWidget) and obj.isWindow()
                and obj.windowType() in (Qt.WindowType.Window, Qt.WindowType.Dialog)
                and obj not in self.pending):
            self.pending.add(obj)
            reference = weakref.ref(obj)
            # Never call winId()/native APIs inside Qt handle creation callbacks.
            QTimer.singleShot(0, lambda: self._apply(reference))
        return False

    def _apply(self, reference):
        if self._stopping:
            return
        widget = reference()
        if widget is None or sip.isdeleted(widget):
            return
        self.pending.discard(widget)
        if not widget.isVisible():
            return
        hwnd = int(widget.effectiveWinId() or 0)  # Does not create a native window.
        if not hwnd:
            return
        try:
            dpi = self.user32.GetDpiForWindow(hwnd) or 96
            for kind, base in ((0, 16), (1, 32)):
                handle = self._icon(round(base * dpi / 96))
                self.user32.SendMessageW(hwnd, 0x80, kind, handle)  # WM_SETICON
            self._bind_class(hwnd, dpi)
            if self.logger:
                self.logger.info('taskbar_icon_bound hwnd=%s dpi=%s', hwnd, dpi)
        except Exception as exc:
            if self.logger:
                self.logger.warning('taskbar_icon_bind_failed hwnd=%s error=%s', hwnd, exc)


def install_windows_taskbar_icon(app, icon_path, logger=None):
    if sys.platform != 'win32':
        return None
    controller = WindowsTaskbarIcon(app, icon_path, logger)
    try:
        controller.prepare()
    except Exception as exc:  # noqa: BLE001  类图标只是兜底，失败不影响窗口图标那条路
        if logger:
            logger.warning('taskbar_class_icon_failed error=%s', exc)
    app._worknode_taskbar_icon = controller
    return controller
