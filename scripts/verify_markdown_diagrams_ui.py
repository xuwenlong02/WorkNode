"""Render every example with real WebEngine, verify device icons and image copying."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_OPENGL','software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')

from pathlib import Path
import argparse
import json
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from PyQt6.QtCore import Qt,QCoreApplication,QEventLoop,QRect,QTimer
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtGui import QFont,QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QMenu
from ui.components.diagram_examples_dialog import DiagramExamplesDialog
from core.markdown.diagram_examples import EXAMPLES
from ui.widgets.markdown_preview import MarkdownPreview
from ui.widgets.theme import apply_theme
from utils.qt_shutdown import dispose_windows


def evaluate(page,code):
    result = []
    page.runJavaScript(code,result.append)
    deadline = time.monotonic()+3
    while not result and time.monotonic()<deadline:
        QTest.qWait(10)
    assert result,'JavaScript callback timed out'
    return result[0]


def wait_diagram(dialog,example):
    deadline = time.monotonic()+20
    while time.monotonic()<deadline:
        state = evaluate(dialog.preview.web.page(),'''(() => {
          const code=document.querySelector('pre code.language-mermaid');
          const svg=document.querySelector('.wb-mermaid svg');
          return {source:code ? code.textContent.trim() : '', svg:svg ? svg.outerHTML : '',
            width:svg ? svg.getBoundingClientRect().width : 0,height:svg ? svg.getBoundingClientRect().height : 0,
            icons:document.querySelectorAll('.icon-shape').length,
            errors:document.querySelectorAll('.mermaid-error').length};
        })()''')
        if state['source']==example.source.strip() and state['svg'] and state['width']>1 and state['height']>1:
            assert not state['errors'],state
            # WebEngine's compositor paints after Mermaid has updated the DOM.
            QTest.qWait(200)
            return state
        QTest.qWait(60)
    raise AssertionError('Diagram did not render: '+example.id)


def verify_context_entry(app,output,method):
    """A standalone gallery misses the modal WebChannel loading deadlock."""
    preview = MarkdownPreview()
    preview.enable_inline_edit()
    preview.set_markdown('Before\n\nAfter')
    preview.resize(900,700)
    preview.show()
    preview.web.page().setVisible(True)
    commits = []
    preview.edit_block_committed.connect(lambda _,value,__ : commits.append(value))
    loop = QEventLoop()
    errors = []

    def check_gallery():
        if not loop.isRunning():
            return
        dialog = app.activeModalWidget()
        if not isinstance(dialog,DiagramExamplesDialog):
            QTimer.singleShot(50,check_gallery)
            return
        try:
            for index,example in enumerate(EXAMPLES):
                dialog.tabs.setCurrentIndex(1)
                dialog.examples.setCurrentRow(index)
                dialog.tabs.setCurrentIndex(0)
                wait_diagram(dialog,example)
                assert dialog.source.toPlainText()==example.markdown
            dialog.grab().save(str(output/(method+'-insertion.png')))
            QTest.mouseClick(dialog.insert_button,Qt.MouseButton.LeftButton)
        except Exception as error:
            errors.append(error)
            dialog.reject()
        finally:
            QTimer.singleShot(0,loop.quit)

    def open_menu():
        if not loop.isRunning():
            return
        ready = evaluate(preview.web.page(),"typeof bridge!=='undefined' && !!document.querySelector('[data-wb-prose]')")
        if not ready:
            QTimer.singleShot(50,open_menu)
            return
        QTimer.singleShot(100,check_gallery)
        arguments = "-1,'{}'" if method=='onTaskContext' else "'',-1,'{}',0,''"
        preview.web.page().runJavaScript(
            "bridge."+method+"(document.querySelector('[data-wb-prose]').dataset.wbEdit,"+arguments+");")

    choose = lambda menu,*_:next(action for action in menu.actions() if action.text()=='插入图表 / 示意图…')
    timeout = QTimer()
    timeout.setSingleShot(True)
    def expired():
        errors.append(AssertionError('Context insertion timed out: '+method))
        dialog = app.activeModalWidget()
        if isinstance(dialog,DiagramExamplesDialog):
            dialog.reject()
        loop.quit()
    timeout.timeout.connect(expired)
    timeout.start(45000)
    with patch.object(QMenu,'exec',choose):
        QTimer.singleShot(0,open_menu)
        loop.exec()
    timeout.stop()
    preview.close()
    preview.deleteLater()
    if errors:
        raise errors[0]
    assert commits==['Before\n\nAfter\n\n'+EXAMPLES[-1].markdown],repr(commits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'.worknode/ai_work/markdown-diagrams')
    args = parser.parse_args()
    app = QApplication(['markdown-diagram-preview'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei',10))
    output = args.output_dir
    output.mkdir(parents=True,exist_ok=True)
    results = []
    for theme in ('light','dark'):
        apply_theme(app,theme,persist=False)
        dialog = DiagramExamplesDialog(can_insert=True)
        dialog.show()
        for index,example in enumerate(EXAMPLES):
            dialog.examples.setCurrentRow(index)
            state = wait_diagram(dialog,example)
            QTest.qWait(80)
            results.append(dict(theme=theme,id=example.id,icons=state['icons']))
            if index==0:
                assert state['icons']>=2,state['icons']
                assert 'A2DP' in state['svg'] and 'GATT' in state['svg']
                QTest.mouseClick(dialog.copy_image_button,Qt.MouseButton.LeftButton)
                deadline = time.monotonic()+3
                while '图片已复制' not in dialog.status.text() and time.monotonic()<deadline:
                    QTest.qWait(20)
                assert '图片已复制' in dialog.status.text(),dialog.status.text()
                pixmap = QApplication.clipboard().pixmap()
                assert not pixmap.isNull() and pixmap.width()>400 and pixmap.height()>200
                QTest.qWait(150)
                rect = evaluate(dialog.preview.web.page(),"(() => { const r=document.querySelector('.wb-mermaid svg').getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; })()")
                import math
                area = QRect(math.floor(rect['x']),math.floor(rect['y']),math.ceil(rect['width']),math.ceil(rect['height']))
                assert pixmap.toImage()==dialog.preview.web.grab(area).toImage(),'Clipboard copied a stale code frame instead of the rendered diagram'
                assert pixmap.save(str(output/(theme+'-phone-car.png')))
                assert dialog.grab().save(str(output/(theme+'-gallery.png')))
                if theme=='light':
                    (output/'phone-car.svg').write_text(state['svg'],encoding='utf-8')
            if example.id=='layers':
                assert dialog.grab().save(str(output/(theme+'-architecture.png')))
        QTest.mouseClick(dialog.insert_button,Qt.MouseButton.LeftButton)
        assert dialog.selected_markdown==EXAMPLES[-1].markdown
        dialog.deleteLater()
        QTest.qWait(60)
    for method in ('onTaskContext','onPluginContext'):
        verify_context_entry(app,output,method)
    (output/'result.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    dispose_windows(app)
    print('PASS: 7 visible diagrams in both themes; real WebChannel insertion from both context entries; tab switching, icons, clipboard images and source writeback.')


if __name__=='__main__':
    main()
