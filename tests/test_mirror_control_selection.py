"""Selected read-only controls copy locally; device writes remain input-only."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import QEvent, Qt, QPoint
from PyQt6.QtGui import QContextMenuEvent, QKeyEvent
from PyQt6.QtWidgets import QApplication, QMenu
from core.devices import DeviceRef
from core.devices.controls import Control, parse_layout
from core.devices.control_selection import clicked_control_context
from core.devices.mirroring import Frame
from ui.components.mirror_text_panel import MirrorTextPanel


class ControlSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs=[]
        worker=patch('ui.components.mirror_text_panel.run_cpu',
            side_effect=lambda fn,ok,fail:self.jobs.append((fn,ok,fail)) or object())
        worker.start()
        self.addCleanup(worker.stop)
        self.panel=MirrorTextPanel()
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel.shutdown)
        self.input=Control((20,60,340,120),'TextInput',True,text='input value',focused=True,identifier='name')
        self.text=Control((20,180,340,380),'Text',False,label='说明',readable_text='完整文字🙂\n'+'长文本 '*100)
        self.button=Control((20,480,340,530),'Button',False,label='提交',clickable=True)
        self.controls=(self.input,self.text,self.button)
        self.session=SimpleNamespace(id='one',device=DeviceRef('harmony','fixture'),mode='embedded',state='streaming',
            latest_frame=Frame(360,720,1080,b'\0'*(1080*720)),inspect_controls=Mock(return_value=self.controls),
            replace_control_text=Mock(),send_input=Mock())
        self.panel.bind(self.session)
        self.panel.resume()

    def tap(self,x=50,y=220):
        for kind in ('touch_down','touch_up'):
            self.panel.device_input(kind,{'x':x,'y':y})

    def start_read(self):
        self.panel._focus_timer.stop()
        self.panel._refresh_focused()
        return self.jobs.pop(0)

    def select(self,x=50,y=220):
        self.tap(x,y)
        fn,ok,_=self.start_read()
        ok(fn())
        self.assertFalse(self.panel._focus_timer.isActive())
        return self.panel.phone.readouts[0]

    def test_noninput_click_overrides_old_input_focus_and_only_offers_copy(self):
        readout=self.select()
        self.assertEqual(self.panel.phone.controls,(self.text,))
        self.assertFalse(self.panel.phone.fields)
        editor=readout.editor
        self.assertTrue(editor.isReadOnly())
        self.assertEqual([button.text() for button in editor.actions.buttons],['复制'])
        editor.actions.copy_button.click()
        self.assertEqual(self.app.clipboard().text(),self.text.readable_text)
        for key,text,mod in ((Qt.Key.Key_Return,'',Qt.KeyboardModifier.NoModifier),
                             (Qt.Key.Key_A,'a',Qt.KeyboardModifier.NoModifier),
                             (Qt.Key.Key_V,'',Qt.KeyboardModifier.ControlModifier)):
            QApplication.sendEvent(editor,QKeyEvent(QEvent.Type.KeyPress,key,mod,text))
        self.assertEqual(editor.value(),self.text.readable_text)
        self.assertEqual(self.jobs,[])
        self.session.replace_control_text.assert_not_called()
        self.session.send_input.assert_not_called()

    def test_readonly_context_menu_contains_only_copy(self):
        editor=self.select().editor
        def choose(menu,_):
            self.assertEqual([action.text() for action in menu.actions()],['复制'])
            menu.actions()[0].trigger()
        with patch.object(QMenu,'exec',new=choose):
            editor.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,QPoint(4,4),QPoint(4,4)))
        self.assertEqual(self.app.clipboard().text(),self.text.readable_text)

    def test_switch_to_button_discards_text_and_manual_refresh_stays_on_the_button(self):
        previous=self.select()
        button=self.select(50,500)
        self.assertFalse(previous.available)
        self.assertTrue(previous.editor.isHidden())
        self.assertEqual(previous.editor.value(),'')
        button.editor.actions.copy_button.click()
        self.assertEqual(self.app.clipboard().text(),'提交')
        updated=replace(self.button,label='完成')
        self.session.inspect_controls.return_value=(self.input,self.text,updated)
        self.panel.refresh_button.click()
        fn,ok,_=self.jobs.pop(0)
        ok(fn())
        self.assertEqual(self.panel.phone.controls,(updated,))
        self.assertFalse(self.panel.phone.fields)
        self.assertEqual(self.panel.phone.readouts[0].editor.value(),'完成')

    def test_late_results_cannot_replace_the_newly_clicked_control(self):
        self.tap()
        _,old_ok,_=self.start_read()
        self.tap(50,500)
        old_ok(self.controls)
        self.assertFalse(self.panel.phone.readouts)
        self.assertTrue(self.panel._focus_timer.isActive())
        fn,ok,_=self.start_read()
        ok(fn())
        self.assertEqual(self.panel.phone.controls,(self.button,))
        self.assertEqual(len(self.panel.phone.readouts),1)

    def test_blank_click_clears_selection_and_swipes_do_not_import_a_page(self):
        self.select()
        self.tap(350,680)
        fn,ok,_=self.start_read()
        ok(fn())
        self.assertFalse(self.panel.phone.readouts)
        self.assertFalse(self.panel.phone.fields)
        self.assertFalse(self.panel._focus_pending)
        self.select()
        for kind,y in (('touch_down',200),('touch_move',400),('touch_up',500)):
            self.panel.device_input(kind,{'x':50,'y':y})
        self.assertFalse(self.panel.phone.readouts)
        self.assertFalse(self.panel._focus_timer.isActive())
        self.assertFalse(self.jobs)

    def test_control_without_text_copies_its_own_image_and_is_discarded_on_pause(self):
        image=Control((20,440,200,580),'Image',False,identifier='picture')
        self.session.inspect_controls.return_value=(*self.controls,image)
        readout=self.select(50,550)
        self.assertEqual([button.text() for button in readout.editor.actions.buttons],['复制'])
        readout.editor.actions.copy_button.click()
        copied=self.app.clipboard().image()
        self.assertEqual((copied.width(),copied.height()),(180,140))
        self.panel.pause()
        self.assertFalse(readout.available)
        self.assertTrue(readout.editor.image.isNull())
        self.assertFalse(self.panel.phone.readouts)

    def test_selectable_readonly_input_is_displayed_and_password_values_are_not_read(self):
        readonly=replace(self.input,editable=False,label='只读结果',readable_text='只读结果🙂')
        self.session.inspect_controls.return_value=(readonly,self.text)
        readout=self.select(50,85)
        self.assertTrue(readout.editor.isReadOnly())
        self.assertEqual(readout.editor.value(),'只读结果🙂')
        secret=replace(readonly,password=True,label='secret',readable_text='secret')
        self.assertEqual(secret.display_text,'')
        self.assertEqual(clicked_control_context((secret,),(50,85)),())

    def test_readonly_values_keep_full_text_without_turning_into_editable_values(self):
        value='多行🙂\n'+'正文'*300
        for kind in ('Text','Button','TextInput'):
            raw=json.dumps({'attributes':{'type':kind,'bounds':'[0,0][360,720]',
                'text':value,'editable':False,'clickable':True}})
            controls=parse_layout(raw,(360,720),include_text=True,include_static=True)
            self.assertIsNone(controls[0].text)
            self.assertEqual(controls[0].display_text,value)
            self.assertLessEqual(len(controls[0].label),120)
            self.assertEqual(clicked_control_context(controls,(50,50)),controls)
        hidden=parse_layout(raw,(360,720))
        self.assertIsNone(hidden[0].readable_text)

    def test_visible_disabled_controls_can_be_copied_but_never_create_an_input(self):
        raw=json.dumps({'attributes':{'type':'TextInput','bounds':'[0,0][360,720]',
            'text':'不可修改的结果','enabled':False}})
        self.assertEqual(parse_layout(raw,(360,720)),())
        controls=parse_layout(raw,(360,720),include_text=True,include_static=True)
        self.assertFalse(controls[0].editable)
        self.assertEqual(controls[0].display_text,'不可修改的结果')
        self.assertEqual(clicked_control_context(controls,(50,50)),controls)

    def test_container_background_is_ignored_and_input_value_children_select_the_editor(self):
        root=Control((0,0,360,720),'Page',False)
        child=Control((25,70,300,110),'Text',False,label='input value')
        self.assertEqual(clicked_control_context((root,self.input,child),(40,80)),(self.input,))
        self.assertEqual(clicked_control_context((root,self.input,child),(350,680)),())


if __name__=='__main__':
    unittest.main()
