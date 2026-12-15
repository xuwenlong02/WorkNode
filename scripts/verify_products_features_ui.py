"""Offscreen visual check of real feature cards, WebChannel/Cytoscape and template table.

Requires the architecture fixture produced by verify_code_map_ui.py.
"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_OPENGL','software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing --no-sandbox')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from PyQt6.QtCore import QCoreApplication, Qt, QTimer

QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication

from core.documents.file_templates import inspect_template, write_template
from ui.work_products.panel import WorkProductsPanel

root = Path(__file__).resolve().parents[1]
artifacts = root/'.worknode/validation/products-map'
project = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else artifacts/'ai-protocol-fixture'
if not (project/'.worknode/map/snapshot.json').is_file():
    raise SystemExit('请先运行 scripts/verify_code_map_ui.py 生成架构协议夹具。')

app = QApplication(['verify-products-features'])
from PyQt6.QtGui import QFont, QFontDatabase

font = Path('C:/Windows/Fonts/msyh.ttc')
if font.is_file():
    QFontDatabase.addApplicationFont(str(font))
app.setFont(QFont('Microsoft YaHei',10))
from ui.widgets.theme import apply_theme

apply_theme(app,'light',persist=False)
with (patch('ui.work_products.panel.load_settings',return_value=SimpleNamespace(workspace_dir='')),
        patch('ui.work_products.panel.project_entries',return_value=[])):
    panel = WorkProductsPanel()
    panel.set_workspace(str(project))

panel.resize(1360,920)
panel.show()
exit_code = 1

def template_capture():
    global exit_code
    page = panel._pages['templates']
    panel.grab().save(str(artifacts/'template-files-ui.png'))
    assert page.splitter.count()==2
    assert page.file_list.count()>=1
    print('OK: real cards, Qt WebChannel, Cytoscape nodes, split template page and screenshots',flush=True)
    exit_code = 0
    panel.close()
    app.quit()

def template_show():
    from docx import Document
    source = artifacts/'example-template.docx'
    document = Document()
    document.add_heading('项目进展报告',0)
    document.add_paragraph('项目名称：示例项目')
    document.add_paragraph('进展概述：请填写本周完成的工作与下一步安排。')
    document.save(source)
    panel._enter_page('templates')
    page = panel._pages['templates']
    page._loaded(inspect_template(source))
    page.instructions.setPlainText('根据项目的需求与最近改动生成本周报告，保留模板标题；未确定的交付日期标记为待补充。')
    replacements = {page._template.fields[1]['id']:'项目名称：WorkNode',
        page._template.fields[2]['id']:'进展概述：新增代码理解地图和按模板生成文件界面，正在完成集成验证。'}
    output = write_template(page._template, replacements, page.output_path.text())
    page.refresh_files(keep=output)
    QTimer.singleShot(400,template_capture)

def check_canvas(attempt=0):
    page = panel._pages['code_map']
    def result(count):
        if count and count>0:
            panel.grab().save(str(artifacts/'code-map-native-ui.png'))
            if page.coverage.topLevelItemCount()>1:
                panel.grab().save(str(artifacts/'code-map-multilanguage-ui.png'))
            template_show()
        elif attempt<40:
            QTimer.singleShot(200,lambda:check_canvas(attempt+1))
        else:
            print('FAILED: native WebChannel did not render graph',flush=True)
            panel.close()
            app.quit()
    page.canvas.web.page().runJavaScript('window.worknodeMap ? window.worknodeMap.graph.nodes().length : 0',result)

def show_map():
    print('Opening code map with native WebEngine…',flush=True)
    panel.grab().save(str(artifacts/'products-home-ui.png'))
    try:
        panel._enter_page('code_map')
        print('Map page constructed; checking WebChannel…',flush=True)
        check_canvas()
    except Exception:  # noqa: BLE001 -- Report callback errors before closing this verification process.
        import traceback
        traceback.print_exc()
        app.quit()

QTimer.singleShot(400,show_map)
app.exec()
from utils.qt_shutdown import dispose_windows

dispose_windows(app)
raise SystemExit(exit_code)
