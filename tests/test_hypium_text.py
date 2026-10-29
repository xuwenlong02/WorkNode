"""Native field identity and framed RPC regressions, without a real device."""
from dataclasses import replace
import json
import socket
import struct
import threading
import unittest
from unittest.mock import Mock, patch

from core.devices.controls import Control, parse_layout
from core.devices.hypium_text import (HEAD, TAIL, MAGIC, MAX_REPLY, HypiumRpc, input_port,
                                    replace_node_text, ime_windows, paste_ime_candidate)


class NativeFields:
    def __init__(self, ids=('675100139454681','675100139454688'), values=('first','old')):
        self.ids, self.values = list(ids),list(values)
        self.calls = []
        self.release = Mock()

    def call(self, api, args, caller):
        self.calls.append((api,args,caller))
        if api == 'On.type':
            return 'On#1'
        if api == 'Driver.findComponents':
            return [f'Component#{i}' for i in range(len(self.ids))]
        index = int(caller.split('#')[1])
        if api == 'Component.getAccessibilityId':
            return int(self.ids[index])
        if api == 'Component.getText':
            return self.values[index]
        if api == 'Component.inputText':
            self.values[index] = args[0]
            return None
        raise AssertionError(api)


class NativeTextTests(unittest.TestCase):
    target = Control((20,80,340,130),'TextInput',True,text='old',native_id='675100139454688')

    def test_second_field_is_targeted_by_full_native_id_without_reading_focus_or_coordinates(self):
        for value in ('中文🙂\n尾行\n', ''):
            rpc = NativeFields()
            self.assertEqual(replace_node_text(rpc,self.target,value),value)
            self.assertEqual(rpc.values,['first',value])
            self.assertIn(('Component.inputText',[value],'Component#1'),rpc.calls)
            self.assertNotIn('Component.isFocused',[c[0] for c in rpc.calls])
            self.assertNotIn('On.accessibilityId',[c[0] for c in rpc.calls])
            rpc.release.assert_called_once_with(['On#1','Component#0','Component#1'])

    def test_changed_missing_or_ambiguous_native_targets_never_write(self):
        for ids,values in ((('11','12'),('first','old')),
                           (('675100139454688',)*2,('old','old')),
                           (('675100139454681','675100139454688'),('first','remote change'))):
            rpc = NativeFields(ids,values)
            with self.subTest(ids=ids,values=values),self.assertRaises(ValueError):
                replace_node_text(rpc,self.target,'draft')
            self.assertNotIn('Component.inputText',[c[0] for c in rpc.calls])
            rpc.release.assert_called_once()

    def test_passwords_are_not_read_and_mismatched_readback_does_not_succeed(self):
        rpc = NativeFields()
        self.assertIsNone(replace_node_text(rpc,replace(self.target,password=True,text=None),'secret'))
        self.assertNotIn('Component.getText',[c[0] for c in rpc.calls])
        rpc = NativeFields()
        original = rpc.call
        rpc.call = lambda api,args,caller: None if api == 'Component.inputText' else original(api,args,caller)
        with self.assertRaisesRegex(ValueError,'回读'):
            replace_node_text(rpc,self.target,'draft')
        rpc.release.assert_called_once()

    def test_owned_forward_is_required_and_parser_keeps_64_bit_native_id(self):
        self.assertEqual(input_port({'forwards':[
            {'local':'tcp:1234','remote':'localabstract:scrcpy_grpc_socket'},
            {'local':'tcp:5678','remote':'localabstract:uitest_socket'}]}),5678)
        for resources in ({},{'forwards':[{'local':'tcp:0','remote':'localabstract:uitest_socket'}]}):
            with self.assertRaises(RuntimeError):
                input_port(resources)
        raw = json.dumps({'attributes':{'type':'TextInput','bounds':'[0,0][200,400]',
            'accessibilityId':675100139454688}})
        control, = parse_layout(raw,(200,400))
        self.assertEqual(control.native_id,'675100139454688')

    def test_native_surface_does_not_tap_a_merged_flutter_card(self):
        raw = json.dumps({'attributes':{'type':'XComponent','bounds':'[0,0][200,400]'},
            'children':[{'attributes':{'type':'TextInput','bounds':'[0,0][200,400]',
                'accessibilityId':675100139454688,'clickable':True}}]})
        control = next(c for c in parse_layout(raw,(200,400)) if c.editable)
        self.assertTrue(control.native_surface)
        rpc = NativeFields()
        with self.assertRaisesRegex(ValueError,'确认'):
            replace_node_text(rpc,control,'draft')
        self.assertEqual(rpc.calls,[])


class RpcTests(unittest.TestCase):
    def exchange(self, response, callback):
        client,server = socket.socketpair()
        failures,requests = [],[]
        def receive(size):
            data = b''
            while len(data) < size:
                chunk = server.recv(size-len(data))
                if not chunk:
                    raise RuntimeError('client disconnected')
                data += chunk
            return data
        def serve():
            try:
                self.assertEqual(receive(len(HEAD)),HEAD)
                magic,size = struct.unpack('>II',receive(8))
                self.assertEqual(magic,MAGIC)
                requests.append(json.loads(receive(size)))
                self.assertEqual(receive(len(TAIL)),TAIL)
                # Split every UTF-8 code point, header and length across reads.
                for part in response:
                    server.sendall(bytes([part]))
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                pass
            except Exception as error:
                failures.append(error)
            finally:
                server.close()
        worker = threading.Thread(target=serve,daemon=True)
        with patch('core.devices.hypium_text.socket.create_connection',return_value=client):
            worker.start()
            try:
                with HypiumRpc('127.0.0.1',1,threading.Event(),timeout=2) as rpc:
                    callback(rpc)
            finally:
                client.close()
                worker.join(3)
        self.assertFalse(worker.is_alive())
        if failures:
            raise failures[0]
        return requests

    @staticmethod
    def frame(value):
        payload = json.dumps(value,ensure_ascii=False).encode('utf-8')
        return HEAD+struct.pack('>II',MAGIC,len(payload))+payload+TAIL

    def test_fragmented_unicode_frames_preserve_exact_text(self):
        value = '中文🙂\n末尾\n'
        requests = self.exchange(self.frame({'result':value}),
            lambda rpc:self.assertEqual(rpc.call('Component.inputText',[value],'Component#2'),value))
        self.assertEqual(requests[0]['params'],dict(api='Component.inputText',args=[value],this='Component#2'))

    def test_agent_errors_hide_text_but_do_not_poison_a_complete_connection(self):
        def check(rpc):
            with self.assertRaises(RuntimeError) as error:
                rpc.call('Component.inputText',['private value'],'Component#2')
            self.assertIn('17000001',str(error.exception))
            self.assertNotIn('private value',str(error.exception))
            self.assertTrue(rpc.usable)
        self.exchange(self.frame({'exception':{'code':17000001,'message':'private value'}}),check)

    def test_invalid_frames_poison_connection_and_skip_cleanup(self):
        frames = (b'x'*len(HEAD),HEAD+struct.pack('>II',MAGIC,MAX_REPLY+1),
                  HEAD+struct.pack('>II',MAGIC,1)+b'x'+TAIL)
        for frame in frames:
            def check(rpc):
                with self.assertRaises(RuntimeError):
                    rpc.call('Component.inputText',['draft'],'Component#2')
                self.assertFalse(rpc.usable)
                with patch.object(rpc,'call') as call:
                    rpc.release(['On#1'])
                    call.assert_not_called()
            with self.subTest(frame=frame[:20]):
                self.exchange(frame,check)

    def test_cancellation_before_send_and_cleanup_failure(self):
        client = Mock()
        with patch('core.devices.hypium_text.socket.create_connection',return_value=client):
            cancel = threading.Event()
            with HypiumRpc('127.0.0.1',1,cancel) as rpc:
                cancel.set()
                with self.assertRaises(RuntimeError):
                    rpc.call('On.type',['TextInput'],'On#seed')
                client.sendall.assert_not_called()
                cancel.clear()
                with patch.object(rpc,'call',side_effect=RuntimeError('unsupported')):
                    rpc.release(['On#1','Component#2'])


class ImeTests(unittest.TestCase):
    def test_only_typed_input_method_window_rows_are_accepted(self):
        raw = ('WindowName DisplayId Pid WinId Type Mode Flag\n'
               'app 0 42 168 1 102 0\nsoftKeyboard1 0 123 63 2105 102 0\n'
               'popup 0 44 64 2100 102 0\n')
        self.assertEqual(ime_windows(raw),{('0','63')})
        self.assertEqual(ime_windows('softKeyboard1 0 123 63 2105 102 0'),set())

    def test_only_one_exact_clickable_candidate_in_the_ime_window_may_be_committed(self):
        value = '中文🙂'
        candidate = dict(type='Text',displayId='0',hostWindowId='63',clickable='true',text=value)
        app = dict(candidate,hostWindowId='168')
        for attrs,allowed in (([app,candidate],True),([app],False),([candidate,candidate],False),
                              ([dict(candidate,text='中文…')],False),
                              ([dict(candidate,clickable='false')],False)):
            rpc = Mock()
            def call(api,args,caller):
                if api == 'On.text':
                    self.assertEqual(args,[value])
                    return 'On#1'
                if api == 'Driver.findComponents':
                    return [f'Component#{i}' for i in range(len(attrs))]
                if api == 'Component.getAllProperties':
                    return attrs[int(caller.split('#')[1])]
                if api == 'Component.click':
                    return None
                raise AssertionError(api)
            rpc.call.side_effect = call
            with self.subTest(attrs=attrs):
                self.assertEqual(paste_ime_candidate(rpc,value,{('0','63')}),allowed)
                clicked = [c for c in rpc.call.call_args_list if c.args[0] == 'Component.click']
                self.assertEqual(len(clicked),int(allowed))
                rpc.release.assert_called_once()


if __name__ == '__main__':
    unittest.main()
