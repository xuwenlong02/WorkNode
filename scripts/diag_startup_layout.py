"""Bisect native first-show failures using copies of the saved layout.

Runs on Windows with the native Qt platform. No real layout/session settings are
written, projects are not restored, and each case owns its child process.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MODES = ('baseline', 'no-max', 'no-geometry', 'no-state', 'clean', 'late-max', 'deferred-max')


def child(mode, snapshot):
    import ctypes
    import faulthandler
    faulthandler.enable()
    if sys.platform == 'win32':
        ctypes.windll.kernel32.SetErrorMode(0x0002 | 0x8000)
    from ui.main_window import MainWindow  # WebEngine import precedes QApplication.
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QSettings, QTimer, Qt, qVersion
    from ui.widgets.theme import apply_theme
    from utils.qt_shutdown import dispose_windows

    settings = QSettings(snapshot, QSettings.Format.IniFormat)
    if mode in ('no-max', 'late-max', 'deferred-max'):
        settings.setValue('layout_maximized', False)
    elif mode == 'no-geometry':
        settings.remove('geometry')
    elif mode == 'no-state':
        settings.remove('state')
    elif mode == 'clean':
        settings.clear()
    settings.sync()
    MainWindow._layout_settings = staticmethod(lambda: settings)
    MainWindow._restore_startup_project = lambda self: None
    MainWindow._save_layout = lambda self: None
    MainWindow._save_startup_project = lambda self: None
    app = QApplication(sys.argv)
    apply_theme(app, 'light', persist=False)
    print('qt_runtime=' + qVersion() + ' mode=' + mode, flush=True)
    window = MainWindow()
    print('window_ready maximized=' + str(window.isMaximized()), flush=True)
    if mode == 'late-max':
        window.setWindowState(Qt.WindowState.WindowMaximized)
    window.show()
    print('show_returned', flush=True)
    if mode == 'deferred-max':
        QTimer.singleShot(0, window.showMaximized)
    QTimer.singleShot(1200, lambda: print('event_loop_ready', flush=True))
    QTimer.singleShot(1800, window.close)
    code = app.exec()
    dispose_windows(app)
    print('cleanup_complete code=' + str(code), flush=True)
    return code


def main(modes):
    from PyQt6.QtCore import QSettings
    original = QSettings('WorkNode', 'Layout')
    results = []
    with tempfile.TemporaryDirectory(prefix='worknode-startup-layout-') as temporary:
        for mode in modes:
            snapshot = str(Path(temporary) / (mode + '.ini'))
            copied = QSettings(snapshot, QSettings.Format.IniFormat)
            for key in original.allKeys():
                copied.setValue(key, original.value(key))
            copied.sync()
            env = dict(os.environ, PYTHONIOENCODING='utf-8')
            env.pop('QT_QPA_PLATFORM', None)
            try:
                result = subprocess.run([sys.executable, __file__, '--child', mode, snapshot],
                    cwd=ROOT, env=env, capture_output=True, timeout=25,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                record = dict(mode=mode, returncode=result.returncode,
                    stdout=result.stdout.decode('utf-8', errors='replace'),
                    stderr=result.stderr.decode('utf-8', errors='replace')[-6000:])
            except subprocess.TimeoutExpired as exc:
                record = dict(mode=mode, timeout=True,
                    stdout=(exc.stdout or b'').decode('utf-8', errors='replace'),
                    stderr=(exc.stderr or b'').decode('utf-8', errors='replace')[-6000:])
            results.append(record)
            print(json.dumps(record, ensure_ascii=True), flush=True)
    destination = ROOT / '.worknode/logs/startup-layout-probe.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 0 if all(record.get('returncode') == 0 and 'cleanup_complete' in record.get('stdout', '')
                    for record in results) else 1


if __name__ == '__main__':
    if '--child' in sys.argv:
        raise SystemExit(child(sys.argv[2], sys.argv[3]))
    requested = sys.argv[1:] or MODES
    if any(mode not in MODES for mode in requested):
        raise SystemExit('Modes: ' + ', '.join(MODES))
    raise SystemExit(main(requested))
