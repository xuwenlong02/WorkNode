"""Window geometry persistence, independent of the main window's Dock layout."""
import struct

from PyQt6.QtCore import QByteArray, QSize


def inspect_geometry_blob(geometry):
    """Return (safe normal geometry, saved window mode requests maximization).

    Qt 6's geometry stream contains frame and client rectangles plus window mode
    bytes. Reject malformed or maximized/fullscreen blobs: only normal geometry
    is restored; the requested mode is applied after Dock restoration finishes.
    Signed rectangle coordinates allow windows placed above/left of the origin.
    """
    data = bytes(geometry)
    if len(data) < 48:
        return False, False
    words = struct.unpack('>12i', data[:48])
    maximized = words[11] != 0
    rects = ((words[2], words[4]), (words[3], words[5]),
             (words[6], words[8]), (words[7], words[9]))
    sizes_sane = all(lo <= hi and 0 < hi - lo + 1 <= 32768 for lo, hi in rects)
    return words[0] == 0x01D9D0CB and sizes_sane and not maximized, maximized


def restore_window_geometry(window, settings):
    """Restore normal geometry; return the mode to apply AFTER Dock restoration."""
    size = settings.value('size')
    if isinstance(size, QSize) and size.isValid():
        window.resize(size)
    saved_mode = settings.value('layout_maximized', False)
    maximized = saved_mode is True or (isinstance(saved_mode, str) and saved_mode.strip().lower() == 'true')
    geometry = settings.value('geometry')
    if isinstance(geometry, QByteArray) and not geometry.isEmpty():
        safe, blob_maximized = inspect_geometry_blob(geometry)
        if safe:
            window.restoreGeometry(geometry)
        else:
            maximized = maximized or blob_maximized
    return maximized


def save_window_geometry(window, settings):
    """Keep the normal restore rectangle separate from the maximization preference."""
    maximized = window.isMaximized()
    settings.setValue('layout_maximized', maximized)
    if maximized:
        normal = window.normalGeometry()
        if normal.isValid() and not normal.isEmpty():
            settings.setValue('size', normal.size())
    else:
        settings.setValue('geometry', window.saveGeometry())
        settings.setValue('size', window.size())
