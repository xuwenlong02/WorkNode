"""验证「全界面包垂直滚动区」修复（控件高度不随拉伸变形，过小出垂直滚动条）。

混合验证：
1. 源码断言 —— 每个目标界面都 import 并调用 wrap_scroll（或 scrolled_panel）。
   面板类（settings/start_work/project_picker/repo_manager/skill_manager/knowledge_base/
   pr_review/work_products/editor_panel/session_manager_dialog）主布局已由建到 self 改为建到 content；
   AI 配置页用 `_finalize_page`；上下文镜 tab 用 `_scroll_tab`（6 个内容页 + 3 个特例页：
   代码图谱 & 影响面 / 代码逻辑图 / 编辑上下文，各自内部或自带滚动）；悬浮窗把 main_widget 包进滚动。
   含 WebEngine 的屏只做源码断言、离屏绝不实例化。
2. 离屏冒烟（QT_QPA_PLATFORM=offscreen）—— 对无 WebEngine 的可安全实例化屏
   （SettingsPanel / AIConfigDialog / ProjectPickerPage / RepoManagerPanel）断言：
   内含 QScrollArea 且 widgetResizable() 为 True，content 最小高度 > 0。

注意：skill_manager / work_products / pr_review / start_work / knowledge_base_panel /
session_manager_dialog 内含或嵌套 MarkdownPreview(QWebEngineView)，在 Bash 沙箱必崩 exit 127，
一律只做源码断言，不实例化。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# 控制台可能是 GBK，无法编码 ✅ 等 Emoji；统一按 UTF-8 输出，避免结尾成功行报错。
if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PyQt6.QtWidgets import QApplication, QScrollArea, QWidget

app = QApplication.instance() or QApplication([])

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read()


# 每个目标：源码里应出现「from ui.components.scroll_wrap import wrap_scroll」且「wrap_scroll(」。
# 部分文件用行内局部 import（`from ui.components.scroll_wrap import wrap_scroll` 出现在函数内），
# 故只要出现 import 即可。
_WRAPPED = {
    "ui/settings_panel.py": "settings_panel",
    "ui/ai_config_dialog.py": "ai_config_dialog",
    "ui/context_mirror_dialog.py": "context_mirror_dialog",
    "ui/start_work.py": "start_work",
    "ui/project_picker.py": "project_picker",
    "ui/repo_manager.py": "repo_manager",
    "ui/skill_manager.py": "skill_manager",
    "ui/knowledge_base_panel.py": "knowledge_base_panel",
    "ui/pr_review_panel.py": "pr_review_panel",
    "ui/work_products.py": "work_products",
    "ui/editor/editor_panel.py": "editor_panel",
    "ui/components/session_manager_dialog.py": "session_manager_dialog",
    "ui/floating_ai_window.py": "floating_ai_window",
}

# ── 1. 源码断言：每个目标都 import + 调用 wrap_scroll ──
for path, label in _WRAPPED.items():
    src = _read(path)
    assert "from ui.components.scroll_wrap import wrap_scroll" in src, (
        f"{label} 应 import wrap_scroll"
    )
    assert "wrap_scroll(" in src, f"{label} 应调用 wrap_scroll( 包内容"
print(f"[OK] {len(_WRAPPED)} 个界面均 import + 调用 wrap_scroll")

# ── 2. 源码断言：面板类主布局已建到 content ──
_PANEL_TARGETS = {
    "ui/settings_panel.py",
    "ui/start_work.py",
    "ui/project_picker.py",
    "ui/repo_manager.py",
    "ui/skill_manager.py",
    "ui/knowledge_base_panel.py",
    "ui/pr_review_panel.py",
    "ui/work_products.py",
    "ui/editor/editor_panel.py",
    "ui/components/session_manager_dialog.py",
}
for path in _PANEL_TARGETS:
    label = _WRAPPED[path]
    assert "QVBoxLayout(content)" in _read(path), (
        f"{label} 应把主布局建到 content 而非 self"
    )
print(f"[OK] {len(_PANEL_TARGETS)} 个面板主布局已改为 QVBoxLayout(content)")

# ── 3. 源码断言：AI 配置页用 _finalize_page 包 stack 页 ──
ai_src = _read("ui/ai_config_dialog.py")
assert "_finalize_page" in ai_src, "AIConfigDialog 应定义 _finalize_page"
assert "return wrap_scroll(content)" in ai_src, "_finalize_page 应返回 wrap_scroll(content)"
print("[OK] AIConfigDialog 用 _finalize_page 包每页")

# ── 4. 源码断言：上下文镜各 tab ──
cm_src = _read("ui/context_mirror_dialog.py")
assert "def _scroll_tab" in cm_src, "ContextMirrorDialog 应定义 _scroll_tab"
assert "return wrap_scroll(w)" in cm_src, "_scroll_tab 应返回 wrap_scroll(w)"
# 内容类 tab 都应经 _scroll_tab（共 6 个）：
#   🧠 系统提示词 / ⚙️ 配置 / 📎 附加目录 & 技能 / 🧩 技能定义 / 📚 会话续接 / 📊 Token 占用
# （📊 Token 占用 是后加的，此前只数到 5 个）
_scrolled_tabs = [ln for ln in cm_src.splitlines()
                  if "self._tabs.addTab(self._scroll_tab(" in ln]
# 特例 tab（自带滚动，不走 _scroll_tab）共 3 个：
#   🗺️ 代码图谱 & 影响面 / 🔗 代码逻辑图 / ✏️ 编辑上下文
_special_tabs = [ln for ln in cm_src.splitlines()
                 if "self._tabs.addTab(graph_w," in ln
                 or "self._tabs.addTab(graph2_w," in ln
                 or "self._tabs.addTab(edit_w," in ln]
assert len(_scrolled_tabs) == 6, (
    f"内容类 tab 应为 6 个经 _scroll_tab（系统提示词/配置/附加目录&技能/技能定义/会话续接/"
    f"Token占用），实际 {len(_scrolled_tabs)}")
assert len(_special_tabs) == 3, (
    f"应有 3 个特例 tab（🗺️ 代码图谱 & 影响面 / 🔗 代码逻辑图 / ✏️ 编辑上下文），"
    f"实际 {len(_special_tabs)}")
# 代码图谱 tab：早期是「整块 graph_content 套 wrap_scroll」，后重构成 QSplitter
# （左 QTreeWidget 项目树 / 右 SyntaxTreeView 真图）+ 影响面 QPlainTextEdit——
# 三者各自带滚动条，外层再套滚动区会和 QGraphicsView 的尺寸互相打架，故不再外包裹，
# 直接以 stretch 铺满 tab。断言改为「直接铺满 + 页内子控件各自可滚动」。
assert "gw.addWidget(graph_content, 1)" in cm_src, (
    "代码图谱 tab 的 graph_content 应以 stretch 直接铺满（不再外层 wrap_scroll）")
assert (
    "QSplitter(" in cm_src and "SyntaxTreeView(" in cm_src and "QTreeWidget()" in cm_src
), "代码图谱 tab 应内含自带滚动的 QSplitter / QTreeWidget / SyntaxTreeView"
print("[OK] ContextMirrorDialog 6 个内容 tab 经 _scroll_tab + 3 个特例 tab"
      "（代码图谱/代码逻辑图/编辑上下文，各自自带滚动）")

# ── 5. 源码断言：悬浮窗把 main_widget 包进滚动 ──
fa_src = _read("ui/floating_ai_window.py")
assert "wrap_scroll(self.main_widget)" in fa_src, "悬浮窗应把 main_widget 包进滚动"
assert "hint_label.setWordWrap(True)" in fa_src, \
    "提示标签应 setWordWrap(True)，否则 58 字单行最小宽度 696px > 窗口 550px，内容右侧被裁、输入框超出窗口"
print("[OK] FloatingAIWindow 把 main_widget 包进滚动 + 提示标签允许换行（防止内容横向撑宽）")


# 悬浮AI窗口（纯 QWidget，无 WebEngine，可离屏实例化）：内容应能收缩回视口宽，
# 输入框右缘不超出窗口（否则横向裁切导致右侧输入字符不可见）。
# ⚠️ 顺序敏感：本段 show+processEvents 必须先于 SettingsPanel/AIConfigDialog 等
# 面板构造——后构造的面板还活着时 show 半透明顶层窗再 processEvents，解释器
# 落幕析构阶段会原生中止 exit 127（probe 实证：FW 在前 exit 0 / FW 在后 exit 127）
from ui.floating_ai_window import FloatingAIWindow
_fw = FloatingAIWindow()
_fw.resize(550, 380)  # 默认尺寸
_fw.show()
QApplication.processEvents()
_sa = _fw.findChild(QScrollArea)
assert _sa.horizontalScrollBar().maximum() == 0, \
    f"悬浮窗在 550px 宽不应出现横向滚动/裁切，实际 hmax={_sa.horizontalScrollBar().maximum()}"
assert _sa.viewport().width() == _sa.widget().width(), (
    f"悬浮窗内容应贴齐视口宽（widget 可收窄），实际 viewport={_sa.viewport().width()} widget={_sa.widget().width()}"
)
_te = _fw.ai_prompt
assert _te.geometry().x() + _te.geometry().width() <= _sa.viewport().width(), (
    f"悬浮窗输入框右缘应不超出视口，实际 right={_te.geometry().x() + _te.geometry().width()} viewport={_sa.viewport().width()}"
)
print(f"[OK] FloatingAIWindow 550px 下无横向裁切：viewport={_sa.viewport().width()}"
      f" widget={_sa.widget().width()} input_right={_te.geometry().x() + _te.geometry().width()}")
# 收尾卫生（offscreen + translucent 顶层窗：断言后显式 hide+del 把析构拉回受控顺序）
_fw.close()
_fw.hide()
del _fw

# ── 6. 离屏冒烟：可安全实例化的无 WebEngine 屏 ──
def _smoke(name: str, w: QWidget) -> None:
    scroll = w.findChild(QScrollArea)
    assert scroll is not None, f"{name} 应有 QScrollArea"
    assert scroll.widgetResizable() is True, f"{name} QScrollArea 应 widgetResizable=True"
    content = scroll.widget()
    assert content is not None, f"{name} 滚动区应挂 content"
    assert content.minimumSizeHint().height() > 0, (
        f"{name} content 最小高度应 > 0，实际 {content.minimumSizeHint().height()}"
    )
    print(f"[OK] {name} 含 QScrollArea + widgetResizable + content.minHeight={content.minimumSizeHint().height()}")


from ui.settings_panel import SettingsPanel
from ui.project_picker import ProjectPickerPage
from ui.repo_manager import RepoManagerPanel

_smoke("SettingsPanel", SettingsPanel())
_smoke("ProjectPickerPage", ProjectPickerPage())
_smoke("RepoManagerPanel", RepoManagerPanel())

# AIConfigDialog 需要临时项目目录
_tmp = tempfile.mkdtemp(prefix="wb_scrollwrap_")
os.makedirs(os.path.join(_tmp, ".worknode"), exist_ok=True)
from ui.ai_config_dialog import AIConfigDialog
dlg = AIConfigDialog(_tmp)
_smoke("AIConfigDialog", dlg)
assert dlg.stack.count() == 13, dlg.stack.count()
# _finalize_page 返回的就是 QScrollArea，故每页直接是 QScrollArea 实例
# 页序：概览/工具/权限/技能/项目规格/预定义任务/附加目录/提示词/MCP/模型/环境/会话/高级（13 页）
page_scrolls = sum(1 for i in range(dlg.stack.count())
                   if isinstance(dlg.stack.widget(i), QScrollArea))
assert page_scrolls == 13, f"AI 配置 13 页都应为 QScrollArea，实际 {page_scrolls}"
print("[OK] AIConfigDialog 13 页均直接为 QScrollArea")

print("\n✅ scripts_verify_scroll_wrap 全部通过")
