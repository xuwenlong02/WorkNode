"""Reversible live check after selecting an empty input in the mirrored phone.

Uses a caller-specified, existing mirror forward. Creates no daemon or driver.
Read-only native snapshots stand in for the running bridge's inspection pipe.
The production transaction and Java text command run against the device; the
running app's private stdin/acknowledgement pipe is replaced by a local adapter.
"""
import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import subprocess
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core.devices import DeviceRef, get_device_service
from core.devices.controls import Control
from core.devices.hypium_text import HypiumRpc
from core.devices.mirroring import MirrorOptions
from core.devices.mirroring.manager import MirrorSession


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial',required=True)
    parser.add_argument('--port',type=int,required=True)
    parser.add_argument('--field',type=int,default=2,help='1-based native TextInput index; must be empty')
    args = parser.parse_args()
    service = get_device_service()
    device = DeviceRef('harmony',args.serial)
    forwards = service.run([service.tool('harmony'),'fport','ls'])
    assert any(args.serial in line and f'tcp:{args.port} ' in line and 'localabstract:uitest_socket' in line
               for line in forwards.splitlines()),'The requested forward is not owned by this device'
    session = MirrorSession(SimpleNamespace(service=service),device,'native-input-check',MirrorOptions(),None)
    session.state = 'streaming'
    session._resources['forwards'] = [{'local':f'tcp:{args.port}','remote':'localabstract:uitest_socket'}]
    temporary = tempfile.TemporaryDirectory(prefix='worknode-focused-input-')
    build = Path(temporary.name)
    harness = build/'FocusedInputCommand.java'
    harness.write_text('''import java.util.Base64;
import java.nio.charset.StandardCharsets;
public class FocusedInputCommand {
 public static void main(String[] args) throws Exception {
  String text=new String(Base64.getDecoder().decode(args[0]),StandardCharsets.UTF_8);
  System.out.print(MirrorTextCommand.script(text,null,"__WN_TEXT_aaaaaaaa__",true));
 }
}''',encoding='utf-8')
    java = Path('D:/ProgramData/JDK/bin')
    subprocess.run([str(java/'javac.exe'),'-d',str(build),str(ROOT/'tools/device_bridge/MirrorTextCommand.java'),
                    str(harness)],check=True,capture_output=True)
    def focused_write(text):
        command = subprocess.run([str(java/'java.exe'),'-cp',str(build),'FocusedInputCommand',
            base64.b64encode(text.encode('utf-8')).decode()],check=True,capture_output=True).stdout.decode('ascii')
        output = service.shell(device,['sh','-c',command],timeout=12)
        assert output.endswith('__WN_TEXT_aaaaaaaa__0'),'Bridge command did not acknowledge success'
    session.replace_focused_text = focused_write
    ime_results = []
    native_paste = session.paste_from_ime
    def ime_paste(text):
        result = native_paste(text)
        ime_results.append(result)
        return result
    session.paste_from_ime = ime_paste

    def inspect(**_):
        with HypiumRpc('127.0.0.1',args.port,session._cancelled,timeout=15) as rpc:
            selector = rpc.call('On.type',['TextInput'],'On#seed')
            refs = []
            try:
                refs = rpc.call('Driver.findComponents',[selector],'Driver#0') or []
                result = []
                for ref in refs:
                    native_id = str(rpc.call('Component.getAccessibilityId',[],ref))
                    box = rpc.call('Component.getBounds',[],ref)
                    result.append(Control(tuple(box[key] for key in ('left','top','right','bottom')),
                        'TextInput',True,text=rpc.call('Component.getText',[],ref),native_id=native_id,
                        runtime_id='native:'+native_id,focused=rpc.call('Component.isFocused',[],ref),native_surface=True))
                return tuple(result)
            finally:
                rpc.release([selector]+refs)

    session.inspect_controls = inspect
    original = inspect()
    target = original[args.field-1]
    assert target.text == '', 'Live check requires an empty field; no data was changed'
    assert not target.focused,'This regression check requires the false focus-flag case'
    assert len(target.native_id) > 10,'This check requires a full 64-bit native ID'
    prefix = 'WorkNode_QA_'
    payloads = [prefix+'中文🙂',prefix+'''引号 '" $()`\\ 路径''',prefix+'长文本中文🙂'*100,'']
    results = []
    restored = False
    try:
        for value in payloads:
            try:
                actual = session.replace_control_text(target,value,use_current_focus=True)
            except Exception:
                observed = next(c.text for c in inspect() if c.native_id == target.native_id)
                print(json.dumps({'completed_cases':len(results),'expected_characters':len(value),
                    'observed_characters':len(observed),'observed_newlines':observed.count('\n'),
                    'test_value_observed':observed if observed.startswith(prefix) else None},ensure_ascii=False))
                raise
            current = inspect()
            same = {c.native_id:c.text for c in current}
            assert same[target.native_id] == value,'Native snapshot readback mismatch'
            assert all(same[c.native_id] == c.text for c in original if c.native_id != target.native_id), 'Another field changed'
            results.append({'characters':len(value),'unicode':any(ord(c)>127 for c in value),
                            'newlines':value.count('\n'),'readback_equal':True,'other_fields_unchanged':True})
            target = actual
    finally:
        current = next(c for c in inspect() if c.native_id == target.native_id)
        if current.text:
            assert current.text.startswith(prefix),'Concurrent external edit; refusing to erase it'
            session.replace_control_text(current,'',use_current_focus=True)
        after = {c.native_id:c.text for c in inspect()}
        restored = all(after[c.native_id] == c.text for c in original)
        assert restored,'Device values were not restored'
    assert forwards == service.run([service.tool('harmony'),'fport','ls']),'Existing forwards changed'
    report = {'time':datetime.now(timezone.utc).isoformat(),'platform':'harmony',
        'native_input_count':len(original),'target_index':args.field,'full_native_id':True,
        'initial_focused':False,'snapshot_adapter':'native read-only; running bridge pipe remains owned by app',
        'production_transaction':True,'production_java_text_command':True,'mode':'explicit current phone focus',
        'real_bridge_stdin_ack_pipe':False,'ime_candidate_results':ime_results,'cases':results,
        'restored_original_values':restored,'forwards_unchanged':True,'created_driver_or_daemon':False}
    destination = ROOT/'docs/validation/device-assistants/mirror-focused-input.json'
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    temporary.cleanup()


if __name__ == '__main__':
    main()
