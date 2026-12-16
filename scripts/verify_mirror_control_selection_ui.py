"""Exercise real Qt clicks, asynchronous control selection and local copying."""
import argparse
import json
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--theme',choices=('light','dark'),default='light')
    args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QFontDatabase
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from core.devices import DeviceRef
    from core.devices.controls import parse_layout
    from core.devices.mirroring import Frame
    from ui.components.device_mirror_panel import DeviceMirrorPanel
    from ui.components.mirror_canvas import MirrorCanvas
    from ui.components.mirror_text_panel import MirrorTextPanel
    from ui.widgets.theme import apply_theme

    app=QApplication([])
    font=Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    apply_theme(app,args.theme,persist=False)
    value='测试结果：已完成全部校验🙂\n'+('这是一段只读说明，支持复制完整内容。\n'*12)
    raw=json.dumps({'attributes':{'type':'Page','bounds':'[0,0][360,720]'},'children':[
        {'attributes':{'type':'TextInput','id':'name','bounds':'[20,60][340,112]','text':'正在编辑的名称','focused':True}},
        {'attributes':{'type':'Text','id':'result','bounds':'[20,150][340,300]','text':value}},
        {'attributes':{'type':'Button','id':'save','bounds':'[20,350][340,400]','text':'保存当前记录','clickable':True}},
        {'attributes':{'type':'Image','id':'picture','bounds':'[20,440][200,580]'}},
        {'attributes':{'type':'Text','bounds':'[20,630][340,670]','text':'其他控件不会一起出现在右侧'}},
    ]},ensure_ascii=False)
    image=QImage(360,720,QImage.Format.Format_RGB888)
    image.fill(QColor('#f6f8fc'))
    painter=QPainter(image)
    painter.setFont(QFont('Microsoft YaHei',11))
    painter.setPen(QColor('#26334a'))
    painter.drawText(20,35,'设备应用 · 点击控件查看')
    painter.setBrush(QColor('#ffffff'))
    painter.drawRoundedRect(20,60,320,52,6,6)
    painter.drawText(30,91,'正在编辑的名称')
    painter.drawText(20,150,320,150,int(Qt.TextFlag.TextWordWrap),value)
    painter.setBrush(QColor('#dceafa'))
    painter.drawRoundedRect(20,350,320,50,6,6)
    painter.drawText(20,350,320,50,int(Qt.AlignmentFlag.AlignCenter),'保存当前记录')
    painter.fillRect(20,440,180,140,QColor('#dc9a55'))
    painter.fillRect(40,460,140,100,QColor('#82a6a0'))
    painter.drawText(20,630,320,40,int(Qt.TextFlag.TextWordWrap),'其他控件不会一起出现在右侧')
    painter.end()
    bits=image.bits()
    bits.setsize(image.sizeInBytes())
    frame=Frame(image.width(),image.height(),image.bytesPerLine(),bytes(bits))
    inspectors=[]
    def inspect(**options):
        inspectors.append(threading.get_ident())
        return parse_layout(raw,(360,720),**options)
    session=SimpleNamespace(id='selection-fixture',device=DeviceRef('harmony','fixture'),
        mode='embedded',state='streaming',latest_frame=frame,inspect_controls=inspect,
        send_input=Mock(),replace_control_text=Mock())
    canvas=MirrorCanvas()
    canvas.set_frame(frame)
    canvas.keyboard_enabled=True
    panel=MirrorTextPanel(preview=canvas)
    host=SimpleNamespace(current_device=lambda:session.device,_session=session,input_panel=panel,status=panel.status)
    canvas.input_requested.connect(lambda kind,payload:DeviceMirrorPanel._input(host,kind,payload))
    panel.bind(session)
    panel.resume()
    panel.resize(920,850)
    panel.show()

    def wait_for(predicate):
        deadline=time.monotonic()+8
        while not predicate():
            assert time.monotonic()<deadline,'Qt control selection timed out'
            QTest.qWait(20)

    def click(x,y):
        rect=canvas.image_rect()
        point=QPoint(round(rect.left()+x*rect.width()/360),round(rect.top()+y*rect.height()/720))
        QTest.mouseClick(canvas,Qt.MouseButton.LeftButton,pos=point)
        wait_for(lambda:not panel._focus_pending and not panel._query_busy)
        QTest.qWait(80)

    try:
        QTest.qWait(80)
        click(50,200)
        assert not panel.phone.fields and len(panel.phone.readouts)==1
        readout=panel.phone.readouts[0]
        assert readout.editor.width() >= panel.phone.width()-50
        assert readout.editor.height() >= panel.phone.height()-50
        assert [b.text() for b in readout.editor.actions.buttons]==['复制']
        QTest.mouseClick(readout.editor.actions.copy_button,Qt.MouseButton.LeftButton)
        assert app.clipboard().text()==value
        panel.grab().save(str(args.output_dir/'selected-text.png'))
        click(50,375)
        readout=panel.phone.readouts[0]
        assert panel.phone.controls[0].identifier=='save'
        QTest.mouseClick(readout.editor.actions.copy_button,Qt.MouseButton.LeftButton)
        assert app.clipboard().text()=='保存当前记录'
        panel.grab().save(str(args.output_dir/'selected-button.png'))
        click(60,480)
        readout=panel.phone.readouts[0]
        QTest.mouseClick(readout.editor.actions.copy_button,Qt.MouseButton.LeftButton)
        copied=app.clipboard().image()
        assert (copied.width(),copied.height())==(180,140)
        assert copied.pixelColor(30,30)==image.pixelColor(50,470)
        panel.grab().save(str(args.output_dir/'selected-image.png'))
        click(50,85)
        assert not panel.phone.readouts and len(panel.phone.fields)==1
        editor=next(iter(panel.phone.fields.values())).editor
        assert [b.text() for b in editor.actions.buttons]==['清空','复制','粘贴','确认']
        assert editor.width() >= panel.phone.width()-50
        assert editor.height() >= panel.phone.height()-50
        editor.set_value('可以在这里编辑长段落，确认后回传到手机原来的输入框。\n'*30)
        QTest.qWait(80)
        assert editor.rect().contains(editor.actions.geometry())
        assert not editor.viewport().geometry().intersects(editor.actions.geometry())
        QTest.mouseClick(editor.actions.copy_button,Qt.MouseButton.LeftButton)
        assert app.clipboard().text()==editor.value()
        panel.grab().save(str(args.output_dir/'selected-input.png'))
        before=canvas.image_rect()
        draft=editor.value()
        QTest.mouseClick(panel.phone_button,Qt.MouseButton.LeftButton)
        QTest.qWait(80)
        after=canvas.image_rect()
        assert panel.phone.isHidden() and not panel.views.paired
        assert panel.phone_button.isVisible() and panel.phone_button.text()=='显示虚拟设备'
        assert canvas.geometry()==panel.views.rect()
        assert after.width()*after.height()>before.width()*before.height()
        assert abs(after.center().x()-canvas.width()/2)<1
        assert abs(after.center().y()-canvas.height()/2)<1
        panel.grab().save(str(args.output_dir/'virtual-device-hidden.png'))
        QTest.mouseClick(panel.phone_button,Qt.MouseButton.LeftButton)
        QTest.qWait(80)
        assert panel.phone.isVisible() and editor.value()==draft
        panel.grab().save(str(args.output_dir/'virtual-device-restored.png'))
        session.replace_control_text.assert_not_called()
        assert all(identity!=threading.get_ident() for identity in inspectors)
        assert len(inspectors)==4
        assert [call.args[0] for call in session.send_input.call_args_list]==['touch_down','touch_up']*4
        result=dict(passed=True,selectedOnly=True,fullUnicodeCopy=True,imageCopy=True,
            inputActionsPreserved=True,offGuiThread=True,deviceWrites=0,inspections=len(inspectors),
            virtualDeviceToggle=True,previewEnlargedAndCentered=True,localDraftPreserved=True)
        print(json.dumps(result,ensure_ascii=False),flush=True)
    finally:
        panel.shutdown()
        wait_for(lambda:not panel._jobs)
        panel.close()
        from utils.qt_shutdown import dispose_windows
        dispose_windows(app)


if __name__=='__main__':
    main()
