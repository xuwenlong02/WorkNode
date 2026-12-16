"""Project-scoped product documents and navigation, without AI or WebEngine."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import sip
from PyQt6.QtCore import QObject, Qt, QUrl, pyqtSignal
from PyQt6.QtWidgets import QApplication, QListWidget, QMenu, QPushButton, QWidget

import ui.widgets.markdown_preview  # noqa: F401
from core.documents.markdown_files import first_heading, scan_markdown_files
from core.project import project_registry
from core.project.product_documents import list_product_documents
from core.project.product_document_sources import save_directory_selection
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.panel import WorkProductsPanel


class FakePreview(QWidget):
    link_activated = pyqtSignal(QUrl)
    archify_open_requested = pyqtSignal(str)
    edit_block_committed = pyqtSignal(str, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project_path = ""
        self.text = ""
        self.scroll = None
        self.sources = {}

    def set_project_path(self, path):
        self.project_path = path

    def set_document_path(self, path):
        self.document_path = path

    def set_markdown(self, text, restore_scroll=None):
        self.text, self.scroll = text, restore_scroll

    def enable_inline_edit(self, image_paste=True):
        self.image_paste = image_paste

    def editable_source(self, index):
        return self.sources.get(index)

    def decode_scroll_restore(self, scroll):
        return scroll

    def inline_edit_commit_failed(self, index):
        raise AssertionError("Unexpected edit failure: " + str(index))


class FakeRunner(QObject):
    state_changed = pyqtSignal(bool)
    is_running = False

    def run(self, **kwargs):
        self.request = kwargs
        return True


def dispose_product_widget(widget):
    # close() only hides the page. Destroy it before a later test restyles all Qt widgets.
    if hasattr(widget, 'shutdown'):
        widget.shutdown()
    widget.close()
    sip.delete(widget)


def synchronous_document_scan(fn, ready, failed):
    try:
        result = fn()
    except Exception as exc:
        failed(str(exc))
    else:
        ready(result)
    return object()


class ProductDocumentsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for patched in (patch("ui.work_products.doc_page.MarkdownPreview", FakePreview),
                        patch("ui.work_products.doc_page.run_cpu", return_value=None),
                        patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan)):
            patched.start()
            self.addCleanup(patched.stop)

    def write(self, relative, text="# Title\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="")
        return path

    def page(self, kind="requirements", project=None, runner=None, directories=None):
        project = project or self.root
        if directories is None:
            directories = [str(project), *(str(project / 'output' / name) for name in ('requirements', 'design', 'artifacts'))]
        save_directory_selection(str(project), directories)
        page = DocPageWidget(kind, ai_runner=runner)
        self.addCleanup(dispose_product_widget, page)
        page.set_project(str(project), "project")
        return page

    @staticmethod
    def rows(page):
        return {page.file_list.item(row).data(Qt.ItemDataRole.UserRole): row
                for row in range(page.file_list.count())}

    def test_all_pages_share_explicit_directories_without_automatic_recursion(self):
        first = self.write("first/README.md")
        uppercase = self.write("first/NOTES.MD")
        nested = self.write("first/subdir/deep/spec.md")
        self.write('first/subdir/not-selected.md')
        self.write("second/not-this-project.md")
        for directory in ('.worknode', '.claude', 'subdir/.worknode', 'subdir/.claude'):
            self.write(f'first/{directory}/nested/not-listed.md')
        requirements = self.write("first/docs/requirements/spec.md")
        design = self.write("first/docs/design/spec.md")
        artifacts = self.write('first/docs/artifacts/report.md')
        for kind, generated in (("requirements", requirements), ("design", design), ('artifacts', artifacts)):
            with self.subTest(kind=kind):
                directories = [str(path) for path in (first.parent, nested.parent, requirements.parent, design.parent, artifacts.parent)]
                page = self.page(kind, first.parent, directories=directories)
                rows = self.rows(page)
                self.assertEqual(set(rows), {str(path) for path in (first, uppercase, nested, requirements, design, artifacts)})
                self.assertEqual(page.file_list.count(), 6)
                nested_item = page.file_list.item(rows[str(nested)])
                self.assertEqual(nested_item.text(), 'spec.md')
                self.assertTrue(nested_item.data(Qt.ItemDataRole.UserRole + 2).startswith('subdir/deep/spec.md'))
                output_item = page.file_list.item(rows[str(generated)])
                root_item = page.file_list.item(rows[str(first)])
                self.assertIn("【生成文档】", output_item.text())
                self.assertTrue(output_item.data(Qt.ItemDataRole.UserRole + 1))
                self.assertNotIn("【生成文档】", root_item.text())
                self.assertFalse(root_item.data(Qt.ItemDataRole.UserRole + 1))

    def test_document_links_use_the_file_directory_and_open_another_product_tab(self):
        source = self.write('docs/design/设计.md', '# 设计\n[细节](细节.md)')
        page = self.page('design')
        page.file_list.setCurrentRow(self.rows(page)[str(source)])
        self.assertEqual(page.preview.document_path, str(source))
        from tests.test_document_links import FakeLinkPage
        page.preview._document_link_receiver.page_factory = FakeLinkPage
        page.preview.link_activated.emit(QUrl.fromLocalFile(str(source.parent / '细节.md')))
        self.assertEqual(page.tabs.count(), 2)
        self.assertIs(page.tabs.widget(0), page.preview)
        self.assertEqual(page.preview.text, '# 设计\n[细节](细节.md)')

    def test_same_named_root_and_generated_documents_open_the_selected_path(self):
        root_file = self.write("spec.md", "# Root document\n")
        generated = self.write("docs/requirements/spec.md", "# Generated document\n")
        page = self.page()
        rows = self.rows(page)
        for path, expected in ((root_file, "# Root document\n"),
                               (generated, "# Generated document\n")):
            output = page._ensure_ai_output()
            page.tabs.setCurrentWidget(output)
            page.file_list.setCurrentRow(rows[str(path)])
            self.assertEqual(page._current_file, str(path))
            self.assertEqual(page.preview.text, expected)
            self.assertIs(page.tabs.currentWidget(), page.preview)

    def test_inline_edit_and_refresh_preserve_root_file_instead_of_same_named_output(self):
        root_file = self.write("spec.md", "# Root document\n")
        generated = self.write("docs/design/spec.md", "# Generated document\n")
        self.write("docs/design/开发设计文档.md")
        page = self.page("design")
        page.file_list.setCurrentRow(self.rows(page)[str(root_file)])
        page.preview.sources = {0: {"kind": "document", "raw": "# Root document\n"}}
        self.assertTrue(page._on_edit_committed("0", "# Edited root\n", "125"))
        self.assertEqual(root_file.read_text("utf-8"), "# Edited root\n")
        self.assertEqual(generated.read_text("utf-8"), "# Generated document\n")
        self.assertEqual(page._current_file, str(root_file))
        self.assertEqual(page.preview.scroll, "125")
        page.set_project(str(self.root), "project")
        self.assertEqual(page._current_file, str(root_file))

    def test_plugin_menu_paste_saves_after_the_selected_duplicate_and_reopens(self):
        from ui.widgets.markdown_preview import MarkdownPreview
        command = '```powershell\nWrite-Output original\n```'
        child = '```gitbash\necho pasted\n```'
        original = '# Design\n\n' + command + '\n\nKeep text\n\n' + command + '\n\nAfter\n'
        target = self.write('design.md', original)
        page = self.page('design')
        page.file_list.setCurrentRow(self.rows(page)[str(target)])
        page.preview.sources = {0: {'kind': 'plugin', 'raw': command, 'nth': 1}}
        page.preview._inline_edit, page.preview._last_render_token = True, 1
        QApplication.clipboard().setText(child)
        with patch.object(QMenu, 'exec', lambda menu, *_: next(a for a in menu.actions() if a.text() == '在此插件后粘贴')):
            MarkdownPreview._on_plugin_context(page.preview, '0', command, -1, '120')
        expected = original[:original.rfind(command)] + command + '\n\n' + child + '\n\nAfter\n'
        self.assertEqual(target.read_text(encoding='utf8'), expected)
        self.assertEqual(page.preview.text, expected)
        self.assertEqual(page.preview.scroll, '120')
        page._open_file(str(target))
        self.assertEqual(page.preview.text, expected)

    def test_switching_project_removes_previous_project_documents(self):
        first = self.write("first/spec.md", "# First\n")
        second = self.write("second/spec.md", "# Second\n")
        page = self.page(project=first.parent)
        page.file_list.setCurrentRow(0)
        save_directory_selection(str(second.parent), [str(second.parent)])
        page.set_project(str(second.parent), "second")
        self.assertEqual(set(self.rows(page)), {str(second)})
        self.assertEqual(page._current_file, "")
        page.file_list.setCurrentRow(0)
        self.assertEqual(page.preview.text, "# Second\n")

    def test_generation_finish_adds_marked_document_and_ignores_old_project_results(self):
        runner = FakeRunner()
        page = self.page(runner=runner)
        page._on_generate_confirmed("Generate requirements", "acceptEdits", {})
        self.assertTrue(runner.request['spec_review_enabled'])
        generated = self.write("docs/requirements/new.md", "# Newly generated\n")
        runner.request["on_finished"](0, "")
        item = page.file_list.item(self.rows(page)[str(generated)])
        self.assertIn("【生成文档】", item.text())
        self.assertEqual(page.preview.text, "# Newly generated\n")
        page._on_generate_confirmed("Another request", "acceptEdits", {'spec_review_enabled': False})
        self.assertFalse(runner.request['spec_review_enabled'])
        second = self.write("second/spec.md", "# Second project\n")
        save_directory_selection(str(second.parent), [str(second.parent)])
        page.set_project(str(second.parent), "second")
        page.file_list.setCurrentRow(0)
        runner.request["on_finished"](0, "")
        self.assertEqual(set(self.rows(page)), {str(second)})
        self.assertEqual(page.preview.text, "# Second project\n")

    def test_artifacts_include_selected_root_and_output_directories(self):
        readme = self.write("README.md")
        output = self.write("docs/artifacts/report.md")
        entries = list_product_documents(str(self.root), "artifacts", directories=[str(self.root), str(output.parent)])
        self.assertEqual({entry.path for entry in entries}, {str(readme), str(output)})

    def test_homepage_contains_entries_without_markdown_browser_or_open_button(self):
        with patch("ui.work_products.panel.load_settings", return_value=SimpleNamespace(workspace_dir=str(self.root))), \
                patch("ui.work_products.panel.project_entries", return_value=[]), \
                patch("core.project.product_documents.scan_markdown_files") as scan:
            panel = WorkProductsPanel()
            self.addCleanup(dispose_product_widget, panel)
            panel.on_show()
            scan.assert_not_called()
            self.assertFalse(panel.findChildren(QListWidget))
            self.assertFalse(any("打开文件" in button.text() for button in panel.findChildren(QPushButton)))

    def test_markdown_scan_is_flat_and_heading_ignores_nested_examples(self):
        root_file = self.write("README.MD", "\ufeff````md\n```\n# Example\n```\n````\n# Real heading\n")
        self.write("subdir/hidden.md")
        self.assertEqual([entry.path for entry in scan_markdown_files(str(self.root))], [str(root_file)])
        self.assertEqual(first_heading(str(root_file)), "Real heading")

    def test_late_background_result_cannot_replace_the_new_project(self):
        first = self.write('first/README.md', '# First\n')
        second = self.write('second/nested/README.md', '# Second\n')
        save_directory_selection(str(second.parents[1]), [str(second.parent)])
        pending = []
        with patch('ui.work_products.document_loader.run_cpu',
                   side_effect=lambda fn, ready, failed: pending.append((fn, ready, failed)) or object()):
            page = self.page(project=first.parent)
            self.assertEqual(page.file_list.count(), 0)
            page.set_project(str(second.parents[1]), 'second')
            self.assertEqual(page.file_list.count(), 0)
            pending[1][1](pending[1][0]())
            self.assertEqual(set(self.rows(page)), {str(second)})
            page.file_list.setCurrentRow(0)
            pending[0][1](pending[0][0]())
            pending[0][2]('old project scan failed')
            self.assertEqual(set(self.rows(page)), {str(second)})
            self.assertEqual(page.preview.text, '# Second\n')
            self.assertEqual(page.count_label.text(), '1 篇文档')

    def test_background_refresh_keeps_a_newer_selection_and_preview_draft(self):
        first = self.write('first.md', '# First\n')
        second = self.write('nested/first.md', '# Second\n')
        page = self.page(directories=[str(self.root), str(second.parent)])
        page.file_list.setCurrentRow(self.rows(page)[str(first)])
        pending = []
        with patch('ui.work_products.document_loader.run_cpu',
                   side_effect=lambda fn, ready, failed: pending.append((fn, ready, failed)) or object()):
            page.refresh_files(keep=str(first))
            page.file_list.setCurrentRow(self.rows(page)[str(second)])
            page.preview.text = '# In-progress second document draft'
            pending[0][1](pending[0][0]())
        self.assertEqual(page._current_file, str(second))
        self.assertEqual(page.preview.text, '# In-progress second document draft')
        self.assertEqual(page.file_list.currentRow(), self.rows(page)[str(second)])

    def test_scan_failure_preserves_open_document_and_refresh_can_retry(self):
        source = self.write('nested/README.md', '# Retain\n')
        page = self.page(directories=[str(source.parent)])
        page.file_list.setCurrentRow(self.rows(page)[str(source)])
        with patch('ui.work_products.document_loader.run_cpu',
                   side_effect=lambda fn, ready, failed: failed('Scan failed') or object()):
            page.refresh_files()
        self.assertEqual(page.count_label.text(), '加载文档失败')
        self.assertEqual(page._current_file, str(source))
        self.assertEqual(page.preview.text, '# Retain\n')
        page.refresh_files()
        self.assertEqual(page.count_label.text(), '1 篇文档')

    def test_reentering_existing_page_loads_new_files_only_in_selected_directories(self):
        original = self.write('README.md')
        save_directory_selection(str(self.root), [str(self.root)])
        panel = WorkProductsPanel()
        self.addCleanup(dispose_product_widget, panel)
        panel.project_combo.addItem('project', str(self.root))
        panel.project_combo.setCurrentIndex(0)
        panel._enter_page('requirements')
        page = panel._pages['requirements']
        self.assertEqual(set(self.rows(page)), {str(original)})
        panel._show_cards()
        self.write('new/subdirectory/not-selected.MD')
        added = self.write('added.MD')
        panel._enter_page('requirements')
        self.assertIs(panel._pages['requirements'], page)
        self.assertEqual(set(self.rows(page)), {str(original), str(added)})

    def test_new_documents_stay_visible_without_moving_excluded_legacy_files(self):
        legacy = self.write('.worknode/docs/requirements/legacy.md', '# Legacy\n')
        directory = self.root / 'output/requirements'   # 本页文档目录（产出目录下，set_project 时自愈）
        page = self.page(directories=[str(directory)])
        with patch('ui.work_products.doc_page.QInputDialog.getText', return_value=('新增需求', True)):
            page._on_new_doc()
        created = self.root / 'output/requirements/新增需求.md'
        self.assertEqual(set(self.rows(page)), {str(created)})
        self.assertEqual(page._current_file, str(created))
        self.assertEqual(legacy.read_text(encoding='utf-8'), '# Legacy\n')

    def test_products_share_home_registry_and_route_registered_projects_by_real_path(self):
        workspace = self.root / "workspace"
        self.write("workspace/alpha/.worknode/schedule.md")
        local = self.write("workspace/same/.worknode/schedule.md").parents[1]
        pdf = self.write("workspace/flutter_pdfviewer/.worknode/schedule.md").parents[1]
        (pdf / ".worknode/.base_dir_project").touch()
        external = self.write("external/same/.worknode/schedule.md").parents[1]
        registry_path = self.root / "project_dirs.json"
        settings = SimpleNamespace(workspace_dir=str(workspace))
        with patch.object(project_registry, "_registry_path", return_value=registry_path), \
                patch("ui.work_products.panel.load_settings", return_value=settings):
            for directory in (local, pdf, external):
                project_registry.register_project_dir(str(directory))
            snapshot = registry_path.read_bytes()
            expected = {os.path.abspath(os.path.join(str(workspace), entry))
                        for entry in project_registry.project_entries(str(workspace))}
            panel = WorkProductsPanel()
            self.addCleanup(dispose_product_widget, panel)
            target = SimpleNamespace(set_project=Mock())
            panel._pages["requirements"] = target
            panel.on_show()
            combo = panel.project_combo
            self.assertEqual({combo.itemData(row) for row in range(combo.count())}, expected)
            self.assertEqual(combo.count(), 4)
            combo.setCurrentIndex(combo.findData(str(pdf)))
            target.set_project.assert_called_with(str(pdf), "flutter_pdfviewer")
            self.assertEqual(registry_path.read_bytes(), snapshot)
            other_pdf = self.write("other/flutter_pdfviewer/.worknode/schedule.md").parents[1]
            project_registry.register_project_dir(str(other_pdf))
            panel.on_show()
            self.assertEqual(combo.currentData(), str(pdf))
            self.assertIn(str(pdf), combo.currentText())
            combo.setCurrentIndex(combo.findData(str(external)))
            target.set_project.assert_called_with(str(external), "same")

    def test_registered_project_is_available_without_workspace_configuration(self):
        pdf = self.write("flutter_pdfviewer/.worknode/schedule.md").parents[1]
        (pdf / ".worknode/.base_dir_project").touch()
        with patch.object(project_registry, "_registry_path", return_value=self.root / "project_dirs.json"), \
                patch("ui.work_products.panel.load_settings", return_value=SimpleNamespace(workspace_dir="")):
            project_registry.register_project_dir(str(pdf))
            panel = WorkProductsPanel()
            self.addCleanup(dispose_product_widget, panel)
            panel.on_show()
            self.assertEqual(panel.project_combo.currentText(), "flutter_pdfviewer")
            self.assertEqual(panel._current_project_dir, str(pdf))
            self.assertEqual(panel.status_label.text(), "共 1 个项目")


if __name__ == "__main__":
    unittest.main()
