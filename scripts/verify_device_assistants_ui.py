"""Render native pages against a real parsed test trace; never construct WebEngine.

The generated trace is an explicit QA fixture, not device performance evidence.
"""
import json
import os
from pathlib import Path
import sys
import tempfile

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# Import WebEngine-linked modules before QApplication, without instantiating any view.
from ui.main_window import MainWindow  # noqa: F401
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase, QFont
from ui.device_manager import DeviceManagerPanel
from ui.development_assistants import DevelopmentAssistantsPanel
from ui.components.device_tools_dialog import DeviceToolsDialog
from ui.components.device_mirror_panel import DeviceMirrorPanel
from core.devices import get_device_service
from core.profiling import ProfilerService
from ui.widgets.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    # Windows' offscreen plugin has no system font database. Supply a real installed
    # font to this validation process so screenshots contain readable Chinese.
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
        app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/device-assistants'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='worknode-page-qa-') as temporary:
        workspace = Path(temporary)
        source = workspace / 'ui-fixture.json'
        source.write_text(json.dumps({'traceEvents': [
            {'name': 'QA fixture / frame', 'ph': 'X', 'pid': 1, 'tid': 2, 'ts': 1000, 'dur': 12000},
            {'name': 'QA fixture / work', 'ph': 'X', 'pid': 1, 'tid': 2, 'ts': 14000, 'dur': 4000},
        ]}), encoding='utf-8')
        service = get_device_service()
        record = ProfilerService(workspace, service).import_trace(source)
        assert record['status'] == 'ready', record.get('error')
        device = DeviceManagerPanel(service=service)
        # Enter only for rendering; do not run discovery against a user device.
        from unittest.mock import patch
        with patch.object(DeviceMirrorPanel, 'refresh_devices'):
            device.open_mirroring()
        device.return_home()
        assistants = DevelopmentAssistantsPanel()
        assistants.set_workspace(str(workspace))
        assistants.on_show()
        profiler = assistants.open_assistant('profiler')
        profiler.refresh_records(record['id'])
        tools = DeviceToolsDialog(service.paths)
        while tools._pending:
            tools._discover_next()
        sizes = {}
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            for name, page, feature in [('devices', device, None), ('device-mirroring',device,'mirroring'),
                    ('assistants-home',assistants,None), ('assistants', assistants,'profiler'), ('tools', tools,None)]:
                if page in (device,assistants):
                    if feature:
                        with patch.object(DeviceMirrorPanel, 'refresh_devices'):
                            page.open_feature(feature)
                    else:
                        page.return_home()
                page.resize(1200 if name != 'tools' else 760, 820 if name != 'tools' else 700)
                page.show()
                page.ensurePolished()
                page.layout().activate()
                page.grab().save(str(output / (name + '-' + theme + '.png')))
                hint = page.minimumSizeHint()
                sizes[name + '-' + theme] = dict(width=page.width(), height=page.height(),
                                                minimumWidth=hint.width(), minimumHeight=hint.height())
                page.hide()
        assert profiler.hotspots.rowCount() == 2, profiler.summary.toPlainText()
        assert profiler.metric_bars.values, 'Real parsed QA fixture must produce bars'
        device.shutdown()
        assistants.shutdown()
        for page in (device, assistants, tools):
            page.deleteLater()
        result = dict(status='passed', nativeWidgetsOnly=True, deviceOperations=False,
                      font=app.font().family(),
                      data='Generated QA fixture processed by actual Perfetto; not device measurements',
                      profilerStatus=record['status'], hotspots=2, sizes=sizes)
        (output / 'native-pages.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
