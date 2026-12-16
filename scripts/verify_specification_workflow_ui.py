"""Render the actual feature workspace in both themes using a disposable project."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('QT_OPENGL','software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu --disable-gpu-compositing')

from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from PyQt6.QtCore import QCoreApplication,Qt
from PyQt6.QtGui import QFont,QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.documents.importing import read_import
from core.specifications.presets import PresetCatalog,builtin_preset
from ui.components.specification_templates_dialog import SpecificationTemplatesDialog
from ui.components.specification_workspace import SpecificationWorkspace
from ui.specification_controller import SpecificationController
from ui.widgets.theme import apply_theme
from tests.test_specification_workflow import SPEC,PLAN,TASKS,make_docx


def main():
    app = QApplication(['specification-workflow-preview'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    output = ROOT/'docs/validation/specification-workflow'
    output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='WorkNode-SDD-') as folder:
        view = SpecificationWorkspace(folder)
        with patch('ui.components.ai_model_catalog.run_cpu',return_value=object()):
            controller = SpecificationController(view,step_binding='demo-step')
        controller.create('MCP 全局连接与项目独立启用')
        feature = controller.feature
        word = Path(folder)/'客户需求说明.docx'
        make_docx(word,image=True)
        controller.store.import_document(feature,read_import(word))
        for kind,text in (('requirements',SPEC),('design',PLAN),('tasks',TASKS)):
            controller.store.save(feature,kind,text,generated=True)
            if kind in ('requirements','design'):
                controller.store.approve(feature,kind)
        for theme in ('light','dark'):
            apply_theme(app,theme,persist=False)
            controller.reload(feature,'requirements')
            controller.message('已导入客户 Word 需求。当前需求与设计已确认，可勾选左侧任务进行开发和验证。')
            view.tasks.item(0).setCheckState(Qt.CheckState.Checked)
            view.show()
            QTest.qWait(1000)
            content = []
            view.preview.web.page().runJavaScript('document.body.innerText',content.append)
            for _ in range(50):
                if content:
                    break
                QTest.qWait(20)
            assert content and 'FR-001' in content[0],content
            assert view.grab().save(str(output/(theme+'-requirements.png')))
            controller.select(feature,'tasks')
            QTest.qWait(500)
            assert view.grab().save(str(output/(theme+'-tasks.png')))
            if theme=='light':
                controller.source(controller.store.metadata(feature)['sources'][0])
                QTest.qWait(500)
                images = []
                view.preview.web.page().runJavaScript("Array.from(document.images).map(image=>image.naturalWidth)",images.append)
                for _ in range(50):
                    if images:
                        break
                    QTest.qWait(20)
                assert images and images[0] and images[0][0]>0,images
                assert view.grab().save(str(output/'light-imported-word.png'))
            templates = SpecificationTemplatesDialog(controller.store.template(feature),view,
                catalog=PresetCatalog(Path(folder)/'shared-templates'))
            templates.list.setCurrentRow(1)
            templates.show()
            QTest.qWait(150)
            assert '场景与优先级' in templates.preview.traits.text()
            assert templates.grab().save(str(output/(theme+'-template-preview.png')))
            templates.preview.show_stage('verification')
            QTest.qWait(100)
            assert templates.grab().save(str(output/(theme+'-template-verification.png')))
            if theme=='light':
                templates.clone()
                templates.fields['name'].setText('团队规范 · 接口与回归')
                templates.policy.appendPlainText('接口变更必须说明兼容影响；验证结论引用实际回归证据。')
                QTest.qWait(100)
                assert templates.grab().save(str(output/'light-template-customize.png'))
                assert templates.save()
            templates.close()
            templates.deleteLater()
            QTest.qWait(50)
        view.close()
        view.deleteLater()
        QTest.qWait(100)
    print(output)


if __name__=='__main__':
    main()
