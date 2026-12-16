"""Exercise session maintenance with real Qt clicks, WebEngine and worker signals."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu')

    from PyQt6.QtCore import QCoreApplication, Qt
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from PyQt6.QtGui import QFont, QFontDatabase
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QMessageBox
    from ui.components.session_manager_dialog import SessionManagerDialog
    from ui.widgets.theme import apply_theme
    from core.ai_module.local_transcripts import append_message, messages
    from core.ai_module.session_providers import record_session_provider

    app = QApplication(['session-maintenance-qa'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    apply_theme(app, 'light', persist=False)

    def wait_for(predicate):
        deadline = time.monotonic() + 10
        while not predicate():
            assert time.monotonic() < deadline, 'Session maintenance timed out'
            QTest.qWait(20)

    with tempfile.TemporaryDirectory(prefix='worknode-session-visual-') as project, \
            patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.Yes), \
            patch('core.ai_module.chatgpt.maintenance.delete_history', new_callable=AsyncMock):
        for sid, title in (('selected', '设备管理界面改进'), ('other', '工作流编排功能验证')):
            record_session_provider(project, sid, 'chatgpt')
            append_message(project, sid, 'user', title, 'chatgpt')
            append_message(project, sid, 'assistant', '已完成相关功能与验证。', 'chatgpt')
        pointer = Path(project) / '.worknode/session_id.txt'
        pointer.write_text('selected', encoding='utf-8')
        dialog = SessionManagerDialog(project, 'selected', provider='chatgpt')
        dialog.resize(1080, 700)
        dialog.show()
        dialog.messages_preview.web.page().setVisible(True)
        for index in range(dialog.session_list.count()):
            if dialog.session_list.item(index).data(Qt.ItemDataRole.UserRole) == 'selected':
                rect = dialog.session_list.visualItemRect(dialog.session_list.item(index))
                QTest.mouseClick(dialog.session_list.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
                break
        QTest.qWait(450)
        dialog.grab().save(str(args.output_dir / 'session-manager-actions.png'))
        QTest.mouseClick(dialog.clear_btn, Qt.MouseButton.LeftButton)
        wait_for(lambda: not dialog._mutation_busy)
        assert '已清空' in dialog.messages_preview._buffer
        assert dialog._selected_session_id == 'selected'
        assert dialog.current_session_id == 'selected'
        assert messages(project, 'other', 'chatgpt')
        QTest.qWait(250)
        dialog.grab().save(str(args.output_dir / 'session-manager-cleared.png'))
        QTest.mouseClick(dialog.delete_btn, Qt.MouseButton.LeftButton)
        wait_for(lambda: not dialog._mutation_busy)
        assert dialog.current_session_id == ''
        assert pointer.read_text(encoding='utf-8') == ''
        assert dialog.session_list.count() == 1
        assert messages(project, 'other', 'chatgpt')
        dialog.close()
        dialog.deleteLater()
        QTest.qWait(100)
        print('PASS: real Qt clear/delete clicks, WebEngine preview, worker completion and unrelated-history isolation')


if __name__ == '__main__':
    main()
