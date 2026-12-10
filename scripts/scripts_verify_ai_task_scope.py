"""Verify task switching and scoped cancellation with concurrent AI runs."""
import os
import sys
import threading
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from ui.components.ai_assistant import AIAssistant
app = QApplication([])
w = AIAssistant()
a, b, child = ('step', (0,)), ('step', (1,)), ('source', 'child')
cancelled = []
done = threading.Event()
w._stop_done.connect(lambda _: done.set(), Qt.ConnectionType.DirectConnection)
w.set_scope(a)
w.add_run('a', scope=a, stop=lambda: cancelled.append('a'))
w.add_run('b', scope=b, stop=lambda: cancelled.append('b'))
w.add_run('child', scope=child, stop=lambda: cancelled.append('child'))
assert w.ai_float_btn.text() == 'AI 协助' and not w.ai_float_btn.icon().isNull()
w.set_scope(('step', (2,)))
assert w.ai_float_btn.text() == '\U0001f916 AI \u534f\u52a9'
w.set_scope(b)
assert w.ai_float_btn.text() == 'AI 协助' and not w.ai_float_btn.icon().isNull()
w._stop_ai()
assert done.wait(3)
assert cancelled == ['b']
assert w._active_runs == {'a', 'child'}
w.set_scope(a)
assert w.ai_float_btn.text() == 'AI 协助' and not w.ai_float_btn.icon().isNull()
w.remove_run('a')
assert w.ai_float_btn.text() == '\U0001f916 AI \u534f\u52a9'
assert w.is_running()  # The child run must not affect the task button.
w.set_scope(child)
assert w.ai_float_btn.text() == 'AI 协助' and not w.ai_float_btn.icon().isNull()
print('PASS: task switching, isolated stop, independent child AI state')
