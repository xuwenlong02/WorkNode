"""Verify the real QWebChannel/QMenu transaction using sample preview text only."""
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')

from ui.widgets.markdown_preview import MarkdownPreview
from core.markdown.block_edit import replace_editable_block
from PyQt6.QtWidgets import QApplication, QMenu
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtTest import QTest


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    command = '```powershell\necho original\n```'
    child = '```gitbash\necho inserted\n```'
    source = '# Test\n\n' + command + '\n\n' + command + '\n'
    view = MarkdownPreview()
    view.resize(850, 650)
    view.enable_inline_edit()
    commits = []

    def save(idx, value, scroll):
        updated = replace_editable_block(source, view.editable_source(int(idx)), value)
        commits.append(updated)
        view.set_markdown(updated)
        return True

    view._edit_commit_handler = save
    QApplication.clipboard().setText(child)
    view.set_markdown(source)
    view.show()
    view.web.page().setVisible(True)
    request = '''(() => {
      const gap=document.querySelectorAll('[data-wb-prose-gap]')[1];
      if(!gap || !bridge || typeof wbOpenProse!=='function') return false;
      if(!gap._wbProse) {
        wbOpenProse(gap);gap.textContent='待保存正文';
        gap.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText'}));
      }
      const range=document.createRange();range.setStart(gap.firstChild,3);range.collapse(true);
      window.getSelection().removeAllRanges();window.getSelection().addRange(range);
      const rect=range.getBoundingClientRect();
      gap.dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,cancelable:true,
        clientX:rect.x+.2,clientY:rect.y+rect.height/2}));return true;
    })()'''
    state = dict(menus=0, requested=False, ok=False)
    original = QMenu.exec

    def choose(menu, *args):
        state['menus'] += 1
        count = state['menus']
        assert any(a.text() == '粘贴插件' for a in menu.actions())
        assert any(a.menu() for a in menu.actions())

        def click():
            if count == 1:
                QTest.keyClick(menu, Qt.Key.Key_Escape)
            else:
                menu.setActiveAction(next(a for a in menu.actions() if a.text() == '粘贴插件'))
                QTest.keyClick(menu, Qt.Key.Key_Return)

        QTimer.singleShot(60, click)
        action = original(menu, *args)
        if count == 1:
            assert not commits
            QTimer.singleShot(200, lambda: view.web.page().runJavaScript(request))
        else:
            QTimer.singleShot(400, finish)
        return action

    def finish():
        expected = '# Test\n\n' + command + '\n\n待保存\n\n' + child + '\n\n正文\n\n' + command + '\n'
        state['ok'] = commits == [expected] and state['menus'] == 2
        print('PASS' if state['ok'] else 'FAIL',
              'native QMenu cancel preserves draft; caret paste commits once between duplicate fences', flush=True)
        if not state['ok']:
            print(repr(commits), flush=True)
        app.exit(0 if state['ok'] else 1)

    def poll():
        if not state['requested'] and view._page_ready:
            state['requested'] = True
            view.web.page().runJavaScript(request, lambda ok: state.update(requested=bool(ok)))

    timer = QTimer()
    timer.timeout.connect(poll)
    timer.start(150)
    QTimer.singleShot(10000, lambda: (print('FAIL timeout', state, flush=True), app.exit(2)))
    with patch.object(QMenu, 'exec', choose):
        code = app.exec()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    return code


if __name__ == '__main__':
    sys.excepthook = sys.__excepthook__
    sys.exit(main())
