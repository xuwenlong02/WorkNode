"""Project session roundtrips use isolated settings and fake tabs, no WebEngine views."""
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call

from ui.main_window import MainWindow  # Import before any QApplication.
from PyQt6.QtCore import QSettings


class Tabs:
    def __init__(self, entries=None, selected=0):
        self.entries = [("首页", SimpleNamespace())] + (entries or [])
        self.selected = selected

    def count(self):
        return len(self.entries)

    def currentIndex(self):
        return self.selected

    def setCurrentIndex(self, index):
        self.selected = index

    def tabText(self, index):
        return self.entries[index][0]

    def widget(self, index):
        return self.entries[index][1]


class StartupProjectTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.settings = QSettings(str(self.root / "session.ini"), QSettings.Format.IniFormat)
        self.window = SimpleNamespace(project_tabs=Tabs(), open_project=Mock(), open_project_dir=Mock(),
            project_picker=SimpleNamespace(first_project=Mock(return_value="AICoding")),
            _session_settings=lambda: self.settings, _project_dir=lambda name: str(self.root / name))
        self.window.open_project.side_effect = lambda name: self.append(self.window._project_dir(name), name)
        self.window.open_project_dir.side_effect = lambda path: self.append(path, path)

    def project(self, name):
        path = self.root / name
        (path / ".worknode").mkdir(parents=True)
        (path / ".worknode/schedule.md").write_text("# Work\n", encoding="utf-8")
        return path

    def select(self, path, label):
        self.window.project_tabs = Tabs()
        self.append(path, label)

    def append(self, path, label):
        context = SimpleNamespace(ai_out_project_dir=str(path), registered_name="" if os.path.isabs(label) else label)
        tabs = self.window.project_tabs
        tabs.entries.append((label, SimpleNamespace(_workspace=context)))
        tabs.setCurrentIndex(tabs.count() - 1)

    def restore(self):
        # 模拟新进程重新读取磁盘，不沿用保存时的 QSettings 实例。
        self.settings.sync()
        self.settings = QSettings(str(self.root / "session.ini"), QSettings.Format.IniFormat)
        self.window.project_tabs = Tabs()
        MainWindow._restore_startup_project(self.window)

    def labels(self):
        return [label for label, _ in self.window.project_tabs.entries]

    def test_first_launch_stays_home_without_selecting_first_project(self):
        self.restore()
        self.assertEqual(self.window.project_tabs.currentIndex(), 0)
        self.window.open_project.assert_not_called()
        self.window.open_project_dir.assert_not_called()
        self.window.project_picker.first_project.assert_not_called()

    def test_registered_project_roundtrip_preserves_registered_open_path(self):
        path = self.project("last-project")
        self.select(path, "last-project")
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.window.open_project.assert_called_once_with("last-project")
        self.window.open_project_dir.assert_not_called()
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)

    def test_home_selection_preserves_open_projects_and_returns_home(self):
        path = self.project("last-project")
        self.select(path, "last-project")
        self.append(self.project("another-project"), "another-project")
        self.window.project_tabs.setCurrentIndex(0)
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页", "last-project", "another-project"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 0)

    def test_all_projects_restore_in_tab_order_with_original_active_project(self):
        self.select(self.project("项目乙"), "项目乙")
        self.append(self.project("项目甲"), "项目甲")
        child = self.project("parent/child")
        self.append(child, str(child))
        self.window.project_tabs.setCurrentIndex(2)
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页", "项目乙", "项目甲", str(child)])
        self.assertEqual(self.window.open_project.call_args_list, [call("项目乙"), call("项目甲")])
        self.window.open_project_dir.assert_called_once_with(str(child))
        self.assertEqual(self.window.project_tabs.currentIndex(), 2)

    def test_moving_home_tab_does_not_exclude_a_project_from_saved_session(self):
        self.select(self.project("first"), "first")
        self.append(self.project("second"), "second")
        tabs = self.window.project_tabs
        tabs.entries.append(tabs.entries.pop(0))
        tabs.setCurrentIndex(0)
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页", "first", "second"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)

    def test_child_or_external_project_restores_by_absolute_path(self):
        path = self.project("parent/child")
        self.select(path, str(path))
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.window.open_project_dir.assert_called_once_with(str(path))
        self.window.open_project.assert_not_called()

    def test_shortened_same_name_tabs_restore_distinct_child_directories(self):
        children = [self.project(f"{parent}/module") for parent in ("one", "two")]
        for child in children:
            self.append(child, str(child))
            tabs = self.window.project_tabs
            tabs.entries[-1] = (child.name, tabs.widget(tabs.currentIndex()))
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.window.open_project_dir.call_args_list, [call(str(child)) for child in children])
        self.window.open_project.assert_not_called()
        self.assertEqual(self.window.project_tabs.currentIndex(), 2)

    def test_missing_project_or_removed_metadata_falls_back_home(self):
        path = self.project("deleted")
        self.select(path, "deleted")
        MainWindow._save_startup_project(self.window)
        (path / ".worknode/schedule.md").unlink()
        self.restore()
        self.window.open_project.assert_not_called()
        self.assertEqual(self.window.project_tabs.currentIndex(), 0)

    def test_missing_project_does_not_block_other_projects_or_shift_active_selection(self):
        removed = self.project("removed")
        self.select(removed, "removed")
        self.append(self.project("active"), "active")
        self.append(self.project("last"), "last")
        self.window.project_tabs.setCurrentIndex(2)
        MainWindow._save_startup_project(self.window)
        (removed / ".worknode/schedule.md").unlink()
        self.restore()
        self.assertEqual(self.labels(), ["首页", "active", "last"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)

    def test_inaccessible_project_does_not_block_remaining_projects(self):
        self.select(self.project("unavailable"), "unavailable")
        self.append(self.project("available"), "available")
        MainWindow._save_startup_project(self.window)
        normal_open = self.window.open_project.side_effect

        def open_project(name):
            if name == "unavailable":
                raise OSError("Project is unavailable")
            normal_open(name)

        self.window.open_project.side_effect = open_project
        self.restore()
        self.assertEqual(self.labels(), ["首页", "available"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)

    def test_closed_project_is_not_restored(self):
        self.select(self.project("closed"), "closed")
        self.append(self.project("remaining"), "remaining")
        self.window.project_tabs.entries.pop(1)
        self.window.project_tabs.setCurrentIndex(1)
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页", "remaining"])
        self.window.open_project.assert_called_once_with("remaining")

    def test_empty_session_replaces_previous_projects_and_legacy_record(self):
        path = self.project("old")
        self.settings.setValue("startup_project", json.dumps({"path": str(path), "name": "old"}))
        self.select(path, "old")
        MainWindow._save_startup_project(self.window)
        self.window.project_tabs = Tabs()
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页"])
        self.window.open_project.assert_not_called()
        self.assertFalse(self.settings.contains("startup_project"))

    def test_changed_workspace_does_not_restore_a_different_same_named_project(self):
        path = self.project("last-project")
        self.select(path, "last-project")
        MainWindow._save_startup_project(self.window)
        self.window._project_dir = lambda name: str(self.root / "new-workspace" / name)
        self.restore()
        self.window.open_project.assert_not_called()
        self.window.open_project_dir.assert_not_called()

    def test_changed_workspace_skips_registered_project_but_keeps_external_project(self):
        self.select(self.project("registered"), "registered")
        external = self.project("external")
        self.append(external, str(external))
        MainWindow._save_startup_project(self.window)
        self.window._project_dir = lambda name: str(self.root / "new-workspace" / name)
        self.restore()
        self.assertEqual(self.labels(), ["首页", str(external)])
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)
        self.window.open_project.assert_not_called()

    def test_legacy_single_project_is_restored_and_migrated_on_save(self):
        path = self.project("legacy")
        self.settings.setValue("startup_project", json.dumps({"path": str(path), "name": "legacy"}))
        self.restore()
        self.assertEqual(self.labels(), ["首页", "legacy"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)
        MainWindow._save_startup_project(self.window)
        self.assertFalse(self.settings.contains("startup_project"))
        session = json.loads(self.settings.value("startup_projects"))
        self.assertEqual(session["projects"], [{"path": str(path), "name": "legacy"}])
        self.assertEqual(session["active_path"], str(path))

    def test_malformed_entries_and_duplicate_paths_do_not_block_valid_projects(self):
        first = self.project("first")
        last = self.project("last")
        self.settings.setValue("startup_projects", json.dumps({"projects": [
            None, [], {"path": 2}, {"path": "relative"}, {"path": str(first), "name": 2},
            {"path": str(first), "name": "first"},
            {"path": str(first / ".." / "first"), "name": "first"},
            {"path": str(last), "name": "last"},
        ], "active_path": str(last)}))
        self.restore()
        self.assertEqual(self.labels(), ["首页", "first", "last"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 2)
        self.assertEqual(self.window.open_project.call_count, 2)

    def test_missing_active_project_keeps_other_tabs_and_selects_home(self):
        removed = self.project("removed")
        self.select(removed, "removed")
        self.append(self.project("remaining"), "remaining")
        self.window.project_tabs.setCurrentIndex(1)
        MainWindow._save_startup_project(self.window)
        (removed / ".worknode/schedule.md").unlink()
        self.restore()
        self.assertEqual(self.labels(), ["首页", "remaining"])
        self.assertEqual(self.window.project_tabs.currentIndex(), 0)

    def test_legacy_metadata_directory_is_supported(self):
        path = self.project("legacy-metadata")
        (path / ".worknode").rename(path / ".workbuddy")
        self.select(path, "legacy-metadata")
        MainWindow._save_startup_project(self.window)
        self.restore()
        self.assertEqual(self.labels(), ["首页", "legacy-metadata"])

    def test_invalid_new_session_does_not_resurrect_legacy_record(self):
        path = self.project("legacy")
        self.settings.setValue("startup_project", json.dumps({"path": str(path), "name": "legacy"}))
        for record in ("", "broken", "[]", "null", '{}', '{"projects": {}}'):
            with self.subTest(record=record):
                self.settings.setValue("startup_projects", record)
                self.restore()
                self.assertEqual(self.labels(), ["首页"])
                self.window.open_project.assert_not_called()

    def test_invalid_record_stays_home(self):
        for record in ("broken", "[]", "null", '{"path": 2}', '{"path": "relative"}'):
            with self.subTest(record=record):
                self.settings.setValue("startup_project", record)
                self.restore()
                self.window.open_project.assert_not_called()

    def test_preopened_project_is_not_overridden_on_first_show(self):
        path = self.project("chosen")
        self.select(path, "chosen")
        MainWindow._restore_startup_project(self.window)
        self.assertEqual(self.window.project_tabs.currentIndex(), 1)
        self.window.open_project.assert_not_called()


if __name__ == "__main__":
    unittest.main()
