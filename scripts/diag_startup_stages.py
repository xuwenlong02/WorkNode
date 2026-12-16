# -*- coding: utf-8 -*-
r"""启动崩溃分级复现阶梯（真机诊断用，勿在 Bash 沙箱运行）。

已知事实：
- `python .\main.py` 在 window.show() 处原生崩溃（CrBrowserMain 线程，
  access violation / Aborted + "QDxgiVSyncService not destroyed in time"）；
- `diag_webengine_minimal.py`（单个可见 QWebEngineView）PASS——WebEngine 本体健康。

真应用与最小脚本的差异 = 「多个**隐藏页**里的 WebEngine 视图 + 其中一个
已在构造期 setHtml(~200KB 模板) + 带主题 QSS 的主窗口首次 show」。本脚本
按 Stage 递进复现，崩在哪一级，问题就在哪一级。

已 PASS：Stage 1（裸隐藏视图 + 大 setHtml）、Stage 2（真 MarkdownPreview ×2）。
Stage 3（apply_theme + MainWindow + show）在真机**两次复现崩溃**（win.show()
处 CrBrowserMain access violation），故扩成三刀二分：

    (.venv) PS E:\WorkBuddy> python .\scripts\diag_startup_stages.py        # 默认 3a → 3b → 4a → 3
    (.venv) PS E:\WorkBuddy> python .\scripts\diag_startup_stages.py 3      # 单跑一级（复认/排除顺序污染）

- Stage 3a 完整 MainWindow + show，但**不** apply_theme：
    崩 → 主题无关，罪在 MainWindow 构造产物本身；
    过 → 主题 QSS 参与触发。
- Stage 3b apply_theme + 普通窗口 + MarkdownPreview ×2（= Stage 2 叠主题）：
    崩 → 主题 × 预览组合触发；过 → 主题与预览无碍。
- Stage 4a apply_theme + 完整 MainWindow，但 SkillManagerPanel /
  WorkProductsPanel（全部 3 个构造期 WebEngine 视图的宿主面板）换成 stub：
    崩 → WebEngine 面板无关，罪在 MainWindow 结构层（Dock 布局/restoreState/
    tabify/抽屉条）；
    过 → 罪在「持有 WebEngine 的面板在隐藏页里构造」。
- Stage 3 完整复现（≈ main.py 第 84~89 行）。判读组合：
    3a 崩 + 4a 过  → 面板里的 WebEngine 是必要条件（真实面板构造出事）；
    3a 崩 + 4a 崩  → 结构层（Dock/restoreState 一族），与 WebEngine 面板无关；
    3a 过 + 3b 过 + 3 崩 → 主题 × 完整窗口的组合效应（单独都不崩）。

每级窗口全部保活到进程退出（_KEEP），排除「上一级窗口被 GC 析构污染下一级」
的混杂因素。崩了以后对**崩的那级**再试一次禁 GPU，可区分是否合成器路径：
    $env:QTWEBENGINE_CHROMIUM_FLAGS = "--disable-gpu"
    python .\scripts\diag_startup_stages.py 3

崩溃是**竞态性**的（同一位置两次运行分别报 access violation / Aborted），
拿不准就同一级多跑两次。
"""

import faulthandler
import os
import sys

faulthandler.enable()  # 与 main.py 同款：崩溃时把线程栈打到 stderr

# 仓库根进 sys.path：Stage 2/3 要 import ui.widgets.markdown_preview / ui.main_window
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 与 main.py 严格同序（main.py:10 在 QApplication 之前 import ui.main_window）：
# QtWebEngineWidgets 必须在 QCoreApplication 存在前 import，PyQt6 硬性检查
from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: E402,F401


def _wait_ms(ms: int) -> None:
    """原地等 ms 毫秒（本脚本只跑在真机 GUI 下，事件循环正常可用）。"""
    from PyQt6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


# 每级创建的窗口全部保活到进程退出：QWebEngineView 所在窗口若中途被
# Python GC 析构，未受控的销毁本身就会在 Chromium 侧留雷，污染后续
# Stage 的判读（本轮疑似混杂因素，必须排除）。
_KEEP = []


# ---------------------------------------------------------------- Stage 1
def stage1_bare_hidden_views() -> None:
    """零 WorkBuddy 代码：多个隐藏页 WebEngine 视图 + 大 setHtml + 首次 show。"""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (
        QApplication, QDockWidget, QLabel, QMainWindow,
        QStackedWidget, QVBoxLayout, QWidget,
    )
    # QWebEngineView 用模块顶部的预导入（app 创建前），此处不再 import

    assert QApplication.instance() is not None

    win = QMainWindow()
    stack = QStackedWidget()

    page0 = QWidget()
    lay0 = QVBoxLayout(page0)
    lay0.addWidget(QLabel("Stage 1: 后面几页各藏一个 WebEngine 视图（当前页不可见）"))
    stack.addWidget(page0)  # 当前页：无 WebEngine（对齐真应用首页）

    views = []
    for _ in range(3):
        page = QWidget()
        lay = QVBoxLayout(page)
        v = QWebEngineView()
        views.append(v)
        lay.addWidget(v)
        stack.addWidget(page)

    # 对齐 skill_ai_output：构造期就 setHtml 一份 ~模板体量的大 HTML
    big_html = (
        "<html><head><style>body{font-size:14px}</style></head><body><div>"
        + "WorkNode 渲染模板占位内容。" * 9000
        + "</div></body></html>"
    )
    print(f"[stage1] setHtml bytes={len(big_html)}", flush=True)
    views[0].setHtml(big_html)

    dock = QDockWidget("侧栏")
    dock.setWidget(QLabel("dock"))
    win.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)

    win.setCentralWidget(stack)
    win.resize(1200, 800)
    _KEEP.append(win)
    win.show()
    _wait_ms(3000)
    print("[stage1] PASS", flush=True)


# ---------------------------------------------------------------- Stage 2
def stage2_real_markdown_preview() -> None:
    """真 ui.widgets.markdown_preview.MarkdownPreview（并行会话当前版本）×2，藏非当前页。"""
    from PyQt6.QtWidgets import (
        QApplication, QLabel, QMainWindow,
        QStackedWidget, QVBoxLayout, QWidget,
    )

    assert QApplication.instance() is not None
    from ui.widgets.markdown_preview import MarkdownPreview

    win = QMainWindow()
    stack = QStackedWidget()

    page0 = QWidget()
    lay0 = QVBoxLayout(page0)
    lay0.addWidget(QLabel("Stage 2: 真实 MarkdownPreview 藏在下页"))
    stack.addWidget(page0)

    page = QWidget()
    lay = QVBoxLayout(page)
    detail = MarkdownPreview()
    lay.addWidget(detail)
    out = MarkdownPreview()
    out.set_markdown("*AI 分析输出将显示在这里（与开始工作的 AI 输出独立）*")
    lay.addWidget(out)
    stack.addWidget(page)

    win.setCentralWidget(stack)
    win.resize(1200, 800)
    _KEEP.append(win)
    win.show()
    _wait_ms(3000)
    print("[stage2] PASS", flush=True)


# ---------------------------------------------------------------- Stage 3
def stage3a_mainwindow_no_theme() -> None:
    """完整 MainWindow + show，但**不** apply_theme——主题 QSS 进出变量。"""
    from PyQt6.QtWidgets import QApplication

    assert QApplication.instance() is not None
    from ui.main_window import MainWindow

    win = MainWindow()
    _KEEP.append(win)
    win.show()
    _wait_ms(3000)
    print("[stage3a] PASS（无主题不崩 → 主题 QSS 参与触发；仍崩 → 主题无关）", flush=True)


def stage3b_theme_plain_previews() -> None:
    """apply_theme + 普通窗口 + MarkdownPreview ×2（= Stage 2 叠加主题）。"""
    from PyQt6.QtWidgets import (
        QApplication, QLabel, QMainWindow,
        QStackedWidget, QVBoxLayout, QWidget,
    )

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name

    apply_theme(app, current_theme_name(app), persist=False)
    from ui.widgets.markdown_preview import MarkdownPreview

    win = QMainWindow()
    stack = QStackedWidget()
    page0 = QWidget()
    QVBoxLayout(page0).addWidget(QLabel("Stage 3b: 主题 × MarkdownPreview"))
    stack.addWidget(page0)
    page = QWidget()
    lay = QVBoxLayout(page)
    lay.addWidget(MarkdownPreview())
    out = MarkdownPreview()
    out.set_markdown("*AI 分析输出将显示在这里*")
    lay.addWidget(out)
    stack.addWidget(page)
    win.setCentralWidget(stack)
    win.resize(1200, 800)
    _KEEP.append(win)
    win.show()
    _wait_ms(3000)
    print("[stage3b] PASS（主题 × MarkdownPreview 单独组合无恙）", flush=True)


def stage4a_stub_webengine_panels() -> None:
    """apply_theme + 完整 MainWindow，但把持有 WebEngine 视图的面板
    （SkillManagerPanel ×2 视图 / WorkProductsPanel ×1 视图）换成 stub——
    3a 崩后用它判「WebEngine 面板」还是「MainWindow 结构（Dock/restoreState）」。
    """
    from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name
    import ui.main_window as mw_mod

    apply_theme(app, current_theme_name(app), persist=False)

    class _Noop:
        """可无限链式的无操作对象：panel.anything.connect(...) 也不炸。"""

        def __call__(self, *a, **k):
            return None

        def __getattr__(self, name):
            return _Noop()

    class _StubPanel(QWidget):
        """接受任意构造参数；未定义成员一律回无操作可调用，不打断诊断。"""

        def __init__(self, *args, **kwargs):
            super().__init__()
            QVBoxLayout(self).addWidget(QLabel("(诊断 stub 面板)"))

        def __getattr__(self, name):
            return _Noop()

    orig = (mw_mod.SkillManagerPanel, mw_mod.WorkProductsPanel)
    mw_mod.SkillManagerPanel = _StubPanel
    mw_mod.WorkProductsPanel = _StubPanel
    try:
        win = mw_mod.MainWindow()
        _KEEP.append(win)
        _n = len(win.findChildren(QWebEngineView))
        print(f"[stage4a] tree 里的 QWebEngineView 数量: {_n}", flush=True)
        win.show()
        _wait_ms(3000)
    finally:
        mw_mod.SkillManagerPanel, mw_mod.WorkProductsPanel = orig
    print("[stage4a] PASS（WebEngine 面板全 stub 仍崩 → 结构/Dock/restoreState 层）", flush=True)


def stage5_clean_layout() -> None:
    """apply_theme + 完整 MainWindow，但布局持久化换成**空临时 ini**——
    _load_layout 读不到存量 state → 走 _apply_default_dock_layout 默认摆放。
    过 → 罪在盘上（注册表）存量布局 blob（restoreState/restoreGeometry 触发）；
    崩 → 默认摆放/构造路径本身有雷。"""
    import tempfile
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name
    import ui.main_window as mw_mod

    apply_theme(app, current_theme_name(app), persist=False)

    ini = os.path.join(tempfile.gettempdir(), "wb_diag_layout_clean.ini")
    if os.path.exists(ini):
        os.remove(ini)

    def _fresh_ini():
        return QSettings(ini, QSettings.Format.IniFormat)

    orig = mw_mod.MainWindow._layout_settings
    mw_mod.MainWindow._layout_settings = staticmethod(_fresh_ini)
    try:
        win = mw_mod.MainWindow()
        _KEEP.append(win)
        win.show()
        _wait_ms(3000)
    finally:
        mw_mod.MainWindow._layout_settings = orig
    print("[stage5] PASS（默认布局路径无恙 → 罪在存量布局 blob）", flush=True)


def stage6_real_settings_drop(drop_key: str) -> None:
    """真注册表布局**拷贝进临时 ini**（可指定丢掉一个键）→ 完整 MainWindow。
    用法：stage6_drop_state / stage6_drop_geometry——哪个丢掉后不崩，哪个就是毒源。"""
    import tempfile
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name
    import ui.main_window as mw_mod

    apply_theme(app, current_theme_name(app), persist=False)

    real = QSettings("WorkNode", "Layout")
    ini = os.path.join(tempfile.gettempdir(), f"wb_diag_layout_drop_{drop_key}.ini")
    if os.path.exists(ini):
        os.remove(ini)
    injected = QSettings(ini, QSettings.Format.IniFormat)
    for key in real.allKeys():
        if key == drop_key:
            continue
        injected.setValue(key, real.value(key))
    injected.sync()

    def _injected():
        return QSettings(ini, QSettings.Format.IniFormat)

    orig = mw_mod.MainWindow._layout_settings
    mw_mod.MainWindow._layout_settings = staticmethod(_injected)
    try:
        win = mw_mod.MainWindow()
        _KEEP.append(win)
        win.show()
        _wait_ms(3000)
    finally:
        mw_mod.MainWindow._layout_settings = orig
    print(f"[stage6 drop={drop_key}] PASS（丢掉 {drop_key} 后无恙）", flush=True)


def stage6_drop_state() -> None:
    stage6_real_settings_drop("state")


def stage6_drop_geometry() -> None:
    stage6_real_settings_drop("geometry")


def stage6_all_keys() -> None:
    """全部真键拷进 ini（一个不丢）——区分「组合触发」还是「注册表原生格式」问题。"""
    stage6_real_settings_drop("__no_such_key__")


_CYCLE_INI = os.path.join(os.environ.get("TEMP", "."), "wb_diag_cycle.ini")


def stage7a_session_save() -> None:
    """干净 ini → 完整 MainWindow + show + _save_layout()（模拟一次正常会话）。"""
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name
    import ui.main_window as mw_mod

    apply_theme(app, current_theme_name(app), persist=False)

    if os.path.exists(_CYCLE_INI):
        os.remove(_CYCLE_INI)

    def _injected():
        return QSettings(_CYCLE_INI, QSettings.Format.IniFormat)

    orig = mw_mod.MainWindow._layout_settings
    mw_mod.MainWindow._layout_settings = staticmethod(_injected)
    try:
        win = mw_mod.MainWindow()
        _KEEP.append(win)
        win.show()
        _wait_ms(3000)
        win._save_layout()
    finally:
        mw_mod.MainWindow._layout_settings = orig
    print("[stage7a] PASS（会话保存完成，重启检验交给 7b）", flush=True)


def stage7b_session_restart() -> None:
    """注入 7a 存下的 ini 再启动（= 用户重启应用）——自投毒检验：
    崩 → 新代码「自己存的布局自己还原不了」，必须改结构层；
    过 → 毒 blob 是历史一次性的，版本门槛作废即可根治。"""
    from PyQt6.QtCore import QSettings
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    assert app is not None
    from ui.widgets.theme import apply_theme, current_theme_name
    import ui.main_window as mw_mod

    apply_theme(app, current_theme_name(app), persist=False)

    if not os.path.exists(_CYCLE_INI):
        print("[stage7b] SKIP（先跑 7a）", flush=True)
        return

    def _injected():
        return QSettings(_CYCLE_INI, QSettings.Format.IniFormat)

    orig = mw_mod.MainWindow._layout_settings
    mw_mod.MainWindow._layout_settings = staticmethod(_injected)
    try:
        win = mw_mod.MainWindow()
        _KEEP.append(win)
        win.show()
        _wait_ms(3000)
    finally:
        mw_mod.MainWindow._layout_settings = orig
    print("[stage7b] PASS（新存的布局可正常还原，无自投毒）", flush=True)


def stage3_full_main_window() -> None:
    """apply_theme + 完整 MainWindow + show（= main.py 第 84~89 行）。"""
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance()
    from ui.widgets.theme import apply_theme, current_theme_name

    apply_theme(app, current_theme_name(app), persist=False)
    from ui.main_window import MainWindow

    win = MainWindow()
    _KEEP.append(win)
    win.show()
    _wait_ms(3000)
    print("[stage3] PASS（主窗口构造 + show 正常；singleShot 启动逻辑不在本级）", flush=True)


def main() -> int:
    # 版本横幅：确认跑的是本文件最新版（顶部预导入是否生效一目了然）
    import datetime

    _mtime = datetime.datetime.fromtimestamp(os.path.getmtime(__file__))
    print(f"[diag] {__file__}", flush=True)
    print(f"[diag] mtime={_mtime:%Y-%m-%d %H:%M:%S} · QtWebEngineWidgets 预导入 OK", flush=True)

    stages = {
        "1": ("bare hidden views + big setHtml", stage1_bare_hidden_views),
        "2": ("real MarkdownPreview x2", stage2_real_markdown_preview),
        "3a": ("full MainWindow, NO theme", stage3a_mainwindow_no_theme),
        "3b": ("theme + plain window + MarkdownPreview x2", stage3b_theme_plain_previews),
        "4a": ("MainWindow with WebEngine panels stubbed", stage4a_stub_webengine_panels),
        "5": ("full MainWindow, layout persistence -> empty temp ini", stage5_clean_layout),
        "6s": ("real layout minus state key", stage6_drop_state),
        "6g": ("real layout minus geometry key", stage6_drop_geometry),
        "6a": ("real layout, ALL keys copied to ini", stage6_all_keys),
        "7a": ("clean ini + full session + _save_layout", stage7a_session_save),
        "7b": ("restart from 7a's saved ini", stage7b_session_restart),
        "3": ("full MainWindow + show", stage3_full_main_window),
    }
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only and only not in stages:
        print(f"用法: {sys.argv[0]} [1|2|3|3a|3b|4a]", flush=True)
        return 2
    # 默认顺序：3a → 3b → 4a → 3（1/2 已 PASS，只在需要复认时单跑）
    order = [only] if only else ["3a", "3b", "4a", "3"]

    from PyQt6.QtWidgets import QApplication

    # 必须持有引用：不接变量的 QApplication 会被 GC 回收，instance() 变 None
    app = QApplication(sys.argv)  # noqa: F841 （各级共用，main 结束前保活）
    for key in order:
        title, fn = stages[key]
        print(f"\n[stage {key}] {title}", flush=True)
        fn()
    print("\n=== all requested stages PASS ===", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
