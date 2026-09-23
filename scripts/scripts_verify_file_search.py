"""File search and code-development action placement regression checks."""
import os
from pathlib import Path
import sys
import tempfile
from threading import Event
import time
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ui.main_window import MainWindow, _CODE_DEV_ACTIONS
from ui.editor.editor_panel import EditorPanel
from ui.editor.file_search import search_files
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget, QMainWindow, QPushButton


def wait_for(predicate):
    end = time.monotonic() + 8
    while time.monotonic() < end:
        if predicate():
            return
        QTest.qWait(20)
    raise AssertionError("Timed out waiting for search")


app = QApplication([])
with tempfile.TemporaryDirectory(prefix="wb-file-search-") as tmp:
    root = Path(tmp)
    for relative in ("ui/start_work.py", "deep/unexpanded/start_worker.py", "other/notes.md", ".git/hidden.py", ".venv/ast_walker.py"):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("example", encoding="utf-8")
    matches, total = search_files(tmp, "START_WORK.PY", Event())
    assert matches[0].replace('\\', '/') == "ui/start_work.py"
    matches, total = search_files(tmp, "stwk", Event())
    assert matches == []
    matches, total = search_files(tmp, "start_w", Event())
    assert len(matches) == 2 and matches[0].replace('\\', '/') == "ui/start_work.py"
    matches, total = search_files(tmp, "deep/start", Event())
    assert matches == [os.path.join("deep", "unexpanded", "start_worker.py")]
    assert search_files(tmp, "hidden", Event()) == ([], 0)
    stopped = Event()
    stopped.set()
    assert search_files(tmp, "py", stopped) == ([], 0)
    assert len(search_files(tmp, "py", Event(), limit=1)[0]) == 1
    target = root / "packages" / "rename" / "LICENSE"
    target.parent.mkdir(parents=True)
    target.write_text("license", encoding="utf-8")
    for i in range(210):
        decoy = root / "r" / "e" / "n" / "a" / "m" / "e" / str(i) / "LICENSE"
        decoy.parent.mkdir(parents=True)
        decoy.write_text("license", encoding="utf-8")
    for query in ("rename/LICENSE", "RENAME\\license"):
        matches, total = search_files(tmp, query, Event())
        assert matches == [str(target.relative_to(root))] and total == 1
    assert search_files(tmp, "rename/LICX", Event()) == ([], 0)
    assert search_files(tmp, "license/rename", Event()) == ([], 0)
    print("PASS: explicit paths exclude 210 cross-directory fuzzy false positives")
    for relative in ('README2.md', 'readme2.txt', 'README20.md', 'myREADME2.md',
                     'R_E_A_D_M_E_2.md', 'README2/unrelated.txt'):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('example', encoding='utf-8')
    assert set(search_files(tmp, 'README2', Event())[0]) == {
        'README2.md', 'readme2.txt', 'README20.md', 'myREADME2.md'}
    assert set(search_files(tmp, 'README2', Event(), whole_word=True)[0]) == {'README2.md', 'readme2.txt'}
    assert search_files(tmp, 'README2', Event(), whole_word=True, case_sensitive=True)[0] == ['README2.md']
    assert search_files(tmp, r'^README\d\.md$', Event(), regex=True, case_sensitive=True)[0] == ['README2.md']
    assert search_files(tmp, r'packages/rename/LICENSE$', Event(), regex=True)[0] == [str(target.relative_to(root))]
    print('PASS: contiguous filename matching, case sensitivity, whole words and regex escapes')
    print("PASS: filename/path fuzzy matching, ranking, unexpanded directories, cancellation and result cap")

    editor = EditorPanel()
    editor.resize(1050, 650)
    editor.set_project_path(tmp)
    opened = []
    editor.open_file = opened.append
    editor.show()
    search = editor.file_tree.file_search
    search.input.setText("start_w")
    wait_for(lambda: search.results.count() == 2)
    assert editor.file_tree.tree.isHidden()
    first = search.results.item(0)
    QTest.mouseClick(search.results.viewport(), Qt.MouseButton.LeftButton,
                     pos=search.results.visualItemRect(first).center())
    assert opened[-1] == str(root / "ui" / "start_work.py")
    search.input.setText('README2')
    wait_for(lambda: search.results.count() == 4)
    search.whole_word.setChecked(True)
    wait_for(lambda: search.results.count() == 2)
    search.case_sensitive.setChecked(True)
    wait_for(lambda: search.results.count() == 1)
    search.regex.setChecked(True)
    search.input.setText('[')
    wait_for(lambda: search.status.text().startswith('正则表达式无效'))
    assert search.results.count() == 0
    search.input.setText(r'^README\d\.md$')
    wait_for(lambda: search.results.count() == 1)
    search.regex.setChecked(False)
    search.whole_word.setChecked(False)
    search.case_sensitive.setChecked(False)
    search.input.setText("notes")
    old = search._generation - 1
    search._receive((old, tmp, ["wrong.py"], 1, ""))
    assert search.results.count() == 0
    wait_for(lambda: search.results.count() == 1)
    search.input.setFocus()
    QTest.keyClick(search.input, Qt.Key.Key_Return)
    assert opened[-1] == str(root / "other" / "notes.md")
    search.set_root(str(root / "ui"))
    wait_for(lambda: search.status.text() == "没有匹配的文件")
    QTest.keyClick(search.input, Qt.Key.Key_Escape)
    assert not editor.file_tree.tree.isHidden() and search.results.isHidden()
    print("PASS: live results, click/Enter open through EditorPanel, stale-result rejection, root switch, clear search")

    window = QMainWindow()
    window._codedev_action_parking = QWidget(window)
    window._codedev_action_parking.hide()
    window._codedev_btns = {key: QPushButton(label, window._codedev_action_parking)
                           for key, label, _ in _CODE_DEV_ACTIONS}
    ctx = SimpleNamespace(panel=SimpleNamespace(), editor_panel=editor)
    window._active_workspace = lambda: ctx
    sync = MainWindow._sync_code_dev_actions.__get__(window)
    sync()
    for key in ("scan", "ai_config", "skills", "context", "session", "ai"):
        assert editor.session_actions_layout.indexOf(window._codedev_btns[key]) >= 0
    editor2 = EditorPanel()
    ctx.editor_panel = editor2
    sync()
    assert editor.session_actions_layout.count() == 1  # spacer remains
    assert editor2.session_actions_layout.count() == 7
    ctx.panel = None
    sync()
    assert all(b.parent() is window._codedev_action_parking and b.isHidden()
               for b in window._codedev_btns.values())
    print("PASS: tree/editor action placement, project switching and safe parking on close")
    editor.close()
    editor2.close()
    window.close()
