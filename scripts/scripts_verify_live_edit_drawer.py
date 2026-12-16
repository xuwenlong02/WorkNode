"""Draft rendering/animation checks; add --webengine for a real browser smoke test."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import faulthandler
import ast
import re
import shutil
import subprocess

faulthandler.enable()

os.environ.setdefault("QT_QPA_PLATFORM", "windows" if os.name == "nt" and "--webengine" in sys.argv else "offscreen")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ui.components.schedule_editor import ScheduleEditor
from ui.widgets.markdown_preview import MarkdownPreview  # initialize WebEngine before QApplication
from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget
from models.data_models import WorkStep
from ui.components.drawer_transition import DrawerTransition


app = QApplication([])
if "--webengine" not in sys.argv:
    from types import SimpleNamespace
    preview = MarkdownPreview.__new__(MarkdownPreview)
    preview._inline_edit = True
    preview._edit_sources = [{"kind": "code", "raw": "original", "nth": 0}]
    preview._code_blocks = [{"existing": "command"}]
    preview._lesson_cache = {}
    preview._project_path = ""
    calls = []
    preview.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=calls.append))
    preview._on_edit_preview("0", "**Updated**\n\n```python\nprint('draft')\n```", "3")
    assert "<strong>Updated</strong>" in calls[-1] and "print('draft')" in calls[-1]
    assert preview._code_blocks == [{"existing": "command"}]
    assert preview._edit_sources == [{"kind": "code", "raw": "original", "nth": 0}]
    preview._on_edit_preview("0", "```tasklist\n任务清单\n- [ ] 1. Example\n```", "4")
    assert "Example" in calls[-1] and "预览暂不可用" not in calls[-1], ascii(calls[-1])
    count = len(calls)
    preview._on_edit_preview("99", "bad", "5")
    preview._inline_edit = False
    preview._on_edit_preview("0", "bad", "5")
    assert len(calls) == count
    print("PASS: draft Markdown/plugin render, command/source isolation, read-only gating")
    if shutil.which("node"):
        module = ast.parse(Path("ui/widgets/markdown_preview.py").read_text(encoding="utf-8"))
        template = next(n.value for n in ast.walk(module) if isinstance(n, ast.Constant)
                        and isinstance(n.value, str) and "function wbBeginEdit" in n.value)
        javascript = "\n".join(re.findall(r"<script>(.*?)</script>", template, re.S))
        javascript = re.sub(r"@@[A-Z_]+@@", "{}", javascript)
        subprocess.run(["node", "--check"], input=javascript, text=True,
                       encoding="utf-8", check=True)
        print("PASS: browser JavaScript syntax after Python string escaping")
    host = QWidget()
    host.resize(600, 400)
    rect = QRect(0, 200, 600, 200)
    for opening in (True, False):
        transition = DrawerTransition(host, rect, host.grab(rect), opening,
                                      before=host.grab(), after=host.grab())
        assert transition.geometry() == host.rect()
        assert transition.animation.startValue() == QPoint(0, 200 if opening else 0)
        assert transition.animation.endValue() == QPoint(0, 0 if opening else 200)
        deleted = []
        transition.destroyed.connect(lambda: deleted.append(True))
        transition.start()
        assert not transition.grab().isNull()
        for _ in range(30):
            QTest.qWait(20)
            if deleted:
                break
        assert deleted
    print("PASS: up/down animation and transition cleanup")
    sys.exit(0)

print("Creating WebEngine editor", flush=True)
editor = ScheduleEditor()
editor.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
editor.resize(800, 700)
editor.show()
print("Editor created", flush=True)
page = editor.detail_preview.web.page()


def wait_for(predicate, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        QTest.qWait(30)
    raise AssertionError("Timed out waiting for UI")


def js(source):
    result = []
    page.runJavaScript(source, result.append)
    wait_for(lambda: bool(result))
    return result[0]


with tempfile.TemporaryDirectory(prefix="wb_live_edit_") as tmp:
    path = Path(tmp) / "schedule.md"
    source = "# Demo\n\nOriginal paragraph\n\n```python\nprint('old')\n```\n"
    path.write_text(source, encoding="utf-8")
    editor.set_step(WorkStep(title="Demo", level=0), str(path))
    wait_for(lambda: js("typeof bridge !== 'undefined' && !!bridge && !!document.querySelector('[data-wb-edit]')"))
    js("document.querySelector('pre[data-wb-edit]').dispatchEvent(new MouseEvent('dblclick', {bubbles:true}))")
    wait_for(lambda: js("!!document.querySelector('textarea.wb-edit-area')"))
    sources_before = list(editor.detail_preview._edit_sources)
    commands_before = list(editor.detail_preview._code_blocks)
    draft = "```python\nprint('new')\n```"
    js("var ta = document.querySelector('textarea.wb-edit-area'); ta.value = " + json.dumps(draft) + "; ta.dispatchEvent(new Event('input'));")
    wait_for(lambda: js("document.querySelector('.wb-edit-preview').textContent.includes(\"print('new')\")"))
    assert path.read_text(encoding="utf-8") == source, "Typing must not prematurely save"
    assert editor.detail_preview._edit_sources == sources_before
    assert editor.detail_preview._code_blocks == commands_before
    js("document.querySelector('textarea.wb-edit-area').blur()")
    wait_for(lambda: "print('new')" in path.read_text(encoding="utf-8"))
    wait_for(lambda: js("!!bridge && !document.querySelector('textarea.wb-edit-area')"))
    assert "Original paragraph" in path.read_text(encoding="utf-8")
    js("document.querySelector('h1').dispatchEvent(new MouseEvent('dblclick', {bubbles:true}))")
    wait_for(lambda: js("!!document.querySelector('textarea.wb-edit-area')"))
    js("var ta = document.querySelector('textarea.wb-edit-area'); ta.value = ta.value.replace('Original paragraph', '**Updated paragraph**'); ta.dispatchEvent(new Event('input'));")
    wait_for(lambda: js("!!document.querySelector('.wb-edit-preview strong')"))
    js("window.dispatchEvent(new Event('blur'))")
    wait_for(lambda: "**Updated paragraph**" in path.read_text(encoding="utf-8"))
    print("PASS: real double-click, draft preview, registry isolation, blur save and prose edit")

host = QWidget()
host.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
host.resize(600, 400)
host.show()
rect = QRect(0, 200, 600, 200)
for opening in (True, False):
    transition = DrawerTransition(host, rect, host.grab(rect), opening)
    assert transition.animation.startValue() == QPoint(0, 200 if opening else 0)
    assert transition.animation.endValue() == QPoint(0, 0 if opening else 200)
    deleted = []
    transition.destroyed.connect(lambda: deleted.append(True))
    transition.start()
    wait_for(lambda: bool(deleted))
print("PASS: drawer slides up/down and releases transition widgets")
editor.close()
host.close()
