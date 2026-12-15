"""Explicit directory selection, persistence, and document browser transitions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog

from core.project.product_document_sources import (
    read_directory_selection, save_directory_selection, selection_path,
)
from core.project.product_documents import list_product_documents, scan_markdown_files
from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.document_directories import DocumentDirectoriesDialog
from ui.work_products.panel import WorkProductsPanel


class DocumentSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.project = self.base / 'project'
        self.project.mkdir()
        for name, replacement in (
            ('ui.work_products.doc_page.MarkdownPreview', FakePreview),
            ('ui.work_products.artifacts_page.MarkdownPreview', FakePreview),
            ('ui.pr_review_panel.MarkdownPreview', FakePreview),
            ('ui.work_products.doc_page.run_cpu', lambda *a: None),
            ('ui.work_products.pr_loader.PrLoader.start', lambda *a: None),
            ('ui.work_products.document_loader.run_cpu', synchronous_document_scan),
        ):
            mocked = patch(name, replacement)
            mocked.start()
            self.addCleanup(mocked.stop)

    def write(self, relative, body='# Document\n'):
        path = self.base / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')
        return path

    def save(self, *directories):
        return save_directory_selection(str(self.project), [str(path) for path in directories])

    def page(self, runner=None):
        page = DocPageWidget('requirements', ai_runner=runner)
        self.addCleanup(page.close)
        page.set_project(str(self.project), 'project')
        return page

    def dialog(self):
        dialog = DocumentDirectoriesDialog(str(self.project))
        self.addCleanup(dialog.close)
        return dialog

    @staticmethod
    def paths(page):
        return {page.file_list.item(row).data(Qt.ItemDataRole.UserRole) for row in range(page.file_list.count())}

    def test_unconfigured_project_loads_root_and_output_locations_without_descending(self):
        root_file = self.write('project/README.md')
        legacy = self.write('project/docs/requirements/generated.md')
        output = self.write('project/output/requirements/generated.md')
        self.write('project/notes/nested.md')
        self.write('project/output/requirements/nested/other.md')
        expected = {str(root_file), str(legacy), str(output)}
        with patch('core.project.product_documents.scan_markdown_files', wraps=scan_markdown_files) as scan:
            self.assertEqual({entry.path for entry in list_product_documents(str(self.project), 'requirements')}, expected)
            page = self.page()
            page.refresh_files()
            self.assertEqual({call.args[0] for call in scan.call_args_list},
                             {str(self.project), str(output.parent.parent), str(output.parent), str(legacy.parent)})
            self.assertTrue(all(not call.kwargs for call in scan.call_args_list))
        self.assertEqual(self.paths(page), expected)
        self.assertEqual(page.directory_picker.refresh(), (str(self.project),))
        self.assertEqual(self.dialog().directories(), [str(self.project)])
        self.assertFalse(selection_path(str(self.project)).exists())
        self.assertTrue(page.directory_picker.button.isEnabled())
        page.set_project('', '')
        self.assertFalse(page.directory_picker.button.isEnabled())
        self.assertEqual(read_directory_selection('').directories, ())

    def test_earlier_saved_selections_gain_root_and_later_explicit_changes_are_preserved(self):
        notes = self.write('project/notes/README.md').parent
        path = selection_path(str(self.project))
        path.parent.mkdir()
        for earlier in ([], ['notes'], ['.', 'notes']):
            with self.subTest(earlier=earlier):
                raw = json.dumps(dict(version=1, directories=earlier))
                path.write_text(raw, encoding='utf-8')
                selected = read_directory_selection(str(self.project))
                expected = (str(self.project), str(notes)) if earlier else (str(self.project),)
                self.assertEqual(selected.directories, expected)
                self.assertEqual(path.read_text('utf-8'), raw)
                saved = self.save(notes)
                self.assertEqual(read_directory_selection(str(self.project)), saved)
                self.assertEqual(saved.directories, (str(notes),))
        self.save()
        self.assertEqual(read_directory_selection(str(self.project)).directories, ())

    def test_switching_to_an_unconfigured_project_defaults_to_its_own_root(self):
        first = self.write('project/README.md')
        second = self.write('second/README.md')
        self.write('second/subdirectory/not-selected.md')
        page = self.page()
        page.file_list.setCurrentRow(0)
        page.set_project(str(second.parent), 'second')
        self.assertEqual(self.paths(page), {str(second)})
        self.assertEqual(page.directory_picker.refresh(), (str(second.parent),))
        self.assertEqual(read_directory_selection(str(self.project)).directories, (str(first.parent),))

    def test_selected_levels_include_external_and_uppercase_but_not_unselected_children(self):
        root = self.write('project/README.md')
        child = self.write('project/notes/说明.MD')
        external = self.write('external/README.md')
        self.write('project/notes/deep/not-selected.md')
        self.write('project/other/not-selected.md')
        legacy = self.write('project/docs/requirements/previous-deliverable.md')
        self.write('project/.claude/not-selected.md')
        self.write('project/.worknode/not-selected.md')
        self.write('project/notes/not-markdown.txt')
        selected = self.save(self.project, child.parent, external.parent, self.project / '.', self.project / 'missing')
        self.assertEqual(len(selected.directories), 4)
        self.assertEqual(read_directory_selection(str(self.project)), selected)
        stored = json.loads(selection_path(str(self.project)).read_text('utf-8'))['directories']
        self.assertEqual(stored[:3], ['.', 'notes', str(external.parent)])
        for kind in ('requirements', 'design', 'artifacts'):
            entries = list_product_documents(str(self.project), kind)
            expected = {str(root), str(child), str(external)}
            if kind == 'requirements':
                expected.add(str(legacy))
            self.assertEqual({entry.path for entry in entries}, expected)
            self.assertEqual(next(entry.name for entry in entries if entry.path == str(child)), 'notes/说明.MD')
            self.assertEqual(next(entry.name for entry in entries if entry.path == str(external)), str(external))
        self.assertEqual(read_directory_selection(str(external.parent)).directories, (str(external.parent),))

    def test_internal_directories_cannot_be_selected_explicitly(self):
        for relative in ('.worknode', '.claude', 'notes/.CLAUDE/nested'):
            with self.subTest(relative=relative), self.assertRaises(ValueError):
                self.save(self.project / relative)
        self.assertFalse(selection_path(str(self.project)).exists())

    def test_dialog_changes_apply_once_cancel_leaves_saved_selection_unchanged(self):
        first = self.write('project/first/a.md').parent
        second = self.write('project/second/b.md').parent
        self.save(first)
        baseline = selection_path(str(self.project)).read_bytes()
        dialog = self.dialog()
        dialog.add_directories([str(second), str(first)])
        self.assertEqual(dialog.directories(), [str(first), str(second)])
        dialog.list.item(0).setSelected(True)
        dialog.remove()
        self.assertEqual(dialog.directories(), [str(second)])
        dialog.reject()
        self.assertEqual(selection_path(str(self.project)).read_bytes(), baseline)
        dialog = self.dialog()
        dialog.add_directories([str(second)])
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(self.dialog().directories(), [str(first), str(second)])
        cleared = self.dialog()
        cleared.clear_button.click()
        cleared.save()
        self.assertEqual(read_directory_selection(str(self.project)).directories, ())

    def test_dialog_uses_existing_multi_directory_picker_with_current_project(self):
        first = self.write('project/notes/a.md').parent
        second = self.write('external/b.md').parent
        dialog = self.dialog()
        with patch('ui.work_products.document_directories.DirectoryMultiSelectDialog') as factory:
            factory.return_value.exec.return_value = QDialog.DialogCode.Accepted
            factory.return_value.paths.return_value = [str(first), str(second)]
            dialog.add_button.click()
            factory.assert_called_once_with(str(self.project), dialog, within_project=False)
        self.assertEqual(dialog.directories(), [str(self.project), str(first), str(second)])
        self.assertEqual(read_directory_selection(str(self.project)).directories, (str(self.project),))

    def test_save_conflict_keeps_current_choices_and_does_not_overwrite_other_editor(self):
        first = self.write('project/first/a.md').parent
        second = self.write('project/second/b.md').parent
        self.save(first)
        dialog = self.dialog()
        dialog.add_directories([str(second)])
        self.save(second)
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertIn('目录未保存', dialog.error.text())
        self.assertEqual(dialog.directories(), [str(first), str(second)])
        self.assertEqual(read_directory_selection(str(self.project)).directories, (str(second),))

    def test_damaged_config_fails_closed_and_can_be_replaced_in_picker(self):
        path = selection_path(str(self.project))
        path.parent.mkdir()
        path.write_text('{broken', encoding='utf-8')
        page = self.page()
        self.assertEqual(self.paths(page), set())
        self.assertEqual(page.count_label.text(), '加载文档失败')
        self.assertIn('有误', page.directory_picker.summary.text())
        dialog = self.dialog()
        self.assertIn('重新选择', dialog.error.text())
        dialog.add_directories([str(self.project)])
        dialog.save()
        self.assertEqual(read_directory_selection(str(self.project)).directories, (str(self.project),))

    def test_applying_selection_refreshes_all_constructed_document_pages(self):
        first = self.write('project/one/a.md')
        second = self.write('project/two/b.md')
        self.save(first.parent)
        panel = WorkProductsPanel()
        self.addCleanup(panel.close)
        panel.project_combo.addItem('project', str(self.project))
        panel.project_combo.setCurrentIndex(0)
        for kind in ('requirements', 'design', 'artifacts'):
            panel._enter_page(kind)
        pages = [getattr(page, 'doc_page', page) for page in panel._pages.values()]
        for page in pages:
            self.assertEqual(self.paths(page), {str(first)})
            page.file_list.setCurrentRow(0)

        def apply(dialog):
            dialog.list.clear()
            dialog.add_directories([str(second.parent)])
            dialog.save()
            return dialog.result()

        with patch.object(DocumentDirectoriesDialog, 'exec', apply):
            pages[0].directory_picker.button.click()
        for page in pages:
            self.assertEqual(self.paths(page), {str(second)})
            self.assertEqual(page._current_file, '')
            self.assertIn(str(second.parent), page.directory_picker.summary.toolTip())

    def test_clearing_directories_invalidates_an_outstanding_load(self):
        source = self.write('project/one/a.md')
        self.save(source.parent)
        page = self.page()
        page.file_list.setCurrentRow(0)
        pending = []
        with patch('ui.work_products.document_loader.run_cpu',
                   side_effect=lambda fn, ready, failed: pending.append((fn, ready, failed)) or object()):
            page.refresh_files()
            self.save()
            page.directory_picker.changed.emit(str(self.project))
            self.assertEqual(self.paths(page), set())
            pending[0][1](pending[0][0]())
            pending[0][2]('stale failure')
        self.assertEqual(self.paths(page), set())
        self.assertEqual(page._current_file, '')
        self.assertIn('选择目录', page.preview.text)
        self.assertEqual(page.count_label.text(), '暂无文档')

    def test_ai_output_is_visible_without_changing_directory_selection(self):
        self.save(self.project)
        runner = FakeRunner()
        page = self.page(runner)
        messages = []
        page.status_changed.connect(messages.append)
        page._on_generate_confirmed('Generate', 'acceptEdits', {})
        created = self.write('project/output/requirements/generated.md')
        runner.request['on_finished'](0, '')
        self.assertEqual(self.paths(page), {str(created)})
        self.assertEqual(read_directory_selection(str(self.project)).directories, (str(self.project),))
        self.assertFalse(any('添加生成目录' in message for message in messages))

    def test_new_document_uses_selected_directory_and_cancel_does_not_write(self):
        first = self.write('project/one/existing.md').parent
        second = self.write('external/existing.md').parent
        self.save(first, second)
        page = self.page()
        with patch('ui.work_products.doc_page.QInputDialog.getItem', return_value=(str(second), True)), \
             patch('ui.work_products.doc_page.QInputDialog.getText', return_value=('新文档', True)):
            page._on_new_doc()
        created = second / '新文档.md'
        self.assertTrue(created.is_file())
        self.assertEqual(page._current_file, str(created))
        self.assertIn(str(created), self.paths(page))
        page._current_file = ''
        with patch('ui.work_products.doc_page.QInputDialog.getItem', return_value=('', False)), \
             patch('ui.work_products.doc_page.QInputDialog.getText') as title:
            page._on_new_doc()
            title.assert_not_called()
        self.assertEqual(list(second.glob('新文档*.md')), [created])


if __name__ == '__main__':
    unittest.main()
