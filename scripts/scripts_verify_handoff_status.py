"""Progress replaces run status; it never reaches output/history observers."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.main_window import MainWindow
from ui.widgets.markdown_preview import MarkdownPreview

statuses, written, observed, scripts = [], [], [], []
target = SimpleNamespace(update_run_status=lambda *v: statuses.append(v))
run = SimpleNamespace(output_observer=lambda *v: observed.append(v))
ctx = SimpleNamespace(display_target=lambda _: target)
host = SimpleNamespace(_take_run=lambda *_: run, _display_ai=lambda *v: written.append(v),
                       _set_output_phase=lambda *v: None)
for subtype in ('system:status', 'system:progress', 'system:thinking_tokens'):
    MainWindow._handle_ai_output(host, ctx, 'run-a', 'waiting', subtype)
assert statuses == [('run-a', 'waiting')] * 3
assert not written and not observed
from core.ai_module.message_handler import handle_system_message
payload = dict(attempt=1, max_retries=10, retry_delay_ms=544, error_status=None,
               error='unknown', session_id='private-session', uuid='private-message')
handle_system_message(SimpleNamespace(subtype='api_retry', data=payload),
    lambda text, subtype: MainWindow._handle_ai_output(host, ctx, 'run-a', text, subtype))
assert '1/10' in statuses[-1][1] and '0.5' in statuses[-1][1]
assert not written and not observed
assert all(word not in statuses[-1][1] for word in ('{', 'unknown', 'private-session', 'private-message'))
for payload in ({}, {'attempt':None, 'retry_delay_ms':'unknown'}, {'attempt':2, 'error_status':429}):
    handle_system_message(SimpleNamespace(subtype='api_retry', data=payload),
        lambda text, subtype: MainWindow._handle_ai_output(host, ctx, 'run-a', text, subtype))
assert 'HTTP 429' in statuses[-1][1] and not written
MainWindow._handle_ai_output(host, ctx, 'run-b', 'plain output', '')
assert written[-1][1] == 'plain output' and '[]' not in written[-1][1]
MainWindow._handle_ai_output(host, ctx, 'run-a', 'answer', 'assistant')
assert statuses[-1] == ('run-a', '')

preview = SimpleNamespace(_run_statuses={}, _page_ready=True, _buffer='original',
    web=SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append)))
MarkdownPreview.update_run_status(preview, 'run-a', 'first')
MarkdownPreview.update_run_status(preview, 'run-a', 'second')
MarkdownPreview.update_run_status(preview, 'run-b', 'other')
assert preview._run_statuses == {'run-a':'second', 'run-b':'other'}
assert preview._buffer == 'original'
assert 'status.textContent' in scripts[-1] and 'status.dataset.busy' in scripts[-1]
MarkdownPreview.update_run_status(preview, 'run-a', '')
assert preview._run_statuses == {'run-b':'other'}
preview._page_ready=False
count=len(scripts)
MarkdownPreview.update_run_status(preview, 'run-b', 'latest')
assert len(scripts)==count and preview._run_statuses['run-b']=='latest'
print('PASS: status-only routing, no empty brackets, per-run replacement, deferred rendering and clear on output')
