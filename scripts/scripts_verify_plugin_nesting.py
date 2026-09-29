"""Nested insertion, multiline tasks and dialog-free generic loop status writes."""
import os
import sys
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication, QWidget, QPushButton
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.nesting import insert_child, replace_nested, compatible_children
from core.md_plugins.loop import find_loops, execution_plan
from core.md_plugins.task_list import parse_tasklist_fences
from ui.components.plugin_insert_dialog import build_fence, PluginInsertDialog, TaskItemsEditor
from ui.loop_controller import LoopController

app = QApplication.instance() or QApplication([])
command = '```powershell\nWrite-Output 1\n```'
tasks, _ = build_fence('tasklist', {'title': '列表', 'tasks': ['第一项\n第一行\n\n第二行', '第二项\n' + command]})
parsed = parse_tasklist_fences(tasks)
assert len(parsed) == 2 and '第一行\n\n第二行' in parsed[0].body
assert command in parsed[1].body and tasks.startswith('````tasklist')
added = insert_child(tasks, command, 0)
assert command in parse_tasklist_fences(added)[0].body
assert len(parse_tasklist_fences(added)) == 2
loop, _ = build_fence('loop', dict(name='通用', container='queue', concurrency='1',
    items='甲\n乙', prompt='处理 {{item}}', execution='检查内容'))
loop = insert_child(loop, tasks)
changed_tasks = insert_child(tasks, '```action\n补充说明\n```', 0)
changed = replace_nested(loop, tasks, changed_tasks)
spec = find_loops(changed)[0]
assert '补充说明' in spec.execution and changed.startswith('`````loop')
assert len(execution_plan(spec, changed)['steps']) >= 2
assert not compatible_children(command)
assert 'loop' not in compatible_children(loop)
assert 'loop' not in compatible_children(tasks, inside_loop=True)
twins, _ = build_fence('tasklist', {'tasks': ['One\n' + tasks, 'Two\n' + tasks]})
replaced = replace_nested(twins, tasks, changed_tasks, 1)
outer_tasks = parse_tasklist_fences(replaced)
assert '补充说明' not in outer_tasks[0].body and '补充说明' in outer_tasks[1].body
html = render_markdown(changed, PluginContext())
assert 'data-wb-plugin-source=' in html

dialog = PluginInsertDialog(plugin_name='tasklist')
editor = dialog.findChild(TaskItemsEditor)
# 新版 TaskItemsEditor：单一输入框 + 预览清单（set_tasks 建两条，选中行 1 删除）
editor.set_tasks(['标题\n多行正文', '第二项'])
assert len(parse_tasklist_fences(dialog._current_fence()[0])) == 2
editor.preview.setCurrentRow(1)
editor.remove_button.click()
assert dialog.collect_values()['tasks'] == ['标题\n多行正文']

for execution in ('处理 {{item}}', tasks, '```flowchart { name: 流程 }\n[] A: 检查\n```'):
    raw, _ = build_fence('loop', dict(name='通用', container='queue', concurrency='1',
        items='甲\n乙', prompt='处理 {{item}}', execution=execution))
    spec = find_loops(raw)[0]
    with tempfile.TemporaryDirectory() as root:
        panel = QWidget()
        panel._project = SimpleNamespace(local_path=root)
        panel.editor = SimpleNamespace(document_text=lambda: raw, _refresh_preview=lambda: None)
        controller = LoopController(panel)
        with patch.object(controller, 'show_status') as show, patch('ui.loop_controller.QMessageBox.warning') as warning:
            controller._action(spec.key, 'edit:0:0:done')
            controller._action(spec.key, 'edit:0:0:blocked')
            show.assert_not_called()
            warning.assert_not_called()
        paths = sorted(Path(root).glob('.worknode/loop_runs/*/*.json'), key=lambda p: p.stat().st_mtime_ns)
        assert len(paths) == 2
        old, new = [json.loads(p.read_text(encoding='utf-8')) for p in paths]
        assert old['rows'][0]['step'] == 1 and new['rows'][0]['step'] == 0
        assert new['rows'][1] == old['rows'][1]
        assert not controller.dialogs
        panel.close()
print('PASS: nesting, multiline task add/delete, prose/tasklist/flowchart inline status and isolated history')
