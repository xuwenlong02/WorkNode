"""WorkNode 应用入口"""

import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow


def _ensure_worknode_dir() -> str:
    """确保 .worknode 共享配置目录存在，返回其路径"""
    wb_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".worknode")
    os.makedirs(wb_dir, exist_ok=True)
    # 创建 skills 子目录用于存储AI分析结果
    skills_dir = os.path.join(wb_dir, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    return wb_dir


def _app_icon():
    """加载应用图标：assets/icon.ico 优先，回退 assets/logo.png；都缺失返回空 QIcon"""
    from PyQt6.QtGui import QIcon
    base = os.path.dirname(os.path.abspath(__file__))
    for name in ("icon.ico", "logo.png"):
        icon = QIcon(os.path.join(base, "assets", name))
        if not icon.isNull():
            return icon
    return QIcon()


def _set_windows_app_user_model_id() -> None:
    """Windows 任务栏归属（最小化后任务栏不显示 logo 的根因，勿删）：
    裸 python.exe 进程没有显式 AppUserModelID，任务栏把窗口归到 python.exe
    名下、沿用它的图标——app.setWindowIcon 只管窗口标题栏，管不到任务栏。
    必须在 QApplication 创建**之前**给当前进程注册自己的 AppUserModelID。"""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "WorkNode.App.1")
        except Exception:
            pass  # 注册失败只影响任务栏聚合，不值得让启动失败


def main() -> None:
    # 原生层崩溃（access violation 等）默认**静默退出**——用户报过「一启动就
    # 退出、也不报错」，无从定位。faulthandler 把崩溃瞬间的线程栈直接打到
    # stderr（等价命令行 -X faulthandler），崩溃至少留下现场。
    import faulthandler
    faulthandler.enable()

    # 启动时创建 .worknode 共享配置目录
    _ensure_worknode_dir()

    # 注入用户配置的环境变量（在当前进程内生效）
    from config.settings import load_settings
    from utils.env_manager import apply_env_vars
    settings = load_settings()
    apply_env_vars(settings.env_vars)

    # 注册技能注册表：把 settings.skill_path 下的 <skill>/SKILL.md 灌入全局
    # SkillRegistry。之后每项目 AI 配置的 skills 勾选经 client.py 的 build_prompt
    # 把技能模板（含 # 简述）注入 user_prompt，告诉 AI 该技能的用途。
    from core.ai_module.ai_config import ensure_skills_registered
    ensure_skills_registered(getattr(settings, "skill_path", ""))

    # 任务栏归属：裸 python.exe 没有自己的 AppUserModelID，缩小到任务栏时
    # 显示的是 python 的图标（详见函数 docstring）
    _set_windows_app_user_model_id()

    app = QApplication(sys.argv)
    app.setApplicationName("WorkNode")

    # 应用图标（任务栏/窗口标题栏；QApplication 级默认图标对所有顶层窗口生效）
    icon = _app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    # 全局主题：Fusion style + token QSS（由 ui.theme 生成，可切换、不随系统）
    from ui.theme import apply_theme, current_theme_name
    apply_theme(app, current_theme_name(app), persist=False)

    window = MainWindow()
    if not icon.isNull():
        window.setWindowIcon(icon)   # 主窗口显式再设一份（防未来某窗口级默认覆盖）
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
