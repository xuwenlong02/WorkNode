# -*- coding: utf-8 -*-
"""Short real WebEngine + PowerShell PTY smoke test for Windows native crashes."""
import faulthandler
import os
import sys

faulthandler.enable()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    from PyQt6.QtCore import QTimer, Qt
    from PyQt6.QtWidgets import QApplication
    from ui.terminal_widget import TerminalWidget

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    app = QApplication(sys.argv)
    terminal = TerminalWidget("PowerShell", "powershell.exe", ["-NoLogo", "-NoProfile"])
    # Owned diagnostic window stays hidden unless explicitly requested.
    if "--show" not in sys.argv:
        terminal.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    terminal.resize(800, 420)
    terminal.show()
    result = {"started": False, "sent": False, "output": "", "screen": "", "size": None}
    terminal._bridge.renderData.connect(lambda text, ticket: result.update(output=(result['output'] + text)[-32000:]))

    def exercise():
        if not terminal._pty or not terminal._pty.isalive() or 'PS ' not in result['output']:
            QTimer.singleShot(100, exercise)
            return
        result['sent'] = terminal.execute_command_directly("Write-Output ('WORKNODE_' + 'PTY_SMOKE_OK'); Write-Output ('中文终端_' + 'OK'); Write-Output ('L' * 180)")
        for delay, width in ((100, 900), (300, 420), (500, 1100), (700, 650)):
            QTimer.singleShot(delay, lambda width=width: terminal.resize(width, 460))
        def edit_after_resize():
            # Exercise PSReadLine's wrapped input across a resize, then Backspace.
            command = "Write-Output ('EDIT_' + 'OK'); $null = '" + "long command " * 12 + "'x"
            terminal._on_user_input(command)
            terminal.resize(420, 460)
            QTimer.singleShot(200, lambda: terminal.resize(1000, 460))
            QTimer.singleShot(500, lambda: terminal._on_user_input('\x7f\r'))
        QTimer.singleShot(1500, edit_after_resize)

    QTimer.singleShot(100, exercise)

    def finish():
        result["started"] = bool(terminal._pty and terminal._pty.isalive())
        print(
            f"[diag] PowerShell PTY alive={result['started']} "
            f"running={terminal._running}",
            flush=True,
        )
        print(f"[diag] metadata={terminal.get_terminal_metadata()} cols/rows={terminal._terminal_size}", flush=True)
        def inspected(state):
            result['screen'] = state.get('screen', '') if state else ''
            result['size'] = state.get('size') if state else None
            terminal.web.page().runJavaScript("term.write('\\x1b[?1049h\\x1b[2J\\x1b[Habc\\nX', function() { window.vtProbe = {line: term.buffer.active.getLine(1).translateToString(true), column: term.buffer.active.cursorX}; term.write('\\x1b[?1049l'); });")
            def probe_ready():
                def checked(probe):
                    result['vt'] = probe
                    result['credits'] = terminal._output_credits.pending
                    terminal.stop()
                    terminal.close()
                    app.quit()
                terminal.web.page().runJavaScript("window.vtProbe || null", checked)
            QTimer.singleShot(250, probe_ready)
        terminal.web.page().runJavaScript("({screen: Array.from({length: term.buffer.active.length}, (_, i) => term.buffer.active.getLine(i).translateToString(true)).join('\\n'), size: [term.rows, term.cols]})", inspected)

    QTimer.singleShot(10000, finish)
    app.exec()
    if (result["started"] and result['sent'] and 'WORKNODE_PTY_SMOKE_OK' in result['output']
            and '中文终端_OK' in result['screen'] and 'EDIT_OK' in result['screen']
            and result['size'] == list(terminal._terminal_size)
            and result.get('vt') == {'line': '   X', 'column': 4} and result.get('credits') == 0):
        print("[diag] PASS - native PTY + WebChannel + xterm; Chinese, wrapped input edit/resize, LF cursor semantics, drained ACKs")
        return 0
    print("[diag] FAIL — PTY did not start or command output was not received before timeout")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
