"""Navigate the real Qt host and device page with one synthetic live session."""
import json
import os
from pathlib import Path
import sys
import time
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ui.main_window import MainWindow  # Load WebEngine libraries before QApplication.
from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget
from core.devices import DeviceRef
from core.devices.controls import Control
from core.devices.mirroring import Frame, MirrorEvent, MirrorManager
from ui.device_manager import DeviceManagerPanel
from ui.widgets.theme import apply_theme


class NavigationHost(QMainWindow):
    # Exercise the production navigation handler without application startup,
    # project restoration, docks or shutdown operations outside this fixture.
    page_changed = pyqtSignal(int)
    _on_menu_changed = MainWindow._on_menu_changed


def main():
    app = QApplication([])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    apply_theme(app,'light',persist=False)
    service = Mock()
    service.operation.side_effect = lambda owner:nullcontext()
    service.paths.overrides.return_value = {}
    service.leases.return_value = []
    service.discovery_errors = {}
    device = DeviceRef('harmony','QA-restore','投屏恢复测试设备')
    service.discover.return_value = (device,)
    manager = MirrorManager(service=service)
    manager.start = Mock(side_effect=AssertionError('Navigation must not start a device session'))

    def frame(value):
        return Frame(360,720,1080,bytes([value,150,200])*(360*720))

    session = SimpleNamespace(id='qa-live-session',device=device,owner='project-A',
        mode='embedded',state='streaming',message='QA 生成画面 · 非真机投屏',latest_frame=frame(40),
        stop=Mock(),send_input=Mock(),inspect_controls=Mock(),replace_control_text=Mock())
    manager._sessions[device.key] = session
    window = NavigationHost()
    window.stacked_widget = QStackedWidget(window)
    window.setCentralWidget(window.stacked_widget)
    window._apply_nav_page_state = Mock()
    window._on_output_area_context_changed = Mock()
    root = DeviceManagerPanel(service=service,manager=manager)
    root.register_feature('fixture','其他功能','切换测试',lambda parent:QWidget(parent))
    window.stacked_widget.addWidget(root)
    window.stacked_widget.addWidget(QWidget())
    root.set_workspace('project-A')
    mirror = root.open_mirroring()
    mirror.input_panel.phone.apply_layout((Control((20,180,340,260),'TextInput',True,
        identifier='name',runtime_id='name-node',text='device value'),),(360,720))
    field = next(iter(mirror.input_panel.phone.fields.values()))
    field.editor.set_value('保留的本地草稿')
    MainWindow._on_menu_changed(window,0)
    window.resize(1200,820)
    window.show()
    failures,result = [],{}
    stage,started = 0,time.monotonic()

    def assert_restored(value, *, discarded=False):
        assert mirror.canvas.isVisible() and not mirror.canvas.image.isNull()
        assert mirror.canvas.image.pixelColor(0,0).red() == value
        assert mirror.devices.count() == 1 and mirror.current_device().key == device.key
        assert mirror._session is session and manager.sessions() == (session,)
        assert mirror.interaction.session is session and mirror.canvas.keyboard_enabled
        assert mirror.mirror_button.text() == '停止投屏' and mirror.mirror_button.isEnabled()
        assert mirror.input_panel.session is session and mirror.input_panel.phone.isVisible()
        if discarded:
            assert not mirror.input_panel.phone.fields
        else:
            assert next(iter(mirror.input_panel.phone.fields.values())) is field
            assert field.editor.value() == '保留的本地草稿'
        assert session.owner == 'project-A'
        manager.start.assert_not_called()
        session.stop.assert_not_called()
        session.inspect_controls.assert_not_called()

    def check():
        nonlocal stage,started,result
        if time.monotonic()-started < .1:
            return
        started = time.monotonic()
        try:
            if stage == 0:
                assert_restored(40)
                MainWindow._on_menu_changed(window,1)
                root.set_workspace('project-B')
                session.latest_frame = frame(80)
                manager._notify(MirrorEvent('frame',session.id,device.key,frame=session.latest_frame))
            elif stage == 1:
                assert not root.isVisible()
                MainWindow._on_menu_changed(window,0)
            elif stage == 2:
                assert_restored(80,discarded=True)
                root.open_feature('fixture')
            elif stage == 3:
                assert mirror.isHidden()
                assert root.open_mirroring() is mirror
            elif stage == 4:
                assert_restored(80,discarded=True)
                session.latest_frame = frame(120)
                manager._notify(MirrorEvent('frame',session.id,device.key,frame=session.latest_frame))
            elif stage == 5:
                assert_restored(120,discarded=True)
                output = ROOT/'.worknode/ai_work/mirror-focus-fix'
                output.mkdir(parents=True,exist_ok=True)
                assert window.grab().save(str(output/'mirror-restored-return.png'))
                result = dict(status='passed',deviceOperations=False,realQtNavigation=True,
                    singleDeviceRestored=True,mainPageReturn=True,featureTabReturn=True,
                    workspaceChanged=True,originalOwnerPreserved=True,latestFrameRestored=True,
                    subsequentFramesVisible=True,inputDiscardedOnPageReturn=True,
                    duplicateStarts=manager.start.call_count,automaticInputReads=session.inspect_controls.call_count,
                    data='Synthetic session and RGB frames; actual WorkNode host navigation and device widgets')
                (output/'mirror-restore-ui.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
                app.quit()
            stage += 1
        except BaseException as error:
            failures.append(repr(error))
            app.quit()

    watcher = QTimer()
    watcher.setInterval(25)
    watcher.timeout.connect(check)
    watcher.start()
    deadline = QTimer()
    deadline.setSingleShot(True)
    deadline.timeout.connect(lambda:(failures.append('Navigation verification timed out'),app.quit()))
    deadline.start(5000)
    app.exec()
    watcher.stop()
    deadline.stop()
    root.shutdown()
    manager._sessions.clear()
    window.hide()
    window.deleteLater()
    if failures:
        raise AssertionError('; '.join(failures))
    assert result
    print(json.dumps(result))


if __name__ == '__main__':
    main()
