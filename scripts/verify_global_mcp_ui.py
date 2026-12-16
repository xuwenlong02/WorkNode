"""Verify global visibility and project checkboxes with native Qt, without AI."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PyQt6.QtCore import QCoreApplication, Qt, QPoint
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from PyQt6.QtGui import QFont, QFontDatabase
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QWidget, QDialog
    from core.ai_module import ai_config
    from core.ai_module.mcp_catalog import edit_catalog
    from ui.ai_config_dialog import AIConfigDialog
    from ui.widgets.theme import apply_theme

    app = QApplication(['global-mcp-qa'])
    app.setQuitOnLastWindowClosed(False)
    QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    app.setFont(QFont('Microsoft YaHei', 10))
    apply_theme(app, 'light', persist=False)
    with tempfile.TemporaryDirectory(prefix='worknode-global-mcp-qa-') as folder, \
            patch('core.ai_module.mcp_catalog.catalog_path', return_value=Path(folder)/'global/mcp.yaml'), \
            patch.object(AIConfigDialog, '_start_ping_timer'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
            patch('ui.components.ai_model_catalog.run_cpu'):
        entries = [dict(name='context-mode', type='stdio', command='context-mode', args=[]),
                   dict(name='example-remote', type='http', url='https://example.test/mcp')]
        with edit_catalog(entries, []):
            pass
        project = str(Path(folder)/'patrol')
        other = str(Path(folder)/'other-project')
        first = AIConfigDialog(project, initial_page='MCP', workflow_preview_factory=QWidget)
        second = None
        try:
            first.resize(1080, 820)
            first.show()
            QTest.qWait(100)
            row = first.mcp_servers_panel.list.item(0)
            rect = first.mcp_servers_panel.list.visualItemRect(row)
            QTest.mouseClick(first.mcp_servers_panel.list.viewport(), Qt.MouseButton.LeftButton,
                             pos=rect.topLeft()+QPoint(14, 13))
            assert row.checkState() == Qt.CheckState.Checked
            assert first._save_changes()
            assert ai_config.load_config(project).mcp_servers == [entries[0]], ai_config.load_config(project).mcp_servers
            QTest.qWait(80)
            first.grab().save(str(args.output_dir/'project-enabled.png'))
            first.hide()
            second = AIConfigDialog(other, initial_page='MCP', workflow_preview_factory=QWidget)
            second.resize(1080, 820)
            second.show()
            QTest.qWait(100)
            assert second.mcp_servers_panel.list.count() == 2
            assert second.mcp_servers_panel.enabled_names() == []
            assert second._mcp_collect() == []
            assert not Path(ai_config.project_config_path(other)).exists()
            second.grab().save(str(args.output_dir/'other-project-unchecked.png'))
            assert (Path(folder)/'global/mcp.yaml').is_file()
            print('PASS: native checkbox click; global definitions shared; other project visible and unchecked; enabled project restored')
        finally:
            for dialog in (first, second):
                if dialog is not None:
                    QDialog.done(dialog, QDialog.DialogCode.Rejected)
                    dialog.deleteLater()
            QTest.qWait(50)


if __name__ == '__main__':
    main()
