"""验证：主题引擎 ui.widgets.theme（可切换、不随系统）。

覆盖（不实例化真 QApplication / 真 WebEngine）：
1. 两套主题 token 完整、值正确（light/dark）
2. build_qss 生成的 QSS 覆盖框架控件 + 新 objectName 选中器，无残留 @@ 占位符
3. theme_palette 关键角色与本主题 token 对齐
4. apply_theme：Fusion 只设一次、QSS/palette 生效、persist=True 写 settings.json
5. settings.theme 字段缺省回退 light、读写往返、当前主题名
6. 关键控件已去框架级硬编码（project_picker/start_work/project_workspace 不再直接
   setStyleSheet 硬编码框架色）
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 先把 config.settings 的 SETTINGS_FILE 指到临时目录，避免污染仓库根 settings.json
import config.settings as cs
_tmp = tempfile.mkdtemp(prefix="wb_theme_verify_")
cs.SETTINGS_FILE = os.path.join(_tmp, "settings.json")

from PyQt6.QtGui import QPalette

from models.data_models import AppSettings
from ui.widgets import theme


# ── 1. token 完整性 ──
assert set(theme.THEMES) == {"light", "dark"}, theme.THEMES
for name, t in theme.THEMES.items():
    assert t.name == name, f"{name} 主题 name 错位"
    for attr in (
        "window_bg", "panel_bg", "input_bg", "border", "text", "text_muted",
        "section_title", "accent", "accent_hover", "accent_pressed",
        "sidebar_bg", "sidebar_text", "sidebar_selected_bg", "sidebar_selected_text",
        "sidebar_hover_bg", "tab_bg", "tab_text", "tab_hover_bg",
        "tab_selected_bg", "tab_selected_text", "tab_pane_bg",
        "table_header_bg", "table_alt_row",
        "scrollbar_bg", "scrollbar_handle",
        "menu_bar_bg", "menu_bar_text", "menu_bg", "menu_text",
        "menu_selected_bg", "menu_selected_text",
        "toolbar_bg", "toolbar_text", "dock_title_bg",
        "tooltip_bg", "tooltip_text", "placeholder", "banner_bg", "banner_border",
        # 2026-09 改版：卡片描边 + 状态徽章五对功能色（#projectCardBadge[st]）
        "card_border",
        "badge_ok_bg", "badge_ok_text", "badge_warn_bg", "badge_warn_text",
        "badge_err_bg", "badge_err_text", "badge_info_bg", "badge_info_text",
        "badge_idle_bg", "badge_idle_text",
    ):
        assert getattr(t, attr, None), f"{name}.{attr} 缺失"

# 主色 / 底色不随主题混用（两主题应有差异）
assert theme.THEMES["light"].window_bg != theme.THEMES["dark"].window_bg
assert theme.THEMES["light"].accent != theme.THEMES["dark"].accent


# ── 2. build_qss：无残留占位符 + 关键选中器 ──
def _qss_of(name: str) -> str:
    return theme.build_qss(theme.THEMES[name])

qss_light = _qss_of("light")
qss_dark = _qss_of("dark")
assert "@@" not in qss_light, "build_qss(light) 留有 @@ 占位符"
assert "@@" not in qss_dark, "build_qss(dark) 留有 @@ 占位符"

# 框架控件选中器
for sel in (
    "QPushButton#primaryBtn", "QListWidget#leftNav", "QTabBar::tab",
    "QLineEdit", "QTableWidget", "QMenuBar", "QToolBar", "QScrollBar",
    "#pickerTitle", "#mutedText", "#projectList", "#startBanner", "#startBannerTitle",
    # 首页项目卡片（objectName 主题化，勿在控件里硬编码色）
    "QWidget#projectCard", "QLabel#projectCardTitle",
    "QLabel#projectCardStats", "QLabel#projectCardProgress",
    "QLabel#projectCardIcon",
    # 左侧导航折叠（56px 图标条：动态属性选择器 + 容器/折叠按钮）
    "QListWidget#leftNav[navCollapsed=\"true\"]",
    "QWidget#navSidebar", "QPushButton#navFoldBtn",
    # 2026-09 改版：页面底色 / 筛选胶囊 / 搜索框 / 徽章 / 进度条
    "QWidget#pickerPage", "QPushButton#filterPill", "QPushButton#filterPill:checked",
    "QLineEdit#projectSearch", "QLabel#projectCardBadge",
    "QProgressBar#projectCardBar", "QProgressBar#projectCardBar::chunk",
    # 项目 Tab 任务/代码切换条（「代码开发」合并进「开始工作」后的新组件）
    "QWidget#workViewBar", "QPushButton#workViewPill", "QPushButton#workViewPill:checked",
    # 工作产出三页入口卡片（docEntryCard 系列，objectName 主题化）
    "QWidget#docEntryCard", "QWidget#docEntryCard:hover",
    "QLabel#docEntryCardIcon", "QLabel#docEntryCardTitle", "QLabel#docEntryCardDesc",
):
    assert sel in qss_light, f"light QSS 缺选中器 {sel}"
    assert sel in qss_dark, f"dark QSS 缺选中器 {sel}"

# 徽章五态属性选择器（[st="…"]）两主题都要有
for st in ("ok", "warn", "err", "info", "idle"):
    sel = f'QLabel#projectCardBadge[st="{st}"]'
    assert sel in qss_light, f"light QSS 缺徽章态 {sel}"
    assert sel in qss_dark, f"dark QSS 缺徽章态 {sel}"

# 关键 token 值实际落到 QSS
L, D = theme.THEMES["light"], theme.THEMES["dark"]
assert L.window_bg and L.window_bg in qss_light, "light.window_bg 未落 QSS"
assert D.window_bg and D.window_bg in qss_dark, "dark.window_bg 未落 QSS"
assert L.accent == "#0e6e8c" and "#0e6e8c" in qss_light, "light 主色应为石油蓝 #0e6e8c"
assert D.accent == "#3bb0c4" and "#3bb0c4" in qss_dark, "dark 主色应为石油蓝 #3bb0c4"
assert L.card_border in qss_light, "light.card_border 未落 QSS"
assert "#1a1b26" in qss_dark, "dark 背景 #1a1b26 未落 QSS"

# 每项目渐变图标：同名恒定、异名（大概率）互异、qlineargradient
assert len(theme.PROJECT_ICON_COLORS) == 8, theme.PROJECT_ICON_COLORS
sis = theme.project_icon_stylesheet
assert "qlineargradient" in sis("alpha"), sis("alpha")
assert sis("alpha") == sis("alpha"), "同名图标样式应恒定"
assert len({sis(n) for n in ("alpha", "beta", "gamma", "delta")}) >= 2, "异名图标样式应互异"


# ── 3. theme_palette：角色对齐 token ──
p_light = theme.theme_palette(L)
assert p_light.color(QPalette.ColorRole.Window).name() == L.window_bg, p_light
assert p_light.color(QPalette.ColorRole.Highlight).name() == L.accent, p_light
p_dark = theme.theme_palette(D)
assert p_dark.color(QPalette.ColorRole.Window).name() == D.window_bg, p_dark
assert p_dark.color(QPalette.ColorRole.Highlight).name() == D.accent, p_dark


# ── 4. apply_theme：Fusion 一次 + QSS/palette + 持久化 ──
class FakeApp:
    """无 QApplication 的桩：仅记录 set* 调用。"""
    def __init__(self):
        self._wb_theme_style_set = False
        self.style = None
        self.style_calls = 0
        self.palette = None
        self.stylesheet = None

    def setStyle(self, s):
        self.style = s
        self.style_calls += 1

    def setPalette(self, p):
        self.palette = p
        active = theme.THEMES[theme.current_theme_name(self)]
        assert p.color(QPalette.ColorRole.Window).name() == active.window_bg

    def setStyleSheet(self, q):
        self.stylesheet = q


app = FakeApp()
assert theme.apply_theme(app, "dark") is theme.THEMES["dark"], "apply_theme 应返回 Theme"
assert app.style == "Fusion", app.style
assert app.style_calls == 1, "Fusion 应只设一次"
assert app.palette is not None and app.stylesheet is not None

# 再切一次 light：style 不应重复设置
theme.apply_theme(app, "light")
assert app.style_calls == 1, "重复 apply_theme 不应重设 Fusion"
assert app.stylesheet and "#0e6e8c" in app.stylesheet

# 持久化：persist=True 应写入 settings.json
theme.apply_theme(app, "dark", persist=True)
with open(cs.SETTINGS_FILE, "r", encoding="utf-8") as f:
    saved = json.load(f)
assert saved.get("theme") == "dark", saved


# ── 5. settings.theme 字段缺省/往返 ──
assert AppSettings().theme == "light", "AppSettings 默认主题应为 light"
settings = cs.load_settings()
assert settings.theme == "dark", f"load_settings 应读到 theme=dark, got {settings.theme!r}"
settings.theme = "light"
cs.save_settings(settings)
assert cs.load_settings().theme == "light", "theme 读写往返失败"
# 已应用主题优先于磁盘配置；未应用时仍从配置读取。
assert theme.current_theme_name(app) == "dark", theme.current_theme_name(app)
assert theme.current_theme_name(FakeApp()) == "light"


# ── 6. 关键控件已去框架级硬编码 ──
def _src(path: str) -> str:
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), path), "r", encoding="utf-8") as f:
        return f.read()

# project_picker：不应再出现硬编码主色背景
src_picker = _src("ui/project_picker.py")
assert "setObjectName(\"pickerTitle\")" in src_picker
assert "setObjectName(\"projectList\")" in src_picker
# project_card（首页项目卡片）：配色全走 objectName + 主题 QSS，零十六进制色值
import re as _re

src_card = _src("ui/components/project_card.py")
for obj in ("projectCard", "projectCardTitle", "projectCardStats",
            "projectCardProgress", "projectCardIcon",
            "projectCardBadge", "projectCardBar"):
    assert f'"{obj}"' in src_card, f"project_card 缺 objectName {obj}"
_hex_hits = _re.findall(r"#[0-9A-Fa-f]{3,8}\b", src_card)
assert not _hex_hits, f"project_card 出现硬编码色值: {_hex_hits}"
# 图标渐变来自 theme.project_icon_stylesheet（卡片只挂内联样式，不带色值）
assert "project_icon_stylesheet" in src_card, "卡片图标未走 theme 渐变助手"
# doc_entry_card（工作产出入口卡片）：配色全走 objectName + 主题 QSS，零十六进制色值
src_doc_card = _src("ui/components/doc_entry_card.py")
for obj in ("docEntryCard", "docEntryCardIcon", "docEntryCardTitle", "docEntryCardDesc"):
    assert f'"{obj}"' in src_doc_card, f"doc_entry_card 缺 objectName {obj}"
_hex_doc = _re.findall(r"#[0-9A-Fa-f]{3,8}\b", src_doc_card)
assert not _hex_doc, f"doc_entry_card 出现硬编码色值: {_hex_doc}"
# 工作产出包拆分后的新文件：面板/文档页/产物页/执行器零框架硬编码色；
# pr_table 的状态四色是功能钉色（_PRTableModel._STATE_COLORS，对齐 AI 绿/会话紫
# 的「功能色不随主题」惯例），只断言钉色未被改动
for _wp in ("panel.py", "doc_page.py", "artifacts_page.py", "ai_runner.py",
            "prompts.py", "pr_loader.py", "../archify_viewer.py"):
    _src_wp = _src(f"ui/work_products/{_wp}")
    _hex_wp = _re.findall(r"#[0-9A-Fa-f]{3,8}\b", _src_wp)
    assert not _hex_wp, f"work_products 新文件出现硬编码色值: {_wp}: {_hex_wp}"
src_pr_table = _src("ui/work_products/pr_table.py")
for _c in ("#27ae60", "#8e44ad", "#e74c3c", "#7f8c8d"):
    assert _c in src_pr_table, f"pr_table 钉色 {_c} 被改动"
# start_work：banner 走 objectName，不再硬编码 #ebf5ff 背景
src_start = _src("ui/start_work.py")
assert "setObjectName(\"startBanner\")" in src_start
assert "#ebf5ff" not in src_start, "start_work 仍硬编码 banner 背景"
# project_workspace：log 不再硬编码 #f8f9fa 背景
src_ws = _src("ui/project_workspace.py")
assert "#f8f9fa" not in src_ws, "project_workspace 仍硬编码 log 背景"
# settings_panel：保存按钮走 primaryBtn 主题选中器
src_settings = _src("ui/settings_panel.py")
assert "primaryBtn" in src_settings

print("THEME_VERIFY_OK")
print(f"  qss_light_len={len(qss_light)} qss_dark_len={len(qss_dark)}")
print(f"  light.window_bg={L.window_bg} light.accent={L.accent}")
print(f"  dark.window_bg={D.window_bg} dark.accent={D.accent}")
print(f"  settings.theme 往返：light→dark→light OK")
