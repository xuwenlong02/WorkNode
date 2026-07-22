"""主题管理器 - 支持跟随系统/浅色/深色主题切换

提供：
1. 自动检测 Windows 系统主题（深色/浅色）
2. 三种模式：跟随系统 / 强制浅色 / 强制深色
3. 主题切换时动态更新所有已创建的 QWidget 样式表
4. 持久化主题设置到 QSettings
"""

from enum import Enum, auto
from typing import Callable

from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import Qt, QSettings, pyqtSignal, QObject
from PyQt6.QtGui import QPalette, QColor


class ThemeMode(Enum):
    """主题模式"""
    SYSTEM = auto()   # 跟随系统
    LIGHT = auto()    # 强制浅色
    DARK = auto()     # 强制深色


class ThemeColors:
    """主题颜色定义"""

    # ── 浅色主题 ──
    LIGHT = {
        # 主背景
        "bg_primary": "#f5f6fa",
        "bg_secondary": "#ffffff",
        "bg_tertiary": "#f8f9fa",

        # 文字
        "text_primary": "#2c3e50",
        "text_secondary": "#5a6c7d",
        "text_muted": "#7f8c8d",

        # 边框
        "border": "#bdc3c7",
        "border_light": "#e0e0e0",

        # 导航栏
        "nav_bg": "#2c3e50",
        "nav_text": "#ecf0f1",
        "nav_hover": "#34495e",
        "nav_selected": "#3498db",

        # 按钮
        "btn_bg": "#ffffff",
        "btn_hover": "#ecf0f1",
        "btn_pressed": "#d5dbdb",
        "btn_primary": "#3498db",
        "btn_primary_hover": "#2980b9",
        "btn_danger": "#dc3545",
        "btn_success": "#10a37f",

        # 输入框
        "input_bg": "#ffffff",
        "input_border": "#bdc3c7",
        "input_focus": "#3498db",

        # 代码/终端
        "code_bg": "#f8f9fa",
        "terminal_bg": "#1e1e1e",
        "terminal_text": "#d4d4d4",

        # 状态
        "success": "#2ecc71",
        "warning": "#f39c12",
        "error": "#e74c3c",
        "info": "#3498db",

        # Dock/面板
        "dock_title_bg": "#e8e8e8",
        "dock_title_text": "#333333",
    }

    # ── 深色主题 ──
    DARK = {
        # 主背景
        "bg_primary": "#1e1e1e",
        "bg_secondary": "#252526",
        "bg_tertiary": "#2d2d30",

        # 文字
        "text_primary": "#cccccc",
        "text_secondary": "#aaaaaa",
        "text_muted": "#808080",

        # 边框
        "border": "#3c3c3c",
        "border_light": "#454545",

        # 导航栏
        "nav_bg": "#252526",
        "nav_text": "#cccccc",
        "nav_hover": "#2a2d2e",
        "nav_selected": "#094771",

        # 按钮
        "btn_bg": "#3c3c3c",
        "btn_hover": "#4d4d4d",
        "btn_pressed": "#5a5a5a",
        "btn_primary": "#0e639c",
        "btn_primary_hover": "#1177bb",
        "btn_danger": "#c75450",
        "btn_success": "#10a37f",

        # 输入框
        "input_bg": "#3c3c3c",
        "input_border": "#5a5a5a",
        "input_focus": "#0e639c",

        # 代码/终端
        "code_bg": "#1e1e1e",
        "terminal_bg": "#0c0c0c",
        "terminal_text": "#cccccc",

        # 状态
        "success": "#89d185",
        "warning": "#cca700",
        "error": "#f48771",
        "info": "#75beff",

        # Dock/面板
        "dock_title_bg": "#2d2d30",
        "dock_title_text": "#cccccc",
    }


class ThemeManager(QObject):
    """主题管理器

    单例模式，通过 theme_manager() 获取全局实例。
    支持自动检测系统主题变化（Windows）。
    """

    # 信号：主题已切换
    theme_changed = pyqtSignal(ThemeMode)

    _instance: "ThemeManager | None" = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # 避免重复初始化
        if hasattr(self, "_initialized"):
            return
        super().__init__()
        self._initialized = True

        self._settings = QSettings("WorkBuddy", "Theme")
        self._mode = self._load_mode()
        self._listeners: list[Callable[[ThemeMode, dict], None]] = []

    # ── 公共接口 ──

    @property
    def mode(self) -> ThemeMode:
        return self._mode

    @property
    def is_dark(self) -> bool:
        """当前是否为深色主题"""
        if self._mode == ThemeMode.SYSTEM:
            return self._detect_system_dark()
        return self._mode == ThemeMode.DARK

    @property
    def colors(self) -> dict[str, str]:
        """获取当前主题颜色字典"""
        return ThemeColors.DARK if self.is_dark else ThemeColors.LIGHT

    def set_mode(self, mode: ThemeMode) -> None:
        """切换主题模式并应用"""
        if self._mode == mode:
            return
        self._mode = mode
        self._save_mode(mode)
        self._apply_theme()
        self.theme_changed.emit(mode)

    def toggle(self) -> None:
        """在浅色/深色之间切换（跳过跟随系统）"""
        if self.is_dark:
            self.set_mode(ThemeMode.LIGHT)
        else:
            self.set_mode(ThemeMode.DARK)

    def add_listener(self, callback: Callable[[ThemeMode, dict], None]) -> None:
        """添加主题变化监听器"""
        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[ThemeMode, dict], None]) -> None:
        """移除主题变化监听器"""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def apply_to_widget(self, widget: QWidget) -> None:
        """手动对某个 widget 应用当前主题样式表"""
        if isinstance(widget, QWidget):
            widget.setStyleSheet(self._build_global_stylesheet())

    # ── 内部方法 ──

    def _load_mode(self) -> ThemeMode:
        """从 QSettings 加载主题模式"""
        val = self._settings.value("mode", "system")
        mapping = {
            "light": ThemeMode.LIGHT,
            "dark": ThemeMode.DARK,
        }
        return mapping.get(str(val).lower(), ThemeMode.SYSTEM)

    def _save_mode(self, mode: ThemeMode) -> None:
        """保存主题模式到 QSettings"""
        mapping = {
            ThemeMode.LIGHT: "light",
            ThemeMode.DARK: "dark",
            ThemeMode.SYSTEM: "system",
        }
        self._settings.setValue("mode", mapping[mode])

    def _detect_system_dark(self) -> bool:
        """检测 Windows 系统是否为深色主题"""
        try:
            import ctypes
            # Windows 10+ 使用 ShouldAppsUseDarkMode 或检查注册表
            # 简单方法：检查 QApplication 的 palette
            app = QApplication.instance()
            if app:
                palette = app.palette()
                bg = palette.color(QPalette.ColorRole.Window)
                # 如果背景色较暗，认为是深色主题
                return bg.lightness() < 128
        except Exception:
            pass
        return False

    def _apply_theme(self) -> None:
        """应用主题到整个应用程序"""
        app = QApplication.instance()
        if not app:
            return

        # 应用全局样式表
        app.setStyleSheet(self._build_global_stylesheet())

        # 通知所有监听器
        colors = self.colors
        for listener in self._listeners:
            try:
                listener(self._mode, colors)
            except Exception:
                pass

    def _build_global_stylesheet(self) -> str:
        """构建全局样式表"""
        c = self.colors
        return f"""
        /* ── 全局 ── */
        QMainWindow {{
            background-color: {c["bg_primary"]};
        }}
        QWidget {{
            background-color: {c["bg_primary"]};
            color: {c["text_primary"]};
        }}

        /* ── 树形控件 ── */
        QTreeWidget {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
            border: none;
            outline: none;
            font-size: 13px;
        }}
        QTreeWidget::item {{
            padding: 4px 8px;
            color: {c["text_primary"]};
        }}
        QTreeWidget::item:selected {{
            background-color: {c["nav_selected"]};
            color: #ffffff;
        }}
        QTreeWidget::item:hover {{
            background-color: {c["nav_hover"]};
            color: #ffffff;
        }}

        /* ── 列表控件 ── */
        QListWidget {{
            background-color: {c["nav_bg"]};
            color: {c["nav_text"]};
            border: none;
            padding: 8px;
        }}
        QListWidget::item {{
            padding: 12px;
            border-radius: 4px;
            margin: 2px 0;
        }}
        QListWidget::item:selected {{
            background-color: {c["nav_selected"]};
            color: white;
        }}
        QListWidget::item:hover {{
            background-color: {c["nav_hover"]};
        }}

        /* ── 文本编辑 ── */
        QTextEdit {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
            border: 1px solid {c["border"]};
            border-radius: 4px;
            padding: 8px;
            font-size: 13px;
        }}
        QTextEdit:focus {{
            border: 1px solid {c["input_focus"]};
        }}

        /* ── 表格 ── */
        QTableWidget {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
            border: 1px solid {c["border"]};
            font-size: 13px;
        }}
        QTableWidget::item {{
            padding: 6px;
        }}
        QTableWidget::item:selected {{
            background-color: {c["nav_selected"]};
            color: white;
        }}

        /* ── 按钮 ── */
        QPushButton {{
            padding: 6px 14px;
            border: 1px solid {c["border"]};
            border-radius: 4px;
            background-color: {c["btn_bg"]};
            color: {c["text_primary"]};
        }}
        QPushButton:hover {{
            background-color: {c["btn_hover"]};
        }}
        QPushButton:pressed {{
            background-color: {c["btn_pressed"]};
        }}
        QPushButton:default {{
            background-color: {c["btn_primary"]};
            color: white;
            border: none;
        }}
        QPushButton:default:hover {{
            background-color: {c["btn_primary_hover"]};
        }}

        /* ── 分组框 ── */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {c["border"]};
            border-radius: 4px;
            margin-top: 8px;
            padding-top: 16px;
            color: {c["text_primary"]};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
            color: {c["text_primary"]};
        }}

        /* ── 下拉框 ── */
        QComboBox {{
            padding: 4px 8px;
            border: 1px solid {c["border"]};
            border-radius: 4px;
            background-color: {c["input_bg"]};
            color: {c["text_primary"]};
        }}
        QComboBox:hover {{
            border: 1px solid {c["input_focus"]};
        }}
        QComboBox::drop-down {{
            border: none;
            width: 20px;
        }}
        QComboBox QAbstractItemView {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
            border: 1px solid {c["border"]};
            selection-background-color: {c["nav_selected"]};
        }}

        /* ── 输入框 ── */
        QLineEdit {{
            padding: 4px 8px;
            border: 1px solid {c["border"]};
            border-radius: 4px;
            background-color: {c["input_bg"]};
            color: {c["text_primary"]};
        }}
        QLineEdit:focus {{
            border: 1px solid {c["input_focus"]};
        }}

        /* ── 标签 ── */
        QLabel {{
            color: {c["text_primary"]};
        }}

        /* ── 菜单 ── */
        QMenu {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
            border: 1px solid {c["border"]};
            padding: 4px;
        }}
        QMenu::item {{
            padding: 6px 20px;
            border-radius: 3px;
        }}
        QMenu::item:selected {{
            background-color: {c["nav_selected"]};
            color: white;
        }}

        /* ── 工具栏 ── */
        QToolBar {{
            background-color: {c["bg_secondary"]};
            border: none;
            padding: 4px;
        }}
        QToolBar QPushButton {{
            padding: 4px 10px;
            background-color: transparent;
            border: none;
        }}
        QToolBar QPushButton:hover {{
            background-color: {c["btn_hover"]};
            border-radius: 4px;
        }}

        /* ── Dock 部件 ── */
        QDockWidget {{
            titlebar-close-icon: url(none);
            titlebar-normal-icon: url(none);
        }}
        QDockWidget::title {{
            background-color: {c["dock_title_bg"]};
            padding: 6px;
            color: {c["dock_title_text"]};
        }}
        QDockWidget::close-button,
        QDockWidget::float-button {{
            background-color: transparent;
            border-radius: 2px;
            padding: 2px;
        }}
        QDockWidget::close-button:hover,
        QDockWidget::float-button:hover {{
            background-color: {c["btn_hover"]};
        }}

        /* ── 滚动条 ── */
        QScrollBar:vertical {{
            background-color: {c["bg_tertiary"]};
            width: 12px;
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {c["border"]};
            border-radius: 6px;
            min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {c["text_muted"]};
        }}
        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background-color: {c["bg_tertiary"]};
            height: 12px;
            border-radius: 6px;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {c["border"]};
            border-radius: 6px;
            min-width: 20px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {c["text_muted"]};
        }}
        QScrollBar::add-line:horizontal,
        QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}

        /* ── Tab 页 ── */
        QTabBar::tab {{
            background-color: {c["bg_tertiary"]};
            color: {c["text_secondary"]};
            padding: 8px 16px;
            border-top-left-radius: 4px;
            border-top-right-radius: 4px;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background-color: {c["bg_secondary"]};
            color: {c["text_primary"]};
        }}
        QTabBar::tab:hover:!selected {{
            background-color: {c["btn_hover"]};
        }}
        QTabWidget::pane {{
            border: 1px solid {c["border"]};
            background-color: {c["bg_secondary"]};
        }}

        /* ── 对话框 ── */
        QDialog {{
            background-color: {c["bg_primary"]};
        }}

        /* ── 分割器 ── */
        QSplitter::handle {{
            background-color: {c["border"]};
        }}
        QSplitter::handle:horizontal {{
            width: 2px;
        }}
        QSplitter::handle:vertical {{
            height: 2px;
        }}
        """

    def _build_nav_stylesheet(self) -> str:
        """构建导航栏专用样式表（深色/浅色自适应）"""
        c = self.colors
        return f"""
        QListWidget {{
            background-color: {c["nav_bg"]};
            color: {c["nav_text"]};
            padding: 8px;
        }}
        QListWidget::item {{
            padding: 12px;
            border-radius: 4px;
            margin: 2px 0;
        }}
        QListWidget::item:selected {{
            background-color: {c["nav_selected"]};
            color: white;
        }}
        QListWidget::item:hover {{
            background-color: {c["nav_hover"]};
        }}
        """


# 便捷函数
def theme_manager() -> ThemeManager:
    """获取全局 ThemeManager 单例"""
    return ThemeManager()
