"""Verify native WebEngine teardown in a subprocess, including interpreter exit."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def child():
    import faulthandler
    faulthandler.enable()
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWidgets import QApplication, QDialog
    from PyQt6.QtCore import QTimer
    from PyQt6 import sip
    from utils.windows_taskbar_icon import install_windows_taskbar_icon
    from utils.qt_shutdown import dispose_windows
    app = QApplication([sys.argv[0]])
    print('app_ready', flush=True)
    view = QWebEngineView()
    binding = install_windows_taskbar_icon(app, ROOT / 'assets/icon.ico')
    binding.watch(view)
    print('icon_ready', flush=True)
    view.setHtml('<html><body>Shutdown regression</body></html>')
    view.move(-10000, -10000)
    view.show()
    dialog = QDialog(view)
    dialog.move(-10000, -10000)
    dialog.show()
    print('windows_ready', flush=True)
    QTimer.singleShot(500, view.showMinimized)
    QTimer.singleShot(700, view.showNormal)
    QTimer.singleShot(1200, app.quit)
    app.exec()
    print('loop_returned', flush=True)
    dispose_windows(app)
    assert sip.isdeleted(view) and sip.isdeleted(dialog)
    assert app._worknode_taskbar_icon._stopping
    print('native_cleanup_complete', flush=True)


if __name__ == '__main__':
    if '--child' in sys.argv:
        child()
    else:
        for attempt in range(3):
            result = subprocess.run([sys.executable, __file__, '--child'], cwd=ROOT,
                capture_output=True, timeout=25,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            assert result.returncode == 0, (result.returncode, result.stdout.decode(errors='replace'), result.stderr.decode(errors='replace'))
            assert b'native_cleanup_complete' in result.stdout
            assert b'Windows fatal exception' not in result.stderr, result.stderr
            print('PASS native WebEngine shutdown', attempt + 1)
