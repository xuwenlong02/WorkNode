"""WorkNode 应用入口"""

import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def _ensure_worknode_dir() -> str:
    """确保 .worknode 共享配置目录存在，返回其路径"""
    from config.runtime_paths import state_dir
    wb_dir = str(state_dir())
    os.makedirs(wb_dir, exist_ok=True)
    # 创建 skills 子目录用于存储AI分析结果
    skills_dir = os.path.join(wb_dir, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    return wb_dir


def _app_icon(logger=None):
    """Decode and retain icon pixels before passing them to native windows."""
    from PyQt6.QtGui import QIcon
    base = os.path.dirname(os.path.abspath(__file__))
    for name in ("icon.ico", "logo.png"):
        path = os.path.join(base, "assets", name)
        source = QIcon(path)
        icon = QIcon()
        for size in (16, 24, 32, 48, 64, 128, 256):
            pixmap = source.pixmap(size, size)
            if not pixmap.isNull():
                icon.addPixmap(pixmap)
        if not icon.isNull():
            if logger:
                logger.info('app_icon_loaded path=%s sizes=%s', path,
                            [(s.width(), s.height()) for s in icon.availableSizes()])
            return icon
        if logger:
            logger.warning('app_icon_unavailable path=%s', path)
    return QIcon()


def _set_windows_app_user_model_id(logger=None) -> None:
    """在 QApplication 创建前设置稳定的 Windows 任务栏分组标识。

    分组标识和窗口图标是两件事；Qt 图标及原生 HWND 图标另外设置。
    """
    if sys.platform == "win32":
        try:
            import ctypes
            register = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
            register.argtypes = [ctypes.c_wchar_p]
            register.restype = ctypes.c_long
            result = register("WorkNode.App.1")
            if result < 0:
                raise OSError(f'SetCurrentProcessExplicitAppUserModelID HRESULT={result:#x}')
            if logger:
                logger.info('windows_app_id_ready id=WorkNode.App.1')
        except Exception as exc:
            if logger:
                logger.warning('windows_app_id_failed error=%s', exc)


def main() -> None:
    # Keep real native crash traces. On Windows, faulthandler also records
    # handled first-chance COM exceptions with a misleading "fatal" label.
    from utils.startup_diagnostics import start_diagnostics, enable_native_diagnostics
    from config.runtime_paths import data_root
    root = str(data_root())
    startup = start_diagnostics(root)
    native_trace = enable_native_diagnostics(root, startup)
    # Set process identity before importing modules that can initialize native UI.
    _set_windows_app_user_model_id(startup)
    startup.info('ui_import_begin')
    # WebEngine must be imported before QApplication; capture failures during imports too.
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QTimer, QT_VERSION_STR
    from ui.main_window import MainWindow
    startup.info('ui_import_complete qt=%s', QT_VERSION_STR)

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

    startup.info('qapplication_begin')
    app = QApplication(sys.argv)
    startup.info('qapplication_ready')
    app.setApplicationName("WorkNode")

    # 应用图标（任务栏/窗口标题栏；QApplication 级默认图标对所有顶层窗口生效）
    icon = _app_icon(startup)
    if not icon.isNull():
        app.setWindowIcon(icon)
    from utils.windows_taskbar_icon import install_windows_taskbar_icon
    install_windows_taskbar_icon(
        app, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'icon.ico'), startup)

    # 全局主题：Fusion style + token QSS（由 ui.theme 生成，可切换、不随系统）
    from ui.theme import apply_theme, current_theme_name
    apply_theme(app, current_theme_name(app), persist=False)

    startup.info('main_window_begin')
    window = MainWindow()
    if getattr(app, '_worknode_taskbar_icon', None) is not None:
        app._worknode_taskbar_icon.watch(window)
    startup.info('main_window_ready')
    if not icon.isNull():
        window.setWindowIcon(icon)   # 主窗口显式再设一份（防未来某窗口级默认覆盖）
    window.show()
    startup.info('window_show_returned')
    def event_loop_ready():
        startup.info('event_loop_ready')
        print('[startup] UI event loop is running; diagnostics: .worknode/logs/startup.log', flush=True)
        if native_trace:
            print('[startup] Native exception traces: .worknode/logs/native-fault.log '
                  '(a trace alone does not mean the process exited)', flush=True)
    QTimer.singleShot(1000, event_loop_ready)
    app.aboutToQuit.connect(lambda: startup.info('qt_quit_requested'))
    startup.info('event_loop_enter')
    exit_code = app.exec()
    startup.info('event_loop_exit code=%s', exit_code)
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app, startup)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
