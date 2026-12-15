"""archify 交互图查看器 — 独立顶层窗口加载自包含 HTML。

archify CLI 产出的交互图是**自包含 HTML**（内联 js/css、无外部依赖），查看器
只需要一个裸 QWebEngineView：

- **off-the-record profile**（无 storeName 构造）：不落盘缓存/cookie，也不与
  主预览页共享 profile；
- **不 setWebChannel**：图 HTML 由 AI 链路产出，不给它任何调用宿主桥的能力
  （与 schedule 预览的安全边界）；
- ``show_path(path)`` 复用同一窗口顺序打开多张图；``closeEvent → hide``
  （关窗 ≠ 销毁，对齐 PendingQuestionsWindow 惯例）。

构造失败（无 WebEngine 平台）由调用方捕获降级（main_window 单例 try/except
→ ``webbrowser.open`` 兜底），本类不自救。
"""

from __future__ import annotations

from ui.i18n import tr
from PyQt6.QtCore import Qt, QUrl
from ui.widgets.qt import QVBoxLayout, QWidget
from PyQt6.QtWebEngineWidgets import QWebEnginePage, QWebEngineProfile, QWebEngineView


class ArchifyViewerWindow(QWidget):
    """archify 自包含 HTML 查看器（全局单例，``show_path`` 复用窗口）。"""

    def __init__(self):
        super().__init__(None)
        self.setWindowTitle(tr("🖼 交互图 — archify"))
        self.setWindowFlag(Qt.WindowType.Window)
        self.resize(1200, 800)

        self._profile = QWebEngineProfile(self)  # off-the-record（不传 storeName）
        self._page = QWebEnginePage(self._profile, self)
        self.view = QWebEngineView(self)
        self.view.setPage(self._page)  # 不 setWebChannel——图页无宿主桥
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

    def show_path(self, path: str) -> None:
        """加载并前置一张交互图（HTML 绝对路径，由 archify 引用卡带出）。"""
        self.view.setUrl(QUrl.fromLocalFile(path))
        self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        # 关窗 ≠ 销毁（单例复用，卡片可反复点开）
        event.ignore()
        self.hide()
