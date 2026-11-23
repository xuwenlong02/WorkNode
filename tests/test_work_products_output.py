"""Work-product output survives new pages and stays attached to its original project."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtWidgets import QApplication

from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan
from ui.main_window import MainWindow
from ui.project_workspace import ProjectWorkspace
from ui.work_products.doc_page import DocPageWidget


class OutputPreview(FakePreview):
    def append_markdown(self, text):
        self.text += text

    def set_active_run(self, _run):
        return ''

    def append_action_placeholder(self, *_args):
        pass

    def append_action_result(self, *_args, **_kwargs):
        pass


class ProductOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for replacement in (
            patch('ui.work_products.doc_page.MarkdownPreview', OutputPreview),
            patch('ui.work_products.doc_page.run_cpu', return_value=None),
            patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.host = SimpleNamespace(append_log=Mock(), _maybe_raise_ai_dock=Mock(),
                                    _ws_alive=lambda ctx: True, _code_change_meta={})
        for name in ('_persist_ai_text', '_display_ai', '_begin_run_group', '_end_run_group',
                     '_handle_ai_output', '_handle_ai_error', '_take_run', '_set_output_phase'):
            setattr(self.host, name, getattr(MainWindow, name).__get__(self.host))
        self.host._is_task_tool_summary = MainWindow._is_task_tool_summary
        self.ctx = ProjectWorkspace('_products', None, lightweight=True)

    def page(self, kind='requirements', root=None, runner=None):
        root = root or self.root
        root.mkdir(parents=True, exist_ok=True)
        page = DocPageWidget(kind, ai_runner=runner)
        self.addCleanup(page.close)
        page.set_project(str(root), root.name)
        return page

    def begin(self, output, label='生成文档'):
        run = self.ctx.begin_run(output_widget=output, label=label)
        self.host._begin_run_group(self.ctx, run)
        return run

    def test_all_three_pages_restore_analysis_tools_summary_errors_and_groups_without_session_id(self):
        for kind in ('requirements', 'design', 'artifacts'):
            with self.subTest(kind=kind):
                page = self.page(kind)
                self.assertIsNone(page.ai_output)
                self.assertFalse(page._ai_output_file().exists())
                output = page._ensure_ai_output()
                run = self.begin(output)
                for text, category in (('分析记录', 'assistant'), ('Read: README.md', 'tool_use(read1)'),
                                       ('OK\n工具输出', 'tool_result(read1)'), ('完成结论', 'success')):
                    self.host._handle_ai_output(self.ctx, run.run_id, text, category)
                self.host._handle_ai_error(self.ctx, run.run_id, '验证失败详情')
                self.host._end_run_group(self.ctx, output, run, run.run_id, 'halted')
                self.ctx.finish_run(run.run_id)
                path = Path(output._ai_output_path)
                saved = path.read_text(encoding='utf-8')
                page.close()
                restored = self.page(kind)
                self.assertIsNotNone(restored.ai_output)
                self.assertEqual(restored.ai_output.text, saved)
                for text in ('分析记录', 'Read: README.md', '工具输出', '完成结论', '验证失败详情', 'AI_RUN:', '/AI_RUN halted'):
                    self.assertIn(text, saved)
                self.assertEqual(restored.ai_output.project_path, str(self.root))
                self.assertEqual(restored.tabs.tabText(restored.tabs.indexOf(restored.ai_output)), '✨ AI 输出')
                self.assertNotIn(str(path), {restored.file_list.item(i).data(256)
                                            for i in range(restored.file_list.count())})
                next_run = self.begin(restored.ai_output, '继续生成')
                self.host._handle_ai_output(self.ctx, next_run.run_id, '后续结论', 'success')
                updated = path.read_text(encoding='utf-8')
                self.assertTrue(updated.startswith(saved))
                self.assertEqual(updated.count('完成结论'), 1)
                self.assertIn('后续结论', updated)

    def test_project_switch_preserves_background_target_and_releases_idle_views(self):
        runner = FakeRunner()
        page = self.page(runner=runner)
        original = page._ensure_ai_output()
        run = self.begin(original)
        runner.output_widget, runner.is_running = original, True
        other = self.root/'other'
        other.mkdir()
        page.set_project(str(other), 'Other')
        self.assertIsNone(page.ai_output)
        second = page._ensure_ai_output()
        self.host._handle_ai_output(self.ctx, run.run_id, '原项目后台输出', 'assistant')
        self.assertIn('原项目后台输出', Path(original._ai_output_path).read_text(encoding='utf-8'))
        self.assertNotIn('原项目后台输出', second.text)
        self.assertEqual(original.project_path, str(self.root))
        self.assertFalse(Path(second._ai_output_path).exists())
        page.set_project(str(self.root), 'Original')
        self.assertIs(page.ai_output, original)
        self.assertEqual(len(page._ai_outputs), 1)
        page.set_project(str(other), 'Other')
        runner.output_widget, runner.is_running = None, False
        runner.state_changed.emit(False)
        self.assertFalse(page._ai_outputs)
        page.set_project(str(self.root), 'Original')
        self.assertIsNot(page.ai_output, original)
        self.assertIn('原项目后台输出', page.ai_output.text)
        page.set_project('', '')
        self.assertIsNone(page.ai_output)
        self.assertFalse(page._ai_outputs)
        self.assertIsNone(page._ensure_ai_output())

    def test_save_failure_is_visible_and_does_not_interrupt_output(self):
        page = self.page()
        messages = []
        page.status_changed.connect(messages.append)
        output = page._ensure_ai_output()
        run = self.ctx.begin_run(output_widget=output)
        with patch('core.ai_module.ai_output.append_output_file', side_effect=OSError('disk full')):
            self.host._display_ai(self.ctx, '仍显示输出', run.run_id)
            self.host._display_ai(self.ctx, '后续输出', run.run_id)
        self.assertEqual(output.text, '仍显示输出后续输出')
        self.assertEqual(len(messages), 1)
        self.assertIn('AI 输出保存失败', messages[0])
        self.assertIn('disk full', messages[0])
        self.host.append_log.assert_called_once()


if __name__ == '__main__':
    unittest.main()
