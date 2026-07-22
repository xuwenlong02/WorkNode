"""WorkBuddy 应用入口"""

import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── QWebEngine 性能优化：必须在 QApplication 之前设置 ──
# 共享 OpenGL 上下文，减少 GPU 进程数
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
    "--process-per-site "
    "--disable-gpu "
    "--no-sandbox "
    "--disable-dev-shm-usage "
    "--disable-features=Translate,BackForwardCache"
)

from PyQt6.QtCore import Qt, QCoreApplication
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.theme_manager import theme_manager


def _ensure_workbuddy_dir() -> str:
    """确保 .workbuddy 共享配置目录存在，返回其路径"""
    wb_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".workbuddy")
    os.makedirs(wb_dir, exist_ok=True)
    # 创建 skills 子目录用于存储AI分析结果
    skills_dir = os.path.join(wb_dir, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    return wb_dir


def main() -> None:
    # 启动时创建 .workbuddy 共享配置目录
    _ensure_workbuddy_dir()

    # 共享 OpenGL 上下文（必须在 QApplication 实例化前）
    QCoreApplication.setAttribute(
        Qt.ApplicationAttribute.AA_ShareOpenGLContexts, True
    )

    app = QApplication(sys.argv)
    app.setApplicationName("WorkBuddy")

    # 应用主题管理器的全局样式表
    tm = theme_manager()
    app.setStyleSheet(tm._build_global_stylesheet())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
