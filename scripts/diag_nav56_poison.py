# -*- coding: utf-8 -*-
r"""真机诊断：布局 blob 毒化二分台（2026-09-16 v5 二次毒案定案工具）。

用户报 `python main.py` 启动即崩（CrBrowserMain access violation @
main.py:89 window.show()）。本脚本最初假设「导航折叠态（56px）保存的布局
有毒」，经本台 + 变体二分后**该假设被证伪**，定案如下（供后来者不再走弯路）：

- 崩的载体是 **geometry 半边**：交叉实验「用户 geometry × 新 state = 崩 /
  新 geometry × 用户 state = 过」实锤毒在 geometry blob，state 无辜；
- 毒签名 = **保存于最大化态的 geometry blob**：状态字 word[11]=0x02000000
  （正常态恒 0）+ 还原过渡中的小客户区矩形（Windows 最大化/贴靠切换时存盘
  才会出现）。字段映射见 ui/main_window.py `_inspect_geometry_blob` 注；
- 仅真平台（windows 插件 + GPU）崩，offscreen 软渲染不崩——沙箱复现须去
  QT_QPA_PLATFORM；
- 导航 56px 折叠（nav_page_collapsed）**无毒**：折叠态保存→还原往返 PASS。

修复（在 ui/main_window.py，非本脚本）：加载侧 `_inspect_geometry_blob`
拒最大化态/畸形 blob；保存侧最大化时不覆写 geometry（偏好单独记
layout_maximized 键、size 落 normalGeometry）；最大化在干净窗口上经
setWindowState 重建。毒 blob 留在注册表里惰性，下次正常关闭即被干净
blob 覆写。

用法（INI 注入台，不碰真实注册表）：
    python scripts/diag_nav56_poison.py save    # 干净 ini → 折叠导航 → show → 存
    python scripts/diag_nav56_poison.py load    # 从该 ini 还原 + show（崩=毒实锤）
    python scripts/diag_nav56_poison.py load-expanded   # 对照：清 nav_page_collapsed
两条铁律：QtWebEngineWidgets 先于 QApplication；QApplication(sys.argv)。
"""
import os
import sys

import faulthandler

faulthandler.enable()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401,E402 须先于 QApplication

INI = os.path.join(os.environ.get("TEMP", "."), "wb_diag_nav56.ini")


def _injected():
    from PyQt6.QtCore import QSettings

    return QSettings(INI, QSettings.Format.IniFormat)


def _build_and_show(seconds: float, after_show=None, save: bool = False) -> None:
    from PyQt6.QtCore import QEventLoop, QTimer
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    assert app is not None
    import ui.main_window as mw_mod
    from ui.widgets.theme import apply_theme, current_theme_name

    apply_theme(app, current_theme_name(app), persist=False)
    orig = mw_mod.MainWindow._layout_settings
    mw_mod.MainWindow._layout_settings = staticmethod(_injected)
    try:
        win = mw_mod.MainWindow()
        win.show()
        if after_show is not None:
            QTimer.singleShot(500, lambda: after_show(win))
        if save:
            QTimer.singleShot(int(seconds * 1000), lambda: (win._save_layout(), win.close()))
        loop = QEventLoop()
        QTimer.singleShot(int(seconds * 1000) + 400, loop.quit)
        loop.exec()
        win.hide()
        del win
    finally:
        mw_mod.MainWindow._layout_settings = orig


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    from PyQt6.QtWidgets import QApplication

    app = QApplication(sys.argv)  # 勿改 QApplication([])

    if mode == "save":
        if os.path.exists(INI):
            os.remove(INI)

        def fold(win):
            win._toggle_nav_fold()  # 折叠导航（56px 图标条）
            print("[save] nav folded:", win.nav_sidebar.is_collapsed(), flush=True)

        _build_and_show(3.0, after_show=fold, save=True)
        print("[save] PASS —— 折叠态布局已存", flush=True)
        return 0

    if mode in ("load", "load-expanded"):
        if mode == "load-expanded":
            _injected().remove("nav_page_collapsed")
        _build_and_show(3.0)
        print(f"[{mode}] PASS —— 该布局还原 + show 不崩", flush=True)
        return 0

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
