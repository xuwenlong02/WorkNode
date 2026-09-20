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
print('PASS: context add/delete, duplicate titles, nested fences, empty list, CRLF and read-only gating')
