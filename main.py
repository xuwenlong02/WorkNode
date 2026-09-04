"""WorkBuddy 应用入口"""

import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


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

    # 注入用户配置的环境变量（在当前进程内生效）
    from config.settings import load_settings
    from utils.env_manager import apply_env_vars
    settings = load_settings()
    apply_env_vars(settings.env_vars)

    app = QApplication(sys.argv)
    app.setApplicationName("WorkBuddy")

    # 全局主题：Fusion style + token QSS（由 ui.theme 生成，可切换、不随系统）
    from ui.theme import apply_theme, current_theme_name
    apply_theme(app, current_theme_name(app), persist=False)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
