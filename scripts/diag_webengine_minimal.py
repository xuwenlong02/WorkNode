# -*- coding: utf-8 -*-
"""WebEngine 启动崩溃最小复现脚本（真机诊断用，勿在 Bash 沙箱运行）。

背景：`python main.py` 启动即原生崩溃——
    Windows fatal exception: access violation
    Current thread ... [CrBrowserMain]
    File "main.py", line 89 in main   ← window.show()
CrBrowserMain 是 Chromium 浏览器线程：崩溃发生在 Qt WebEngine 原生层，
与 WorkBuddy 业务代码无关与否，用本脚本一刀切开：

    (.venv) PS E:\\WorkBuddy> python .\\scripts\\diag_webengine_minimal.py

- 脚本只做三件事：建 QApplication → 建**一个** QWebEngineView 并 setHtml →
  show() 后 4 秒自动退出。不 import 任何 WorkBuddy 代码。
- **同样崩 access violation / CrBrowserMain** → 问题在环境层（Qt/PyQt6/
  GPU 驱动/残留进程），与仓库代码无关，走环境修复：
    1) 任务管理器结束所有 QtWebEngineProcess.exe / python.exe 残留（或重启）；
    2) 再试一次带 GPU 禁用标记：
       $env:QTWEBENGINE_CHROMIUM_FLAGS = "--disable-gpu"
       python .\\scripts\\diag_webengine_minimal.py
       （能起来则主程序也临时加该环境变量启动，并考虑更新显卡驱动）
    3) 仍崩 → `.venv\\Scripts\\pip.exe install --force-reinstall PyQt6 PyQt6-WebEngine`
- **脚本正常跑完（显示 hello 并 4 秒后退出）** → WebEngine 本体健康，
  问题在 WorkBuddy 启动构造链（页面构造期创建的多个 WebEngine 视图），
  把结果告诉 Claude，按页面逐个惰性化定位。
"""

import faulthandler
import sys

faulthandler.enable()  # 崩溃时把线程栈打到 stderr，与 main.py 同款


def main() -> int:
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtWebEngineWidgets import QWebEngineView

    import PyQt6
    from PyQt6.QtCore import PYQT_VERSION_STR
    from PyQt6.QtCore import QT_VERSION_STR
    print(f"[diag] PyQt6={PyQt6.__file__}")
    print(f"[diag] PYQT_VERSION_STR={PYQT_VERSION_STR} QT_VERSION_STR={QT_VERSION_STR}")

    app = QApplication(sys.argv)
    view = QWebEngineView()
    view.setHtml("<html><body><h1>hello</h1><p>WebEngine OK</p></body></html>")
    view.resize(480, 320)
    view.show()
    print("[diag] view shown — waiting 4s (crash usually hits around show)")
    QTimer.singleShot(4000, app.quit)
    app.exec()
    print("[diag] PASS — WebEngine 独立运行正常，问题不在环境层")
    return 0


if __name__ == "__main__":
    sys.exit(main())
