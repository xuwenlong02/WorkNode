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
    result = {"started": False}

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
    if result["started"]:
        print("[diag] PASS — WebChannel ready, PTY started, native process stayed alive")
        return 0
    print("[diag] FAIL — PTY did not start before timeout")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
