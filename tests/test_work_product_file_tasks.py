"""Ctrl-click batches target files independently of previews, reviews, and generation."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QListWidgetItem
from core.documents.template_outputs import default_output_dir
from ui.components.checkable_file_list import CheckableFileList
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.code_map_page import CodeMapPage
from ui.work_products.artifacts_page import ArtifactsPage
from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan
from tests.test_products_features_ui import FakeCanvas, FakeFileHost


def target_paths(prompt):
    tail = prompt.split('## 勾选的文件', 1)[1].split('\n', 1)[1]
    return json.JSONDecoder().raw_decode(tail)[0]


class FileTaskTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.paths = [self.root/name for name in ('first.md', 'second.md', 'third.md')]
        for path in self.paths:
            path.write_text('# ' + path.stem + '\n', encoding='utf-8')

    def add(self, view, paths):
        for path in paths:
            item = QListWidgetItem(Path(path).name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            view.addItem(item)
        view.finish_reload()

    def click(self, view, row, *, ctrl=False, checkbox=False):
        rect = view.visualItemRect(view.item(row))
        point = QPoint(rect.left()+8, rect.center().y()) if checkbox else rect.center()
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier if ctrl else Qt.KeyboardModifier.NoModifier, point)

    def test_plain_click_is_single_ctrl_click_adds_or_removes_and_checkbox_does_not_toggle_twice(self):
        view = CheckableFileList()
        self.addCleanup(view.close)
        self.add(view, self.paths)
        view.resize(450, 220)
        view.show()
        QTest.qWait(10)
        self.click(view, 0)
        self.assertEqual(view.checked_paths(), [str(self.paths[0])])
        self.click(view, 1, ctrl=True)
        self.assertEqual(view.checked_paths(), [str(path) for path in self.paths[:2]])
        self.click(view, 2)
        self.assertEqual(view.checked_paths(), [str(self.paths[2])])
        self.click(view, 0, ctrl=True, checkbox=True)
        self.assertEqual(set(view.checked_paths()), {str(self.paths[0]),str(self.paths[2])})
        self.click(view, 2, ctrl=True)
        self.assertEqual(view.checked_paths(), [str(self.paths[0])])
        view.set_preview_item(view.item(1))
        self.assertEqual(view.checked_paths(), [str(self.paths[0])])
        QTest.keyClick(view, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(view.checked_paths()), 3)

    def test_refresh_and_rename_preserve_batch_but_project_switch_clears_it(self):
        view = CheckableFileList()
        self.addCleanup(view.close)
        view.set_scope('first-project')
        self.add(view, self.paths)
        view.item(0).setCheckState(Qt.CheckState.Checked)
        view.item(1).setCheckState(Qt.CheckState.Checked)
        renamed = self.root/'renamed.md'
        view.retarget(str(self.paths[0]), str(renamed))
        view.clear()
        self.add(view, [renamed, self.paths[1]])
        self.assertEqual(set(view.checked_paths()), {str(renamed),str(self.paths[1])})
        view.set_scope('other-project')
        self.assertEqual(view.checked_paths(), [])
        view.clear()
        self.add(view, self.paths)
        self.assertEqual(view.checked_paths(), [])

    def test_document_row_and_checkbox_clicks_use_ctrl_for_multiple_files(self):
        page, _runner = self.doc_page('requirements')
        page.resize(1000, 700)
        page.show()
        QTest.qWait(10)
        rows = {page.file_list.item(row).data(Qt.ItemDataRole.UserRole): row for row in range(page.file_list.count())}
        self.click(page.file_list, rows[str(self.paths[0])])
        rect = page.file_list.visualItemRect(page.file_list.item(rows[str(self.paths[1])]))
        QTest.mouseClick(page.file_list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         QPoint(rect.left()+12, rect.top()+14))
        self.assertEqual(len(page.file_list.checked_paths()), 2)
        self.assertEqual(len(page.file_list.selectedItems()), 2)
        page._open_file(str(self.paths[2]))
        self.assertEqual(len(page.file_list.checked_paths()), 2)
        self.assertEqual(len(page.file_list.selectedItems()), 2)
        self.click(page.file_list, rows[str(self.paths[2])])
        self.assertEqual(page.file_list.checked_paths(), [str(self.paths[2])])

    def doc_page(self, kind):
        for context in (patch('ui.work_products.doc_page.MarkdownPreview', FakePreview),
                        patch('ui.work_products.doc_page.run_cpu', return_value=None),
                        patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan)):
            context.start();self.addCleanup(context.stop)
        runner = FakeRunner()
        page = DocPageWidget(kind, ai_runner=runner)
        self.addCleanup(page.close)
        page.set_project(str(self.root), 'project')
        page.ai_assistant.request_execution = Mock()
        return page, runner

    def check_paths(self, view, paths):
        for row in range(view.count()):
            if view.item(row).data(Qt.ItemDataRole.UserRole) in {str(path) for path in paths}:
                view.item(row).setCheckState(Qt.CheckState.Checked)

    def test_all_document_categories_modify_a_batch_without_reviews_and_keep_the_preview(self):
        for kind in ('requirements', 'design', 'artifacts'):
            with self.subTest(kind=kind):
                page, runner = self.doc_page(kind)
                self.check_paths(page.file_list, self.paths[:2])
                page._open_file(str(self.paths[2]))
                self.assertFalse(page.review.mode.isChecked())
                self.assertFalse(page.review.comments)
                page._on_ai()
                self.assertFalse(hasattr(runner, 'request'))
                callback = page.ai_assistant.request_execution.call_args.args[1]
                callback('统一补充接口说明', 'acceptEdits', {'provider':'chatgpt'})
                self.assertEqual(set(target_paths(runner.request['prompt'])), {str(path) for path in self.paths[:2]})
                self.assertFalse(runner.request.get('readonly_task', False))
                self.assertNotIn('唯一目标文档', runner.request['prompt'])
                self.paths[0].write_text('# Updated first\n', encoding='utf-8')
                self.paths[1].write_text('# Updated second\n', encoding='utf-8')
                runner.request['on_finished'](0, '')
                self.assertEqual(page._current_file, str(self.paths[2]))
                self.assertEqual(len(page.file_list.checked_paths()), 2)

    def test_explicit_file_names_are_supported_without_checks_and_review_errors_do_not_block(self):
        page, runner = self.doc_page('design')
        page.review.error = 'broken optional notes'
        page.review.sync_state()
        self.assertTrue(page.btn_generate.isEnabled())
        page._on_generate_confirmed('修改 first.md 和 second.md 的标题', 'acceptEdits', {})
        self.assertIn('修改 first.md 和 second.md', runner.request['prompt'])
        self.assertNotIn('文档唯一可写位置', runner.request['prompt'])
        self.assertNotIn('只写 开发设计文档.md', runner.request['prompt'])

    def test_generated_file_modification_needs_no_template_or_new_destination(self):
        # 产出目录里的文件（按模板生成的、或用户放进去的）出现在文档页清单里，勾选后照常交给 AI 修改
        runner = FakeRunner()
        with (patch('ui.work_products.doc_page.MarkdownPreview', FakePreview),
              patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan)):
            page = DocPageWidget('requirements', ai_runner=runner, editor_factory=FakeFileHost)
            self.addCleanup(page.shutdown)
            page.set_project(str(self.root), 'project')
            output = default_output_dir(self.root)
            output.mkdir(parents=True, exist_ok=True)
            for path in self.paths[:2]:
                (output/path.name).write_text('# generated\n', encoding='utf-8')
            page.refresh_files()
            listed = [page.file_list.item(row).data(Qt.ItemDataRole.UserRole) for row in range(page.file_list.count())]
            self.assertIn(str(output/self.paths[0].name), listed, '产出目录始终在清单里')
            page.file_list.set_checked_paths([str(output/path.name) for path in self.paths[:2]])
            page._on_generate_confirmed('一起修正格式', 'acceptEdits', {})
            self.assertEqual(len(target_paths(runner.request['prompt'])), 2)
            self.assertFalse(runner.request.get('readonly_task', False))

    def test_code_map_file_task_is_writable_and_separate_from_architecture_analysis(self):
        runner = FakeRunner()
        with patch('ui.work_products.code_map_page.run_cpu', return_value=None), \
                patch('ui.work_products.code_map_page.MarkdownPreview', FakePreview):
            page = CodeMapPage(ai_runner=runner, canvas_factory=FakeCanvas)
            self.addCleanup(page.close)
            page.set_project(str(self.root))
            page._busy = False
            page.ai_assistant.request_execution = Mock()
            page.modify_files()
            callback = page.ai_assistant.request_execution.call_args.args[1]
            callback('修改 first.md 和 second.md', 'acceptEdits', {})
            self.assertIn('first.md 和 second.md', runner.request['prompt'])
            self.assertFalse(runner.request.get('readonly_task', False))

    def test_artifacts_ai_entry_is_available_on_pr_and_output_tabs(self):
        runner = FakeRunner()
        with patch('ui.work_products.doc_page.MarkdownPreview', FakePreview), \
                patch('ui.work_products.artifacts_page.MarkdownPreview', FakePreview), \
                patch('ui.pr_review_panel.MarkdownPreview', FakePreview), \
                patch('ui.work_products.doc_page.run_cpu', return_value=None), \
                patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan), \
                patch('ui.work_products.pr_loader.PrLoader.start', return_value=None):
            page = ArtifactsPage(ai_runner=runner)
            self.addCleanup(page.close)
            page.set_project(str(self.root), 'project')
            self.check_paths(page.doc_page.file_list, self.paths[:2])
            page.doc_page.ai_assistant.request_execution = Mock()
            for tab in range(1, page.tabs.count()):
                page.tabs.setCurrentIndex(tab)
                page.btn_ai.click()
                callback = page.doc_page.ai_assistant.request_execution.call_args.args[1]
                callback('统一补充接口说明', 'acceptEdits', {})
                self.assertEqual(len(target_paths(runner.request['prompt'])), 2)


if __name__ == '__main__':
    unittest.main()
