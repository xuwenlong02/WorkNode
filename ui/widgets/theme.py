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
import zlib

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
    # 「首页」项目卡片：柔和边框（比 BORDER 轻，白卡浮在页面底色上）
    card_border: str
    # 「首页」状态徽章（#projectCardBadge）五对功能色：ok 绿 / warn 琥珀 /
    # err 红 / info 靛 / idle 灰（软底 + 同系深字，亮暗各自配对比度）
    badge_ok_bg: str
    badge_ok_text: str
    badge_warn_bg: str
    badge_warn_text: str
    badge_err_bg: str
    badge_err_text: str
    badge_info_bg: str
    badge_info_text: str
    badge_idle_bg: str
    badge_idle_text: str


# —— 调色板 ——
LIGHT = Theme(
    name="light",
    window_bg="#f5f6fa",
    panel_bg="#ffffff",
    input_bg="#ffffff",
    border="#d4d9e0",
    text="#2c3e50",
    text_muted="#7f8c8d",
    section_title="#2c3e50",
    accent="#0e6e8c",
    accent_hover="#0a5a74",
    accent_pressed="#07465c",
    sidebar_bg="#2c3e50",
    sidebar_text="#ecf0f1",
    sidebar_selected_bg="#0e6e8c",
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
    menu_selected_bg="#d8ecf3",
    menu_selected_text="#0a5a74",
    toolbar_bg="#f5f6fa",
    toolbar_text="#2c3e50",
    dock_title_bg="#eef1f6",
    tooltip_bg="#2c3e50",
    tooltip_text="#ecf0f1",
    placeholder="#95a5a6",
    banner_bg="#e2f2f7",
    banner_border="#b5dbe7",
    card_border="#e5e7eb",
    badge_ok_bg="#dcfce7",
    badge_ok_text="#15803d",
    badge_warn_bg="#fef3c7",
    badge_warn_text="#b45309",
    badge_err_bg="#fee2e2",
    badge_err_text="#b91c1c",
    badge_info_bg="#d9f0f6",
    badge_info_text="#0a5a74",
    badge_idle_bg="#f3f4f6",
    badge_idle_text="#6b7280",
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
    accent="#3bb0c4",
    accent_hover="#5ec7d7",
    accent_pressed="#2b93a6",
    sidebar_bg="#16161e",
    sidebar_text="#a9b1d6",
    sidebar_selected_bg="#2b93a6",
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
    banner_border="#2c4c58",
    card_border="#333748",
    badge_ok_bg="#1c3326",
    badge_ok_text="#4ade80",
    badge_warn_bg="#3a2d12",
    badge_warn_text="#fbbf24",
    badge_err_bg="#3a1d1d",
    badge_err_text="#f87171",
    badge_info_bg="#123540",
    badge_info_text="#6fd0dd",
    badge_idle_bg="#262b38",
    badge_idle_text="#9ca3af",
)


THEMES: dict[str, Theme] = {"light": LIGHT, "dark": DARK}
DEFAULT_THEME = "light"


# —— 「首页」项目图标渐变（功能性配色：每项目一个稳定渐变，白字可读、
#    亮暗主题通用；由 project_icon_stylesheet 按项目名稳定散列取色） ——
PROJECT_ICON_COLORS: tuple[tuple[str, str], ...] = (
    ("#6366f1", "#4338ca"),  # 靛
    ("#14b8a6", "#0f766e"),  # 青
    ("#8b5cf6", "#6d28d9"),  # 紫
    ("#f59e0b", "#b45309"),  # 橙
    ("#22c55e", "#15803d"),  # 绿
    ("#f43f5e", "#be123c"),  # 玫红
    ("#06b6d4", "#0e7490"),  # 天蓝
    ("#64748b", "#334155"),  # 石板灰
)


def project_icon_stylesheet(name: str) -> str:
    """项目名 → 首字母徽标的渐变背景样式（crc32 稳定散列，同名恒定）。

    只设 ``background-color``（qlineargradient 对角渐变）；字体/圆角/字色仍由
    QSS 的 ``QLabel#projectCardIcon`` 提供（QSS 侧不设 background-color，让
    这份内联样式干净胜出、无优先级歧义）。值内无花括号，f-string 安全。
    """
    top, bottom = PROJECT_ICON_COLORS[
        zlib.crc32(str(name or "").encode("utf-8")) % len(PROJECT_ICON_COLORS)
    ]
    return (
        f"background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
        f" stop:0 {top}, stop:1 {bottom});"
    )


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
    border-radius: 6px;
    background-color: @@PANEL_BG@@;
    color: @@TEXT@@;
}
QPushButton:hover { background-color: @@TAB_HOVER_BG@@; }
QPushButton:pressed { background-color: @@TAB_BG@@; }
QPushButton[widgetRole="primary"], QPushButton#primaryBtn, QPushButton#primary {
    background-color: @@ACCENT@@; color: #ffffff; border: none; border-radius: 4px;
    padding: 8px 18px; font-weight: bold;
}
QPushButton[widgetRole="primary"]:hover, QPushButton#primaryBtn:hover, QPushButton#primary:hover { background-color: @@ACCENT_HOVER@@; }
QPushButton[widgetRole="primary"]:pressed, QPushButton#primaryBtn:pressed, QPushButton#primary:pressed { background-color: @@ACCENT_PRESSED@@; }
QToolButton#mirrorInputAction, QToolButton#mirrorInputConfirm {
    border: none; border-radius: 6px;
    padding: 0px; font-size: 11px; font-weight: 600;
}
QToolButton#mirrorInputAction { background-color: @@TAB_BG@@; color: @@TEXT@@; font-weight: 500; }
QToolButton#mirrorInputAction:hover { background-color: @@MENU_SELECTED_BG@@; color: @@ACCENT@@; }
QToolButton#mirrorInputAction:pressed { background-color: @@TAB_HOVER_BG@@; color: @@ACCENT@@; }
QToolButton#mirrorInputConfirm {
    background-color: @@ACCENT@@; color: #ffffff;
}
QToolButton#mirrorInputConfirm:hover { background-color: @@ACCENT_HOVER@@; }
QToolButton#mirrorInputConfirm:pressed { background-color: @@ACCENT_PRESSED@@; }
QToolButton#mirrorInputAction:disabled, QToolButton#mirrorInputConfirm:disabled {
    background-color: @@TAB_BG@@; color: @@TEXT_MUTED@@;
    border: 1px solid @@BORDER@@;
}
QPushButton#dangerBtn {
    background-color: #c0392b; color: #ffffff; border: none; border-radius: 4px; padding: 8px 18px;
}
/* 输出抽屉按钮（开始工作页底部常驻的 ⬆/⬇ 双向开关小圆钮，
   见 MainWindow._create_drawer_strip / Key Design #21） */
QPushButton#outputDrawerHandle {
    background-color: @@CARD_BORDER@@;
    border: none;
    border-radius: 3px;
    padding: 0px;
    color: @@TEXT@@;
}
QPushButton#outputDrawerHandle:hover { background-color: @@ACCENT@@; }
QPushButton#outputDrawerHandle:pressed { background-color: @@TAB_BG@@; }
QWidget#outputDrawerStrip { background-color: transparent; border: none; }

/* ---- 项目预定义工作流：紧凑目录、画布预览、源码 ---- */
QLabel#workflowPageTitle { font-size: 17px; font-weight: 600; }
QLabel#workflowCount {
    background-color: @@TAB_BG@@; color: @@TEXT_MUTED@@;
    border-radius: 6px; padding: 3px 8px; font-size: 11px;
}
QToolButton#workflowMode, QToolButton#deviceHoverMode {
    background-color: transparent; color: @@TEXT_MUTED@@;
    border: none; border-radius: 6px; padding: 6px 10px;
}
QToolButton#workflowMode:hover, QToolButton#deviceHoverMode:hover { background-color: @@TAB_HOVER_BG@@; }
QToolButton#workflowMode:checked, QToolButton#deviceHoverMode:checked { background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@; font-weight: 600; }
QFrame#workflowSidebar, QFrame#workflowPreviewCard, QFrame#workflowEmpty {
    background-color: @@PANEL_BG@@; border: 1px solid @@BORDER@@; border-radius: 8px;
}
QSplitter#workflowSplitter::handle { background-color: transparent; }
QSplitter#workflowSplitter::handle:hover { background-color: @@TAB_HOVER_BG@@; border-radius: 3px; }
QListWidget#workflowList {
    background-color: transparent; border: none; outline: none;
}
QWidget#workflowSelectionHeader { border-bottom: 1px solid @@BORDER@@; }
QWidget#workflowSelectionFooter { border-top: 1px solid @@BORDER@@; }
QLabel#workflowSelectedTitle { font-size: 14px; font-weight: 600; border: none; }
QLabel#workflowEmptyTitle { font-size: 17px; font-weight: 600; padding: 10px 0 2px; }
QLabel#workflowPlaceholder { color: @@TEXT_MUTED@@; }
QLabel#workflowNotice { color: @@TEXT_MUTED@@; font-size: 11px; }
QLabel#workflowNotice[error="true"] { color: @@BADGE_ERR_TEXT@@; }
QToolButton#workflowMore {
    background-color: transparent; color: @@TEXT_MUTED@@;
    border: none; border-radius: 6px; padding: 3px 8px; font-size: 19px; font-weight: 600;
}
QToolButton#workflowMore::menu-indicator { image: none; }
QToolButton#workflowMore:hover { background-color: @@TAB_HOVER_BG@@; }
QPlainTextEdit#workflowSource { padding: 12px; border-radius: 8px; font-family: Consolas, 'Microsoft YaHei', monospace; }
/* ---- 功能页顶栏与设备选择 ---- */
QFrame#featureHeader {
    background-color: @@PANEL_BG@@;
    border: 1px solid @@CARD_BORDER@@;
    border-radius: 8px;
}
QFrame#featureHeader QLabel, QWidget#deviceSelector {
    background-color: transparent; border: none;
}
QFrame#featureHeader QLabel#pageTitle {
    color: @@TEXT@@; font-size: 18px; font-weight: 600;
}
QPushButton#featureBack {
    background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@;
    border: none; border-radius: 6px; padding: 0px 12px;
}
QPushButton#featureBack:hover { background-color: @@MENU_SELECTED_BG@@; }
QPushButton#featureBack:pressed { background-color: @@TAB_HOVER_BG@@; }
QLabel#deviceSelectorLabel { color: @@TEXT_MUTED@@; background-color: transparent; }
QComboBox#devicePicker {
    background-color: @@INPUT_BG@@; color: @@TEXT@@;
    border: 1px solid @@CARD_BORDER@@; border-radius: 6px; padding: 0px 12px;
}
QComboBox#devicePicker:hover, QComboBox#devicePicker:focus { border-color: @@ACCENT@@; }
QComboBox#devicePicker:disabled { color: @@TEXT_MUTED@@; background-color: @@TAB_BG@@; }
QComboBox#devicePicker::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right;
    width: 28px; border: none; background: transparent;
}
QComboBox#devicePicker::down-arrow { image: none; width: 0px; height: 0px; }
QPushButton#deviceRefresh {
    background-color: @@PANEL_BG@@; border: 1px solid @@CARD_BORDER@@;
    border-radius: 6px; padding: 0px;
}
QPushButton#deviceRefresh:hover { background-color: @@BADGE_INFO_BG@@; border-color: @@ACCENT@@; }
QPushButton#deviceRefresh:pressed { background-color: @@TAB_HOVER_BG@@; }
QProgressBar#deviceUploadProgress {
    border: 1px solid @@CARD_BORDER@@; border-radius: 6px;
    background-color: @@TAB_BG@@; color: @@TEXT@@;
    min-height: 16px; text-align: center;
}
QProgressBar#deviceUploadProgress::chunk { background-color: @@ACCENT@@; border-radius: 4px; }
QPlainTextEdit#deviceConnectionStatus { padding: 10px; border-radius: 6px; background-color: @@TAB_BG@@; }
QPlainTextEdit#deviceConnectionStatus[state="busy"] { background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@; }
QPlainTextEdit#deviceConnectionStatus[state="success"] { background-color: @@BADGE_OK_BG@@; color: @@BADGE_OK_TEXT@@; }
QPlainTextEdit#deviceConnectionStatus[state="warning"] { background-color: @@BADGE_WARN_BG@@; color: @@BADGE_WARN_TEXT@@; }
QPlainTextEdit#deviceConnectionStatus[state="error"] { background-color: @@BADGE_ERR_BG@@; color: @@BADGE_ERR_TEXT@@; }

/* ---- 输入控件 ---- */
QLineEdit, QTextEdit, QTextBrowser, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit {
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
    border: 1px solid @@BORDER@@; selection-background-color: @@BADGE_INFO_BG@@;
    selection-color: @@BADGE_INFO_TEXT@@; outline: 0;
}

/* ---- 插件设计：安静的插件库、需求输入与开发区 ---- */
QWidget#pluginDesigner { background-color: @@WINDOW_BG@@; }
QLabel#pluginDesignerTitle { font-size: 18px; font-weight: bold; }
QLabel#pluginDraftTitle, QLabel#pluginSectionTitle { font-size: 14px; font-weight: bold; }
QWidget#pluginDesigner QLabel[designerRole="muted"], QLabel#pluginDesignerStatus {
    color: @@DESIGNER_MUTED@@; font-size: 12px;
}
QWidget#pluginDesigner QPushButton[widgetRole="primary"] { color: @@DESIGNER_PRIMARY_TEXT@@; }
QWidget#pluginDesigner QPushButton:disabled { background-color: @@TAB_BG@@; color: @@DESIGNER_MUTED@@; }
QWidget#pluginDesigner QToolButton:checked { background-color: @@MENU_SELECTED_BG@@; color: @@MENU_SELECTED_TEXT@@; }
QComboBox[widgetRole="choice"] { min-height: 22px; padding-right: 30px; }
QComboBox[widgetRole="choice"]:focus { border-color: @@ACCENT@@; }
QComboBox[widgetRole="choice"]::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right;
    width: 26px; border: none; background: transparent;
}
QComboBox[widgetRole="choice"]::down-arrow { image: none; }
QWidget#pluginDesigner QLineEdit { min-height: 22px; }
QWidget#pluginDesigner QSplitter::handle { background: transparent; }
QWidget#pluginDesigner QSplitter::handle:hover { background-color: @@TAB_HOVER_BG@@; }
QTabWidget#pluginEditorTabs::pane { border: 1px solid @@CARD_BORDER@@; border-radius: 6px; }
QPlainTextEdit#pluginSourceEditor, QPlainTextEdit#pluginBundleEditor {
    font-family: Consolas, 'Microsoft YaHei', monospace; font-size: 13px;
}
QPushButton#pluginStopButton {
    color: @@BADGE_ERR_TEXT@@; background-color: @@BADGE_ERR_BG@@; border-color: @@BADGE_ERR_BG@@;
}
QPushButton#pluginStopButton:hover { border-color: @@BADGE_ERR_TEXT@@; }

/* ---- 列表 / 树 / 表格 ---- */
QListView, QTreeView {
    background-color: @@INPUT_BG@@; color: @@TEXT@@;
    border: 1px solid @@BORDER@@; border-radius: 6px;
}
QListView {
    selection-background-color: @@BADGE_INFO_BG@@;
    selection-color: @@BADGE_INFO_TEXT@@;
}
QListView[widgetRole="borderless"], QTreeView[widgetRole="borderless"] { border: none; }
/* Default list density; custom delegates keep their own geometry, not their own colors. */
QListView::item {
    padding: 8px 10px; margin: 2px 4px; border-radius: 6px; color: @@TEXT@@;
}
QListView[describedRows="true"]::item { padding: 0; }
QTreeView::item { padding: 7px 10px; margin: 1px 2px; border-radius: 4px; color: @@TEXT@@; }
QListView::item:hover:!selected, QTreeView::item:hover:!selected { background-color: @@TAB_HOVER_BG@@; }
QListView::item:selected { background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@; }
QListView::item:disabled { color: @@TEXT_MUTED@@; }
/* A focused list can mark its perimeter instead of drawing a box inside the selected row. */
QListView[listFocus="perimeter"] { outline: none; }
QListView[widgetRole="lineItems"] { border-color: transparent; }
QListView[listFocus="perimeter"]:focus { border-color: @@ACCENT@@; }
QListView[widgetRole="lineItems"]::item { margin: 0; }
QTreeView::item:selected { background-color: @@MENU_SELECTED_BG@@; color: @@MENU_SELECTED_TEXT@@; }
/* Hierarchies have an indentation gutter painted by Qt in Highlight.
   No item margin or rounding there: the branch and title must read as one row. */
QTreeView[widgetRole="hierarchy"]::item { padding: 10px 8px; margin: 0; border-radius: 0; }
QTreeView[widgetRole="hierarchy"]::item:selected {
    background-color: @@ACCENT@@; color: @@ON_ACCENT@@;
}
QTableView::item:selected { background-color: @@ACCENT@@; color: #ffffff; }
QTableView[listRows="true"]::item { padding: 2px 8px; }
QTableView[listRows="true"]::item:selected { background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@; }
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

/* ---- 项目选择页 →「首页」（#pickerPage / #pickerTitle / #mutedText /
        #projectList / #projectCard* / #filterPill / #projectSearch） ---- */
/* 页面底色：白卡浮在浅底上（暗色同理），列表本体透明无边框 */
QWidget#pickerPage { background-color: @@WINDOW_BG@@; border-radius: 8px; }
QLabel#pickerTitle {
    font-size: 18px; font-weight: bold; color: @@SECTION_TITLE@@; padding: 4px 0;
}
QLabel#mutedText { color: @@TEXT_MUTED@@; font-size: 12px; }
QListWidget#projectList { border: none; background-color: transparent; }
/* 网格单元本体让位给 itemWidget（ProjectCard）：卡片吃鼠标事件，矩阵
   （IconMode）下 padding/margin 归零——卡间间隙统一由 setSpacing 提供
   （margin 会与 gridSize 叠加出不定间隙）；键盘选中态保留 1px ACCENT 边 +
   透明背景（selected 不再整格反色压住卡片） */
QListWidget#projectList::item {
    padding: 0; border-radius: 12px; margin: 0; border: 1px solid transparent;
}
QListWidget#projectList::item:hover { background-color: transparent; }
QListWidget#projectList::item:selected {
    background-color: transparent; border: 1px solid @@ACCENT@@;
}
/* 筛选胶囊 + 搜索框（列表上方一行） */
QPushButton#filterPill {
    padding: 3px 12px; border-radius: 8px; border: 1px solid @@BORDER@@;
    background-color: @@PANEL_BG@@; color: @@TEXT@@;
}
QPushButton#filterPill:hover { background-color: @@TAB_HOVER_BG@@; }
QPushButton#filterPill:checked {
    background-color: @@MENU_SELECTED_BG@@; color: @@ACCENT@@;
    border: 1px solid @@ACCENT@@; font-weight: bold;
}
/* ---- 项目 Tab「任务/代码」切换条（ProjectWorkTab，合并「代码开发」页后） ---- */
QWidget#workViewBar { background-color: transparent; }
QPushButton#workViewPill {
    padding: 3px 14px; border-radius: 8px; border: 1px solid @@BORDER@@;
    background-color: @@PANEL_BG@@; color: @@TEXT@@;
}
QPushButton#workViewPill:hover { background-color: @@TAB_HOVER_BG@@; }
QPushButton#workViewPill:checked {
    background-color: @@MENU_SELECTED_BG@@; color: @@ACCENT@@;
    border: 1px solid @@ACCENT@@;
}
QLineEdit#projectSearch { border-radius: 12px; padding: 4px 12px; }
/* 项目卡片（每行 itemWidget）：白底 + 轻边框 + 圆角 12（轻投影由
   QGraphicsDropShadowEffect 提供，QSS 不支持 box-shadow） */
QWidget#projectCard {
    background-color: @@PANEL_BG@@; border: 1px solid @@CARD_BORDER@@;
    border-radius: 12px;
}
QWidget#projectCard:hover {
    border: 1px solid @@ACCENT@@; background-color: @@TAB_HOVER_BG@@;
}
QLabel#projectCardTitle { font-size: 16px; font-weight: bold; color: @@TEXT@@; }
QLabel#projectCardStats { color: @@TEXT_MUTED@@; font-size: 12px; }
QLabel#projectCardProgress { color: @@TEXT_MUTED@@; font-size: 12px; }
QToolButton#projectSubprojects {
    color: @@ACCENT@@; background-color: transparent; border: none;
    border-radius: 6px; padding: 2px 6px; font-size: 12px;
}
QToolButton#projectSubprojects:hover { background-color: @@MENU_SELECTED_BG@@; }
/* 状态徽章（标题行右端 pill）：底/字色按 st 属性分流，软底同系深字 */
QLabel#projectCardBadge {
    border-radius: 8px; padding: 1px 8px; font-size: 11px; font-weight: bold;
}
QLabel#projectCardBadge[st="ok"] {
    background-color: @@BADGE_OK_BG@@; color: @@BADGE_OK_TEXT@@;
}
QLabel#projectCardBadge[st="warn"] {
    background-color: @@BADGE_WARN_BG@@; color: @@BADGE_WARN_TEXT@@;
}
QLabel#projectCardBadge[st="err"] {
    background-color: @@BADGE_ERR_BG@@; color: @@BADGE_ERR_TEXT@@;
}
QLabel#projectCardBadge[st="info"] {
    background-color: @@BADGE_INFO_BG@@; color: @@BADGE_INFO_TEXT@@;
}
QLabel#projectCardBadge[st="idle"] {
    background-color: @@BADGE_IDLE_BG@@; color: @@BADGE_IDLE_TEXT@@;
}
/* 真进度条（进度行）：4-6px 圆角细条，chunk 走 ACCENT */
QProgressBar#projectCardBar {
    border: none; border-radius: 3px;
    background-color: @@TAB_BG@@; max-height: 6px; min-height: 6px;
}
QProgressBar#projectCardBar::chunk {
    border-radius: 3px; background-color: @@ACCENT@@;
}
/* 首字母徽标（左侧整高一列，固定宽 + 垂直拉伸）：每项目一个稳定渐变底
   （theme.project_icon_stylesheet 内联注入，此处**不设 background-color**、
   让内联样式干净胜出）+ 白字（SIDEBAR_SELECTED_TEXT 即「深底上的字」，
   两主题皆白，复用既有 token、不新增） */
QLabel#projectCardIcon {
    color: @@SIDEBAR_SELECTED_TEXT@@;
    border-radius: 8px; font-size: 20px; font-weight: bold;
}
/* 工作产出「文件评审」列表（ReviewCard）：每条评审一张卡，范围 / 内容 / 状态同屏，
   点卡片让文档跳到这段。基类用 QFrame——QWidget 子类不吃 QSS 的边框和底色 */
QFrame#reviewCard {
    background-color: @@PANEL_BG@@; border: 1px solid @@CARD_BORDER@@;
    border-radius: 6px;
}
QFrame#reviewCard:hover { border: 1px solid @@ACCENT@@; }
QLabel#reviewCardRange { font-weight: bold; color: @@TEXT@@; }
QLabel#reviewCardConclusion { border-left: 3px solid @@ACCENT@@; padding-left: 6px; }
/* 评审列表上方「评审模式还没有在文档上生效：…」的原因提示 */
QLabel#reviewProblem { color: @@BADGE_ERR_TEXT@@; }
QToolButton#reviewCardStatus {
    background-color: transparent; border: 1px solid @@BORDER@@;
    border-radius: 4px; padding: 1px 8px;
}

/* 工作产出三页入口卡片（doc_entry_card）：结构对齐 #projectCard——
   radius 12 + card_border 描边（投影由 QGraphicsDropShadowEffect 数值 rgba 承担）；
   hover 描边转 ACCENT */
QWidget#docEntryCard {
    background-color: @@PANEL_BG@@;
    border: 1px solid @@CARD_BORDER@@;
    border-radius: 12px;
}
QWidget#docEntryCard:hover {
    border: 1px solid @@ACCENT@@;
}
QLabel#docEntryCardIcon { font-size: 20px; }
QLabel#docEntryCardTitle { color: @@TEXT@@; font-size: 16px; font-weight: bold; }
QLabel#docEntryCardDesc { color: @@TEXT_MUTED@@; font-size: 12px; }

/* GitHub daily list: cards paint their own palette-aware selection and typography. */
QLabel#repositoryPageTitle { color: @@TEXT@@; font-size: 17px; font-weight: 600; }
QLabel#repositorySectionTitle { color: @@TEXT@@; font-size: 14px; font-weight: 600; padding: 2px 0; }
QLabel#repositoryMuted { color: @@TEXT_MUTED@@; font-size: 11px; }
QListWidget#githubRepositoryList {
    background: transparent; border: none; padding: 0px; outline: none;
}
QListWidget#githubRepositoryList::item {
    background: transparent; border: none; margin: 0px; padding: 0px;
}
QListWidget#githubRepositoryList::item:selected, QListWidget#githubRepositoryList::item:hover {
    background: transparent;
}

/* Shared project graph metrics; all controls inherit the global widget rules. */
QWidget#graphMetricCard {
    background-color: @@PANEL_BG@@; border: 1px solid @@CARD_BORDER@@; border-radius: 8px;
}
QLabel#graphMetricValue { color: @@TEXT@@; font-size: 20px; font-weight: bold; }
QLabel#graphSectionTitle { color: @@TEXT@@; font-size: 15px; font-weight: bold; }
QPlainTextEdit#graphCodeBlock { font-family: Consolas, 'Courier New', monospace; font-size: 12px; }
QListWidget#graphNavigation { background-color: @@PANEL_BG@@; border: 1px solid @@CARD_BORDER@@; border-radius: 8px; }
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
    padding: 12px 3px; border-radius: 4px; margin: 2px 0; color: @@SIDEBAR_TEXT@@;
}
QListWidget#leftNav::item:hover { background-color: @@SIDEBAR_HOVER_BG@@; color: @@SIDEBAR_TEXT@@; }
QListWidget#leftNav::item:selected { background-color: @@SIDEBAR_SELECTED_BG@@; color: @@SIDEBAR_SELECTED_TEXT@@; }

/* 左侧导航折叠态（56px 图标条）：navCollapsed 动态属性由 NavSidebar 维护
   （unpolish/polish），只收窄容器/item 的水平内边距，选中态沿用上面 :selected */
QListWidget#leftNav[navCollapsed="true"] { padding: 8px 0; }
QListWidget#leftNav[navCollapsed="true"]::item { padding: 12px 0; }
QWidget#navSidebar { background-color: @@SIDEBAR_BG@@; }
QPushButton#navSettings {
    color: @@SIDEBAR_TEXT@@; background-color: transparent; border: none;
    padding: 12px 2px; margin: 4px 8px; border-radius: 5px; font-size: 14px;
}
QPushButton#navSettings:hover { background-color: @@SIDEBAR_HOVER_BG@@; }
QPushButton#navSettings:checked {
    background-color: @@SIDEBAR_SELECTED_BG@@; color: @@SIDEBAR_SELECTED_TEXT@@; font-weight: bold;
}
QPushButton#navFoldBtn {
    background: transparent; color: @@SIDEBAR_TEXT@@;
    border: none; border-radius: 4px; padding: 4px 6px;
}
QPushButton#navFoldBtn:hover { background-color: @@SIDEBAR_HOVER_BG@@; }

/* Preferences share the palette and controls of the notebook and plugin editor. */
QWidget#settingsPanel, QWidget#settingsContent, QWidget#settingsPanel QScrollArea {
    background-color: @@WINDOW_BG@@;
}
QLabel#settingsTitle { font-size: 18px; font-weight: bold; }
QLabel#settingsHeading { font-size: 22px; font-weight: bold; color: @@SECTION_TITLE@@; }
QLabel#settingsLabel { font-size: 14px; font-weight: bold; }
QLabel#settingsHint { color: @@DESIGNER_MUTED@@; font-size: 13px; }
QLabel#settingsSaved { color: @@ACCENT@@; }
QFrame#settingsRule { background-color: @@BORDER@@; }
QWidget#settingsPanel QLineEdit { min-height: 22px; }
QLineEdit#settingsSearch { padding: 7px 12px; border-radius: 6px; }
QListWidget#settingsNav { background-color: transparent; border: none; padding: 0; }
QListWidget#settingsNav::item { padding: 0 10px; border-radius: 6px; }
QListWidget#settingsNav::item:hover { background-color: @@TAB_HOVER_BG@@; }
QListWidget#settingsNav::item:selected {
    background-color: @@MENU_SELECTED_BG@@; color: @@MENU_SELECTED_TEXT@@; font-weight: bold;
}
QWidget#settingsPanel QPushButton[widgetRole="primary"] { color: @@DESIGNER_PRIMARY_TEXT@@; }

/* Dialog navigation uses the same list palette, with roomier row geometry. */
QListView[listDensity="navigation"]::item { padding: 0 10px; }
QListView[listDensity="navigation"]::item:selected { font-weight: bold; }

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
/* PopupMenuStyle paints QMenu rows and frame. QMenu item QSS bypasses that painter. */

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
        "@@ON_ACCENT@@": t.window_bg if t.name == 'dark' else '#ffffff',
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
        "@@CARD_BORDER@@": t.card_border,
        "@@BADGE_OK_BG@@": t.badge_ok_bg,
        "@@BADGE_OK_TEXT@@": t.badge_ok_text,
        "@@BADGE_WARN_BG@@": t.badge_warn_bg,
        "@@BADGE_WARN_TEXT@@": t.badge_warn_text,
        "@@BADGE_ERR_BG@@": t.badge_err_bg,
        "@@BADGE_ERR_TEXT@@": t.badge_err_text,
        "@@BADGE_INFO_BG@@": t.badge_info_bg,
        "@@BADGE_INFO_TEXT@@": t.badge_info_text,
        "@@BADGE_IDLE_BG@@": t.badge_idle_bg,
        "@@BADGE_IDLE_TEXT@@": t.badge_idle_text,
    }
    # Local workbench contrast, derived from the existing theme rather than another palette.
    foreground = QColor(t.text).getRgb()[:3]
    background = QColor(t.window_bg).getRgb()[:3]
    mapping['@@DESIGNER_MUTED@@'] = QColor(*[round(fg * .8 + bg * .2)
                                           for fg, bg in zip(foreground, background)]).name()
    mapping['@@DESIGNER_PRIMARY_TEXT@@'] = t.window_bg if t.name == 'dark' else t.panel_bg
    for k, v in mapping.items():
        qss = qss.replace(k, v)
    if css_extra:
        qss += "\n" + css_extra
    return qss


def markdown_document_css(t: Theme) -> str:
    """Shared rich-document typography; controls continue to use global QSS."""
    return (
        f'body {{ color: {t.text}; }} '
        f'h1, h2, h3, h4 {{ color: {t.section_title}; margin-top: 16px; margin-bottom: 8px; }} '
        'h1 { font-size: 20px; } h2 { font-size: 17px; } h3 { font-size: 14px; } '
        'p, li { line-height: 145%; } '
        f'a {{ color: {t.accent}; text-decoration: underline; }} '
        f'pre {{ background-color: {t.window_bg}; padding: 10px; white-space: pre-wrap; }} '
        "pre, code { font-family: Consolas, 'Courier New', monospace; } "
        f'blockquote {{ color: {t.text_muted}; margin-left: 8px; }} '
        'table { border-collapse: collapse; margin-top: 8px; margin-bottom: 8px; } '
        f'th, td {{ border: 1px solid {t.border}; padding: 6px; }} '
        f'th {{ background-color: {t.table_header_bg}; }}'
    )


def bind_markdown_preview_theme(preview):
    """Apply shared document colors to a browser preview on reload and theme changes."""
    if not hasattr(preview,'web') or getattr(preview,'_document_theme_bound',False):
        return
    import json
    import weakref
    from PyQt6 import sip
    from ui.widgets.qt import QApplication
    reference = weakref.ref(preview)
    def update(*_):
        widget = reference()
        if widget is None or sip.isdeleted(widget):
            return
        theme = THEMES[current_theme_name(QApplication.instance())]
        colors = {'fg-default':theme.text,'fg-muted':theme.text_muted,'fg-subtle':theme.text_muted,
                  'canvas-default':theme.panel_bg,'canvas-subtle':theme.window_bg,
                  'border-default':theme.border,'border-muted':theme.border,'accent-fg':theme.accent}
        css = '.markdown-body {'+''.join(f'--color-{key}:{value};' for key,value in colors.items())+'}'
        css += f'html, body.markdown-body {{ background:{theme.panel_bg}; color:{theme.text}; }}'
        css += markdown_document_css(theme)
        widget.web.page().runJavaScript("(() => { let style=document.getElementById('worknode-document-theme');"
            "if(!style){style=document.createElement('style');style.id='worknode-document-theme';document.head.appendChild(style);}"
            'style.textContent='+json.dumps(css)+'; })()')
    preview.web.loadFinished.connect(update)
    on_theme_apply(update)
    preview._document_theme_bound = True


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
    # PaletteChange is delivered before persistence; web surfaces need the active
    # theme during that event, including temporary previews with persist=False.
    app._wb_theme_name = name
    # Fusion remains the base style; only popup rows use WorkNode's layout.
    from ui.widgets.qt import QApplication
    from ui.widgets.popup_menu_style import PopupMenuStyle
    if getattr(app, "_wb_theme_style_set", False) is not True:
        if isinstance(app, QApplication):
            app._wb_popup_style = PopupMenuStyle()
            app.setStyle(app._wb_popup_style)
        else:
            app.setStyle('Fusion')
        app._wb_theme_style_set = True
    app._worknode_menu_icon_colors = dict(normal=t.menu_text, selected=t.menu_selected_text, disabled=t.text_muted)
    if popup_style := getattr(app, '_wb_popup_style', None):
        popup_style.colors = dict(app._worknode_menu_icon_colors, background=t.menu_bg,
                                  border=t.border, highlight=t.menu_selected_bg)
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
    """读取应用中生效的主题；应用尚未设置主题时回退到持久化配置。"""
    name = getattr(app, '_wb_theme_name', None)
    if name not in THEMES:
        from ui.widgets.qt import QApplication
        name = getattr(QApplication.instance(), '_wb_theme_name', None)
    if name in THEMES:
        return name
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
