"""Connection probing must not block construction or the Qt event loop."""
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QEventLoop, QTimer, QThreadPool
from PyQt6.QtWidgets import QApplication
from ui.ai_config_dialog import AIConfigDialog

app = QApplication([])
main_thread = threading.get_ident()
calls = []


def probe(endpoint, timeout):
    calls.append(threading.get_ident())
    time.sleep(.25)
    return True, 42, 'test response'


def events(milliseconds):
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


with tempfile.TemporaryDirectory() as project, \
        patch('core.ai_module.ai_config.resolve_endpoint', return_value='https://example.test'), \
        patch('core.ai_module.ai_config.ping_endpoint', side_effect=probe):
    start = time.perf_counter()
    dialog = AIConfigDialog(project)
    print('constructor seconds:', round(time.perf_counter() - start, 3))
    assert not calls
    ticks = []
    timer = QTimer()
    timer.timeout.connect(lambda: ticks.append(1))
    timer.start(10)
    events(600)
    timer.stop()
    assert len(calls) == 1 and calls[0] != main_thread
    assert len(ticks) > 10
    assert '42ms' in dialog.status_label.text()
    dialog._ping()
    dialog._ping()
    dialog.reject()
    previous = dialog.status_label.text()
    events(400)
    assert len(calls) == 2
    assert dialog.status_label.text() == previous
    assert not dialog._timer.isActive()
QThreadPool.globalInstance().waitForDone()
print('PASS: background probe, responsive UI, overlap guard, close guard')
