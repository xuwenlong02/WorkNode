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

    # 全局样式
    app.setStyleSheet("""
        QMainWindow {
            background-color: #f5f6fa;
        }
        QTreeWidget {
            font-size: 13px;
        }
        QTextEdit {
            font-size: 13px;
        }
        QTableWidget {
            font-size: 13px;
        }
        QPushButton {
            padding: 6px 14px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            background-color: #ffffff;
        }
        QPushButton:hover {
            background-color: #ecf0f1;
        }
        QPushButton:pressed {
            background-color: #d5dbdb;
        }
        QGroupBox {
            font-weight: bold;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            margin-top: 8px;
            padding-top: 16px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
        QComboBox {
            padding: 4px 8px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
        }
        QLineEdit {
            padding: 4px 8px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
        }
    """)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
