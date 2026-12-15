"""Native sandbox/media UI renders with generated files; no device or WebEngine."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef
from core.devices.files import DeviceFile, DeviceFiles
from ui.components.device_file_locations import DeviceFileLocations
from ui.components.device_files_panel import DeviceFilesPanel
from ui.widgets.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    if Path('C:/Windows/Fonts/msyh.ttc').is_file():
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
        app.setFont(QFont('Microsoft YaHei', 10))
    settings = Mock()
    settings.value.return_value = ''
    panel = DeviceFilesPanel(Mock(), lambda fn, done: done(fn()), locations=DeviceFileLocations(settings))
    device = DeviceRef('harmony', 'QA-generated-device')
    panel.set_device(device)
    photo = '/storage/media/100/local/files/Photo'
    base = '/data/storage/el2/base'
    def entry(path, kind='directory', read_only=False):
        return DeviceFile(path.rsplit('/', 1)[-1], path, kind, 246 if kind == 'file' else None, 1792200000,
                          'drwxrwx--x' if kind == 'directory' else '-rw-rw----', read_only=read_only)
    media, sandbox = Mock(spec=DeviceFiles), Mock(spec=DeviceFiles)
    media.debug_apps.return_value = ['com.example.debug']
    media.list.side_effect = lambda device, path: dict(path=path, entries=[entry(photo + '/album-01', read_only=True),
        entry(photo + '/sample.jpg', 'file', True)], truncated=False, read_only=True, notice='QA 生成目录；媒体服务只读')
    mapping = {base: [entry(base + '/files'), entry(base + '/database')],
               base + '/files': [entry(base + '/files/sample.txt', 'file')]}
    sandbox.list.side_effect = lambda device, path: dict(path=path, entries=mapping[path], truncated=False)
    output = ROOT / 'docs/validation/device-assistants'
    output.mkdir(parents=True, exist_ok=True)
    screenshots = []
    for scope in ('media', 'sandbox'):
        panel._reset()
        panel.bundle = ''
        panel.files = media
        if scope == 'media':
            panel._update_file_actions()
            panel.navigate(photo)
        else:
            panel.sandbox_input.setText('com.example.debug')
            with patch('ui.components.device_files_panel.DeviceFiles', return_value=sandbox):
                panel.open_sandbox()
            panel.tree.nodes[base + '/files'].setExpanded(True)
            panel.status.setText('QA 生成目录；当前应用的沙箱视图，可返回设备文件。')
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            panel.resize(900, 560)
            panel.show()
            panel.ensurePolished()
            panel.layout().activate()
            name = 'device-file-' + scope + '-' + theme + '.png'
            assert panel.grab().save(str(output / name))
            screenshots.append(name)
            assert panel.rect().contains(panel.sandbox_input.geometry())
            assert panel.rect().contains(panel.sandbox_open_button.geometry())
            if scope == 'sandbox':
                assert panel.rect().contains(panel.scope_button.geometry())
            panel.hide()
    panel.shutdown()
    panel.deleteLater()
    result = dict(status='passed', nativeWidgetsOnly=True, data='Generated application and media fixtures, not hardware screenshots', screenshots=screenshots)
    (output / 'device-file-channels-ui.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
