"""Render the device header, picker and mapped input with generated fixtures."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ui.main_window import MainWindow  # noqa: F401 -- Load WebEngine before QApplication.
from PyQt6.QtCore import Qt,QRect,QPoint
from PyQt6.QtGui import QImage,QPainter,QColor,QFont,QFontDatabase
from PyQt6.QtWidgets import QApplication, QMenu
from core.devices.controls import Control
from core.devices import DeviceRef
from core.devices.mirroring import Frame
from ui.components.device_mirror_panel import DeviceMirrorPanel
from ui.device_manager import DeviceManagerPanel
from ui.widgets.theme import apply_theme

NAME_VALUE = 'WorkNode 输入测试：较长的输入内容会随输入框宽度自动换行，便于查看和编辑。'
BODY_VALUE = ('第一行：已有内容\n第二行：复制、粘贴后回填，较长的段落会自动折行。\n'
              'https://example.com/'+'long-path-without-spaces-'*6)


def assert_wrapped_inputs(panel):
    fields = {field.control.identifier:field for field in panel.input_panel.phone.fields.values() if field.available}
    for identifier,value in (('name',NAME_VALUE),('body',BODY_VALUE)):
        editor = fields[identifier].editor
        assert editor.value() == value, 'Visual wrapping changed the field content'
        assert editor.horizontalScrollBar().maximum() == 0, 'Input still overflows horizontally'
        actions = editor.actions
        assert editor.rect().contains(actions.geometry()), 'Input actions are outside the editor'
        assert not editor.viewport().geometry().intersects(actions.geometry()), 'Input actions overlap text'
        assert actions.geometry().bottom() > editor.height()/2, 'Input actions are not at the bottom'
        for button in actions.buttons:
            assert button.isVisible() and button.width() >= 30 and button.height() >= 20, 'Input action is clipped'
            assert actions.rect().contains(button.geometry()), 'Input action is outside its toolbar'
        assert actions.buttons[-1] is editor.confirm, 'Confirmation is not the last action'
        scrollbar = editor.verticalScrollBar()
        if scrollbar.isVisible():
            container = scrollbar.parentWidget()
            scroll_rect = QRect(container.mapTo(editor,container.rect().topLeft()),container.size())
            assert not actions.geometry().intersects(scroll_rect), 'Input actions overlap scrollbar'
        document = editor.document()
        block = document.firstBlock()
        lines = 0
        while block.isValid():
            layout = block.layout()
            lines += layout.lineCount()
            for index in range(layout.lineCount()):
                assert layout.lineAt(index).naturalTextWidth() <= editor.viewport().width()
            block = block.next()
        assert lines > document.blockCount(), 'Long text did not wrap'
    assert fields['name'].editor.document().blockCount() == 1, 'Single-line wrapping inserted a newline'


def assert_paired_screens(panel, root):
    phone = panel.input_panel.phone
    live, mapped = panel.canvas.image_rect(), phone.screen_rect()
    assert abs(mapped.width()-live.width()*1.3) <= 1, (live,mapped)
    assert abs(mapped.height()-live.height()) <= 2, (live,mapped)
    live_top = panel.canvas.mapTo(root,QPoint(0,0)).y()+live.top()
    mapped_top = phone.mapTo(root,QPoint(0,0)).y()+mapped.top()
    assert abs(live_top-mapped_top) <= 1, (live_top,mapped_top)
    assert panel.canvas.device_point(live.center()) == (panel.canvas.image.width()//2,panel.canvas.image.height()//2)


def main():
    app = QApplication(sys.argv)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    image = QImage(360,720,QImage.Format.Format_RGB888)
    image.fill(QColor('#f3f6fb'))
    painter = QPainter(image)
    painter.setFont(QFont('Microsoft YaHei',12))
    painter.setPen(QColor('#172b4d'))
    painter.drawText(QRect(15,36,330,70),Qt.AlignmentFlag.AlignCenter,'投屏输入 · QA 生成画面')
    painter.drawText(QRect(20,150,320,24),Qt.AlignmentFlag.AlignVCenter,'名称')
    painter.fillRect(QRect(20,180,320,64),QColor('#ffffff'))
    painter.drawText(QRect(30,180,300,64),Qt.TextFlag.TextWordWrap,NAME_VALUE)
    painter.fillRect(QRect(20,300,320,160),QColor('#ffffff'))
    painter.drawText(QRect(20,270,320,24),Qt.AlignmentFlag.AlignVCenter,'详细说明')
    painter.drawText(QRect(30,310,300,140),Qt.TextFlag.TextWordWrap,BODY_VALUE)
    painter.fillRect(QRect(20,500,320,54),QColor('#dbeafe'))
    painter.drawText(QRect(30,500,300,54),Qt.AlignmentFlag.AlignCenter,'提交')
    painter.drawText(QRect(20,560,320,90),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,'验证控件缩放与高亮\n非设备运行截图')
    painter.end()
    frame = Frame(360,720,image.bytesPerLine(),image.constBits().asstring(image.sizeInBytes()))
    output = ROOT/'docs/validation/device-assistants'
    output.mkdir(parents=True,exist_ok=True)
    sizes = {}
    for theme in ('light','dark'):
        apply_theme(app,theme,persist=False)
        service,manager = Mock(),Mock()
        service.leases.return_value = []
        service.paths.overrides.return_value = {}
        manager.subscribe.return_value = lambda:None
        device = DeviceRef('harmony','QA-generated-device','Harmony 测试机')
        session = SimpleNamespace(id='qa',device=device,mode='embedded',state='streaming',
            owner='device-manager',message='界面样例 · 非真机画面',latest_frame=frame,stop=Mock(),send_input=Mock(),
            inspect_controls=Mock(),replace_control_text=Mock())
        manager.sessions.return_value = []
        root = DeviceManagerPanel(service=service,manager=manager)
        with patch.object(DeviceMirrorPanel,'refresh_devices'):
            panel = root.open_mirroring()
        panel.input_panel.pause()
        root.resize(1200,820)
        root.show()
        root.ensurePolished()
        root.layout().activate()
        assert panel.input_panel.phone.isHidden()
        assert panel.input_panel.toolbar.isHidden()
        assert root.grab().save(str(output/('mirror-text-stopped-'+theme+'.png')))
        manager.sessions.return_value = [session]
        for item in (device,DeviceRef('android','QA-Android','Android 测试机'),
                DeviceRef('android','QA-offline','离线设备',state='offline')):
            panel.devices.addItem(panel._device_text(item),item)
        panel.devices.setCurrentIndex(0)
        panel.input_panel.phone.apply_layout((
            Control((20,60,340,105),'Text',False,label='投屏输入 · QA 生成画面'),
            Control((20,150,340,174),'Text',False,label='名称',input_label=True),
            Control((20,180,340,244),'TextInput',True,identifier='name',text=NAME_VALUE),
            Control((20,300,340,460),'TextArea',True,identifier='body',text=BODY_VALUE,multiline=True),
            Control((20,270,340,294),'Text',False,label='详细说明',input_label=True),
            Control((20,500,340,554),'Button',False,label='提交'),
        ),(360,720))
        panel.input_panel._last_synced = '12:34:56'
        panel.input_panel._show_sync_status()
        assert [control.label for control in panel.input_panel.phone.controls if not control.editable] == ['名称','详细说明']
        panel.canvas.mapping_action.setChecked(True)
        panel.canvas.device_hover_action.setChecked(True)
        panel.canvas.cancel_device_hover()
        for width in (1200,900):
            root.resize(width,820)
            root.show()
            root.ensurePolished()
            root.layout().activate()
            app.processEvents()
            panel.canvas.set_control(Control((20,180,340,244),'TextInput',True))
            name = 'mirror-text-'+theme if width == 1200 else 'mirror-text-narrow-'+theme
            assert root.grab().save(str(output/(name+'.png')))
            assert_wrapped_inputs(panel)
            assert root.width() == width, root.minimumSizeHint().width()
            assert root.header.isAncestorOf(panel.devices)
            assert not panel.device_selector.isHidden()
            assert root.header.rect().contains(panel.device_selector.geometry())
            assert len(panel.input_panel.phone.fields) == 2
            assert all(not field.editor.isHidden() for field in panel.input_panel.phone.fields.values())
            assert panel.mirror_group.isAncestorOf(panel.input_panel)
            assert not panel.controls_panel.isAncestorOf(panel.input_panel)
            assert [panel.action_tabs.tabText(i) for i in range(panel.action_tabs.count())] == ['功能','终端']
            canvas_right = panel.canvas.mapTo(root,QPoint(panel.canvas.width(),0)).x()
            phone = panel.input_panel.phone
            input_left = phone.mapTo(root,QPoint(0,0)).x()
            input_right = phone.mapTo(root,QPoint(phone.width(),0)).x()
            sidebar_left = panel.controls_panel.mapTo(root,QPoint(0,0)).x()
            assert canvas_right <= input_left < input_right <= sidebar_left
            assert_paired_screens(panel,root)
            assert abs(phone.control_rect(panel.canvas.control).width()-panel.canvas.control_rect().width()*1.3) <= 1
            sizes[name] = [root.width(),root.height()]
        rect = panel.canvas.control_rect()
        assert panel.canvas.rect().contains(rect.toRect())
        menu = QMenu(panel.canvas)
        menu.addAction(panel.canvas.mapping_action)
        menu.addAction(panel.canvas.device_hover_action)
        menu.ensurePolished()
        menu.adjustSize()
        assert panel.canvas.mapping_action.isChecked()
        assert menu.grab().save(str(output/('mirror-mapping-menu-'+theme+'.png')))
        menu.deleteLater()
        for source_width,source_height in ((360,720),(720,360)):
            panel.canvas.set_frame(Frame(source_width,source_height,source_width*3,b'\0'*(source_width*source_height*3)))
            panel.input_panel.phone.apply_layout((),(source_width,source_height))
            for width in (900,901,1200):
                root.resize(width,820)
                root.layout().activate()
                root.grab()
                assert_paired_screens(panel,root)
        root.hide()
        manager.sessions.return_value = []
        root.shutdown()
        root.deleteLater()
    result = dict(status='passed',nativeWidgetsOnly=True,deviceOperations=False,
        virtualWidthFactor=1.3,virtualFontPixels=11,rotationAndOddWidths=True,
        hiddenBeforeStreaming=True,boundTextOnly=True,wrappedInputs=True,wrappedLongUrls=True,
        preservedOriginalText=True,
        data='Generated devices and input field; real Qt header, picker and mapped outline, not hardware evidence',sizes=sizes)
    (output/'mirror-input-ui.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    main()
