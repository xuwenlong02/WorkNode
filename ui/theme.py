"""主题引擎 — 全局可切换的亮色/暗色主题。

用「token 调色板 + 模板生成」替代散落在各控件里的硬编码 QSS。两套内置主题
（light/dark），`apply_theme(app, name)` 设 Fusion style + QPalette + 全局 QSS，
从此界面观感跟随应用内选择、不随系统。

设计约束：
- QSS 模板含大量花括号，拼 token 一律用占位符（@@TOKEN@@）+ .replace，
  不能用 f-string/str.format（会误解析花括号）。
- 主界面框架性 widget（主窗口/导航/页签/输入框/表格/菜单/工具栏/tooltip）
  由这里统一定制；功能性配色（AI 绿/会话紫/停止红/文件树 VS Code Dark/
  编辑器/终端暗色）保留在各控件里，属有意为之。
"""

from dataclasses import dataclass
from typing import Callable

from PyQt6.QtGui import QPalette, QColor


@dataclass(frozen=True)
class Theme:
    """一套主题的完整 token 调色板。词义对应界面框架控件，非功能色。"""

    name: str                      # "light" / "dark"
    # 主背景 / 面板 / 次级面板
    window_bg: str                 # QMainWindow 背景
    panel_bg: str                  # 面板/卡片背景
    input_bg: str                  # 输入框/表格底
    # 边框 / 文字
    border: str
    text: str
    text_muted: str
    section_title: str             # 面板/分组标题
    # 主色（accent）
    accent: str
    accent_hover: str
    accent_pressed: str
    # 左侧导航栏
    sidebar_bg: str
    sidebar_text: str
    sidebar_selected_bg: str
    sidebar_selected_text: str
    sidebar_hover_bg: str
    # 页签
    tab_bg: str
    tab_text: str
    tab_hover_bg: str
    tab_selected_bg: str
    tab_selected_text: str
    tab_pane_bg: str
    # 表格
    table_header_bg: str
    table_alt_row: str
    # 滚动条
    scrollbar_bg: str
    scrollbar_handle: str
    # 菜单 / 工具栏 / dock
    menu_bar_bg: str
    menu_bar_text: str
    menu_bg: str
    menu_text: str
    menu_selected_bg: str
    menu_selected_text: str
    toolbar_bg: str
    toolbar_text: str
    dock_title_bg: str
    # tooltip
    tooltip_bg: str
    tooltip_text: str
    # 输入框 placeholder
    placeholder: str
    # 「开始工作」顶部 banner 卡片（#startBanner）
    banner_bg: str
    banner_border: str


# —— 调色板 ——
LIGHT = Theme(
    name="light",
    window_bg="#f5f6fa",
    panel_bg="#ffffff",
    input_bg="#ffffff",
    border="#bdc3c7",
    text="#2c3e50",
    text_muted="#7f8c8d",
    section_title="#2c3e50",
    accent="#3498db",
    accent_hover="#2980b9",
    accent_pressed="#1f6fa8",
    sidebar_bg="#2c3e50",
    sidebar_text="#ecf0f1",
    sidebar_selected_bg="#3498db",
    sidebar_selected_text="#ffffff",
    sidebar_hover_bg="#34495e",
    tab_bg="#eef1f6",
    tab_text="#5b6673",
    tab_hover_bg="#e2e8f0",
    tab_selected_bg="#ffffff",
    tab_selected_text="#1f2937",
    tab_pane_bg="#ffffff",
    table_header_bg="#f2f3f5",
    table_alt_row="#f8f9fa",
    scrollbar_bg="#f0f1f3",
    scrollbar_handle="#c4ccd4",
    menu_bar_bg="#f5f6fa",
    menu_bar_text="#2c3e50",
    menu_bg="#ffffff",
    menu_text="#2c3e50",
    menu_selected_bg="#e8f1fb",
    menu_selected_text="#1f6fa8",
    toolbar_bg="#f5f6fa",
    toolbar_text="#2c3e50",
    dock_title_bg="#eef1f6",
    tooltip_bg="#2c3e50",
    tooltip_text="#ecf0f1",
    placeholder="#95a5a6",
    banner_bg="#ecf4fd",
    banner_border="#bfdbfe",
)

DARK = Theme(
    name="dark",
    window_bg="#1a1b26",
    panel_bg="#24283b",
    input_bg="#1f2335",
    border="#3b3f4c",
    text="#c8ccd4",
    text_muted="#7a8194",
    section_title="#c8ccd4",
    accent="#4f8de8",
    accent_hover="#6aa0ec",
    accent_pressed="#3a6fbe",
    sidebar_bg="#16161e",
    sidebar_text="#a9b1d6",
    sidebar_selected_bg="#4f8de8",
    sidebar_selected_text="#ffffff",
    sidebar_hover_bg="#1f2335",
    tab_bg="#1f2335",
    tab_text="#7a8194",
    tab_hover_bg="#2a2f3d",
    tab_selected_bg="#24283b",
    tab_selected_text="#c8ccd4",
    tab_pane_bg="#24283b",
    table_header_bg="#2a2f3d",
    table_alt_row="#1f2335",
    scrollbar_bg="#1f2335",
    scrollbar_handle="#3b3f4c",
    menu_bar_bg="#16161e",
    menu_bar_text="#a9b1d6",
    menu_bg="#24283b",
    menu_text="#c8ccd4",
    menu_selected_bg="#2a2f3d",
    menu_selected_text="#ffffff",
    toolbar_bg="#1a1b26",
    toolbar_text="#a9b1d6",
    dock_title_bg="#1f2335",
    tooltip_bg="#24283b",
    tooltip_text="#c8ccd4",
    placeholder="#5c6370",
    banner_bg="#2a2f3d",
    banner_border="#3b4a63",
)


THEMES: dict[str, Theme] = {"light": LIGHT, "dark": DARK}
DEFAULT_THEME = "light"


def _ff(s: str) -> str:
    """把带 # 的颜色转成 \"r, g, b\" 给 QSS 的 rgba() 用（占位，未用到则忽略）。"""
    c = QColor(s)
    return f"{c.red()}, {c.green()}, {c.blue()}"


def build_qss(t: Theme, css_extra: str = "") -> str:
    """由 token 生成全局 QSS。

    css_extra：可选追加片段（如功能色专属规则），不常用。
    注意：QSS 里的 `{}` 不能被 str.format/f-string 解析，全部用 @@TOKEN@@ 占位。
    """
    qss = """\
QMainWindow { background-color: @@WINDOW_BG@@; }
QWidget { color: @@TEXT@@; }

/* ---- 按钮（默认/主/次级） ---- */
QPushButton {
    padding: 6px 14px;
    border: 1px solid @@BORDER@@;
    border-radius: 4px;
    background-color: @@PANEL_BG@@;
    color: @@TEXT@@;
}
QPushButton:hover { background-color: @@TAB_HOVER_BG@@; }
QPushButton:pressed { background-color: @@TAB_BG@@; }
QPushButton#primaryBtn, QPushButton#primary {
    background-color: @@ACCENT@@; color: #ffffff; border: none; border-radius: 4px;
    padding: 8px 18px; font-weight: bold;
}
QPushButton#primaryBtn:hover, QPushButton#primary:hover { background-color: @@ACCENT_HOVER@@; }
QPushButton#primaryBtn:pressed, QPushButton#primary:pressed { background-color: @@ACCENT_PRESSED@@; }
QPushButton#dangerBtn {
    background-color: #c0392b; color: #ffffff; border: none; border-radius: 4px; padding: 8px 18px;
}

/* ---- 输入控件 ---- */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit {
    background-color: @@INPUT_BG@@;
    color: @@TEXT@@;
    border: 1px solid @@BORDER@@;
    border-radius: 4px;
    padding: 4px 8px;
    selection-background-color: @@ACCENT@@;
    selection-color: #ffffff;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus { border: 1px solid @@ACCENT@@; }
QComboBox {
    background-color: @@INPUT_BG@@; color: @@TEXT@@; border: 1px solid @@BORDER@@;
    border-radius: 4px; padding: 4px 8px;
}
QComboBox:hover { border: 1px solid @@ACCENT@@; }
QComboBox QAbstractItemView {
    background-color: @@MENU_BG@@; color: @@MENU_TEXT@@;
    border: 1px solid @@BORDER@@; selection-background-color: @@MENU_SELECTED_BG@@;
    selection-color: @@MENU_SELECTED_TEXT@@; outline: 0;
}

/* ---- 列表 / 树 / 表格 ---- */
QListWidget, QTreeWidget, QTreeView {
    background-color: @@INPUT_BG@@; color: @@TEXT@@;
    border: 1px solid @@BORDER@@; border-radius: 4px;
}
QListWidget::item, QTreeWidget::item {
    padding: 6px 8px; border-radius: 4px; color: @@TEXT@@;
}
QListWidget::item:hover, QTreeWidget::item:hover { background-color: @@TAB_HOVER_BG@@; }
QListWidget::item:selected, QTreeWidget::item:selected,
QTableView::item:selected {
    background-color: @@ACCENT@@; color: #ffffff;
}
QTableWidget, QTableView {
    background-color: @@INPUT_BG@@; color: @@TEXT@@;
    border: 1px solid @@BORDER@@; gridline-color: @@BORDER@@;
    alternate-background-color: @@TABLE_ALT_ROW@@;
}
QHeaderView::section {
    background-color: @@TABLE_HEADER_BG@@; color: @@TEXT@@;
    border: none; border-right: 1px solid @@BORDER@@; border-bottom: 1px solid @@BORDER@@;
    padding: 6px 8px; font-weight: bold;
}

/* ---- 项目选择页（#pickerTitle / #mutedText / #projectList） ---- */
QLabel#pickerTitle {
    font-size: 18px; font-weight: bold; color: @@SECTION_TITLE@@; padding: 4px 0;
}
QLabel#mutedText { color: @@TEXT_MUTED@@; font-size: 12px; }
QListWidget#projectList {
    border: 1px solid @@BORDER@@; border-radius: 8px; background-color: @@INPUT_BG@@;
}
QListWidget#projectList::item {
    padding: 14px 16px; border-radius: 6px; margin: 4px 6px; color: @@TEXT@@;
}
QListWidget#projectList::item:hover { background-color: @@TAB_HOVER_BG@@; }
QListWidget#projectList::item:selected {
    background-color: @@ACCENT@@; color: #ffffff; font-weight: bold;
}

/* ---- 开始工作顶部 banner（#startBanner / #startBannerTitle） ---- */
QWidget#startBanner {
    background-color: @@BANNER_BG@@; border: 1px solid @@BANNER_BORDER@@;
    border-radius: 8px; border-left: 4px solid @@ACCENT@@;
}
QLabel#startBannerTitle {
    font-size: 15px; font-weight: bold; color: @@ACCENT@@; border: none;
}

/* ---- 页签（含左侧导航 #leftNav / 项目页签 #projectTabs） ---- */
QTabWidget::pane {
    border: 1px solid @@BORDER@@; border-radius: 8px; background-color: @@TAB_PANE_BG@@; top: -1px;
}
QTabBar::tab {
    background: @@TAB_BG@@; color: @@TAB_TEXT@@; padding: 8px 18px; margin-right: 4px;
    border-top-left-radius: 8px; border-top-right-radius: 8px; border: 1px solid transparent;
    font-size: 13px; font-weight: bold;
}
QTabBar::tab:hover:!selected { background: @@TAB_HOVER_BG@@; color: @@TAB_SELECTED_TEXT@@; }
QTabBar::tab:selected { background: @@TAB_SELECTED_BG@@; color: @@TAB_SELECTED_TEXT@@; border-top: 2px solid @@ACCENT@@; }
QTabBar::close-button { subcontrol-position: right; margin: 3px 2px 0 4px; }

/* 左侧导航（跟随主题亮暗） */
QListWidget#leftNav {
    background-color: @@SIDEBAR_BG@@; color: @@SIDEBAR_TEXT@@;
    border: none; border-radius: 0; padding: 8px;
}
QListWidget#leftNav::item {
    padding: 12px; border-radius: 4px; margin: 2px 0; color: @@SIDEBAR_TEXT@@;
}
QListWidget#leftNav::item:hover { background-color: @@SIDEBAR_HOVER_BG@@; color: @@SIDEBAR_TEXT@@; }
QListWidget#leftNav::item:selected { background-color: @@SIDEBAR_SELECTED_BG@@; color: @@SIDEBAR_SELECTED_TEXT@@; }

/* 每项目 AI 配置对话框的左侧导航。行高由 setSizeHint(0,38) 决定（见 ai_config_dialog.py），
   上下行距由 setSpacing(6) 决定；QSS 这里只负责颜色与少量内边距/圆角，**不设垂直 margin**，
   否则会把每个 item 的着色框挤小。 */
QListWidget#aiConfigNav {
    background-color: @@INPUT_BG@@; color: @@TEXT@@;
    border: 1px solid @@BORDER@@; border-radius: 4px;
}
QListWidget#aiConfigNav::item {
    padding: 4px 10px; margin: 0 3px; border-radius: 4px; color: @@TEXT@@;
}
QListWidget#aiConfigNav::item:hover { background-color: @@TAB_HOVER_BG@@; }
QListWidget#aiConfigNav::item:selected { background-color: @@ACCENT@@; color: #ffffff; }

/* ---- 分组框 ---- */
QGroupBox {
    font-weight: bold; border: 1px solid @@BORDER@@; border-radius: 4px;
    margin-top: 8px; padding-top: 16px; color: @@SECTION_TITLE@@;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }

/* ---- Dock / 分割器 ---- */
QDockWidget { color: @@TEXT@@; }
QDockWidget::title {
    background-color: @@DOCK_TITLE_BG@@; text-align: left; padding: 4px 8px; color: @@TEXT@@;
}
QSplitter::handle { background-color: @@BORDER@@; }
QSplitter::handle:hover { background-color: @@ACCENT@@; }

/* ---- 滚动条 ---- */
QScrollBar:vertical {
    background: @@SCROLLBAR_BG@@; width: 12px; border: none; border-radius: 6px;
}
QScrollBar::handle:vertical {
    background: @@SCROLLBAR_HANDLE@@; min-height: 24px; border-radius: 6px;
}
QScrollBar::handle:vertical:hover { background: @@ACCENT@@; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; background: none; }
QScrollBar:horizontal {
    background: @@SCROLLBAR_BG@@; height: 12px; border: none; border-radius: 6px;
}
QScrollBar::handle:horizontal {
    background: @@SCROLLBAR_HANDLE@@; min-width: 24px; border-radius: 6px;
}
QScrollBar::handle:horizontal:hover { background: @@ACCENT@@; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; background: none; }

/* ---- 菜单 ---- */
QMenuBar { background-color: @@MENU_BAR_BG@@; color: @@MENU_BAR_TEXT@@; }
QMenuBar::item { background-color: transparent; color: @@MENU_BAR_TEXT@@; padding: 6px 12px; }
QMenuBar::item:selected { background: @@MENU_SELECTED_BG@@; color: @@MENU_SELECTED_TEXT@@; }
QMenu {
    background-color: @@MENU_BG@@; color: @@MENU_TEXT@@;
    border: 1px solid @@BORDER@@; padding: 4px;
}
QMenu::item { background-color: transparent; color: @@MENU_TEXT@@; padding: 6px 24px; border-radius: 4px; }
QMenu::item:selected { background-color: @@MENU_SELECTED_BG@@; color: @@MENU_SELECTED_TEXT@@; }
QMenu::separator { height: 1px; background: @@BORDER@@; margin: 4px 8px; }

/* ---- 工具栏 ---- */
QToolBar {
    background-color: @@TOOLBAR_BG@@; color: @@TOOLBAR_TEXT@@;
    border: none; border-bottom: 1px solid @@BORDER@@; padding: 2px 6px;
}
QToolButton {
    background: transparent; color: @@TOOLBAR_TEXT@@; padding: 6px 10px; border-radius: 4px;
}
QToolButton:hover { background: @@MENU_SELECTED_BG@@; }
QToolButton:pressed { background: @@TAB_BG@@; }

/* ---- Tooltip ---- */
QToolTip {
    background-color: @@TOOLTIP_BG@@; color: @@TOOLTIP_TEXT@@;
    border: 1px solid @@BORDER@@; padding: 4px 8px; border-radius: 4px;
}

/* ---- 状态栏 ---- */
QStatusBar { background-color: @@MENU_BAR_BG@@; color: @@TEXT_MUTED@@; }
"""
    # 有序替换：占位符 → 主题值
    mapping = {
        "@@WINDOW_BG@@": t.window_bg,
        "@@PANEL_BG@@": t.panel_bg,
        "@@INPUT_BG@@": t.input_bg,
        "@@BORDER@@": t.border,
        "@@TEXT@@": t.text,
        "@@TEXT_MUTED@@": t.text_muted,
        "@@SECTION_TITLE@@": t.section_title,
        "@@ACCENT@@": t.accent,
        "@@ACCENT_HOVER@@": t.accent_hover,
        "@@ACCENT_PRESSED@@": t.accent_pressed,
        "@@SIDEBAR_BG@@": t.sidebar_bg,
        "@@SIDEBAR_TEXT@@": t.sidebar_text,
        "@@SIDEBAR_SELECTED_BG@@": t.sidebar_selected_bg,
        "@@SIDEBAR_SELECTED_TEXT@@": t.sidebar_selected_text,
        "@@SIDEBAR_HOVER_BG@@": t.sidebar_hover_bg,
        "@@TAB_BG@@": t.tab_bg,
        "@@TAB_TEXT@@": t.tab_text,
        "@@TAB_HOVER_BG@@": t.tab_hover_bg,
        "@@TAB_SELECTED_BG@@": t.tab_selected_bg,
        "@@TAB_SELECTED_TEXT@@": t.tab_selected_text,
        "@@TAB_PANE_BG@@": t.tab_pane_bg,
        "@@TABLE_HEADER_BG@@": t.table_header_bg,
        "@@TABLE_ALT_ROW@@": t.table_alt_row,
        "@@SCROLLBAR_BG@@": t.scrollbar_bg,
        "@@SCROLLBAR_HANDLE@@": t.scrollbar_handle,
        "@@MENU_BAR_BG@@": t.menu_bar_bg,
        "@@MENU_BAR_TEXT@@": t.menu_bar_text,
        "@@MENU_BG@@": t.menu_bg,
        "@@MENU_TEXT@@": t.menu_text,
        "@@MENU_SELECTED_BG@@": t.menu_selected_bg,
        "@@MENU_SELECTED_TEXT@@": t.menu_selected_text,
        "@@TOOLBAR_BG@@": t.toolbar_bg,
        "@@TOOLBAR_TEXT@@": t.toolbar_text,
        "@@DOCK_TITLE_BG@@": t.dock_title_bg,
        "@@TOOLTIP_BG@@": t.tooltip_bg,
        "@@TOOLTIP_TEXT@@": t.tooltip_text,
        "@@PLACEHOLDER@@": t.placeholder,
        "@@BANNER_BG@@": t.banner_bg,
        "@@BANNER_BORDER@@": t.banner_border,
    }
    for k, v in mapping.items():
        qss = qss.replace(k, v)
    if css_extra:
        qss += "\n" + css_extra
    return qss


def theme_palette(t: Theme) -> QPalette:
    """用主题色构造 QPalette，让不写 QSS 的原生控件也跟随主题。

    QPalette.ColorRole 同步 Window/Base/Text/PlaceholderText/Highlight/
    Button/ButtonText/Link 等关键角色。
    """
    p = QPalette()
    def _c(s: str) -> QColor:
        return QColor(s)
    p.setColor(QPalette.ColorRole.Window, _c(t.window_bg))
    p.setColor(QPalette.ColorRole.WindowText, _c(t.text))
    p.setColor(QPalette.ColorRole.Base, _c(t.input_bg))
    p.setColor(QPalette.ColorRole.AlternateBase, _c(t.panel_bg))
    p.setColor(QPalette.ColorRole.ToolTipBase, _c(t.tooltip_bg))
    p.setColor(QPalette.ColorRole.ToolTipText, _c(t.tooltip_text))
    p.setColor(QPalette.ColorRole.Text, _c(t.text))
    p.setColor(QPalette.ColorRole.PlaceholderText, _c(t.placeholder))
    p.setColor(QPalette.ColorRole.Button, _c(t.panel_bg))
    p.setColor(QPalette.ColorRole.ButtonText, _c(t.text))
    p.setColor(QPalette.ColorRole.Highlight, _c(t.accent))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    p.setColor(QPalette.ColorRole.Link, _c(t.accent))
    p.setColor(QPalette.ColorRole.LinkVisited, _c(t.accent_hover))
    return p


def apply_theme(app, name: str, persist: bool = False) -> Theme:
    """把指定主题应用到 QApplication。

    - 设 Fusion style（只设一次；QT 自定义 QSS 才完全受控、不泄系统原生渲染）
    - 设 app palette（原生控件跟随）
    - 设全局 QSS（框架控件跟随）
    - persist=True 时写入 settings.json 的 theme 字段

    Returns: 应用后的 Theme。
    """
    if name not in THEMES:
        name = DEFAULT_THEME
    t = THEMES[name]
    # 只设一次 style：Fusion 让 QSS 生效且不随系统
    if getattr(app, "_wb_theme_style_set", False) is not True:
        try:
            app.setStyle("Fusion")
            app._wb_theme_style_set = True
        except Exception:
            pass
    try:
        app.setPalette(theme_palette(t))
    except Exception:
        pass
    app.setStyleSheet(build_qss(t))
    if persist:
        _persist_theme(name)
    _notify(t)
    return t


def _persist_theme(name: str) -> None:
    """把当前主题名写入 settings.json（不改内存里已 load 的设置对象）。"""
    from config.settings import load_settings, save_settings
    settings = load_settings()
    settings.theme = name
    save_settings(settings)


def current_theme_name(app) -> str:
    """读取当前生效的主题名（settings.json 优先，缺省回退 light）。"""
    try:
        from config.settings import load_settings
        name = load_settings().theme
        return name if name in THEMES else DEFAULT_THEME
    except Exception:
        return DEFAULT_THEME


# —— 主题切换信号（供 UI 订阅，必要时） ——
_apply_theme_callbacks: list[Callable[[Theme], None]] = []


def on_theme_apply(cb: Callable[[Theme], None]) -> None:
    """注册主题切换回调（便于 Web 形式组件据此刷新，目前预留）。"""
    _apply_theme_callbacks.append(cb)


def _notify(t: Theme) -> None:
    for cb in list(_apply_theme_callbacks):
        try:
            cb(t)
        except Exception:
            pass
