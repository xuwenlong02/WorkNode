"""Explicit value snapshots and verified whole-field replacement, without a device."""
from dataclasses import replace
import json
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import Mock, patch

from core.devices.controls import Control, parse_layout
from core.devices.mirroring import Frame, MirrorOptions, MirrorError
from core.devices.mirroring.manager import MirrorSession
from core.devices.mirroring.android import control_packet
from core.devices.text_editing import replace_control_text


class TextEditingTests(unittest.TestCase):
    def test_layout_values_are_explicit_multiline_is_native_and_passwords_remain_hidden(self):
        raw = json.dumps({'attributes':{'bounds':'[0,0][360,720]','type':'Column'},'children':[
            {'attributes':{'bounds':'[20,80][340,130]','type':'TextInput','id':'name','text':'现有名字'}},
            {'attributes':{'bounds':'[20,160][340,320]','type':'TextArea','id':'body','text':'第一行\n第二行'}},
            {'attributes':{'bounds':'[20,340][340,390]','type':'TextInput','id':'password','password':True,'text':'never export'}},
            {'attributes':{'bounds':'[20,420][340,460]','type':'Text','text':'说明'}}]})
        public = parse_layout(raw,(360,720),(360,720))
        self.assertTrue(all(c.text is None for c in public))
        controls = parse_layout(raw,(360,720),(360,720),include_text=True,include_static=True)
        self.assertEqual(controls[1].text,'现有名字')
        self.assertTrue(controls[2].multiline)
        self.assertEqual(controls[2].text,'第一行\n第二行')
        self.assertTrue(controls[3].password)
        self.assertIsNone(controls[3].text)
        self.assertNotIn('never export',repr(controls))
        self.assertNotIn('现有名字',repr(controls))
        self.assertFalse(controls[-1].editable)

    def session(self):
        target = Control((20,80,340,130),'TextInput',True,identifier='name',text='old')
        session = SimpleNamespace(inspect_controls=Mock(),replace_text_at=Mock(),
            focus_text_at=Mock(),replace_focused_text=Mock(),_cancelled=threading.Event())
        return session,target

    def test_replace_relocates_by_id_and_verifies_unicode_newlines_and_clearing(self):
        for text in ('中文🙂\n末尾\n', ''):
            session,target = self.session()
            moved = replace(target,bounds=(20,140,340,200))
            actual = replace(moved,text=text)
            session.inspect_controls.side_effect = [(moved,),(replace(moved,focused=True),),(actual,)]
            self.assertEqual(replace_control_text(session,target,text),actual)
            session.focus_text_at.assert_called_once_with(180,170)
            session.replace_focused_text.assert_called_once_with(text)
            session.replace_text_at.assert_not_called()
            self.assertEqual(session.inspect_controls.call_count,3)

    def test_harmony_uses_component_backend_even_when_layout_never_reports_focus(self):
        session,target = self.session()
        target = replace(target,native_id='675100139454688',runtime_id='field-2')
        moved = replace(target,bounds=(20,20,340,60),focused=False)
        session.device = SimpleNamespace(platform='harmony')
        session.inspect_controls.return_value = (moved,)
        session.replace_native_control_text = Mock(return_value='中文🙂\n')
        actual = replace_control_text(session,target,'中文🙂\n')
        self.assertEqual(actual.text,'中文🙂\n')
        session.replace_native_control_text.assert_called_once_with(moved,'中文🙂\n')
        session.focus_text_at.assert_not_called()
        session.replace_focused_text.assert_not_called()
        self.assertEqual(session.inspect_controls.call_count,1)

    def test_confirmed_phone_focus_replaces_without_tapping_coordinates(self):
        session,target = self.session()
        session.device = SimpleNamespace(platform='harmony')
        target = replace(target,native_surface=True,native_id='675100139454688',runtime_id='field-2',focused=True)
        value = '中文🙂\n末尾\n'
        session.inspect_controls.side_effect = [(target,),(replace(target,text=value,focused=False),)]
        session.replace_native_control_text = Mock()
        actual = replace_control_text(session,target,value,use_current_focus=True)
        self.assertEqual(actual.text,value)
        session.replace_focused_text.assert_called_once_with(value)
        session.focus_text_at.assert_not_called()
        session.replace_native_control_text.assert_not_called()

    def test_confirming_native_harmony_field_does_not_require_a_layout_focus_flag(self):
        session,target = self.session()
        target = replace(target,native_id='675100139454688',runtime_id='field-2',focused=False)
        session.device = SimpleNamespace(platform='harmony')
        session.inspect_controls.return_value = (target,)
        session.replace_native_control_text = Mock(return_value='中文🙂')
        result = replace_control_text(session,target,'中文🙂',use_current_focus=True)
        self.assertEqual(result.text,'中文🙂')
        session.replace_native_control_text.assert_called_once_with(target,'中文🙂')
        session.replace_focused_text.assert_not_called()

    def test_explicit_focus_mode_still_rejects_stale_target_values_before_writing(self):
        session,target = self.session()
        session.inspect_controls.return_value = (replace(target,text='remote edit'),)
        with self.assertRaisesRegex(ValueError,'内容已变化'):
            replace_control_text(session,target,'draft',use_current_focus=True)
        session.replace_focused_text.assert_not_called()

    def test_confirm_never_replaces_another_field_when_the_phone_focus_changed(self):
        session,target = self.session()
        target = replace(target,runtime_id='first',focused=True)
        current = replace(target,focused=False)
        other = replace(target,identifier='second',runtime_id='second',focused=True)
        session.inspect_controls.return_value = (current,other)
        with self.assertRaisesRegex(ValueError,'焦点已离开'):
            replace_control_text(session,target,'draft',use_current_focus=True)
        session.replace_focused_text.assert_not_called()
        session.focus_text_at.assert_not_called()

    def test_confirm_rejects_missing_or_ambiguous_focus_and_ignores_other_windows(self):
        for variant in ('missing','ambiguous','other_window'):
            session,target = self.session()
            target = replace(target,window_id='app',focused=variant != 'missing')
            other = replace(target,identifier='ime',window_id='ime' if variant == 'other_window' else 'app')
            session.inspect_controls.side_effect = [(target,other),(replace(target,text='draft'),)]
            if variant == 'other_window':
                result = replace_control_text(session,target,'draft',use_current_focus=True)
                self.assertEqual(result.text,'draft')
                session.replace_focused_text.assert_called_once_with('draft')
            else:
                with self.assertRaisesRegex(ValueError,'焦点已离开'):
                    replace_control_text(session,target,'draft',use_current_focus=True)
                session.replace_focused_text.assert_not_called()

    def test_field_becoming_readonly_cannot_be_written_even_in_current_focus_mode(self):
        for use_current_focus in (False,True):
            session,target = self.session()
            session.device = SimpleNamespace(platform='harmony')
            session.replace_native_control_text = Mock()
            session.inspect_controls.return_value = (replace(target,editable=False,text=None),)
            with self.subTest(current_focus=use_current_focus),self.assertRaises(ValueError):
                replace_control_text(session,target,'draft',use_current_focus=use_current_focus)
            session.focus_text_at.assert_not_called()
            session.replace_focused_text.assert_not_called()
            session.replace_native_control_text.assert_not_called()

    def test_ime_candidate_is_used_once_only_after_an_empty_readback_in_explicit_mode(self):
        session,target = self.session()
        target = replace(target,focused=True)
        session.device = SimpleNamespace(platform='harmony')
        session.paste_from_ime = Mock(return_value=True)
        value = '中文🙂'
        session.inspect_controls.side_effect = [(target,),(replace(target,text=''),),
                                               (replace(target,text=value),)]
        result = replace_control_text(session,target,value,use_current_focus=True)
        self.assertEqual(result.text,value)
        session.paste_from_ime.assert_called_once_with(value)
        session.replace_focused_text.assert_called_once_with(value)

    def test_stale_ambiguous_missing_or_changed_values_cannot_overwrite_another_field(self):
        for variant in ('changed','missing','ambiguous'):
            session,target = self.session()
            session.inspect_controls.return_value = (replace(target,text='remote edit'),) if variant == 'changed' else (
                () if variant == 'missing' else (target,target))
            with self.subTest(variant=variant),self.assertRaises(ValueError):
                replace_control_text(session,target,'new')
            session.replace_text_at.assert_not_called()
            session.focus_text_at.assert_not_called()
            session.replace_focused_text.assert_not_called()

    def test_device_write_failure_preserves_draft_and_does_not_report_success(self):
        session,target = self.session()
        session.inspect_controls.return_value = (replace(target,focused=True),)
        session.replace_focused_text.side_effect = RuntimeError('failed')
        with self.assertRaisesRegex(RuntimeError,'failed'):
            replace_control_text(session,target,'draft')

    def test_scroll_reusing_coordinates_never_matches_a_different_or_anonymous_field(self):
        for identity in ('runtime','anonymous','duplicate_id','view'):
            session,target = self.session()
            if identity == 'runtime':
                target = replace(target,runtime_id='second')
                controls = (replace(target,runtime_id='first'),)
            elif identity == 'anonymous':
                target = replace(target,identifier='')
                controls = (target,)
            elif identity == 'duplicate_id':
                controls = (target,replace(target,bounds=(20,140,340,200)))
            else:
                target = replace(target,view_id='before scroll')
                controls = (replace(target,view_id='after scroll'),)
            session.inspect_controls.return_value = controls
            with self.subTest(identity=identity),self.assertRaises(ValueError):
                replace_control_text(session,target,'draft')
            session.focus_text_at.assert_not_called()
            session.replace_focused_text.assert_not_called()

    def test_second_field_is_identified_even_at_the_first_fields_old_position(self):
        session,target = self.session()
        target = replace(target,identifier='',runtime_id='second',bounds=(20,140,340,200))
        moved = replace(target,bounds=(20,80,340,130))
        first = replace(moved,runtime_id='first',bounds=(20,20,340,60))
        session.inspect_controls.side_effect = [(first,moved),(first,replace(moved,focused=True)),
                                               (first,replace(moved,text='second value'))]
        replace_control_text(session,target,'second value')
        session.focus_text_at.assert_called_once_with(180,105)
        session.replace_focused_text.assert_called_once_with('second value')

    def test_wrong_focus_never_clears_a_field(self):
        session,target = self.session()
        other = replace(target,identifier='other',focused=True)
        session.inspect_controls.return_value = (target,other)
        with patch('core.devices.text_editing.FOCUS_TIMEOUT',0),self.assertRaisesRegex(ValueError,'焦点'):
            replace_control_text(session,target,'draft')
        session.focus_text_at.assert_called_once()
        session.replace_focused_text.assert_not_called()

    def test_parsed_snapshots_allow_unrelated_updates_and_another_windows_focused_ime_input(self):
        def snapshot(value, focused, revision, keyboard=False):
            children = [
                {'attributes':{'type':'TextArea','id':'body','accessibilityId':'field-2',
                    'hostWindowId':'141','displayId':'0','bounds':'[20,160][340,320]',
                    'text':value,'focused':focused}},
                {'attributes':{'type':'Button','accessibilityId':f'counter-{revision}',
                    'bounds':'[20,40][340,80]','text':str(revision)}},
            ]
            if keyboard:
                children.append({'attributes':{'type':'TextInput','id':'ime-search','accessibilityId':'ime-1',
                    'hostWindowId':'200','displayId':'0','bounds':'[20,400][340,450]',
                    'text':'','focused':True}})
            raw = json.dumps({'attributes':{'type':'Page','bounds':'[0,0][360,720]'},'children':children})
            return parse_layout(raw,(360,720),include_text=True,include_static=True)
        session,_ = self.session()
        target = next(c for c in snapshot('old',False,0) if c.identifier == 'body')
        before = snapshot('old',False,1)
        focused = snapshot('old',True,2,True)
        after = snapshot('中文🙂\n末尾\n',True,3,True)
        self.assertNotEqual(target.view_id,before[0].view_id)
        self.assertEqual(sum(c.editable and c.focused for c in focused),2)
        session.inspect_controls.side_effect = [before,focused,after]
        actual = replace_control_text(session,target,'中文🙂\n末尾\n')
        self.assertEqual(actual.text,'中文🙂\n末尾\n')
        session.focus_text_at.assert_called_once_with(180,240)
        session.replace_focused_text.assert_called_once_with('中文🙂\n末尾\n')

    def test_slow_first_layout_read_does_not_exhaust_the_focus_confirmation_budget(self):
        session,target = self.session()
        clock = [0]
        snapshots = [(target,),(target,),(replace(target,focused=True),),(replace(target,text='draft'),)]
        def inspect(**options):
            if len(snapshots) == 3:
                clock[0] = 4
            return snapshots.pop(0)
        session.inspect_controls.side_effect = inspect
        session._cancelled = Mock(wait=Mock(return_value=False))
        with patch('core.devices.text_editing.time.monotonic',side_effect=lambda:clock[0]):
            actual = replace_control_text(session,target,'draft')
        self.assertEqual(actual.text,'draft')
        self.assertEqual(session.inspect_controls.call_count,4)
        session.replace_focused_text.assert_called_once_with('draft')

    def test_two_focused_inputs_in_the_same_application_window_still_block_writing(self):
        session,target = self.session()
        target = replace(target,window_id='0:141',focused=True)
        other = replace(target,identifier='other')
        session.inspect_controls.return_value = (target,other)
        with patch('core.devices.text_editing.FOCUS_TIMEOUT',0),self.assertRaisesRegex(ValueError,'焦点'):
            replace_control_text(session,target,'draft')
        session.replace_focused_text.assert_not_called()

    def test_retry_after_a_completed_write_is_idempotent(self):
        session,target = self.session()
        current = replace(target,text='draft')
        session.inspect_controls.return_value = (current,)
        self.assertEqual(replace_control_text(session,target,'draft'),current)
        session.focus_text_at.assert_not_called()
        session.replace_focused_text.assert_not_called()

    def test_keyboard_scroll_after_focus_does_not_trigger_another_coordinate_tap(self):
        session,target = self.session()
        shifted = replace(target,bounds=(20,20,340,60),focused=True,view_id='keyboard open')
        session.inspect_controls.side_effect = [(target,),(shifted,),(replace(shifted,text='draft'),)]
        replace_control_text(session,target,'draft')
        session.focus_text_at.assert_called_once_with(180,105)
        session.replace_focused_text.assert_called_once_with('draft')
        session.replace_text_at.assert_not_called()

    def test_split_android_commands_focus_without_clearing_then_replace_without_tapping(self):
        size = (100,200)
        focus = control_packet(dict(type='focus_text',x=10,y=20),size)
        self.assertEqual(focus,b''.join(control_packet(dict(type=kind,x=10,y=20),size)
                                       for kind in ('touch_down','touch_up')))
        fill = control_packet(dict(type='replace_focused_text',text='second'),size)
        self.assertEqual(fill,b''.join(control_packet(step,size) for step in (
            dict(type='select_all'),dict(type='key',key_code=67),dict(type='text',text='second'))))

    def test_android_replace_is_one_ordered_packet_including_clear_and_empty_value(self):
        for text in ('中文🙂\n', ''):
            packet = control_packet(dict(type='replace_text',x=10,y=20,text=text),(100,200))
            steps = [dict(type='touch_down',x=10,y=20),dict(type='touch_up',x=10,y=20),
                     dict(type='select_all'),dict(type='key',key_code=67)]
            if text:
                steps.append(dict(type='text',text=text))
            self.assertEqual(packet,b''.join(control_packet(step,(100,200)) for step in steps))

    def test_request_acknowledgement_is_not_confused_with_layout_requests(self):
        session = MirrorSession(SimpleNamespace(service=Mock()),SimpleNamespace(platform='harmony'),'',MirrorOptions(),None)
        session.state = 'streaming'
        session.latest_frame = Frame(100,200,300,b'\0'*60000)
        def acknowledge(kind,**payload):
            self.assertEqual(kind,'replace_text')
            self.assertEqual(payload['text'],'')
            pending = session._inspections[payload['request_id']]
            pending['result'] = {'ok':True}
            pending['ready'].set()
        session.send_input = Mock(side_effect=acknowledge)
        session.replace_text_at(20,30,'')
        self.assertEqual(session._inspections,{})
        session.send_input = MirrorSession.send_input.__get__(session)
        for payload in (dict(x=True,y=3),dict(x=100,y=3),dict(x=1,y=200)):
            with self.assertRaises(MirrorError):
                session.send_input('replace_text',request_id='a'*32,text='',**payload)
        self.assertEqual(len(session._input),0)

    def test_split_requests_use_the_real_queue_and_android_acknowledgements(self):
        session = MirrorSession(SimpleNamespace(service=Mock()),SimpleNamespace(platform='android'),'',MirrorOptions(),None)
        session.mode,session.state = 'embedded','streaming'
        session.latest_frame = Frame(100,200,300,b'\0'*60000)
        session._android = Mock()
        worker = threading.Thread(target=session._input_loop,daemon=True)
        worker.start()
        try:
            session.focus_text_at(20,30)
            session.replace_focused_text('中文🙂')
            session.replace_focused_text('')
            commands = [call.args[0] for call in session._android.send.call_args_list]
            self.assertEqual([c['type'] for c in commands],['focus_text','replace_focused_text','replace_focused_text'])
            self.assertEqual((commands[0]['x'],commands[0]['y']),(20,30))
            self.assertEqual(commands[0]['text'],'')
            self.assertNotIn('x',commands[1])
            self.assertEqual(commands[1]['text'],'中文🙂')
            self.assertEqual(session._inspections,{})
            for kind,payload in (
                ('focus_text',dict(x=True,y=20,request_id='a'*32)),
                ('focus_text',dict(x=20,y=30,request_id='invalid')),
                ('replace_focused_text',dict(text='\0',request_id='a'*32)),
                ('replace_focused_text',dict(text='',request_id='invalid')),
            ):
                with self.subTest(kind=kind,payload=payload),self.assertRaises(MirrorError):
                    session.send_input(kind,**payload)
        finally:
            session._cancelled.set()
            session._input_ready.set()
            worker.join(2)
        self.assertFalse(worker.is_alive())

    def test_two_fields_cannot_interleave_focus_and_write_transactions(self):
        session = MirrorSession(SimpleNamespace(service=Mock()),SimpleNamespace(platform='harmony'),'',MirrorOptions(),None)
        first_entered,second_entered,release = threading.Event(),threading.Event(),threading.Event()
        def operation(_session,target,text):
            if target == 'first':
                first_entered.set()
                release.wait(2)
            else:
                second_entered.set()
        threads = [threading.Thread(target=session.replace_control_text,args=(name,'draft'),daemon=True)
                   for name in ('first','second')]
        with patch('core.devices.text_editing.replace_control_text',side_effect=operation):
            try:
                threads[0].start()
                self.assertTrue(first_entered.wait(1))
                threads[1].start()
                self.assertFalse(second_entered.wait(.05),'Second field entered during the first transaction')
            finally:
                release.set()
                for thread in threads:
                    if thread.ident is not None:
                        thread.join(2)
        self.assertTrue(second_entered.is_set())


if __name__ == '__main__':
    unittest.main()
