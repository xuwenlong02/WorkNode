"""Capture the real document viewer before/after height-only expansion in a temporary project."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_OPENGL','software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')

from pathlib import Path
import json
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from PyQt6.QtCore import Qt,QCoreApplication
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtGui import QFont,QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDockWidget,QLabel,QMainWindow,QToolBar,QWidget

from core.markdown.diagram_examples import EXAMPLES
from core.project.product_document_sources import save_directory_selection
from ui.work_products.document_directories import DocumentDirectoriesDialog
from ui.components.directory_multi_select import DirectoryMultiSelectDialog
from ui.work_products.panel import WorkProductsPanel
from ui.widgets.theme import apply_theme
from utils.qt_shutdown import dispose_windows


def dimensions(host,page):
    origin = page.preview.mapTo(host,page.preview.rect().topLeft())
    return dict(x=origin.x(),y=origin.y(),width=page.preview.width(),height=page.preview.height(),columns=page.splitter.sizes())


def main():
    app = QApplication(['vertical-document-preview'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei',10))
    output = ROOT/'docs/validation/work-products-reading'
    output.mkdir(parents=True,exist_ok=True)
    evidence = {}
    with tempfile.TemporaryDirectory(prefix='WorkNode-reader-') as folder:
        project = Path(folder)
        doc = project/'docs/design/连接方案.md'
        doc.parent.mkdir(parents=True)
        doc.write_text('# 手机与车载系统连接方案\n\n## 连接方式\n\n'+EXAMPLES[0].description+'\n\n'+EXAMPLES[0].markdown
            +'\n\n## 实现与验证\n\n连接方式、上层协议和能力协商分别描述，按实际设备规格确认。\n'*8,encoding='utf-8')
        visible = {'docs/design/连接方案.md', 'README.md', 'docs/api/说明.MD', 'notes/说明.md'}
        for relative in visible - {'docs/design/连接方案.md'}:
            path = project/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('# 项目文档\n正文\n',encoding='utf-8')
        for relative in ('.worknode/hidden.md', '.claude/hidden.md', 'nested/.worknode/hidden.md', 'nested/.claude/hidden.md', 'not-selected/hidden.md', 'notes/subdirectory/hidden.md'):
            path = project/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('# 不应出现在列表\n',encoding='utf-8')
        selected = [str(project / directory) for directory in ('.', 'docs/design', 'docs/api', 'notes')]
        save_directory_selection(str(project), selected)
        host = QMainWindow()
        host.setWindowTitle('WorkNode · 工作产出')
        host.resize(1440,920)
        toolbar = QToolBar('页面导航',host)
        toolbar.setObjectName('navigationToolbar')
        for title in ('开始工作','工作产出','仓库管理','SKILL 管理'):
            toolbar.addAction(title)
        host.addToolBar(toolbar)
        host.menuBar().addMenu('文件')
        host.menuBar().addMenu('视图')
        host.menuBar().addMenu('工具')
        host.menuBar().addMenu('帮助')
        host.statusBar().showMessage('就绪 · 当前项目文档')
        placeholder = QWidget()
        placeholder.setFixedSize(0,0)
        host.setCentralWidget(placeholder)
        nav = QDockWidget('导航',host)
        nav.setObjectName('navigationDock')
        nav.setFixedWidth(160)
        nav.setWidget(QLabel('  开始工作\n\n  工作产出\n\n  仓库管理'))
        nav.setTitleBarWidget(QWidget())
        host.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,nav)
        center = QDockWidget('主视图',host)
        center.setObjectName('productsDock')
        center.setTitleBarWidget(QWidget())
        panel = WorkProductsPanel(host)
        panel.display.set_fill(False)
        center.setWidget(panel)
        host.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,center)
        with patch('ui.work_products.doc_page.run_cpu',return_value=None):
            panel._enter_page('design')
            panel.project_combo.addItem('车载连接示例',str(project))
            panel.project_combo.setCurrentIndex(0)
        page = panel._pages['design']
        for _ in range(250):
            if not page._loading_files:
                break
            QTest.qWait(20)
        assert not page._loading_files, 'Document discovery did not finish'
        paths = [page.file_list.item(row).data(Qt.ItemDataRole.UserRole) for row in range(page.file_list.count())]
        assert {Path(path).relative_to(project).as_posix() for path in paths} == visible, paths
        page.file_list.setCurrentRow(paths.index(str(doc)))
        for theme in ('light','dark'):
            apply_theme(app,theme,persist=False)
            host.show()
            host.resizeDocks([nav],[160],Qt.Orientation.Horizontal)
            QTest.qWait(1200)
            before = dimensions(host,page)
            source = page.preview._buffer
            host.grab().save(str(output/(theme+'-normal.png')))
            dialog = DocumentDirectoriesDialog(str(project), host)
            dialog.show()
            QTest.qWait(100)
            dialog.grab().save(str(output/(theme+'-directories.png')))
            dialog.reject()
            picker = DirectoryMultiSelectDialog(str(project), host, within_project=False)
            picker.show()
            for _ in range(100):
                QTest.qWait(10)
                if not picker._initial_location_pending:
                    break
            index = picker.tree.currentIndex()
            assert Path(picker.model.filePath(index)) == project
            assert picker.tree.isExpanded(index)
            assert picker.tree.visualRect(index).intersects(picker.tree.viewport().rect())
            assert not picker._initial_location_pending
            picker.grab().save(str(output/(theme+'-directory-picker.png')))
            picker.reject()
            controls = panel.display_controls
            controls.show()
            QTest.mouseClick(controls.vertical_button,Qt.MouseButton.LeftButton)
            QTest.qWait(400)
            expanded = dimensions(host,page)
            assert expanded['height']>before['height']+100,(before,expanded)
            assert expanded['x']==before['x'] and expanded['width']==before['width'],(before,expanded)
            assert expanded['columns']==before['columns'],(before,expanded)
            assert expanded['y']<10,expanded
            assert host.menuBar().isHidden() and host.statusBar().isHidden() and toolbar.isHidden()
            assert page.directory_picker.isHidden()
            assert page.preview._buffer==source
            host.grab().save(str(output/(theme+'-expanded.png')))
            QTest.mouseClick(controls.vertical_button,Qt.MouseButton.LeftButton)
            QTest.qWait(300)
            restored = dimensions(host,page)
            assert restored==before,(before,restored)
            assert host.menuBar().isVisible() and host.statusBar().isVisible() and toolbar.isVisible()
            assert page.directory_picker.isVisible()
            host.grab().save(str(output/(theme+'-restored.png')))
            evidence[theme] = dict(before=before,expanded=expanded,restored=restored,documents=sorted(visible))
        host.close()
        host.deleteLater()
        QTest.qWait(100)
    (output/'result.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    dispose_windows(app)
    print(json.dumps(evidence,ensure_ascii=False))


if __name__=='__main__':
    main()
