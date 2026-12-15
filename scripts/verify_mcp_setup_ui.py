"""Capture the real Qt MCP setup UI using configuration drafts only."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--repository',default='')
    source.add_argument('--install',default='',help='Read an npm global-install command without installing')
    parser.add_argument('--theme',choices=('light','dark'),default='light')
    parser.add_argument('--output-dir',type=Path,required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    if args.repository:
        from core.mcp_setup.github import resolve_github
        discovery = resolve_github(args.repository)
    elif args.install:
        from core.mcp_setup.npm import resolve_npm_install
        discovery = resolve_npm_install(args.install)
    else:
        discovery = dict(candidates=[dict(entry=dict(name='example',type='http',url='https://example.test/mcp'),source='示例配置')])
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PyQt6.QtCore import QTimer
    from PyQt6.QtGui import QFont, QFontDatabase
    from PyQt6.QtWidgets import QApplication, QDialog
    from ui.ai_config_dialog import AIConfigDialog
    from ui.components.mcp_setup_dialog import McpSetupDialog
    from ui.widgets.theme import apply_theme
    app = QApplication(['mcp-setup-qa'])
    app.setQuitOnLastWindowClosed(False)
    font_id = QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
    if font_id >= 0:
        app.setFont(QFont(QFontDatabase.applicationFontFamilies(font_id)[0],10))
    apply_theme(app,args.theme,persist=False)
    folder = tempfile.TemporaryDirectory(prefix='worknode-mcp-setup-qa-')
    with patch.object(AIConfigDialog,'_start_ping_timer'),patch.object(AIConfigDialog,'_refresh_archify_status'), \
            patch('ui.components.ai_model_catalog.run_cpu'):
        host = AIConfigDialog(folder.name,initial_page='MCP')
    host.resize(1080,760)
    host.show()
    setup = McpSetupDialog(host,resolver=lambda _:discovery,npm_resolver=lambda _:discovery)
    result = {'ok':False}

    def capture_page():
        host.grab().save(str(args.output_dir/'mcp-page-empty.png'))
        host.mcp_servers_panel.set_servers([dict(name='example-remote',type='http',url='https://example.test/mcp'),
                                           dict(name='example-local',type='stdio',command='python',args=['mcp_server.py'])])
        QTimer.singleShot(80,capture_list)

    def capture_list():
        host.grab().save(str(args.output_dir/'mcp-page.png'))
        setup.show()
        if args.repository:
            setup.source.setPlainText(args.repository)
            setup.inspect()
        elif args.install:
            setup.source.setPlainText(args.install)
            setup.inspect()
        else:
            setup.source.setPlainText('https://example.test/mcp')
            setup.inspect()
        timer.start(100)

    def capture_setup():
        try:
            if not setup._candidates:
                return
            timer.stop()
            assert setup.name.text() and setup.add_button.isEnabled()
            assert not Path(folder.name,'.worknode','settings.yaml').exists()
            if args.install:
                assert not setup.install_hint.isHidden()
                assert setup.target.text() not in ('npm','npm.cmd')
                setup.install_hint.copy_button.click()
                assert QApplication.clipboard().text()==discovery['candidates'][0]['install_command']
            setup.grab().save(str(args.output_dir/'mcp-add.png'))
            setup.resize(650,640)
            QTimer.singleShot(100,finish)
        except Exception as error:
            print(repr(error),flush=True)
            app.exit(1)

    def finish():
        try:
            for widget in (setup.add_button,setup.name,setup.target):
                point = widget.mapTo(setup,widget.rect().bottomRight())
                assert point.x()<=setup.width() and point.y()<=setup.height(),(widget.objectName(),point)
            setup.grab().save(str(args.output_dir/'mcp-add-narrow.png'))
            setup.reject()
            assert len(host._mcp_collect())==2, 'Cancel must not add the discovered service'
            assert not Path(folder.name,'.worknode','settings.yaml').exists()
            result['ok'] = True
            print('PASS: native MCP list and setup; repository discovery; compact form; cancellation leaves config unchanged; no server started',flush=True)
            QDialog.done(host,QDialog.DialogCode.Rejected)
            app.exit(0)
        except Exception as error:
            print(repr(error),flush=True)
            app.exit(1)

    timer = QTimer()
    timer.timeout.connect(capture_setup)
    QTimer.singleShot(200,capture_page)
    QTimer.singleShot(10000,lambda:app.exit(2))
    code = app.exec()
    setup.deleteLater()
    host.deleteLater()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    folder.cleanup()
    sys.exit(code if result['ok'] else 1)


if __name__ == '__main__':
    main()
