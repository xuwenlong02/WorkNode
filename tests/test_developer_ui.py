"""Native widget behavior with a fake Monaco; never instantiate WebEngine."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import Qt, QCoreApplication, pyqtSignal
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from ui.editor.editor_panel import EditorPanel
from ui.components.developer_console import DeveloperConsole
from core.diagnostics.problems import Problem
from core.documents.working_copy import document_uri
from core.execution.events import publish
from PyQt6.QtWidgets import QApplication, QWidget, QMessageBox


class FakeMonaco(QWidget):
    text_changed = pyqtSignal(str)
    initialized = pyqtSignal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.text = ""
        self._connector = Mock()
        self.position = None
        self.fake_page = Mock()

    def set_text(self, text, **kwargs):
        self.text, self.options = text, kwargs
        self.text_changed.emit(text)

    def get_text(self):
        return self.text

    def set_cursor(self, line, column=1, **_):
        self.position = (line, column)

    def page(self):
        return self.fake_page


class DeveloperUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / "main.py"
        self.path.write_text("original\n", encoding="utf-8")
        self.patch = patch("ui.editor.editor_widget.Monaco", FakeMonaco)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.panel = EditorPanel()
        self.panel.set_project_path(str(self.root))
        self.addCleanup(self.panel.deleteLater)

    def open(self):
        self.panel.open_file(str(self.path))
        return self.panel._open_files[str(self.path)]

    def test_real_model_uri_dirty_undo_atomic_save_and_location(self):
        editor = self.open()
        self.assertEqual(editor._monaco.options["uri"], document_uri(str(self.path)))
        editor._monaco.set_text("edit\n")
        self.assertTrue(self.panel.documents[str(self.path)].dirty)
        self.assertTrue(self.panel.tab_widget.tabText(0).startswith("● "))
        editor._monaco.set_text("original\n")
        self.assertFalse(self.panel.documents[str(self.path)].dirty)
        self.assertEqual(self.panel.tab_widget.tabText(0), "main.py")
        editor._monaco.set_text("saved\n")
        self.assertTrue(self.panel.save_file(str(self.path)))
        self.assertEqual(self.path.read_text(), "saved\n")
        self.panel.open_location(str(self.path), 4, 7)
        self.assertEqual(editor._monaco.position, (4, 7))

    def test_external_change_retains_unsaved_buffer_but_reloads_clean_buffer(self):
        editor = self.open()
        self.path.write_text("external\n")
        self.panel.check_external_changes()
        self.assertEqual(editor.get_content(), "external\n")
        editor._monaco.set_text("unsaved\n")
        self.path.write_text("AI changes\n")
        self.panel.reload_file(str(self.path))
        self.assertEqual(editor.get_content(), "unsaved\n")
        self.assertTrue(self.panel.documents[str(self.path)].conflicted)
        self.assertEqual(self.path.read_text(), "AI changes\n")

    def test_close_cancel_retains_tab_discard_closes_and_save_persists(self):
        editor = self.open()
        editor._monaco.set_text("unsaved")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Cancel):
            self.panel._on_tab_close(0)
        self.assertEqual(self.panel.tab_widget.count(), 1)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Save):
            self.panel._on_tab_close(0)
        self.assertEqual(self.panel.tab_widget.count(), 0)
        self.assertEqual(self.path.read_text(), "unsaved")
        editor = self.open()
        editor._monaco.set_text("discard")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Discard):
            self.panel._on_tab_close(0)
        self.assertEqual(self.path.read_text(), "unsaved")

    def test_problems_filters_navigation_and_versions(self):
        console = DeveloperConsole()
        self.addCleanup(console.shutdown)
        self.addCleanup(console.deleteLater)
        problem = Problem(document_uri(str(self.path)), 8, 3, "error", "syntax error", "Python", version=2)
        console.publish_diagnostics("python", [problem])
        self.assertEqual(console.problem_tree.topLevelItemCount(), 1)
        positions = []
        console.location_requested.connect(lambda *args: positions.append(args))
        console._navigate_problem(console.problem_tree.topLevelItem(0), 0)
        self.assertEqual(positions, [(problem.uri, 8, 3)])
        console.severity.setCurrentText("warning")
        self.assertEqual(console.problem_tree.topLevelItemCount(), 0)
        console.severity.setCurrentText("全部")
        console.document_changed(problem.uri, 3)
        self.assertEqual(console.problem_tree.topLevelItemCount(), 0)

    def test_fence_events_are_isolated_to_deepest_workspace(self):
        child_root = self.root / "nested"
        child_root.mkdir()
        parent, child = DeveloperConsole(), DeveloperConsole()
        for console in (parent, child):
            self.addCleanup(console.deleteLater)
            self.addCleanup(console.shutdown)
        parent.set_workspace(str(self.root))
        child.set_workspace(str(child_root))
        publish(str(child_root), dict(kind="task_started", run_id="fence1", task_id="fence1", label="PowerShell"))
        problem = Problem(document_uri(str(child_root / "a.py")), 1, 1, "error", "failed", "fence")
        publish(str(child_root), dict(kind="problems", run_id="fence1", task_id="fence1", problems=[problem]))
        child.drain_events()
        parent.drain_events()
        self.assertEqual(child.task_tree.topLevelItemCount(), 1)
        self.assertEqual(child.problem_tree.topLevelItemCount(), 1)
        self.assertEqual(parent.task_tree.topLevelItemCount(), 0)

    def test_concurrent_task_diagnostics_do_not_overwrite_each_other(self):
        console = DeveloperConsole()
        self.addCleanup(console.deleteLater)
        self.addCleanup(console.shutdown)
        for run_id in ("one", "two"):
            console.enqueue(dict(kind="task_started", run_id=run_id, task_id="build", label="build"))
            console.enqueue(dict(kind="problems", run_id=run_id, task_id="build", problems=[
                Problem(document_uri(str(self.path)), 1, 1, "error", run_id, "build")]))
        console.drain_events()
        self.assertEqual({p.message for p in console.diagnostics.all()}, {"one", "two"})

    def test_remote_async_save_retains_newer_edits_and_close_waits(self):
        jobs = []
        def fake_worker(fn, result, error=None, args=(), **_):
            jobs.append((lambda: fn(*args), result, error))
            return object()
        uri = "worknode-remote://host/work/main.py"
        provider = Mock()
        provider.read.return_value = (b"old\n", "revision-one")
        provider.write.return_value = "revision-two"
        with patch("utils.async_worker.run_cpu", fake_worker):
            self.panel.open_remote_file(uri, provider)
            fn, callback, _ = jobs.pop(0)
            callback(fn())
            editor = self.panel._open_files[uri]
            self.assertEqual(editor._monaco.options["language"], "plaintext")
            editor._monaco.set_text("snapshot\n")
            self.assertFalse(self.panel.save_file(uri))
            editor._monaco.set_text("newer\n")
            fn, callback, _ = jobs.pop(0)
            callback(fn())
            document = self.panel.documents[uri]
            self.assertTrue(document.dirty)
            self.assertEqual(document.baseline, "snapshot\n")
            self.assertEqual(document.text, "newer\n")
            provider.write.assert_called_once_with(uri, b"snapshot\n", "revision-one")

    def test_clean_rebuild_replaces_previous_completed_diagnostics(self):
        console = DeveloperConsole()
        self.addCleanup(console.deleteLater)
        self.addCleanup(console.shutdown)
        problem = Problem(document_uri(str(self.path)), 1, 1, "error", "old failure", "build")
        for event in [dict(kind="task_started", run_id="old", task_id="build"),
                      dict(kind="problems", run_id="old", task_id="build", problems=[problem]),
                      dict(kind="finished", run_id="old", state="failed", exit_code=1),
                      dict(kind="task_started", run_id="new", task_id="build")]:
            console.enqueue(event)
        console.drain_events()
        self.assertEqual(console.diagnostics.all(), [])

    def test_dependency_steps_have_their_own_output_and_log(self):
        console = DeveloperConsole()
        self.addCleanup(console.deleteLater)
        self.addCleanup(console.shutdown)
        for step in ("dependencies", "build"):
            console.enqueue(dict(kind="task_started", run_id="run", task_id=step, label=step, log_path=step + ".log"))
            console.enqueue(dict(kind="output", run_id="run", task_id=step, tail=step + " output"))
            console.enqueue(dict(kind="task_finished", run_id="run", task_id=step, exit_code=0, log_path=step + ".log"))
        console.drain_events()
        root = console.task_tree.topLevelItem(0)
        self.assertEqual(root.childCount(), 2)
        console.task_tree.setCurrentItem(root.child(0))
        self.assertEqual(console.output.toPlainText(), "dependencies output")
        console.task_tree.setCurrentItem(root.child(1))
        self.assertEqual(console.output.toPlainText(), "build output")


if __name__ == "__main__":
    unittest.main()
