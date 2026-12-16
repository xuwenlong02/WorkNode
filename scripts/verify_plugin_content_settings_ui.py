"""Capture real queue/prompt settings and verify save, without WebEngine or AI."""
import json
import os
from pathlib import Path
import sys

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QDialogButtonBox
from ui.components.plugin_dialogs import create_plugin_edit_dialog
from ui.widgets.theme import apply_theme
from core.md_plugins.editing import plugin_source
from core.md_plugins.loop import find_loops
from core.md_plugins.loop_edit import configuration, update_configuration
from core.md_plugins.loop_reference import new_reference
from core.md_plugins.workflow_library import append_library
from core.project.workflow_source import new_source


def main():
    app = QApplication(['plugin-content-settings-verification'])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/plugin-content-settings'
    output.mkdir(parents=True, exist_ok=True)
    template = new_source('loop', '批量兼容性验证')
    template = update_configuration(template, {**configuration(template), 'items': 'example/app-a\nexample/app-b',
                                               'concurrency': '2', 'prompt': '检查 {{item}} 的接口兼容性。\n修改后执行测试，记录验证结果与待确认事项。'})
    results = []
    for theme in ('light', 'dark'):
        apply_theme(app, theme, persist=False)
        for kind in ('loop', 'loopref'):
            raw = template if kind == 'loop' else new_reference('批量兼容性验证', site='本次回归')
            saved = []
            dialog = create_plugin_edit_dialog(raw, saved.append)
            dialog.show()
            QTest.qWait(100)
            queue = dialog.content_settings.inputs['items'] if kind == 'loop' else dialog.inputs['items']
            prompt = dialog.content_settings.inputs['prompt']
            assert queue.isVisible() and prompt.isVisible()
            assert dialog.grab().save(str(output / (theme + '-' + kind + '.png')))
            queue.setPlainText('example/app-c\nexample/app-d')
            prompt.setPlainText('逐项核对 {{item}} 的回归结果，并记录依据。')
            dialog.buttons.button(QDialogButtonBox.StandardButton.Save).click()
            assert dialog.result() == QDialog.DialogCode.Accepted
            actual = find_loops(saved[0] if kind == 'loop' else append_library(saved[0], [template]))[0]
            assert actual.items == ('example/app-c', 'example/app-d')
            assert actual.prompt.endswith(prompt.toPlainText())
            assert actual.execution == find_loops(template)[0].execution
            assert plugin_source(saved[0])['info'] == kind
            dialog.close()
            direct = create_plugin_edit_dialog(raw, lambda _: None, section='prompt')
            direct.show()
            QTest.qWait(80)
            assert direct.focusWidget() is direct.content_settings.inputs['prompt']
            assert direct.grab().save(str(output / (theme + '-' + kind + '-prompt.png')))
            direct.close()
            results.append(dict(theme=theme, plugin=kind, saved=True, execution_preserved=True, prompt_entry_focused=True))
    (output / 'result.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print('PASS: loop/loopref queue and prompt settings, direct prompt entry, save and execution preservation (light/dark)')


if __name__ == '__main__':
    main()
