"""Independent device-mirroring application, sharing WorkNode's device UI and backends."""
import argparse
import sys
import time


def main(argv=None):
    parser = argparse.ArgumentParser(description='WorkNode 独立设备投屏')
    parser.add_argument('--project', default='', help='截屏、录屏等产出的项目目录（可选）')
    args = parser.parse_args(argv)
    from config.runtime_paths import APP_ROOT, data_root
    from utils.startup_diagnostics import start_diagnostics, enable_native_diagnostics
    from ui.app_identity import _app_icon, _set_windows_app_user_model_id
    logger = start_diagnostics(data_root(), 'mirror-startup')
    enable_native_diagnostics(data_root(), logger, 'mirror-native-fault')
    _set_windows_app_user_model_id(logger, 'WorkNode.Mirror.1')
    from PyQt6.QtCore import QCoreApplication, Qt
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from ui.widgets.qt import QApplication, QMessageBox
    from PyQt6 import QtWebEngineWidgets  # The shared panel can lazily open its device terminal.
    from ui.mirror_process import MirrorInstance
    app = QApplication([sys.argv[0]])
    app.setApplicationName('WorkNode Mirror')
    from config.settings import load_settings
    from ui.i18n import apply_language
    settings = load_settings()
    apply_language(app, settings.language)
    instance = MirrorInstance()
    if not instance.claim():
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if instance.notify(args.project):
                return 0
            time.sleep(.1)
        QMessageBox.warning(None, '设备投屏', '已有投屏窗口正在启动或结束，请稍后重试。')
        return 1
    try:
        from utils.env_manager import apply_env_vars
        from ui.widgets.theme import apply_theme, current_theme_name
        from ui.mirror_window import MirrorWindow
        apply_env_vars(settings.env_vars)
        apply_theme(app, current_theme_name(app), persist=False)
        icon = _app_icon(logger)
        app.setWindowIcon(icon)
        window = MirrorWindow(args.project)
        window.setWindowIcon(icon)
        from utils.windows_taskbar_icon import install_windows_taskbar_icon
        install_windows_taskbar_icon(app, str(APP_ROOT/'assets/icon.ico'), logger)
        if getattr(app, '_worknode_taskbar_icon', None) is not None:
            app._worknode_taskbar_icon.watch(window)
        instance.activated.connect(window.activate)
        window.activate()
        window.panel.on_show()
        logger.info('mirror_window_ready')
        code = app.exec()
        logger.info('event_loop_exit code=%s', code)
        from utils.qt_shutdown import dispose_windows
        dispose_windows(app, logger)
        return code
    finally:
        instance.close()


if __name__ == '__main__':
    sys.exit(main())
