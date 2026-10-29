"""Check an actual local ConPTY, optionally an authorized device shell; no UI input."""
import argparse
import json
import os
from pathlib import Path
import queue
import re
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from core.devices import get_device_service
from core.devices.terminal import DevicePty


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serial')
    args = parser.parse_args()
    service = get_device_service()
    if args.serial:
        device = next(device for device in service.discover() if device.serial == args.serial)
        spawn = None
        mode = device.platform+' device shell'
    else:
        from core.devices import DeviceRef
        from core.terminal.profiles import find_git_bash
        from winpty import PtyProcess
        bash = find_git_bash()
        if not bash:
            raise RuntimeError('No local Bash fixture available')
        device = DeviceRef('android','LOCAL-QA-ONLY')
        # Check our PTY wrapper against a real local POSIX shell, without ADB.
        service.argv = lambda device: ['not-executed']
        spawn = lambda argv,**kwargs: PtyProcess.spawn([str(bash),'--noprofile','--norc','-i'],**kwargs)
        mode = 'local Bash in actual Windows ConPTY; not device evidence'
    pty = DevicePty(service,device,'device-terminal-QA',spawn=spawn)
    enter = '\r' if args.serial else '\n'
    chunks = queue.Queue(maxsize=64)
    import pyte  # QA-only terminal emulator; production uses xterm.js.
    screen = pyte.HistoryScreen(80,24,history=2000)
    stream = pyte.Stream(screen)
    raw_tail = ['']
    def read():
        try:
            while pty.isalive():
                chunk = pty.read(4096)
                if chunk:
                    raw_tail[0] = (raw_tail[0]+chunk)[-2500:]
                    if '\x1b[6n' in chunk:
                        pty.write('\x1b[1;1R')  # Cursor query normally answered by xterm.js.
                    if '\x1b[c' in chunk:
                        pty.write('\x1b[?1;2c')
                    chunks.put(chunk,timeout=2)
        except (EOFError,OSError,queue.Full):
            pass
    threading.Thread(target=read,daemon=True).start()
    def command(script):
        nonce = uuid.uuid4().hex[:8]
        start,end = '__WN_START_'+nonce+'__','__WN_END_'+nonce+'__'
        pty.write("printf '\\n__WN_START_%s__\\n' "+nonce+'; '+script+
                  "; printf '\\n__WN_END_%s__\\n' "+nonce+enter)
        data = ''
        deadline = time.monotonic()+10
        while time.monotonic()<deadline:
            try:
                stream.feed(chunks.get(timeout=.2))
            except queue.Empty:
                continue
            history = [''.join(line[column].data for column in range(80)) for line in screen.history.top]
            data = '\n'.join(history+screen.display)
            if start in data and end in data:
                return data.split(start,1)[1].split(end,1)[0].strip()
        raise RuntimeError('Interactive shell response timed out: '+repr(data[-1500:])+
            ' state='+repr((pty.isalive(),pty.exitstatus,pty._error,pty._input.qsize()))+' raw='+repr(raw_tail[0][-800:]))
    result = {}
    try:
        command('export _WORKNODE_PTY_QA=kept')
        result['persistentEnvironment'] = command('printf "%s" "$_WORKNODE_PTY_QA"') == 'kept'
        path = '/data/local/tmp' if args.serial else '/tmp'
        command('cd '+path)
        result['persistentDirectory'] = command('pwd') == path
        unicode_result = command("printf '%s' '中文输入'")
        result['unicode'] = unicode_result == '中文输入'
        result['unicodeScope'] = 'CJK; this device shell line editor rejects supplementary characters' if args.serial else 'CJK in local Bash fixture'
        if not result['unicode']:
            result['unicodeResult'] = unicode_result
        pty.write('sleep 20'+enter)
        time.sleep(.3)
        pty.write('\x03')
        time.sleep(.3)  # Let the remote foreground group handle SIGINT and flush input.
        result['ctrlC'] = command("printf '%s' interrupted") == 'interrupted'
        result['repeatedCommands'] = all(command("printf '%s' "+str(index)) == str(index) for index in range(8))
        result['mode'] = mode
        result['status'] = 'passed' if all(result[key] for key in ('persistentEnvironment','persistentDirectory','unicode','ctrlC','repeatedCommands')) else 'failed'
        pty.write('exit'+enter)
    finally:
        pty.close()
        result['leaseReleased'] = pty.done.wait(5) and not service.leases(device)
    print(json.dumps(result,ensure_ascii=False))
    output = ROOT/'docs/validation/device-assistants'/('terminal-harmony.json' if args.serial else 'terminal-local.json')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if result.get('status') != 'passed' or not result['leaseReleased']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
