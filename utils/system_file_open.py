"""Open a local document using the user's operating-system file associations."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import sys


def _windows_open_with(path):
    class OpenAsInfo(ctypes.Structure):
        _fields_ = [('file', wintypes.LPCWSTR), ('file_class', wintypes.LPCWSTR),
                    ('flags', wintypes.DWORD)]
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    show = shell.SHOpenWithDialog
    show.argtypes = [wintypes.HWND, ctypes.POINTER(OpenAsInfo)]
    show.restype = ctypes.c_long
    # OAIF_EXEC opens this file with the selected application; no default changes.
    info = OpenAsInfo(str(path), None, 0x00000004)
    result = show(None, ctypes.byref(info)) & 0xffffffff
    if result == 0x800704c7:  # HRESULT_FROM_WIN32(ERROR_CANCELLED)
        return False
    if result & 0x80000000:
        raise OSError(f'Windows 无法显示“选择应用”窗口（0x{result:08X}）')
    return True


def open_local_file(path, *, choose_app=False):
    """Return False if app selection was cancelled; pass native paths without a shell."""
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError('本地文件不存在：' + str(path))
    if sys.platform == 'win32':
        if choose_app:
            return _windows_open_with(path)
        try:
            os.startfile(str(path), 'open')
        except OSError as exc:
            if getattr(exc, 'winerror', None) != 1155:  # ERROR_NO_ASSOCIATION
                raise
            return _windows_open_with(path)
        return True
    if choose_app:
        raise OSError('当前系统暂不支持选择打开应用；请使用默认应用打开或保存为本地文件')
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices
    if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        raise OSError('系统未能打开文件，请先设置默认应用：' + str(path))
    return True
