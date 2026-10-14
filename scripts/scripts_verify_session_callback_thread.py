"""Exercise the production SDK session callback across a real Qt thread boundary."""
import ast
import inspect
from pathlib import Path
import sys
import textwrap
import threading
import time
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QCoreApplication, QObject, pyqtSignal
from ui.main_window import MainWindow
from ui.project_workspace import RunState


class Receiver(QObject):
    ai_session_bound_signal = pyqtSignal(object, str, str)
    _handle_session_bound = MainWindow._handle_session_bound

    def __init__(self):
        super().__init__()
        self.ai_session_bound_signal.connect(self._handle_session_bound)

    def _take_run(self, ctx, run_id):
        return ctx.runs.get(run_id)


def main():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    receiver = Receiver()
    main_thread = threading.get_ident()
    events = []
    ctx = SimpleNamespace(ai_output=None, runs={})
    tree = ast.parse(textwrap.dedent(inspect.getsource(MainWindow.run_ai)))
    callback_node = next(n for n in ast.walk(tree)
                         if isinstance(n, ast.FunctionDef) and n.name == '_on_session_id')
    # Compile the actual producer closure, so a direct callback on the worker regresses this test.
    code = compile(ast.Module(body=[callback_node], type_ignores=[]), '<session callback>', 'exec')
    workers = []
    errors = []
    for i in range(5):
        run_id = str(i)
        def observe(sid, key=run_id):
            events.append((key, sid, threading.get_ident()))
        rs = RunState(run_id=run_id, on_session_id=observe)
        ctx.runs[run_id] = rs
        scope = dict(self=receiver, ctx=ctx, run_id=run_id, rs=rs,
                     report_root='', caller_on_session_id=observe)
        exec(code, scope)
        def send(callback=scope['_on_session_id'], sid='sid-' + run_id):
            try:
                callback(sid)
            except Exception as exc:
                errors.append(exc)
        worker = threading.Thread(target=send)
        workers.append(worker)
        worker.start()
    for worker in workers:
        worker.join(timeout=5)
        assert not worker.is_alive()
    assert not errors, errors
    assert not events, 'SDK worker executed a UI callback before Qt dispatch'
    # Closed/finished runs must not invoke callbacks against discarded views.
    del ctx.runs['4']
    deadline = time.monotonic() + 3
    while len(events) < 4 and time.monotonic() < deadline:
        app.processEvents()
    assert len(events) == 4, events
    assert all(tid == main_thread for _, _, tid in events), events
    for key, sid, _ in events:
        assert sid == 'sid-' + key
        assert ctx.runs[key].session_id == sid
    print('PASS: worker callbacks queued to GUI thread, concurrent runs isolated, stale run ignored')


if __name__ == '__main__':
    main()
