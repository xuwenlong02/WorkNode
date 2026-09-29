"""Tasklist context actions: exact row edits, nested bodies, empty lists and UI dispatch."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.md_plugins.tasklist_edit import edit_tasklist
from core.md_plugins.task_list import parse_tasklist_fences
import ui.markdown_preview as preview_module
from core.md_plugins.builtins import build_tasklist_html
from core.ai_module.task_prompt import tasks_for_ai
from PyQt6.QtWidgets import QApplication, QDialogButtonBox
from ui.components.task_input_dialog import TaskInputDialog

app = QApplication.instance() or QApplication([])
dialog = TaskInputDialog()
assert dialog.task_type.currentData() is False
assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
dialog.task_type.setCurrentIndex(1)
dialog.editor.setPlainText('本地验证\n详细步骤')
assert dialog.task_type.currentData() is True
assert dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()

raw = '````tasklist { name: "测试" }\n- [ ] 同名任务\n正文A\n```python\n- [ ] 代码里的假任务\n```\n- [ ] 同名任务\n正文B\n````\n'
updated = edit_tasklist(raw, 'delete', 1)
assert '正文A' in updated and '代码里的假任务' in updated and '正文B' not in updated
assert len(parse_tasklist_fences(updated)) == 1
updated = edit_tasklist(raw, 'add', 0, '新增任务')
assert [t.title for t in parse_tasklist_fences(updated)] == ['同名任务', '新增任务', '同名任务']
local_added = edit_tasklist(raw, 'add', 0, '本地验证\n详细步骤', local=True)
assert '- () 本地验证' in local_added
assert parse_tasklist_fences(local_added)[1].local is True
assert '详细步骤' in parse_tasklist_fences(local_added)[1].body
assert all(t.title != '本地验证' for t in tasks_for_ai(local_added))
assert parse_tasklist_fences(updated)[1].local is False
empty = edit_tasklist(edit_tasklist(raw, 'delete', 1), 'delete', 0)
assert empty == '````tasklist { name: "测试" }\n````\n'
assert 'task-list-block' in build_tasklist_html([], '测试', allow_empty=True)
assert parse_tasklist_fences(edit_tasklist(empty, 'add', -1, '重新增加'))[0].title == '重新增加'
crlf = raw.replace('\n', '\r\n')
assert edit_tasklist(crlf, 'delete', 1) == edit_tasklist(raw, 'delete', 1).replace('\n', '\r\n')
long_text = '验证任务内容' * 30 + '\n详细步骤\n第二步：检查结果'
multiline = edit_tasklist(raw, 'add', 0, long_text)
tasks = parse_tasklist_fences(multiline)
assert len(tasks) == 3
assert tasks[1].title == long_text.splitlines()[0]
assert '详细步骤\n第二步：检查结果' in tasks[1].body
assert edit_tasklist(crlf, 'add', 0, long_text) == multiline.replace('\n', '\r\n')
nested = edit_tasklist(empty, 'add', -1, '代码示例\n````python\nprint(1)\n````')
assert nested.startswith('`````tasklist')
assert len(parse_tasklist_fences(nested)) == 1
assert 'print(1)' in parse_tasklist_fences(nested)[0].body
for action, row, title in [('delete', -1, ''), ('delete', 3, ''), ('add', -1, ' \n ')]:
    try:
        edit_tasklist(raw, action, row, title)
    except ValueError:
        pass
    else:
        raise AssertionError('invalid edit accepted')

class FakeMenu:
    selection = 0
    def __init__(self, *_): self.actions = []
    def addAction(self, label):
        action = object()
        self.actions.append(action)
        return action
    def exec(self, *_): return self.actions[self.selection]
    def addMenu(self, *_): return FakeMenu()
    def setEnabled(self, *_): pass

emitted = []
entry = {'kind': 'plugin', 'raw': raw, 'nth': 1}
view = SimpleNamespace(_inline_edit=True, _last_render_token=3, editable_source=lambda _: entry,
                       edit_block_committed=SimpleNamespace(emit=lambda *args: emitted.append(args)))
with patch.object(preview_module, 'QMenu', FakeMenu), \
     patch.object(preview_module, 'ask_task_text', return_value=('新增', False, True)), \
     patch.object(preview_module.QCursor, 'pos', return_value=None):
    preview_module.MarkdownPreview._on_task_context(view, '7', 0, '120')
    assert emitted[-1] == ('7', edit_tasklist(raw, 'add', 0, '新增'), '120')
    with patch.object(preview_module, 'ask_task_text', return_value=('本地验证', True, True)):
        preview_module.MarkdownPreview._on_task_context(view, '7', 0, '120')
        assert emitted[-1] == ('7', edit_tasklist(raw, 'add', 0, '本地验证', local=True), '120')
    FakeMenu.selection = 1
    preview_module.MarkdownPreview._on_task_context(view, '7', 1, '120')
    assert emitted[-1] == ('7', edit_tasklist(raw, 'delete', 1), '120')
    view._inline_edit = False
    count = len(emitted)
    preview_module.MarkdownPreview._on_task_context(view, '7', 0, '0')
    assert len(emitted) == count
# AI backfill updates both the editable source and the source carried by the DOM menu.
import base64
import json
from core.md_plugins.tasklist_edit import write_task_ai_result
from ui.components.task_input_dialog import ask_task_text
original = '```tasklist\n- [] first\nbody\n```'
backfilled = write_task_ai_result(original, parse_tasklist_fences(original)[0], 'Verified\n```python\nprint(1)\n```')
scripts = []
state = SimpleNamespace(_buffer=original, _edit_sources=[{'kind':'plugin', 'raw':original, 'nth':0}],
                        _page_ready=True, web=SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append)))
preview_module.MarkdownPreview._sync_incremental_markdown(state, backfilled)
patches = json.loads(scripts[-1].split('})(', 1)[1][:-2])
menu_source = base64.b64decode(patches[0][1][0][1]).decode('utf-8')
assert menu_source == backfilled
assert state._edit_sources[0]['raw'] == backfilled
for newline in ('\n', '\r\n'):
    first = original.replace('\n', newline)
    document = 'intro' + newline + first + newline + 'tail'
    completed = write_task_ai_result(document, parse_tasklist_fences(document)[0], 'Result\n```text\ncode\n```')
    current = SimpleNamespace(_buffer=document, _edit_sources=[{'kind':'plugin', 'raw':first, 'nth':0}],
                              _page_ready=True, web=state.web)
    preview_module.MarkdownPreview._sync_incremental_markdown(current, completed)
    refreshed = current._edit_sources[0]['raw']
    assert refreshed in completed and 'wb-ai-conclusion:end' in refreshed
    assert len(parse_tasklist_fences(edit_tasklist(refreshed, 'add', 0, 'next'))) == 2
view._inline_edit = True
view.editable_source = lambda _: state._edit_sources[0]
FakeMenu.selection = 0
with patch.object(preview_module, 'QMenu', FakeMenu), \
     patch.object(preview_module, 'ask_task_text', return_value=('follow up\ndetails', True, True)), \
     patch.object(preview_module.QCursor, 'pos', return_value=None), \
     patch.object(preview_module.QMessageBox, 'information') as info:
    preview_module.MarkdownPreview._on_task_context(view, '0', 0, '120', menu_source)
    info.assert_not_called()
    added = emitted[-1][1]
    assert 'wb-ai-conclusion:start' in added and '> print(1)' in added
    assert [task.title for task in parse_tasklist_fences(added)] == ['first', 'follow up']
    assert view._pending_task_input is None
    # A stale payload must still refuse to overwrite, but keep the user's text.
    preview_module.MarkdownPreview._on_task_context(view, '0', 0, '120', original)
    assert view._pending_task_input == ('follow up\ndetails', True)

from PyQt6.QtWidgets import QWidget, QDialog
parent = QWidget()
parent._pending_task_input = view._pending_task_input
def check_restored(dialog):
    assert dialog.editor.toPlainText() == 'follow up\ndetails'
    assert dialog.task_type.currentData() is True
    return QDialog.DialogCode.Accepted
with patch.object(TaskInputDialog, 'exec', check_restored):
    assert ask_task_text(parent) == ('follow up\ndetails', True, True)
print('PASS: context editing, AI backfill source synchronization and failed-input recovery')

from ui.components.task_input_dialog import TaskEditDialog
from core.md_plugins.tasklist_edit import tasklist_item_text
single = edit_tasklist(backfilled, 'add', 0, 'first\nuntouched', local=True)
old_title, old_body = tasklist_item_text(single, 0)
saved = []
editor = TaskEditDialog(old_title, old_body, saved.append)
assert 'wb-ai-conclusion' not in editor.body_edit.toPlainText()
assert 'wb-ai-conclusion' not in editor.conclusion_edit.toPlainText()
assert editor.conclusion_edit.toPlainText() == 'Verified\n```python\nprint(1)\n```'
editor.title_edit.setText('renamed')
editor.body_edit.setPlainText('new body\n```python\nprint(2)\n```')
editor.conclusion_edit.setPlainText('Updated result\nsecond line')
editor.save()
changed = edit_tasklist(single, 'edit', 0, saved[0])
items = parse_tasklist_fences(changed)
assert [t.title for t in items] == ['renamed', 'first']
assert items[0].status == parse_tasklist_fences(single)[0].status
assert items[1].local and items[1].body == parse_tasklist_fences(single)[1].body
assert '> Updated result\n> second line' in changed
assert '<!-- wb-ai-conclusion:end -->' in changed
assert changed.startswith('````tasklist')
editor.close()
def reject_stale(text):
    raise ValueError('changed externally')
editor = TaskEditDialog(old_title, old_body, reject_stale)
editor.show()
editor.body_edit.setPlainText('keep my edits')
editor.save()
assert editor.isVisible() and editor.body_edit.toPlainText() == 'keep my edits'
assert 'changed externally' in editor.error.text()
editor.close()
print('PASS: single-task edits preserve siblings/type/status and hide AI storage markers; conflicts retain input')

view.editable_source = lambda _: {'kind': 'plugin', 'raw': single, 'nth': 0}
def edit_dialog(title, body, callback, parent):
    dialog = TaskEditDialog(title, body, callback)
    dialog.exec = lambda: (dialog.title_edit.setText('single edit'), dialog.save())
    return dialog
with patch('ui.components.task_input_dialog.TaskEditDialog', side_effect=edit_dialog):
    preview_module.MarkdownPreview._on_task_edit(view, '0', single, 0, '120')
assert [t.title for t in parse_tasklist_fences(emitted[-1][1])] == ['single edit', 'first']
assert 'wb-ai-conclusion:end' in emitted[-1][1]
before_count = len(emitted)
view._inline_edit = False
preview_module.MarkdownPreview._on_task_edit(view, '0', single, 0, '120')
assert len(emitted) == before_count
print('PASS: single-task bridge dispatch and read-only gating')
