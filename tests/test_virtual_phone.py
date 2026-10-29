"""Native editing/clipboard/IME plus delayed worker and device-switch regressions."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from dataclasses import replace
from types import SimpleNamespace
import json
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QKeyEvent, QInputMethodEvent, QTextCursor
from PyQt6.QtWidgets import QApplication, QPlainTextEdit
from core.devices import DeviceRef
from core.devices.controls import Control, parse_layout
from core.devices.mirroring import Frame
from ui.components.mirror_text_panel import MirrorTextPanel
from ui.components.virtual_phone import MappedTextEdit


class VirtualPhoneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs = []
        self.worker = patch('ui.components.mirror_text_panel.run_cpu',
            side_effect=lambda fn,ok,fail:self.jobs.append((fn,ok,fail)) or object())
        self.worker.start()
        self.addCleanup(self.worker.stop)
        self.panel = MirrorTextPanel()
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel.shutdown)
        self.name = Control((20,80,340,130),'TextInput',True,identifier='name',text='旧名字',runtime_id='name-node')
        self.body = Control((20,180,340,360),'TextArea',True,identifier='body',text='第一行\n第二行',multiline=True,runtime_id='body-node')
        self.session = SimpleNamespace(id='one',device=DeviceRef('harmony','first'),mode='embedded',state='streaming',
            latest_frame=Frame(360,720,1080,b'\0'*(1080*720)),inspect_controls=Mock(return_value=(self.name,self.body)),
            replace_control_text=Mock(),send_input=Mock())
        self.panel.bind(self.session)
        self.panel.resume()
        self.assertEqual(self.jobs,[])
        self.panel.refresh_button.click()
        fn,ok,_ = self.jobs.pop(0)
        ok(fn())

    def field(self, identifier):
        return next(f for f in self.panel.phone.fields.values() if f.control.identifier == identifier)

    def key(self, editor, key, text='', modifiers=Qt.KeyboardModifier.NoModifier):
        QApplication.sendEvent(editor,QKeyEvent(QEvent.Type.KeyPress,key,modifiers,text))

    def select(self, editor, start, length):
        cursor = editor.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(start+length,QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)

    def test_confirmation_button_writes_to_verified_focus_without_an_opt_in(self):
        self.assertFalse(hasattr(self.panel,'current_focus'))
        self.assertIn('确认',self.panel.hint.text())
        field = self.field('body')
        field.editor.set_value('中文🙂')
        self.assertEqual(field.editor.confirm.text(),'确认')
        self.assertTrue(field.editor.isAncestorOf(field.editor.confirm))
        self.assertEqual(field.editor.confirm.focusPolicy(),Qt.FocusPolicy.NoFocus)
        field.editor.confirm.click()
        self.assertFalse(field.editor.confirm.isEnabled())
        field.editor.confirm.click()
        self.assertEqual(len(self.jobs),1)
        fn,ok,_ = self.jobs.pop()
        actual = replace(self.body,text='中文🙂')
        self.session.replace_control_text.return_value = actual
        ok(fn())
        self.session.replace_control_text.assert_called_once_with(self.body,'中文🙂',use_current_focus=True)
        self.assertTrue(field.editor.confirm.isEnabled())
        self.panel.bind(None)
        self.assertTrue(field.editor.isHidden())

    def test_field_actions_copy_all_paste_selection_and_clear_with_undo_locally(self):
        for identifier in ('name','body'):
            with self.subTest(field=identifier):
                field = self.field(identifier)
                editor = field.editor
                original = editor.value()
                self.select(editor,0,1)
                selection = editor.textCursor().selectedText()
                editor.actions.copy_button.click()
                self.assertEqual(self.app.clipboard().text(),original)
                self.assertEqual(editor.textCursor().selectedText(),selection)
                self.app.clipboard().setText('粘贴🙂')
                editor.actions.paste_button.click()
                self.assertEqual(editor.value(),'粘贴🙂'+original[1:])
                editor.actions.clear_button.click()
                self.assertEqual(editor.value(),'')
                self.assertTrue(field.dirty)
                self.assertFalse(editor.actions.clear_button.isEnabled())
                self.assertFalse(editor.actions.copy_button.isEnabled())
                editor.undo()
                self.assertEqual(editor.value(),'粘贴🙂'+original[1:])
                self.assertTrue(editor.actions.copy_button.isEnabled())
        self.assertEqual(self.jobs,[])
        self.session.replace_control_text.assert_not_called()
        self.session.send_input.assert_not_called()

    def test_password_field_has_local_clipboard_and_clear_actions(self):
        secret = replace(self.name,identifier='password',password=True,text=None,runtime_id='secret')
        self.panel.phone.apply_layout((secret,),(360,720))
        field = self.field('password')
        editor = field.editor
        editor.set_value('local secret')
        editor.actions.copy_button.click()
        self.assertEqual(self.app.clipboard().text(),'local secret')
        editor.selectAll()
        self.app.clipboard().setText('new secret')
        editor.actions.paste_button.click()
        self.assertEqual(editor.value(),'new secret')
        editor.actions.clear_button.click()
        self.assertEqual(editor.value(),'')
        self.assertEqual(self.jobs,[])
        self.session.replace_control_text.assert_not_called()

    def test_actions_respect_readonly_writes_and_ime_composition(self):
        editor = self.field('body').editor
        value = editor.value()
        editor.setReadOnly(True)
        for button in (editor.actions.clear_button,editor.actions.paste_button,editor.confirm):
            self.assertFalse(button.isEnabled())
            button.click()
        self.assertEqual(editor.value(),value)
        editor.actions.copy_button.click()
        self.assertEqual(self.app.clipboard().text(),value)
        editor.setReadOnly(False)
        editor.inputMethodEvent(QInputMethodEvent('zhongwen',[]))
        self.assertTrue(all(not button.isEnabled() for button in editor.actions.buttons))
        editor.inputMethodEvent(QInputMethodEvent())
        self.assertTrue(all(button.isEnabled() for button in editor.actions.buttons))
        self.assertEqual(self.jobs,[])

    def test_sync_removes_readonly_fields_and_reloads_remaining_device_values(self):
        name,body = self.field('name'),self.field('body')
        name.editor.set_value('keep this draft')
        self.panel.phone.apply_layout((self.name,replace(self.body,editable=False,text=None)),(360,720))
        self.assertFalse(body.available)
        self.assertTrue(body.editor.isHidden())
        self.assertTrue(name.available)
        self.assertEqual(name.editor.value(),self.name.text)
        self.assertFalse(name.editor.isHidden())

    def tap(self, x=50, y=220):
        from ui.components.device_mirror_panel import DeviceMirrorPanel
        host = SimpleNamespace(current_device=lambda:self.session.device,
            _session=self.session,input_panel=self.panel,status=self.panel.status)
        for kind in ('touch_down','touch_up'):
            DeviceMirrorPanel._input(host,kind,{'x':x,'y':y})

    def focused_query(self):
        self.panel._focus_timer.stop()
        self.panel._refresh_focused()
        return self.jobs.pop(0)

    def test_real_screen_tap_creates_only_the_confirmed_focused_field_and_never_steals_focus(self):
        self.session.inspect_controls.return_value = (self.name,replace(self.body,focused=True))
        self.tap()
        self.assertEqual(self.jobs,[])
        self.assertTrue(self.panel._focus_timer.isActive())
        fn,ok,_ = self.focused_query()
        self.session.send_input.assert_any_call('touch_up',x=50,y=220)
        ok(fn())
        self.assertTrue(self.field('body').available)
        self.assertFalse(any(field.control.identifier == 'name' for field in self.panel.phone.fields.values()))
        self.assertFalse(self.field('body').editor.hasFocus())
        self.assertFalse(self.panel._focus_timer.isActive())
        self.session.replace_control_text.assert_not_called()

    def test_delayed_focus_is_retried_only_for_the_click_and_then_stops(self):
        previous_calls = self.session.inspect_controls.call_count
        self.tap()
        for _ in range(2):
            fn,ok,_ = self.focused_query()
            ok(fn())
            self.assertTrue(self.panel._focus_timer.isActive())
        self.session.inspect_controls.return_value = (replace(self.body,focused=True),)
        fn,ok,_ = self.focused_query()
        ok(fn())
        self.assertFalse(self.panel._focus_pending)
        self.assertFalse(self.panel._focus_timer.isActive())
        self.assertEqual(self.session.inspect_controls.call_count,previous_calls+3)

    def test_missing_focus_flag_displays_only_the_clicked_editor_and_stops_retrying(self):
        draft = self.field('body')
        draft.editor.set_value('keep local draft')
        self.tap()
        for _ in range(3):
            fn,ok,_ = self.focused_query()
            ok(fn())
        self.assertEqual(self.panel.phone.controls,(self.body,))
        self.assertTrue(all(field.available for field in self.panel.phone.fields.values()))
        self.assertEqual(draft.editor.value(),self.body.text)
        self.assertIn('点击同步',self.panel.status.text())
        self.assertNotIn('未检测到',self.panel.status.text())
        self.assertEqual(self.panel.phone.message,'')
        self.assertFalse(self.panel._focus_timer.isActive())
        self.assertFalse(self.panel._focus_pending)
        self.panel._refresh_focused()
        self.assertEqual(self.jobs,[])
        self.session.replace_control_text.assert_not_called()

    def test_native_inputs_without_focus_flags_auto_sync_like_manual_refresh(self):
        raw = json.dumps({'attributes':{'type':'XComponent','bounds':'[0,0][360,720]'},'children':[
            {'attributes':{'type':'TextInput','bounds':'[20,60][340,120]',
                'accessibilityId':'12345678901234','text':'Native value','clickable':True,'focused':False}},
            {'attributes':{'type':'TextInput','bounds':'[20,180][340,360]',
                'accessibilityId':'12345678901235','text':'Readonly','clickable':False,'focused':False}},
        ]})
        controls = parse_layout(raw,(360,720),include_text=True,include_static=True)
        self.session.inspect_controls.return_value = controls
        self.tap(50,90)
        for _ in range(3):
            fn,ok,_ = self.focused_query()
            ok(fn())
        automatic = self.panel.phone.controls
        available = [field for field in self.panel.phone.fields.values() if field.available]
        self.assertEqual([field.editor.value() for field in available],['Native value'])
        self.assertFalse(available[0].control.focused)
        self.assertFalse(available[0].editor.hasFocus())
        self.panel.refresh_button.click()
        fn,ok,_ = self.jobs.pop(0)
        ok(fn())
        self.assertEqual(self.panel.phone.controls,automatic)
        self.session.replace_control_text.assert_not_called()

    def test_clicking_flutter_field_without_focus_flags_then_confirming_writes_that_field(self):
        from core.devices.text_editing import replace_control_text
        raw = json.dumps({'attributes':{'type':'XComponent','bounds':'[0,0][360,720]'},'children':[
            {'attributes':{'type':'TextInput','bounds':'[20,60][340,120]',
                'accessibilityId':'12345678901234','text':'Native value','clickable':True,'focused':False}},
        ]})
        controls = parse_layout(raw,(360,720),include_text=True,include_static=True)
        self.session.inspect_controls.return_value = controls
        self.session.replace_control_text.side_effect = lambda target,text,**options: replace_control_text(
            self.session,target,text,**options)
        self.session.replace_focused_text = Mock(side_effect=lambda text: setattr(
            self.session.inspect_controls,'return_value',tuple(replace(c,text=text) if c.editable else c for c in controls)))
        self.session.focus_text_at = Mock()
        self.session.replace_native_control_text = Mock()
        self.tap(50,90)
        for _ in range(3):
            fn,ok,_ = self.focused_query()
            ok(fn())
        field = next(field for field in self.panel.phone.fields.values() if field.available)
        field.editor.set_value('中文🙂')
        field.editor.confirm.click()
        write,ok,_ = self.jobs.pop()
        ok(write())
        self.assertFalse(field.dirty)
        self.assertIn('已回填',self.panel.status.text())
        self.session.replace_focused_text.assert_called_once_with('中文🙂')
        self.session.focus_text_at.assert_not_called()
        self.session.replace_native_control_text.assert_not_called()

    def test_page_without_editable_fields_stays_empty_after_click_sync(self):
        self.session.inspect_controls.return_value = (replace(self.name,editable=False,text=None),)
        self.tap()
        fn,ok,_ = self.focused_query()
        ok(fn())
        self.assertFalse(any(field.available for field in self.panel.phone.fields.values()))
        self.assertIn('没有可映射控件',self.panel.phone.message)
        self.assertFalse(self.panel._focus_timer.isActive())
        self.assertFalse(self.panel._focus_pending)

    def test_new_click_discards_an_inflight_focus_result_and_removes_the_old_field(self):
        original = self.field('name')
        original.editor.set_value('keep draft')
        self.tap(50,100)
        _,old_ok,_ = self.focused_query()
        self.tap(50,220)
        self.assertFalse(self.panel._focus_timer.isActive())
        old_ok((replace(self.name,focused=True),))
        self.assertEqual(original.editor.value(),'keep draft')
        self.assertTrue(self.panel._focus_timer.isActive())
        _,new_ok,_ = self.focused_query()
        new_ok((self.name,replace(self.body,focused=True)))
        self.assertFalse(original.available)
        self.assertTrue(self.field('body').available)
        self.assertEqual(original.editor.value(),'')
        self.assertNotIn(original,self.panel.phone.fields.values())

    def test_drag_and_page_pause_do_not_keep_requesting_layouts(self):
        self.panel.device_input('touch_down',{'x':20,'y':100})
        self.panel.device_input('touch_move',{'x':20,'y':300})
        self.panel.device_input('touch_up',{'x':20,'y':300})
        self.assertFalse(self.panel._focus_timer.isActive())
        self.tap()
        self.panel.pause()
        self.assertFalse(self.panel._focus_timer.isActive())
        self.panel._refresh_focused()
        self.assertEqual(self.jobs,[])

    def test_confirmation_during_ime_composition_is_disabled_and_draft_stays_local(self):
        field = self.field('body')
        field.editor.inputMethodEvent(QInputMethodEvent('zhongwen',[]))
        self.assertFalse(field.editor.confirm.isEnabled())
        field.editor.confirm.click()
        self.assertEqual(self.jobs,[])
        self.session.replace_control_text.assert_not_called()

    def test_direct_device_typing_discards_a_focus_read_started_before_the_text(self):
        self.tap()
        _,old_ok,_ = self.focused_query()
        self.panel.device_input('text',{'text':'typing directly on phone'})
        old_ok((replace(self.body,focused=True),))
        self.assertFalse(self.panel._focus_timer.isActive())
        self.assertFalse(self.panel._focus_pending)
        self.assertTrue(self.field('name').available)  # Late automatic layout did not replace it.

    def test_password_editor_keeps_confirmation_inside_and_does_not_read_device_password(self):
        secret = replace(self.name,identifier='password',password=True,text=None,runtime_id='secret')
        self.panel.phone.apply_layout((secret,),(360,720))
        field = self.field('password')
        self.assertEqual(field.editor.value(),'')
        self.assertEqual(field.editor.echoMode(),field.editor.EchoMode.Password)
        field.editor.set_value('local secret')
        field.editor.confirm.click()
        fn,ok,_ = self.jobs.pop(0)
        self.session.replace_control_text.return_value = secret
        ok(fn())
        self.assertIn('密码不回读',self.panel.status.text())

    def test_automatic_focus_includes_only_labels_logically_bound_to_that_field(self):
        raw = json.dumps({'attributes':{'type':'Page','bounds':'[0,0][360,720]'},'children':[
            {'attributes':{'type':'FormItem','bounds':'[0,0][360,300]'},'children':[
                {'attributes':{'type':'Text','text':'Name label','bounds':'[20,10][200,40]'}},
                {'attributes':{'type':'TextInput','id':'a','bounds':'[20,50][340,100]','focused':False}}]},
            {'attributes':{'type':'FormItem','bounds':'[0,300][360,600]'},'children':[
                {'attributes':{'type':'Text','text':'Body label','bounds':'[20,310][200,340]'}},
                {'attributes':{'type':'TextArea','id':'b','bounds':'[20,350][340,500]','focused':True}}]}]})
        self.session.inspect_controls.return_value = parse_layout(raw,(360,720),include_text=True,include_static=True)
        self.tap(50,400)
        fn,ok,_ = self.focused_query()
        ok(fn())
        self.assertEqual([c.identifier for c in self.panel.phone.controls if c.editable],['b'])
        self.assertEqual([c.label for c in self.panel.phone.controls if not c.editable],['Body label'])

    def test_only_selectable_readonly_text_shows_no_editor(self):
        raw = json.dumps({'attributes':{'type':'XComponent','bounds':'[0,0][360,720]'},
            'children':[{'attributes':{'type':'TextInput','bounds':'[20,50][340,650]',
                'clickable':'false','longClickable':'true','text':'read-only result'}}]})
        controls = parse_layout(raw,(360,720),include_text=True,include_static=True)
        self.panel.phone.apply_layout(controls,(360,720))
        self.assertEqual(self.panel.phone.controls,())
        self.assertTrue(all(not f.available and f.editor.isHidden() for f in self.panel.phone.fields.values()))
        self.assertEqual(self.panel.phone.message,'当前页面没有可编辑输入框')

    def test_single_and_multiline_values_use_native_selection_copy_paste_undo(self):
        line,body = self.field('name'),self.field('body')
        self.assertIsInstance(line.editor,QPlainTextEdit)
        self.assertIsInstance(body.editor,MappedTextEdit)
        self.assertEqual(line.editor.value(),'旧名字')
        self.assertEqual(body.editor.toPlainText(),'第一行\n第二行')
        line.editor.selectAll()
        line.editor.copy()
        self.assertEqual(self.app.clipboard().text(),'旧名字')
        self.app.clipboard().setText('粘贴🙂')
        line.editor.paste()
        self.assertEqual(line.editor.value(),'粘贴🙂')
        line.editor.undo()
        self.assertEqual(line.editor.value(),'旧名字')
        self.app.clipboard().setText('多行\n粘贴🙂')
        body.editor.selectAll()
        body.editor.paste()
        self.assertEqual(body.editor.toPlainText(),'多行\n粘贴🙂')
        self.session.send_input.assert_not_called()
        self.session.replace_control_text.assert_not_called()

    def test_enter_submits_once_shift_enter_inserts_newline_and_ime_confirmation_stays_local(self):
        field = self.field('body')
        field.editor.moveCursor(field.editor.textCursor().MoveOperation.End)
        self.key(field.editor,Qt.Key.Key_Return,'\n',Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(field.editor.value(),'第一行\n第二行\n')
        self.assertEqual(self.jobs,[])
        preedit = QInputMethodEvent('zhongwen',[])
        field.editor.inputMethodEvent(preedit)
        self.key(field.editor,Qt.Key.Key_Return,'\n')
        self.assertEqual(self.jobs,[])
        event = QInputMethodEvent()
        event.setCommitString('中文')
        field.editor.inputMethodEvent(event)
        self.key(field.editor,Qt.Key.Key_Return,'\n')
        self.key(field.editor,Qt.Key.Key_Return,'\n')
        self.assertEqual(len(self.jobs),1)
        self.assertTrue(field.editor.isReadOnly())
        fn,ok,_ = self.jobs.pop()
        actual = replace(self.body,text=field.editor.value())
        self.session.replace_control_text.return_value = actual
        ok(fn())
        self.session.replace_control_text.assert_called_once_with(self.body,actual.text,use_current_focus=True)
        self.assertFalse(field.editor.isReadOnly())
        self.assertFalse(field.dirty)
        self.assertTrue(field.editor.document().isUndoAvailable())

    def test_refresh_reloads_device_text_and_keeps_the_current_editor_widget(self):
        field = self.field('name')
        field.editor.set_value('本地草稿')
        self.select(field.editor,1,2)
        self.panel.refresh()
        self.assertEqual(len(self.jobs),1)
        _,ok,_ = self.jobs.pop()
        newer = replace(self.name,text='设备上的修改',bounds=(20,100,340,150))
        ok((newer,self.body))
        self.assertIs(self.field('name'),field)
        self.assertEqual(field.editor.value(),'设备上的修改')
        self.assertEqual(field.editor.textCursor().selectedText(),'备上')
        self.assertEqual(field.control.text,'设备上的修改')
        self.key(field.editor,Qt.Key.Key_Escape)
        self.assertEqual(field.editor.value(),'设备上的修改')
        self.assertFalse(field.dirty)

    def test_manual_refresh_reloads_even_the_focused_editor(self):
        field = self.field('name')
        self.select(field.editor,1,2)
        with patch.object(MappedTextEdit,'hasFocus',return_value=True):
            self.panel.refresh_button.click()
            fn,ok,_ = self.jobs.pop()
            newer = replace(self.name,text='新名字加长')
            ok((newer,self.body))
        self.assertEqual(field.editor.value(),'新名字加长')
        self.assertEqual(field.editor.textCursor().selectedText(),'名字')
        self.assertFalse(field.dirty)

    def test_manual_refresh_reloads_both_fields_and_their_labels(self):
        name,body = self.field('name'),self.field('body')
        body.accept(replace(self.body,text=''))
        name.editor.set_value('本地草稿')
        self.select(name.editor,1,2)
        self.panel.refresh_button.click()
        _,ok,_ = self.jobs.pop()
        label = Control((20,150,340,174),'Text',False,label='新的说明',input_label=True)
        newer = replace(self.name,text='手机上的修改')
        ok((newer,replace(self.body,text='手机上的多行内容'),label))
        self.assertEqual(name.editor.value(),'手机上的修改')
        self.assertEqual(name.editor.textCursor().selectedText(),'机上')
        self.assertEqual(name.latest.text,'手机上的修改')
        self.assertEqual(body.editor.value(),'手机上的多行内容')
        self.assertIn(label,self.panel.phone.controls)
        self.assertNotIn('草稿',self.panel.status.text())
        self.assertTrue(self.panel._last_synced)

    def test_input_uses_its_bound_hint_and_a_smaller_font(self):
        self.panel.phone.apply_layout((replace(self.name,hint='请输入姓名'),self.body),(360,720))
        field = self.field('name')
        field.editor.ensurePolished()
        self.assertEqual(field.editor.placeholderText(),'请输入姓名')
        self.assertEqual(field.editor.font().pixelSize(),11)

    def test_failed_refresh_waits_for_manual_retry_and_reports_success_time(self):
        self.panel.refresh_button.click()
        _,_,fail = self.jobs.pop()
        fail('test timeout')
        self.assertIn('同步失败',self.panel.status.text())
        self.assertTrue(self.panel.refresh_button.isEnabled())
        self.assertEqual(self.jobs,[])
        self.panel.refresh_button.click()
        fn,ok,_ = self.jobs.pop()
        ok(fn())
        self.assertIn(self.panel._last_synced,self.panel.status.text())
        self.panel.refresh_button.click()
        self.assertEqual(self.panel.refresh_button.text(),'同步中…')
        self.assertFalse(self.panel.refresh_button.isEnabled())
        fn,ok,_ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.refresh_button.text(),'更新同步')
        self.session.inspect_controls.assert_called_with(include_text=True,include_static=True)

    def test_pause_and_returning_to_the_page_never_start_implicit_queries(self):
        self.panel.pause()
        self.panel.refresh()
        self.assertEqual(self.jobs,[])
        self.panel.resume()
        self.assertEqual(self.jobs,[])
        self.assertFalse(hasattr(self.panel,'timer'))
        self.panel.refresh_button.click()
        self.assertEqual(len(self.jobs),1)

    def test_pending_read_started_before_write_does_not_overwrite_confirmed_value(self):
        field = self.field('name')
        self.panel.refresh()
        _,read,_ = self.jobs.pop()
        field.editor.set_value('刚回填的值')
        self.panel.commit(field)
        _,write,_ = self.jobs.pop()
        write(replace(self.name,text='刚回填的值'))
        read((self.name,self.body))
        self.assertEqual(field.editor.value(),'刚回填的值')
        self.assertEqual(len(self.jobs),0)

    def test_stale_layout_and_previous_device_edits_are_discarded_on_switch(self):
        original = self.field('name')
        original.editor.set_value('保留草稿')
        self.panel.refresh()
        _,old_ok,_ = self.jobs.pop()
        other = SimpleNamespace(**{**vars(self.session),'id':'two','device':DeviceRef('harmony','second')})
        self.panel.bind(other)
        old_ok((self.name,self.body))
        self.assertEqual(self.panel.phone.fields,{})
        self.panel.refresh()
        fn,ok,_ = self.jobs.pop()
        ok(fn())
        self.assertNotEqual(self.field('name').editor.value(),'保留草稿')
        self.panel.bind(self.session)
        self.assertTrue(original.editor.isHidden())
        self.assertEqual(original.editor.value(),'')
        self.assertEqual(self.panel.phone.fields,{})
        self.panel.refresh()
        fn,ok,_ = self.jobs.pop()
        ok(fn())
        self.assertIsNot(self.field('name'),original)
        self.assertEqual(self.field('name').editor.value(),self.name.text)

    def test_manual_update_reloads_nonempty_unfocused_fields(self):
        field = self.field('body')
        self.assertFalse(field.dirty)
        with patch.object(type(field.editor),'hasFocus',return_value=False):
            self.panel.refresh_button.click()
            _,ok,_ = self.jobs.pop()
            ok((self.name,replace(self.body,text='设备新内容')))
        self.assertEqual(field.editor.value(),'设备新内容')
        self.assertEqual(field.latest.text,'设备新内容')
        self.assertFalse(field.dirty)

    def test_refresh_updates_empty_focused_fields_without_taking_keyboard_focus(self):
        field = self.field('name')
        field.accept(replace(self.name,text=''))
        with patch.object(MappedTextEdit,'hasFocus',return_value=True):
            self.panel.refresh_button.click()
            _,ok,_ = self.jobs.pop()
            ok((replace(self.name,text='设备新内容'),self.body))
        self.assertEqual(field.editor.value(),'设备新内容')
        self.assertEqual(field.latest.text,'设备新内容')
        self.assertEqual(self.panel.refresh_button.focusPolicy(),Qt.FocusPolicy.NoFocus)
        self.assertFalse(field.dirty)

    def test_new_edit_after_manual_refresh_is_committed_against_the_fresh_target(self):
        field = self.field('name')
        field.editor.set_value('本地草稿')
        self.panel.refresh_button.click()
        _,ok,_ = self.jobs.pop()
        newer = replace(self.name,text='设备修改',view_id='current page')
        ok((newer,self.body))
        self.assertEqual(field.editor.value(),'设备修改')
        field.editor.set_value('新的输入')
        self.panel.commit(field)
        fn,written,_ = self.jobs.pop()
        self.session.replace_control_text.return_value = replace(newer,text='新的输入')
        written(fn())
        self.session.replace_control_text.assert_called_once_with(newer,'新的输入',use_current_focus=True)

    def test_recycled_coordinates_do_not_transfer_drafts_to_another_field(self):
        first = replace(self.name,identifier='',runtime_id='first')
        second = replace(first,runtime_id='second')
        self.panel.phone.apply_layout((first,),(360,720))
        original = next(field for field in self.panel.phone.fields.values() if field.available)
        original.editor.set_value('第一个框的草稿')
        self.panel.phone.apply_layout((second,),(360,720))
        current = next(field for field in self.panel.phone.fields.values() if field.available)
        self.assertIsNot(current,original)
        self.assertEqual(current.editor.value(),'旧名字')
        self.assertEqual(original.editor.value(),'')
        self.assertFalse(original.available)
        self.assertNotIn(original,self.panel.phone.fields.values())

    def test_duplicate_runtime_and_resource_ids_do_not_merge_distinct_inputs(self):
        first = replace(self.name,runtime_id='duplicated',identifier='duplicated')
        second = replace(first,bounds=(20,160,340,210))
        self.panel.phone.apply_layout((first,second),(360,720))
        current = [field for field in self.panel.phone.fields.values() if field.available]
        self.assertEqual(len(current),2)
        self.assertIsNot(current[0].editor,current[1].editor)
        current[0].editor.set_value('first draft')
        self.assertEqual(current[1].editor.value(),'旧名字')

    def test_disconnect_discards_input_and_completion_cannot_commit_to_a_new_device(self):
        field = self.field('name')
        field.editor.set_value('草稿')
        self.panel.commit(field)
        _,_,fail = self.jobs.pop()
        self.panel.bind(None)
        fail('device disconnected')
        self.assertEqual(field.editor.value(),'')
        self.assertFalse(field.busy)
        self.assertEqual(self.panel.phone.fields,{})
        self.panel.commit(field)
        self.assertEqual(self.jobs,[])

    def test_submitted_old_field_cannot_write_to_a_newly_selected_device(self):
        field = self.field('name')
        field.editor.set_value('old device draft')
        other = SimpleNamespace(**{**vars(self.session),'id':'two','device':DeviceRef('harmony','second')})
        self.panel.bind(other)
        self.panel.commit(field)
        self.assertFalse(self.panel._write_busy)
        self.session.replace_control_text.assert_not_called()

    def test_queued_write_is_cancelled_before_touching_a_newly_selected_device(self):
        field = self.field('name')
        field.editor.set_value('pending input')
        self.panel.commit(field)
        write,_,fail = self.jobs.pop()
        other = SimpleNamespace(**{**vars(self.session),'id':'two','device':DeviceRef('harmony','second')})
        self.panel.bind(other)
        with self.assertRaisesRegex(ValueError,'输入目标已变化'):
            write()
        fail('cancelled')
        self.session.replace_control_text.assert_not_called()
        self.assertEqual(self.panel.phone.fields,{})

    def test_page_pause_discards_input_without_restoring_a_cache_on_return(self):
        field = self.field('name')
        field.editor.set_value('unsubmitted')
        self.panel.pause()
        self.assertEqual(self.panel.phone.fields,{})
        self.panel.resume()
        self.assertEqual(self.panel.phone.fields,{})
        self.panel.refresh()
        fn,ok,_ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.field('name').editor.value(),self.name.text)
        self.assertIsNot(self.field('name'),field)

    def test_new_live_gesture_revokes_a_click_binding_before_the_queued_write(self):
        from core.devices.input_focus import ClickedInputFocus
        target = replace(self.name,native_id='12345678901234',native_surface=True)
        self.panel.phone.apply_layout((target,),(360,720))
        binding = ClickedInputFocus.capture((target,),(50,100))
        self.panel._clicked_focus = binding
        field = self.field('name')
        field.editor.set_value('pending')
        self.panel.commit(field)
        write,_,fail = self.jobs.pop()
        self.panel.device_input('touch_down',{'x':50,'y':220})
        self.assertFalse(binding.active)
        with self.assertRaisesRegex(ValueError,'输入目标已变化'):
            write()
        fail('cancelled')
        self.session.replace_control_text.assert_not_called()

    def test_write_failure_shows_the_reason_and_unlocks_the_current_editor(self):
        field = self.field('name')
        field.editor.set_value('保留草稿')
        self.panel.commit(field)
        _,_,fail = self.jobs.pop()
        reason = 'ValueError: 目标输入框未获得焦点，未执行回填'
        fail(reason)
        self.assertIn(reason,self.panel.status.text())
        self.assertEqual(self.panel.status.toolTip(),reason)
        self.assertEqual(field.editor.value(),'保留草稿')
        self.assertFalse(field.editor.isReadOnly())

    def test_different_fields_can_submit_without_losing_enter_while_another_write_is_pending(self):
        name,body = self.field('name'),self.field('body')
        name.editor.set_value('new name')
        body.editor.setPlainText('new body')
        self.panel.commit(name)
        self.panel.commit(body)
        self.panel.commit(body)
        self.assertEqual(len(self.jobs),2)
        _,first,_ = self.jobs[0]
        _,second,_ = self.jobs[1]
        first(replace(self.name,text='new name'))
        self.assertTrue(self.panel._write_busy)
        second(replace(self.body,text='new body'))
        self.assertFalse(self.panel._write_busy)


if __name__ == '__main__':
    unittest.main()
