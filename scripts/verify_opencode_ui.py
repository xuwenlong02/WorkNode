"""Capture OpenCode settings/composer with native Qt, without network/model calls."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication, QScrollArea

QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module.model_catalog import ModelChoice
from ui.ai_config_dialog import AIConfigDialog
from ui.floating_ai_window import FloatingAIWindow
from ui.widgets.theme import apply_theme


def main():
    output = ROOT / 'docs/validation/opencode-ui'
    output.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    with tempfile.TemporaryDirectory(prefix='worknode-opencode-ui-') as folder, \
            patch.object(AIConfigDialog, '_ping'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
            patch('ui.components.ai_model_catalog.run_cpu', return_value=object()):
        settings = AIConfigDialog(folder)
        settings._services.selector.setCurrentIndex(settings._services.selector.findData('opencode'))
        settings.model_edit.setText('gateway/project-model')
        settings._services.providers.setPlainText(json.dumps({'gateway': {'npm': '@ai-sdk/openai-compatible',
            'options': {'baseURL': 'https://gateway.example/v1', 'apiKey': '{env:WORKNODE_GATEWAY_KEY}'},
            'models': {'project-model': {'name': 'Project model'}}}}, indent=2))
        composer = FloatingAIWindow()
        composer._provider_combo.setCurrentIndex(composer._provider_combo.findData('opencode'))
        composer.set_service_model_defaults('opencode', 'gateway/project-model', '')
        composer.set_model_catalog('opencode', [ModelChoice('gateway/project-model', 'Project model', variants=('low', 'high'))])
        composer.set_service_options('opencode', {'agent': 'build', 'variant': 'high'})
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            composer.resize(620, 720)
            composer.show()
            app.processEvents()
            assert composer.grab().save(str(output / f'{theme}-composer.png'))
            settings.resize(1100, 820)
            settings.show()
            app.processEvents()
            for area in settings.findChildren(QScrollArea):
                if area.isAncestorOf(settings._services.providers):
                    area.ensureWidgetVisible(settings._services.providers)
            app.processEvents()
            assert settings.grab().save(str(output / f'{theme}-settings.png'))
        sip.delete(composer)
        sip.delete(settings)
    app.quit()
    print(output)


if __name__ == '__main__':
    main()
