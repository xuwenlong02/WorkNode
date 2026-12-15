"""Render the merged project configuration using generated local documents."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui.main_window import MainWindow  # noqa: F401 - Import WebEngine before QApplication; no view constructed.
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication, QDialog
from core.ai_module.ai_config import AIProjectConfig, save_config
from ui.ai_config_dialog import AIConfigDialog
from ui.components.project_defaults_dialog import ProjectDefaultsDialog
from ui.widgets.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT/'.worknode/ai_work/project-context-ui'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='worknode-project-context-') as folder:
        root = Path(folder)
        for path in ('src', 'tests', 'docs'):
            (root/path).mkdir()
        (root/'docs/需求说明.md').write_text('# 需求说明\n\nREQ-01：两台设备并排对比，可录制为一个视频。\n', encoding='utf-8')
        save_config(folder, AIProjectConfig(project_spec='沿用现有架构与开源组件；基于关注目录的代码分析与开发。\n未知事项先说明，不能编造验证结果。',
            project_context=dict(code_roots=['src', 'tests'],
                requirements=dict(text='手机与车载系统的连接展示，明确每种连接使用的协议。', file='docs/需求说明.md'),
                acceptance=dict(text='两台设备均可操作；视频无中间留白；不同尺寸画面保持比例。'),
                requirements_design=dict(text='描述用户操作步骤、边界情况和可观察结果。'),
                development_design=dict(text='界面负责交互，设备层负责输入，录屏复用 Qt Multimedia。'))))
        with patch.object(AIConfigDialog, '_ping'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
             patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
            dialog = AIConfigDialog(folder, initial_page='项目配置')
            dialog.resize(1060, 820)
            sizes = {}
            for theme in ('light', 'dark'):
                apply_theme(app, theme, persist=False)
                dialog.show()
                dialog.ensurePolished()
                dialog.layout().activate()
                app.processEvents()
                assert dialog.nav.currentItem().text() == '项目配置'
                assert dialog.project_panel.tabs.count() == 5
                assert dialog.project_panel.generate_button.isVisible()
                assert dialog.grab().save(str(output/(theme+'.png')))
                sizes[theme] = dict(width=dialog.width(), height=dialog.height(),
                                    minimumWidth=dialog.minimumSizeHint().width())
                scan = ProjectDefaultsDialog(folder, AIProjectConfig(), dialog, auto_start=False)
                scan.show()
                app.processEvents()
                assert scan.grab().save(str(output/('scan-'+theme+'.png')))
                scan.reject()
                scan.deleteLater()
            dialog._changes.ready = False
            dialog.done(QDialog.DialogCode.Rejected)
            dialog.deleteLater()
    result = dict(status='passed', AIInvoked=False, generatedFixtures=True, sizes=sizes)
    (output/'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
