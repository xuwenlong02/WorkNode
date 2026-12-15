"""Read-only comparison of /data enumeration and DevEco-style navigation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication
from core.devices import get_device_service
from core.devices.files import DeviceFiles
from ui.components.device_file_locations import DeviceFileLocations
from ui.components.device_files_panel import DeviceFilesPanel
from ui.widgets.theme import apply_theme

OUTPUT = ROOT / 'docs/validation/device-assistants'


def verify(serial):
    service = get_device_service()
    devices = [d for d in service.discover('harmony') if d.serial == serial and d.state == 'device']
    if len(devices) != 1:
        raise RuntimeError('请指定一台已连接的 Harmony 设备')
    device, files = devices[0], DeviceFiles(service)
    tool = Path(service.tool('harmony'))
    result = dict(status='passed', serial=serial, readOnlyDeviceOperations=True,
        hdc=dict(path=str(tool), sha256=hashlib.sha256(tool.read_bytes()).hexdigest(),
                 version=service.run([str(tool), 'version'])), identity=service.shell(device, ['id']), paths=[])
    for path in ('/data', '/data/local', '/data/local/tmp', '/'):
        try:
            listing = service.shell(device, ['ls', '-l', '-A', path])
            direct = dict(status='readable', lines=len(listing.splitlines()))
        except RuntimeError as exc:
            direct = dict(status='denied' if 'Permission denied' in str(exc) else 'error', error=str(exc))
        start = time.monotonic()
        listing = files.list(device, path)
        summary = dict(path=path, directLs=direct, navigation=listing.get('navigation', False),
                       entries=len(listing['entries']), truncated=listing['truncated'],
                       seconds=round(time.monotonic() - start, 3))
        if listing.get('navigation'):
            summary['navigationChildren'] = [dict(path=e.path, navigationOnly=e.virtual) for e in listing['entries']]
        result['paths'].append(summary)
    data = result['paths'][0]
    if data['directLs']['status'] == 'denied':
        assert data['navigation'] and [e['path'] for e in data['navigationChildren']] == ['/data/app', '/data/local', '/data/log']
    assert not result['paths'][2]['navigation']
    return result, device, service


def render(device, service):
    app = QApplication.instance() or QApplication(sys.argv)
    if Path('C:/Windows/Fonts/msyh.ttc').is_file():
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
        app.setFont(QFont('Microsoft YaHei', 10))
    settings = Mock()
    settings.value.return_value = ''
    panel = DeviceFilesPanel(service, lambda fn, done: done(fn()), locations=DeviceFileLocations(settings))
    panel.set_device(device)
    panel.navigate('/data')
    panel.tree.nodes['/data/local'].setExpanded(True)
    assert '/data/local/tmp' in panel.tree.nodes
    screenshots = []
    for theme in ('light', 'dark'):
        apply_theme(app, theme, persist=False)
        panel.resize(900, 520)
        panel.show()
        panel.ensurePolished()
        panel.layout().activate()
        name = 'device-file-data-navigation-' + theme + '.png'
        assert panel.grab().save(str(OUTPUT / name))
        screenshots.append(name)
        panel.hide()
    panel.shutdown()
    panel.deleteLater()
    return screenshots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result, device, service = verify(args.serial)
    result['screenshots'] = render(device, service)
    result['screenshotsScope'] = 'Real /data navigation responses; /data/local/tmp is not expanded in screenshots. No private file names are retained.'
    (OUTPUT / 'device-file-access.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
