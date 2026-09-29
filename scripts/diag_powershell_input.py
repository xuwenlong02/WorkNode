"""Compare programmatic CRLF with keyboard Enter in a real PowerShell PTY."""
import threading
import time
from winpty import PtyProcess


def capture(ending):
    pty = PtyProcess.spawn(['powershell.exe', '-NoLogo', '-NoProfile', '-NoExit'], dimensions=(24, 100))
    chunks = []
    def read():
        try:
            while pty.isalive():
                chunks.append(pty.read(4096))
        except Exception:
            pass
    threading.Thread(target=read, daemon=True).start()
    try:
        time.sleep(2)
        pty.write('cd .'+ending)
        time.sleep(2)
        for char in 'cd .':
            pty.write(char)
            time.sleep(.1)
        pty.write('\r')
        time.sleep(2)
        return ''.join(chunks)
    finally:
        pty.close(force=True)


if __name__ == '__main__':
    for ending in ('\r\n', '\r'):
        print(repr(ending), repr(capture(ending)[-2400:]))
