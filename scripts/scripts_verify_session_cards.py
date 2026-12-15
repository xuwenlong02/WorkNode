"""Session links count only their own pending cards and route through the Qt bridge."""
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
import html
import re
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.main_window import MainWindow
from ui.pending_questions_window import PendingQuestionsWindow
from ui.widgets.markdown_preview import _JsBridge

records = [dict(id='a', session_id='one', status='pending'),
           dict(id='b', session_id='two', status='pending'),
           dict(id='c', session_id='one', status='completed'),
           dict(id='d', session_id='', status='pending')]
scope = SimpleNamespace(_session_scope=('project', 'one'))
assert [r['id'] for r in PendingQuestionsWindow._scope_records(scope, 'project', records)] == ['a', 'c']
assert not PendingQuestionsWindow._scope_records(scope, 'other-project', records)
scope._session_scope = None
assert PendingQuestionsWindow._scope_records(scope, 'project', records) == records
output = []
project = 'E:/project with space/"example"'
win = SimpleNamespace(_project_dir_of=lambda ctx: project,
    _connect_target_answer_signals=lambda target: None,
    _display_ai=lambda ctx, text, run: output.append(text),
    append_log=lambda text: (_ for _ in ()).throw(AssertionError(text)))
ctx = SimpleNamespace(display_target=lambda run: object())
with patch('core.ai_module.pending_questions.read_pending', return_value=records):
    MainWindow._append_session_cards_link(win, ctx, 'run', SimpleNamespace(session_id='one'))
    assert len(output) == 1 and 'onclick=' in output[0]
    args = re.search(r'onSessionCards\((.*?)\);', html.unescape(output[0])).group(1)
    assert json.loads('[' + args + ']') == [project, 'one']
    MainWindow._append_session_cards_link(win, ctx, 'run', SimpleNamespace(session_id='missing'))
    MainWindow._append_session_cards_link(win, ctx, 'run', SimpleNamespace(session_id=''))
    assert len(output) == 1
bridge = _JsBridge()
received = []
bridge.session_cards_requested.connect(lambda p, s: received.append((p, s)))
bridge.onSessionCards(project, 'one')
assert received == [(project, 'one')]
print('PASS: scoped records, escaped persistent link, empty sessions, Qt click routing')
