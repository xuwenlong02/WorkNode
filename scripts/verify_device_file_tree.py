"""Native file-tree renders; optional isolated file roundtrip on one selected device."""
import argparse
import json
import os
from pathlib import Path
import sys
from unittest.mock import Mock
import tempfile
import uuid

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef, get_device_service
from core.devices.files import DeviceFile, DeviceFiles
from ui.components.device_file_locations import DeviceFileLocations
from ui.components.device_file_browser_page import DeviceFileBrowserPage
from ui.widgets.theme import apply_theme

OUTPUT = ROOT / 'docs/validation/device-assistants'


def render():
    app = QApplication.instance() or QApplication(sys.argv)
    if Path('C:/Windows/Fonts/msyh.ttc').is_file():
        QFontDatabase.addApplicationFont('C:/Windows/Fonts/msyh.ttc')
        app.setFont(QFont('Microsoft YaHei', 10))
    service = Mock()
    panel = DeviceFileBrowserPage(service=service)
    settings = Mock()
    settings.value.return_value = ''
    browser = panel.file_browser
    browser.locations = DeviceFileLocations(settings)
    browser.submit = lambda fn, done: done(fn())
    def item(path, kind, size=128):
        return DeviceFile(path.rsplit('/', 1)[-1], path, kind, size, 1789633200,
                          'drwxr-xr-x' if kind == 'directory' else '-rw-r--r--')
    base = '/data/local/tmp'
    data = {base: [item(base + '/logs', 'directory'), item(base + '/worknode', 'directory'), item(base + '/app.log', 'file', 12502)],
            base + '/worknode': [item(base + '/worknode/config', 'directory'), item(base + '/worknode/cache', 'directory'), item(base + '/worknode/readme.txt', 'file', 314)],
            base + '/worknode/config': [item(base + '/worknode/config/settings.json', 'file', 246), item(base + '/worknode/config/界面配置.json', 'file', 512)]}
    browser.files = Mock(spec=DeviceFiles)
    browser.files.list.side_effect = lambda device, path: dict(path=path, entries=data[path], truncated=False)
    device = DeviceRef('harmony', 'QA-generated-device', 'HarmonyOS · 界面样例')
    panel.devices.addItem(device.name, device)
    panel.devices.setCurrentIndex(0)
    panel.on_show()
    browser.tree.nodes[base + '/worknode'].setExpanded(True)
    browser.tree.nodes[base + '/worknode/config'].setExpanded(True)
    browser.tree.setCurrentItem(browser.tree.nodes[base + '/worknode/config'])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result = dict(status='passed', nativeWidgetsOnly=True, webEngineCreated=False,
                  data='Generated device/directory fixtures; not hardware UI evidence', screenshots=[])
    for theme in ('light', 'dark'):
        apply_theme(app, theme, persist=False)
        panel.resize(1440, 900)
        panel.show()
        panel.ensurePolished()
        panel.layout().activate()
        screenshot = OUTPUT / ('device-file-tree-' + theme + '.png')
        assert panel.grab().save(str(screenshot))
        assert browser.parent() is panel
        assert browser.width() == panel.layout().contentsRect().width()
        assert browser.tree.columnWidth(0) > 900
        assert browser.tree.nodes[base + '/worknode/config'].isExpanded()
        menu = browser.actions.menu([item(base + '/worknode/config', 'directory')])
        assert next(a for a in menu.actions() if a.text() == '上传…').isEnabled()
        assert browser.upload_button.isEnabled()
        menu.ensurePolished()
        menu.adjustSize()
        menu_screenshot = OUTPUT / ('device-file-menu-' + theme + '.png')
        assert menu.grab().save(str(menu_screenshot))
        result['screenshots'] += [screenshot.name, menu_screenshot.name]
        menu.deleteLater()
        progress = browser.upload_progress.start('大型视频样例.mp4')
        progress(dict(transferred=768 * 1024**2, total=2 * 1024**3, phase='sending'))
        browser.status.setText('上传进度界面样例；数值为生成数据，非真机传输记录。')
        upload_screenshot = OUTPUT / ('device-upload-progress-' + theme + '.png')
        assert panel.grab().save(str(upload_screenshot))
        assert browser.upload_progress.bar.value() == 375
        result['screenshots'].append(upload_screenshot.name)
        browser.upload_progress.reset()
        panel.hide()
    panel.shutdown()
    panel.deleteLater()
    return result


def hardware(platform, serial):
    service = get_device_service()
    devices = [d for d in service.discover(platform) if d.serial == serial and d.state == 'device']
    if len(devices) != 1:
        raise RuntimeError('未找到指定的已授权设备：' + serial)
    device, files = devices[0], DeviceFiles(service)
    remote = '/data/local/tmp/worknode-tree-test-' + uuid.uuid4().hex
    service.shell(device, ['mkdir', remote])
    try:
        with tempfile.TemporaryDirectory(prefix='worknode-tree-verification-') as temporary:
            local = Path(temporary)
            source = local / "文本 ; ' test.txt"
            expected = '逐层加载\nUnicode 与空格\n'.encode('utf-8')
            source.write_bytes(expected)
            files.mkdir(device, remote, 'folder')
            files.mkdir(device, remote + '/folder', 'nested')
            files.mkdir(device, remote + '/folder', 'empty')
            files.new_file(device, remote + '/folder', 'zero.txt')
            nested = remote + '/folder/nested'
            uploaded = files.upload(device, source, nested)
            source.write_bytes(expected + b'overwrite fixture\n')
            try:
                files.upload(device, source, nested)
                raise AssertionError('Upload overwrote an existing file without confirmation')
            except FileExistsError:
                pass
            probe = local / 'before-overwrite.txt'
            files.download(device, uploaded, probe)
            assert probe.read_bytes() == expected
            expected = source.read_bytes()
            files.upload(device, source, nested, overwrite=True)
            level_one = files.list(device, remote)['entries']
            assert len(level_one) == 1 and level_one[0].kind == 'directory'
            listing = files.list(device, nested)['entries']
            assert len(listing) == 1 and listing[0].name == source.name
            assert listing[0].permissions and listing[0].size == len(expected)
            assert files.stat(device, uploaded).kind == 'file'
            assert files.stat(device, nested).kind == 'directory'
            destination = local / 'saved'
            files.download_directory(device, remote + '/folder', destination)
            assert (destination / 'nested' / source.name).read_bytes() == expected
            assert (destination / 'empty').is_dir()
            assert (destination / 'zero.txt').read_bytes() == b''
            try:
                files.new_file(device, nested, source.name)
                raise AssertionError('New file overwrote an existing file')
            except RuntimeError:
                pass
            assert files.stat(device, uploaded).size == len(expected)
            opened = local / 'opened.txt'
            files.download(device, uploaded, opened)
            assert opened.read_bytes() == expected
            files.delete(device, listing[0])
            assert files.list(device, nested)['entries'] == []
            result = dict(status='passed', platform=platform, serial=serial, temporaryRemoteRoot=remote,
                          checks=['nested listing', 'permissions', 'unicode shell punctuation', 'new file',
                                  'no clobber', 'upload conflict preserves bytes', 'explicit upload overwrite',
                                  'file stat', 'upload', 'open download bytes',
                                  'directory download bytes', 'empty directories', 'delete owned file'])
    finally:
        # Exact UUID directory created above; no shared directory or session is removed.
        assert remote.startswith('/data/local/tmp/worknode-tree-test-') and len(remote.rsplit('-', 1)[-1]) == 32
        service.shell(device, ['rm', '-rf', '--', remote])
    result['temporaryRemoteRootRemoved'] = True
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', help='Opt into isolated hardware checks for this exact device')
    parser.add_argument('--platform', choices=['android', 'harmony'], default='harmony')
    args = parser.parse_args()
    result = render()
    if args.serial:
        result['hardware'] = hardware(args.platform, args.serial)
    (OUTPUT / 'device-file-tree-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
