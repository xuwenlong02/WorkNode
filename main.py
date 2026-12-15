"""WorkNode 应用入口"""

import sys
import os

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.app_identity import _app_icon, _set_windows_app_user_model_id

def _ensure_worknode_dir() -> str:
    """确保 .worknode 共享配置目录存在，返回其路径"""
    from config.runtime_paths import state_dir
    wb_dir = str(state_dir())
    os.makedirs(wb_dir, exist_ok=True)
    # 创建 skills 子目录用于存储AI分析结果
    skills_dir = os.path.join(wb_dir, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    return wb_dir


def _release_device_on_exit(startup) -> None:
    """退出前让 AI 测试（hypium）连着的设备放干净。

    设备上的 uitest 守护进程不会自己退出：留着它，下一次投屏就被「UITest 正被占用」
    拦住（2026-12-02 真机反复出现）。只在本进程装载过 hypium 工具时才有事可做；
    限时执行，失败不影响退出。
    """
    module = sys.modules.get('core.ai_module.mcp.hypium_tool.driver_manager')
    if module is None:
        return
    try:
        startup.info('hypium_release_begin')
        done = module.release_on_exit()
        startup.info('hypium_release_done finished=%s', done)
    except Exception as error:  # noqa: BLE001
        startup.info('hypium_release_failed error=%r', error)


def _start_agent_memory(startup) -> None:
    """后台启动项目记忆服务（agentmemory）：所有项目默认带记忆，服务随应用启动拉起。

    安装 / 启动都在后台线程里做，不等待；没装 Node.js、组件下载失败都只是「记忆不可用」，
    不影响应用启动——原因在「AI 配置 → MCP」页的项目记忆状态里能看到。
    """
    try:
        from config.runtime_paths import state_dir
        from core.ai_module.mcp.agent_memory import runtime
        from core.ai_module.mcp.agent_memory.service import memory_service
        runtime.set_managed_root_resolver(lambda: state_dir() / 'agentmemory')
        startup.info('agent_memory_start_scheduled')
        # 让窗口先出来：服务热启动约 5 秒、首次要下载引擎，都不该和界面初始化抢
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(2000, memory_service().start)
    except Exception as error:  # noqa: BLE001
        startup.info('agent_memory_start_failed error=%r', error)


def _stop_agent_memory(startup) -> None:
    """退出前让项目记忆服务收尾：停机要等引擎落盘（约一分钟），放成脱离的子进程，不拖住退出。"""
    module = sys.modules.get('core.ai_module.mcp.agent_memory.service')
    if module is None:
        return
    try:
        startup.info('agent_memory_stop_begin')
        module.memory_service().stop(wait=False)
        startup.info('agent_memory_stop_dispatched')
    except Exception as error:  # noqa: BLE001
        startup.info('agent_memory_stop_failed error=%r', error)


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
    from ui.widgets.qt import QApplication
    from PyQt6.QtCore import QTimer, QT_VERSION_STR
    # Bind global extension paths before provider discovery during UI imports.
    from config.settings import load_settings
    from ui.main_window import MainWindow
    startup.info('ui_import_complete qt=%s', QT_VERSION_STR)

    # 启动时创建 .worknode 共享配置目录
    _ensure_worknode_dir()

    # 注入用户配置的环境变量（在当前进程内生效）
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
    from ui.i18n import apply_language
    apply_language(app, settings.language)

    # UI 线程卡死监视：事件循环停跳 >5s 自动把全线程栈落 .worknode/logs/ui-freeze.log
    # （真机事故 2026-11-18「按模板生成文件」界面卡死无栈可查；timer/watchdog
    # 持引用防 GC，随进程存活）
    from utils.ui_freeze_watchdog import start_ui_freeze_watchdog
    from config.runtime_paths import state_dir
    _freeze_watchdog, _freeze_timer = start_ui_freeze_watchdog(state_dir() / 'logs')

    # 应用图标（任务栏/窗口标题栏；QApplication 级默认图标对所有顶层窗口生效）
    icon = _app_icon(startup)
    if not icon.isNull():
        app.setWindowIcon(icon)
    from utils.windows_taskbar_icon import install_windows_taskbar_icon
    install_windows_taskbar_icon(
        app, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'icon.ico'), startup)

    # 全局主题：Fusion style + token QSS（由 ui.widgets.theme 生成，可切换、不随系统）
    from ui.widgets.theme import apply_theme, current_theme_name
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
    # 项目记忆服务（agentmemory）：后台启动，所有项目默认带记忆
    _start_agent_memory(startup)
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
    _stop_agent_memory(startup)
    _release_device_on_exit(startup)
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app, startup)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
