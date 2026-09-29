"""Bind durable native icons after Qt has finished creating a top-level HWND."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import weakref

from PyQt6 import sip
from PyQt6.QtCore import QObject, QEvent, QTimer, Qt
from PyQt6.QtWidgets import QWidget


class WindowsTaskbarIcon(QObject):
    def __init__(self, app, icon_path, logger=None):
        super().__init__(app)
        self.path = str(Path(icon_path).resolve())
        self.logger = logger
        self.pending = weakref.WeakSet()
        self.windows = weakref.WeakSet()
        self.handles = {}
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
            if self.logger:
                self.logger.info('taskbar_icon_bound hwnd=%s dpi=%s', hwnd, dpi)
        except Exception as exc:
            if self.logger:
                self.logger.warning('taskbar_icon_bind_failed hwnd=%s error=%s', hwnd, exc)


def install_windows_taskbar_icon(app, icon_path, logger=None):
    if sys.platform != 'win32':
        return None
    controller = WindowsTaskbarIcon(app, icon_path, logger)
    app._worknode_taskbar_icon = controller
    return controller
