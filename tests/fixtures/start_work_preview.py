"""Isolated native Qt/WebEngine project-opening regression; no AI requests."""
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtTest import QTest
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication
from PyQt6 import sip
from ui.start_work import StartWorkPanel


def main():
    # WebEngine requires a program name; a suite's QApplication([]) is not sufficient.
    app = QApplication(sys.argv)
    with tempfile.TemporaryDirectory(prefix='worknode-task-preview-') as folder:
        root = Path(folder)
        (root / '.worknode').mkdir()
        (root / 'CLAUDE.md').write_text('# Offline fixture\n', encoding='utf-8')
        path = root / '.worknode/schedule.md'
        source = ('# 项目计划\n\n## 开发\n\n````tasklist\n- [] 修复任务\n'
                  '任务正文 **原文**\n\n```powershell { tag: "回归命令" }\n'
                  'Write-Output keep\n```\n````\n')
        path.write_text(source, encoding='utf-8')
        panel = None
        try:
            with patch('core.project.project_manager._init_claude_session') as ai:
                panel = StartWorkPanel(root.name, project_dir=folder)
                ai.assert_not_called()
            preview = panel.editor.detail_preview
            panel.show()
            if not preview.isVisible():
                panel._on_view_toggle_clicked()
            QTest.qWait(150)
            assert '_lesson_counter' not in preview.__dict__
            assert preview._inline_edit
            assert any(item['kind'] == 'prose' and item['raw'] == '任务正文 **原文**'
                       for item in preview._edit_sources)
            assert len(preview._code_blocks) == 1
            assert preview._code_blocks[0]['tag'] == '回归命令'
            for _ in range(2):
                panel._on_view_toggle_clicked()
                panel._on_view_toggle_clicked()
            panel.editor.detail_edit.setPlainText(source.replace('原文', '修改后'))
            QTest.qWait(150)
            assert any(item['kind'] == 'prose' and item['raw'] == '任务正文 **修改后**'
                       for item in preview._edit_sources)
            assert len(preview._code_blocks) == 1
            panel._on_step_clicked(panel._project.root_step.children[0])
            panel._on_step_clicked(panel._project.root_step)
            QTest.qWait(150)
            assert '任务正文 **修改后**' in path.read_text(encoding='utf-8')
            assert preview._code_blocks[0]['tag'] == '回归命令'
            print('PASS: real project task preview, view switching, editing and command registration')
        finally:
            if panel is not None:
                panel.editor.detail_preview._exec_runner.shutdown()
                panel.editor.detail_preview._cleanup_temp_html()
                sip.delete(panel)
            app.processEvents()


if __name__ == '__main__':
    main()
