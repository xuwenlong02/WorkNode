"""产出文档同步：代码改动判定、提示词、写入范围钩子、宿主节奏与主窗口接线（零模型、零 WebEngine）。"""
import asyncio
import inspect
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import ui.widgets.markdown_preview  # noqa: F401  WebEngine 先于 QApplication
from core.ai_module.claude.hooks import attach_write_scope_hook
from core.ai_module.config import ClaudeConfig
from core.documents.output_sync import (
    SYNC_DISALLOWED, SYNC_LABEL, SYNC_TOOLS, build_sync_prompt, code_changes,
)
from core.project.product_settings import read_product_settings
from tests.test_work_products_files import FakePreview
from ui.work_products.output_sync import OutputSyncController


class CodeChangeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name).resolve()

    def test_only_project_code_counts(self):
        # 用户原话「每次修改代码自动完善 output 下的产出文档」：产出目录里的文档（同步 run 自己改的）、
        # .worknode / .claude 下的工作数据、项目之外的文件都不算修改代码
        output = self.project/'output'
        (output/'requirements').mkdir(parents=True)
        (output/'requirements/需求.md').write_text('# 需求', encoding='utf-8')
        (self.project/'.worknode/schedule.md').parent.mkdir()
        (self.project/'.worknode/schedule.md').write_text('# 计划', encoding='utf-8')
        changed = [str(self.project/'src/app.py'), str(self.project/'src/app.py'),       # 重复
                   'src\\util.ts', str(self.project/'tests/test_a.py'),                  # 相对路径、反斜杠
                   str(self.project/'output/requirements/需求.md'), str(output/'新文档.md'),
                   str(self.project/'.worknode/schedule.md'), str(self.project/'.claude/x.md'),
                   str(self.project.parent/'elsewhere/other.py')]
        self.assertEqual(code_changes(str(self.project), changed),
                         ['src/app.py', 'src/util.ts', 'tests/test_a.py'])
        self.assertEqual(code_changes('', changed), [])
        self.assertEqual(code_changes(str(self.project), [None, '', 'x.py']), ['x.py'])

    def test_prompt_updates_documents_to_the_latest_state_without_a_changelog(self):
        (self.project/'output').mkdir()
        (self.project/'output/开发设计文档.md').write_text('# 设计\n\n## 模块\n\n旧方案\n', encoding='utf-8')
        prompt = build_sync_prompt(str(self.project), ['src/app.py', 'src/util.ts'])
        self.assertIn(str(self.project), prompt)
        self.assertIn(str(self.project/'output'), prompt)
        self.assertIn('- src/app.py', prompt)
        self.assertIn('不写「本次修改了什么」「更新记录」「修订说明」这类流水账', prompt)
        self.assertIn('按代码现状改写这些内容', prompt)
        self.assertIn('其它格式文档（Word / PPT / Excel / PDF）不要动', prompt)
        self.assertIn('output/开发设计文档.md', prompt, '产出目录下的 Markdown 文档列给模型')
        self.assertIn('## 文档体检', prompt, '现有文档的体检线索')
        self.assertIn('## 写作与配图规范', prompt)
        self.assertTrue(prompt.rstrip().endswith('没有需要更新的也如实说明。'), '怎么写与结论要求排在最后')
        manual = build_sync_prompt(str(self.project))
        self.assertIn('没有给出具体的改动清单', manual)
        self.assertNotIn('## 刚发生的代码改动', manual)
        self.assertNotIn('src/app.py', manual)
        listed = build_sync_prompt(str(self.project), [f'f{i}.py' for i in range(80)])
        self.assertIn('- f59.py', listed)
        self.assertNotIn('- f60.py', listed)
        self.assertIn('另有 20 个文件未列出', listed)


class WriteScopeHookTests(unittest.TestCase):
    def test_writes_outside_the_scope_are_denied_before_the_tool_runs(self):
        import ui.widgets.markdown_preview  # noqa: F401  WebEngine 先于 QApplication（本用例不建应用，只为导入顺序稳定）
        with tempfile.TemporaryDirectory() as folder:
            scope = os.path.join(folder, 'output')
            config = ClaudeConfig(cwd=folder, write_scope=('output',))
            options = SimpleNamespace(hooks=None)
            attach_write_scope_hook(options, config)
            before = options.hooks['PreToolUse'][0].hooks[0]
            allowed = asyncio.run(before({'tool_input': {'file_path': os.path.join(scope, 'a.md')}}))
            nested = asyncio.run(before({'tool_input': {'file_path': os.path.join(scope, 'design', 'b.md')}}))
            relative = asyncio.run(before({'tool_input': {'file_path': 'output/c.md'}}))
            denied = asyncio.run(before({'tool_input': {'file_path': os.path.join(folder, 'src', 'app.py')}}))
            sneaky = asyncio.run(before({'tool_input': {'file_path': os.path.join(scope, '..', 'src', 'app.py')}}))
            other_tool = asyncio.run(before({'tool_input': {'command': 'rm -rf .'}}))
        self.assertEqual((allowed, nested, relative, other_tool), ({}, {}, {}, {}))
        self.assertEqual(denied['hookSpecificOutput']['permissionDecision'], 'deny')
        self.assertIn('本次任务只能修改这些目录里的文件：output', denied['hookSpecificOutput']['permissionDecisionReason'])
        self.assertEqual(sneaky['hookSpecificOutput']['permissionDecision'], 'deny', '用 .. 绕出去也不行')
        untouched = SimpleNamespace(hooks=None)
        attach_write_scope_hook(untouched, ClaudeConfig(cwd=folder))
        self.assertIsNone(untouched.hooks, '没有设可写范围就不挂钩子')


class _Runner:
    """共享运行器的最小假件：排进来的请求都记下；在飞时 is_running 为真。"""
    def __init__(self):
        self.requests, self.is_running, self.cancelled = [], False, False
    def run(self, **request):
        self.requests.append(request)
        self.is_running = True
        return True
    def finish(self, index, code=0, error=''):
        self.is_running = False
        self.requests[index]['on_finished'](code, error)


def synchronous(work, done, failed):
    try:
        done(work())
    except Exception as problem:
        failed(str(problem))
    return object()


class OutputSyncControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ui.widgets.markdown_preview  # noqa: F401
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name).resolve()
        (self.project/'output').mkdir()
        (self.project/'output/开发设计文档.md').write_text('# 设计\n', encoding='utf-8')
        self.runner = _Runner()
        for mocked in (patch('ui.work_products.output_sync.run_cpu', synchronous),
                       patch('core.ai_module.client.is_claude_running', return_value=False),
                       patch('ui.widgets.markdown_preview.MarkdownPreview', FakePreview)):
            mocked.start()
            self.addCleanup(mocked.stop)
        self.controller = OutputSyncController(lambda: self.runner)
        self.status = []
        self.controller.status.connect(lambda project, text: self.status.append(text))
        self.addCleanup(self.controller.shutdown)

    def test_code_changes_start_one_sync_run_scoped_to_the_output_folder(self):
        self.assertTrue(self.controller.note_run(str(self.project), [str(self.project/'src/app.py'), str(self.project/'output/开发设计文档.md')]))
        self.assertEqual(self.status[-1], '代码有改动（1 个文件），稍后把产出文档同步到最新。')
        self.assertTrue(self.controller._timer.isActive(), '先等一会儿：接连结束的几条 run 合并成一次同步')
        self.controller._run_pending()
        (request,) = self.runner.requests
        self.assertEqual((request['cwd'], request['run_label'], request['fresh_session'], request['assistant']),
                         (str(self.project), SYNC_LABEL, True, None), '同步跑在自己的会话里，不占项目主线')
        self.assertEqual(request['tools'], list(SYNC_TOOLS))
        self.assertTrue(set(SYNC_DISALLOWED) <= set(request['disallowed_tools']), '命令类工具一律不给')
        self.assertEqual(request['write_scope'], (str(self.project/'output'),))
        self.assertEqual(request['max_turns'], 40)
        self.assertEqual(request['permission_mode'], 'acceptEdits')
        self.assertIsNone(request['skills'], '同步文档用不着技能')
        self.assertIn('只依据读到的代码事实更新文档', request['system_prompt'])
        self.assertIn('- src/app.py', request['prompt'])
        self.assertNotIn('开发设计文档.md）', request['prompt'].split('## 产出目录现有的 Markdown 文档')[0])
        request['on_result']('- 已更新 开发设计文档.md 的「接口契约」一节\n- 没有其它需要更新的内容')
        self.runner.finish(0)
        logged = (self.project/'.worknode/ai_out/products/output-sync.md').read_text(encoding='utf-8')
        self.assertIn(SYNC_LABEL + '（1 个文件的改动）', logged)
        self.assertIn('已更新 开发设计文档.md 的「接口契约」一节', logged)
        self.assertTrue(self.status[-1].startswith('产出文档已同步。- 已更新'), self.status[-1])
        self.assertFalse(self.controller._timer.isActive())

    def test_documents_and_work_files_do_not_trigger_and_the_switch_stops_it(self):
        self.assertFalse(self.controller.note_run(str(self.project), [str(self.project/'output/a.md')]))
        self.assertFalse(self.controller.note_run(str(self.project), [str(self.project/'.worknode/schedule.md')]))
        self.assertFalse(self.controller.note_run('', ['src/app.py']))
        self.controller.set_enabled(str(self.project), False)
        self.assertFalse(self.controller.note_run(str(self.project), ['src/app.py']), '关掉开关后代码改动不再触发')
        self.assertFalse(self.controller.enabled(str(self.project)))
        self.assertEqual(read_product_settings(str(self.project)).auto_sync, False, '开关是项目设置')
        self.controller.set_enabled(str(self.project), True)
        self.assertTrue(self.controller.note_run(str(self.project), ['src/app.py']))
        self.controller._run_pending()
        self.assertEqual(len(self.runner.requests), 1)

    def test_sync_waits_while_the_project_is_still_running_and_merges_later_changes(self):
        self.controller.note_run(str(self.project), ['src/a.py'])
        with patch('core.ai_module.client.is_claude_running', return_value=True):
            self.controller._run_pending()
        self.assertEqual(self.runner.requests, [], '项目里还有 AI 在跑（流水线的下一个节点要起了）：先等')
        self.assertTrue(self.controller._timer.isActive())
        self.controller.note_run(str(self.project), ['src/b.py'])
        self.controller._run_pending()
        self.assertIn('- src/a.py', self.runner.requests[0]['prompt'])
        self.assertIn('- src/b.py', self.runner.requests[0]['prompt'], '等的那一会儿里又有改动：合成一次')
        self.controller.note_run(str(self.project), ['src/c.py'])
        self.assertFalse(self.controller.start(str(self.project)), '上一次同步还没结束：不叠着跑')
        self.runner.finish(0)
        self.assertTrue(self.controller._timer.isActive(), '同步期间的改动在收尾后排上')

    def test_stopped_or_failed_sync_is_reported_and_written_down(self):
        self.controller.start(str(self.project))
        request = self.runner.requests[0]
        self.assertIn('没有给出具体的改动清单', request['prompt'])
        self.runner.cancelled = True
        self.runner.finish(0)
        self.assertTrue(self.status[-1].startswith('产出文档同步未完成：任务已停止。'), self.status[-1])
        self.runner.cancelled = False                     # 真运行器每起一条 run 都会复位取消标志
        self.controller.start(str(self.project))
        self.runner.finish(1, 1, '网关 502')
        self.assertIn('未完成：网关 502', (self.project/'.worknode/ai_out/products/output-sync.md').read_text(encoding='utf-8'))

    def test_other_formats_get_a_markdown_twin_before_the_sync(self):
        from docx import Document
        document = Document()
        document.add_heading('测试报告', 0)
        document.add_paragraph('登录功能正常')
        document.save(str(self.project/'output/测试报告.docx'))
        self.controller.start(str(self.project))
        twin = self.project/'output/测试报告.md'
        self.assertTrue(twin.is_file(), '其它格式文档不动，补一份内容一样的 Markdown')
        self.assertIn('登录功能正常', twin.read_text(encoding='utf-8'))
        self.assertTrue((self.project/'output/测试报告.docx').is_file())
        self.assertIn('output/测试报告.md', self.runner.requests[0]['prompt'], '补出来的 Markdown 一起交给同步')
        self.assertTrue(any('已为 1 份其它格式文档补了 Markdown' in line for line in self.status))

    def test_nothing_to_do_when_the_output_folder_has_no_markdown(self):
        (self.project/'output/开发设计文档.md').unlink()
        self.controller.start(str(self.project))
        self.assertEqual(self.runner.requests, [])
        self.assertEqual(self.status[-1], '产出目录下没有 Markdown 文档，没有需要同步的内容。')

    def test_record_window_shows_the_log_of_the_project(self):
        from ui.work_products.output_sync import log_path
        log_path(self.project).parent.mkdir(parents=True)
        log_path(self.project).write_text('# 记录\n\n- 第一次同步\n', encoding='utf-8')
        with patch('ui.widgets.markdown_preview.MarkdownPreview', FakePreview):
            self.controller.show_output(str(self.project))
            preview = self.controller._window.layout().itemAt(0).widget()
            self.assertEqual(preview.text, '# 记录\n\n- 第一次同步\n')
            self.assertEqual(preview.project_path, str(self.project))


class MainWindowWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ui.widgets.markdown_preview  # noqa: F401
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_a_finished_run_hands_its_changed_files_to_the_sync_controller(self):
        from PyQt6.QtWidgets import QMainWindow
        from ui.main_window import MainWindow
        window = MainWindow.__new__(MainWindow)
        QMainWindow.__init__(window)
        self.addCleanup(window.deleteLater)
        window.append_log = Mock()
        plugin = SimpleNamespace(call=Mock(return_value=True))
        window._plugin_pages = {'products': plugin}
        project = str(Path(tempfile.gettempdir()))
        ctx = SimpleNamespace(ai_out_project_dir=project)
        MainWindow._note_output_sync(window, ctx, SimpleNamespace(changed_files=['E:/p/src/app.py'], label='任务'))
        plugin.call.assert_called_once_with('on_run_finished', project, ['E:/p/src/app.py'], '任务')
        MainWindow._note_output_sync(window, SimpleNamespace(ai_out_project_dir=None),
                                     SimpleNamespace(changed_files=['x.py'], label='任务'))
        MainWindow._note_output_sync(window, ctx, SimpleNamespace(changed_files=[], label='任务'))
        MainWindow._note_output_sync(window, ctx, SimpleNamespace(changed_files=['x.py'], label=SYNC_LABEL))
        self.assertEqual(plugin.call.call_count, 2, '无工作空间或没改文件不广播；插件自行过滤同步任务')
        plugin.call.assert_called_with('on_run_finished', project, ['x.py'], SYNC_LABEL)
        plugin.call.side_effect = RuntimeError('坏了')
        MainWindow._note_output_sync(window, ctx, SimpleNamespace(changed_files=['x.py'], label='任务'))
        window.append_log.assert_called_once_with('[产出文档同步] 触发失败: 坏了\n')

    def test_changed_files_are_collected_while_the_run_is_alive_and_notified_when_it_ends(self):
        from ui.main_window import MainWindow
        self.assertIn('rs.changed_files.append', inspect.getsource(MainWindow._handle_code_change))
        self.assertIn('self._note_output_sync(ctx, rs)', inspect.getsource(MainWindow._handle_ai_finished))


if __name__ == '__main__':
    unittest.main()
