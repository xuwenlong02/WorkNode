"""Exercise explicit device reloads and keyboard focus with real Qt workers."""
import json
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ui.main_window import MainWindow  # Load WebEngine libraries before QApplication.
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef
from core.devices.controls import Control
from core.devices.mirroring import Frame
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.mirror_text_panel import MirrorTextPanel


def main():
    app = QApplication([])
    calls,failures = [],[]
    lock = threading.Lock()

    def inspect_controls(**options):
        assert options == dict(include_text=True,include_static=True)
        with lock:
            calls.append(time.monotonic())
            count = len(calls)
        if count == 3:
            raise RuntimeError('fixture query failure')
        return (
            Control((20,150,340,174),'Text',False,label='Name',input_label=True),
            Control((20,180,340,244),'TextInput',True,identifier='name',text=f'device name {count}'),
            Control((20,270,340,294),'Text',False,label='Description',input_label=True),
            Control((20,300,340,460),'TextArea',True,identifier='body',
                    text='' if count == 1 else f'device body {count}',multiline=True),
            Control((20,480,340,530),'TextInput',True,identifier='focused',
                    text='' if count == 1 else 'remote focused value'),
            Control((20,580,340,620),'Button',False,label='Submit'),
        )

    panel = MirrorTextPanel(preview=MirrorCanvas())
    panel.resize(800,700)
    panel.show()
    assert panel.phone.isHidden() and panel.toolbar.isHidden()
    session = SimpleNamespace(id='qt-manual-fixture',device=DeviceRef('harmony','fixture'),
        mode='embedded',state='streaming',latest_frame=Frame(360,720,1080,b'\0'*(1080*720)),
        inspect_controls=inspect_controls)
    panel.bind(session)
    panel.resume()
    stage = 0
    stage_started = time.monotonic()
    result = {}

    def check():
        nonlocal stage,stage_started,result
        try:
            if panel._query_busy:
                return
            fields = {field.control.identifier:field for field in panel.phone.fields.values() if field.available}
            elapsed = time.monotonic()-stage_started
            if stage == 0 and elapsed >= 2.2:
                assert len(calls) == 0, 'Binding or showing implicitly read the device'
                stage = 1
                panel.refresh_button.click()
            elif stage == 1 and len(calls) == 1:
                assert fields['name'].editor.value() == 'device name 1'
                app.setActiveWindow(panel)
                fields['focused'].editor.setFocus()
                stage = 2
            elif stage == 2:
                assert fields['focused'].editor.hasFocus()
                stage = 3
                panel.refresh_button.click()
            elif stage == 3 and len(calls) == 2:
                assert fields['focused'].editor.hasFocus(), 'Sync stole input focus'
                assert fields['focused'].editor.value() == 'remote focused value'
                assert fields['focused'].latest.text == 'remote focused value'
                assert fields['name'].editor.value() == 'device name 2'
                assert fields['name'].latest.text == 'device name 2'
                assert fields['body'].editor.value() == 'device body 2', 'Empty unfocused input did not update'
                assert all(control.editable or control.kind == 'Text' for control in panel.phone.controls)
                panel.pause()
                panel.resume()
                assert not panel.phone.fields, 'Page return restored discarded input'
                stage,stage_started = 4,time.monotonic()
            elif stage == 4 and elapsed >= 2.2:
                assert len(calls) == 2, 'Idle or returning to page triggered an automatic read'
                stage = 5
                stage_started = time.monotonic()
                panel.refresh_button.click()
            elif stage == 5 and len(calls) == 3 and elapsed >= .6:
                assert '同步失败' in panel.status.text()
                assert len(calls) == 3, 'Failed query retried automatically'
                stage = 6
                panel.refresh_button.click()
            elif stage == 6 and len(calls) == 4:
                assert fields['body'].editor.value() == 'device body 4'
                assert fields['name'].editor.value() == 'device name 4'
                assert fields['focused'].editor.value() == 'remote focused value'
                panel.bind(None)
                assert panel.phone.isHidden() and panel.toolbar.isHidden()
                assert panel.views.canvas.geometry() == panel.views.rect()
                panel.pause()
                result = dict(status='passed',deviceOperations=False,automaticReads=0,manualReads=4,
                    manualReloadsDeviceValues=True,noDraftCache=True,updatedEmptyUnfocused=True,
                    preservedFocus=True,noRetryAfterFailure=True,noReadOnPageReturn=True,
                    hiddenBeforeStreaming=True,hiddenAfterDisconnect=True,boundTextOnly=True)
                app.quit()
        except BaseException as error:
            failures.append(repr(error))
            app.quit()

    watcher = QTimer()
    watcher.setInterval(50)
    watcher.timeout.connect(check)
    watcher.start()
    deadline = QTimer()
    deadline.setSingleShot(True)
    deadline.timeout.connect(lambda:(failures.append('Manual synchronization timed out'),app.quit()))
    deadline.start(10000)
    app.exec()
    watcher.stop()
    deadline.stop()
    panel.shutdown()
    panel.close()
    if failures:
        raise AssertionError('; '.join(failures))
    assert result
    output = ROOT/'.worknode/ai_work/mirror-focus-fix/mirror-input-sync.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
