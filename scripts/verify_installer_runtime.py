"""Exercise a staged EXE runtime or an unpacked MSIX without loading user projects."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def unpack_msix(report):
    sys.path.insert(0, str(ROOT))
    from tools.packaging.msix import windows_sdk
    package = Path(report['installer'])
    with package.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != report['sha256']:
            raise ValueError('The MSIX does not match the build report')
    folder = Path(tempfile.mkdtemp(prefix='WorkNode MSIX-'))
    with (folder/'unpack.log').open('wb') as log:
        subprocess.run([windows_sdk()/'makeappx.exe', 'unpack', '/p', package, '/d', folder/'app-root'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    root = folder/'app-root'
    if not (root/'AppxSignature.p7x').is_file():
        raise ValueError('Missing MSIX signature')
    if (root/'runtime/runtime.ready').read_text(encoding='utf-8') != report['release_id']:
        raise ValueError('Runtime does not match this build')
    return root


def smoke(directory,output):
    directory=Path(directory).resolve()
    os.environ['QT_QPA_PLATFORM']='offscreen'
    os.environ['QTWEBENGINE_CHROMIUM_FLAGS']='--disable-gpu --disable-gpu-compositing'
    os.environ['QT_API']='pyqt6'
    os.environ['WORKNODE_DATA_DIR']=str(directory/'test-profile/WorkNode')
    os.chdir(directory/'app')
    sys.path.insert(0,str(directory/'app'))
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtCore import QSettings,QTimer
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QFont,QFontDatabase
    QSettings.setDefaultFormat(QSettings.Format.IniFormat)
    QSettings.setPath(QSettings.Format.IniFormat,QSettings.Scope.UserScope,str(directory/'test-profile/Qt'))
    from ui.main_window import MainWindow
    app=QApplication(['worknode-installed-smoke'])
    # The offscreen Qt backend does not load Windows fallback fonts on its own.
    for name in ('msyh.ttc', 'seguisym.ttf', 'seguiemj.ttf'):
        font = Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/name
        if font.is_file():
            QFontDatabase.addApplicationFont(str(font))
    app.setFont(QFont('Microsoft YaHei',10))
    from ui.widgets.theme import apply_theme
    apply_theme(app,'light',persist=False)
    window=MainWindow()
    window.show()
    state={'ok':False}
    def finish():
        state['ok']=window.isVisible() and window.width()>300 and window.project_tabs.count()==1
        if state['ok']:
            Path(output).parent.mkdir(parents=True,exist_ok=True)
            state['ok']=window.grab().save(str(output))
        app.quit()
    QTimer.singleShot(2500,finish)
    app.exec()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    if not state['ok']:raise RuntimeError('Installed application did not render its window')
    print('PASS: fresh installed runtime rendered MainWindow',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path)
    parser.add_argument('--reuse',type=Path)
    parser.add_argument('--skip-install',action='store_true')
    parser.add_argument('--ui-child',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'docs/validation/installer/installed-window.png')
    args=parser.parse_args()
    if args.ui_child:
        smoke(args.ui_child,args.output)
        return
    if args.report is None:
        sys.path.insert(0, str(ROOT))
        from tools.packaging.build import default_exe_report
        args.report = default_exe_report('WorkNode')
    report=json.loads(args.report.read_text(encoding='utf-8'))
    msix = Path(report['installer']).suffix.lower() == '.msix'
    if args.reuse:
        directory=args.reuse.resolve()
    elif msix:
        directory=unpack_msix(report)
    else:
        directory=Path(tempfile.mkdtemp(prefix='安装 验证-',dir=ROOT/'.worknode/packaging'))
        shutil.copytree(report['stage'],directory,dirs_exist_ok=True)
    environment=dict(os.environ,LOCALAPPDATA=str(directory/'test-profile'),PYTHONUTF8='1',QT_API='pyqt6')
    if msix:
        environment.update(WORKNODE_DATA_DIR=str(directory/'test-profile/WorkNode'),
                           PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
        environment.pop('PYTHONHOME', None)
        environment.pop('PYTHONPATH', None)
        subprocess.run([directory/'runtime/Scripts/python.exe', '-I', '-B', '-X', 'utf8',
                        directory/'installer/check_runtime.py'], env=environment, cwd=directory, check=True)
    elif not args.skip_install:
        subprocess.run(['powershell','-NoLogo','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                        '-File',str(directory/'installer/install-runtime.ps1'),'-InstallDirectory',str(directory)],
                       env=environment,check=True)
    subprocess.run([str(directory/'runtime/Scripts/python.exe'),'-X','utf8',str(Path(__file__).resolve()),
                    '--ui-child',str(directory),'--output',str(args.output.resolve())],
                   env=environment,check=True,timeout=60)
    result=dict(installation=str(directory),python=str(directory/'runtime/Scripts/python.exe'),
                downloads_verified=not msix and not args.skip_install,window_rendered=True,installer_sha256=report['sha256'])
    args.output.with_suffix('.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS: independent Python/dependency installation and GUI; '+str(directory),flush=True)


if __name__=='__main__':main()
