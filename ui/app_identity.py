"""Shared native application icon and Windows taskbar identity."""
import os
import sys


def _app_icon(logger=None):
    """Decode and retain icon pixels before passing them to native windows."""
    from PyQt6.QtGui import QIcon
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("icon.ico", "logo.png"):
        path = os.path.join(base, "assets", name)
        source = QIcon(path)
        icon = QIcon()
        for size in (16, 24, 32, 48, 64, 128, 256):
            pixmap = source.pixmap(size, size)
            if not pixmap.isNull():
                icon.addPixmap(pixmap)
        if not icon.isNull():
            if logger:
                logger.info('app_icon_loaded path=%s sizes=%s', path,
                            [(s.width(), s.height()) for s in icon.availableSizes()])
            return icon
        if logger:
            logger.warning('app_icon_unavailable path=%s', path)
    return QIcon()


def _set_windows_app_user_model_id(logger=None, app_id='WorkNode.App.1') -> None:
    """在 QApplication 创建前设置稳定的 Windows 任务栏分组标识。

    分组标识和窗口图标是两件事；Qt 图标及原生 HWND 图标另外设置。
    """
    if sys.platform == "win32":
        try:
            import ctypes
            register = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
            register.argtypes = [ctypes.c_wchar_p]
            register.restype = ctypes.c_long
            result = register(app_id)
            if result < 0:
                raise OSError(f'SetCurrentProcessExplicitAppUserModelID HRESULT={result:#x}')
            if logger:
                logger.info('windows_app_id_ready id=%s', app_id)
        except Exception as exc:
            if logger:
                logger.warning('windows_app_id_failed error=%s', exc)

