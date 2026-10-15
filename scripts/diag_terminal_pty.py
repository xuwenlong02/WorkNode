# -*- coding: utf-8 -*-
"""Short real WebEngine + PowerShell PTY smoke test for Windows native crashes."""
import faulthandler
import os
import sys

faulthandler.enable()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    from ui.terminal_widget import TerminalWidget

    app = QApplication(sys.argv)
    terminal = TerminalWidget(
        "PowerShell", "powershell.exe", ["-NoLogo", "-NoExit"]
    )
    terminal.resize(800, 420)
    terminal.show()
    result = {"started": False, "sent": False, "output": ""}
    terminal._bridge.writeData.connect(lambda text: result.update(output=(result['output'] + text)[-16000:]))

    def exercise():
        if not terminal._pty or not terminal._pty.isalive():
            QTimer.singleShot(100, exercise)
            return
        result['sent'] = terminal.execute_command_directly("Write-Output ('WORKNODE_' + 'PTY_SMOKE_OK')")
        terminal.resize(900, 460)

    QTimer.singleShot(100, exercise)

    def finish():
        result["started"] = bool(terminal._pty and terminal._pty.isalive())
        print(
            f"[diag] PowerShell PTY alive={result['started']} "
            f"running={terminal._running}",
            flush=True,
        )
        terminal.stop()
        terminal.close()
        app.quit()

    QTimer.singleShot(5000, finish)
    app.exec()
    if result["started"] and result['sent'] and 'WORKNODE_PTY_SMOKE_OK' in result['output']:
        print("[diag] PASS — WebChannel ready, PTY started, command output received, native process stayed alive")
        return 0
    print("[diag] FAIL — PTY did not start or command output was not received before timeout")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
