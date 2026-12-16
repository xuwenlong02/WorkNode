"""Render connection states with fake transport data; never restart a real HDC."""
import json
import os
from pathlib import Path
import sys
from contextlib import nullcontext
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtGui import QFontDatabase, QFont
from PyQt6.QtWidgets import QApplication, QMainWindow, QLabel
from core.devices import DeviceRef, DeviceService
from ui.components.device_connect_dialog import DeviceConnectDialog
from ui.components.device_status import DeviceStatusBar
from ui.widgets.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
        app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/device-connection'
    output.mkdir(parents=True, exist_ok=True)
    service = Mock()
    service.endpoint.side_effect = DeviceService.endpoint
    service.operation.side_effect = lambda _: nullcontext()
    device = DeviceRef('harmony', '192.0.2.10:33449')
    jobs = []
    def schedule(fn, ok, fail):
        jobs.append((fn, ok, fail))
        return object()
    sizes = {}
    with patch('ui.components.device_connect_dialog.run_cpu', schedule):
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            window = QMainWindow()
            window.setCentralWidget(QLabel('连接状态验证（模拟设备）'))
            window.resize(800, 100)
            status = DeviceStatusBar(window)
            window.statusBar().addPermanentWidget(status, 1)
            dialog = DeviceConnectDialog(service=service, device=device)
            dialog.status_changed.connect(status.set_status)
            def capture(state):
                dialog.show()
                dialog.ensurePolished()
                dialog.layout().activate()
                dialog.grab().save(str(output / (state + '-' + theme + '.png')))
                sizes[state + '-' + theme] = [dialog.width(), dialog.height()]
            service.shell.side_effect = lambda device, args, **_: args[1]
            dialog.connect_button.click()
            fn, ok, _ = jobs.pop()
            result = fn()  # Hold the result to render the actual validation phase.
            capture('verifying')
            ok(result)
            assert dialog.isVisible() and dialog.status.property('state') == 'success'
            capture('connected')
            window.show()
            window.grab().save(str(output / ('status-' + theme + '.png')))
            dialog.address.setText('192.0.2.10:33450')
            service.shell.side_effect = RuntimeError('设备命令超时（8 秒）：hdc.exe')
            dialog.connect_button.click()
            fn, _, fail = jobs.pop()
            try:
                fn()
            except RuntimeError as exc:
                fail(str(exc))
            assert dialog.status.property('state') == 'error'
            capture('timeout')
            dialog.reject()
            window.close()
    result = dict(status='passed', nativeWidgetsOnly=True, transport='mock',
                  deviceOperations=False, states=['verifying', 'connected', 'timeout'], sizes=sizes)
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
