"""Install and render the separate mirror in isolation, without contacting any device."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def smoke(directory, output):
    directory, output = Path(directory).resolve(), Path(output).resolve()
    sys.path.insert(0, str(directory/'app'))
    os.chdir(directory/'app')
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ['QTWEBENGINE_CHROMIUM_FLAGS'] = '--disable-gpu --disable-gpu-compositing'
    os.environ['WORKNODE_DATA_DIR'] = str(directory/'test-profile/WorkNode')
    from PyQt6.QtCore import QTimer
    from PyQt6.QtGui import QFont, QFontDatabase
    from PyQt6.QtWidgets import QApplication
    from ui.components.device_mirror_panel import DeviceMirrorPanel
    from ui.mirror_window import MirrorWindow
    from ui.widgets.theme import apply_theme
    import mirror_main
    DeviceMirrorPanel.on_show = lambda self: self.status.setText('界面验证：未连接设备，未执行 ADB/HDC 命令。')
    original = MirrorWindow.__init__
    errors, results = [], {}
    def construct(self, *args, **kwargs):
        original(self, *args, **kwargs)
        def inspect():
            try:
                app = QApplication.instance()
                font = Path('C:/Windows/Fonts/msyh.ttc')
                if font.is_file():
                    QFontDatabase.addApplicationFont(str(font))
                    app.setFont(QFont('Microsoft YaHei', 10))
                output.mkdir(parents=True, exist_ok=True)
                sizes = {}
                for theme in ('light', 'dark'):
                    apply_theme(app, theme, persist=False)
                    for more in (False, True):
                        self.more.setChecked(more)
                        app.processEvents()
                        name = theme+('-expanded' if more else '-compact')
                        assert self.grab().save(str(output/(name+'.png')))
                        sizes[name] = [self.width(), self.height()]
                assert not self.isModal()
                assert not any(name.startswith('core.ai_module') for name in sys.modules)
                results.update(status='passed', pid=os.getpid(), AIImported=False, DeviceCommands=False,
                               sharedPanel=isinstance(self.panel, DeviceMirrorPanel), sizes=sizes)
            except Exception as error:
                errors.append(str(error))
            finally:
                self.close()
        QTimer.singleShot(150, inspect)
    MirrorWindow.__init__ = construct
    code = mirror_main.main(['--project', str(directory/'example-project')])
    if errors or code:
        raise RuntimeError(str(errors) + ' exit=' + str(code))
    (output/'result.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(results), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--directory', type=Path, default=ROOT/'.worknode/ai_work/standalone-mirror/installation')
    parser.add_argument('--output', type=Path, default=ROOT/'.worknode/ai_work/standalone-mirror/ui')
    parser.add_argument('--skip-install', action='store_true')
    parser.add_argument('--child', action='store_true')
    args = parser.parse_args()
    directory = args.directory.resolve()
    if args.child:
        smoke(directory, args.output)
        return
    if args.report is None:
        sys.path.insert(0, str(ROOT))
        from tools.packaging.build import default_exe_report
        args.report = default_exe_report('WorkNodeMirror')
    report = json.loads(args.report.read_text(encoding='utf-8'))
    shutil.copytree(report['stage'], directory, dirs_exist_ok=True)
    env = dict(os.environ, LOCALAPPDATA=str(directory/'test-profile'), PYTHONUTF8='1', QT_API='pyqt6')
    if not args.skip_install:
        subprocess.run(['powershell', '-NoLogo', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
            '-File', str(directory/'installer/install-runtime.ps1'), '-InstallDirectory', str(directory)],
            check=True, env=env)
    subprocess.run([str(directory/'runtime/Scripts/python.exe'), '-X', 'utf8', str(Path(__file__).resolve()),
        '--child', '--directory', str(directory), '--output', str(args.output.resolve())],
        check=True, env=env, timeout=40)


if __name__ == '__main__':
    main()
