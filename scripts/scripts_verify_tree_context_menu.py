"""验证「开始工作」任务树右键菜单（十项，含创建子项目）的接线与语义。

覆盖（对齐 docs/右键菜单需求.md，菜单原则 = 方便简易）：
A. 树 / 菜单：右键策略、`step_context_requested` 只由 viewport 发一次、右键不触发
   `step_clicked`、左键恰好一次、空白处不发；`CONTEXT_ACTIONS` 十项顺序与标签；
   `build_menu` 每个动作命中各自 handler（缺 handler 置灰不崩）；「添加插件」
   子菜单（只列名称 + 顶部「❓ 插件使用帮助…」入口）与「技能列表」多选对话框
   （一次勾/取消多个 + 顶部编辑入口 + 恢复默认/全选/全不选）的构建与回传；
   toolTipsVisible 打开（QMenu 默认不显示 tooltip）；
   ❓ 帮助对话框（PluginHelpDialog，与「帮助」菜单共用）。
B. 插入语义：刚 `set_step`（无光标）→ 追加文末且**不落盘**、切到编辑页；光标在非空行
   → 落到**下一行**、原行完整；光标在空行 → 原地插入；空文档 → 与模板逐字相同；
   带 anchor → 插入后被选中；`_insert_at_cursor` 老路径不回归；
   源码/渲染**单页化**（默认渲染页、标签栏隐藏、toggle_view 互换并广播
   view_mode_changed、插入插件自动切源码、Ctrl+S 也保存）。
C. 对话框：查看任务只看**当前步骤**贡献的两段（正文 / 任务列表，
   与 `_build_ai_prompt` 同源；流水线不进提示词——定义/清单由宿主本地执行；
   待确认答复段只能由「▶ 立即处理」主动注入，不在其中）；
   设置页的插件模板查看器（只读原文、预览够高）；token消费空文件与两条记录的表格。
D. 源码断言：`/cost` 提前返回在首个 `_build_ai_prompt(` 之前；`_temp_skills` 只被
   `_skills_for_run` 读一次（run 与快照都经它）；上下文路径下 `_on_step_clicked` 有守卫；
   `on_usage=` 已接；`main_window` 的 `ctx.ai_on_usage` 链路仍在；「添加插件」弹
   引导式对话框（PluginInsertDialog，不再裸插模板原文）；源码/渲染单页化与
   「源码/渲染切换」按钮接线；💀 强制停止按钮已删；新组件零 WebEngine。

**全程不实例化 QWebEngineView**（`ui.widgets.markdown_preview` 用桩注入 sys.modules），
**不调 app.processEvents()** —— 两者在离屏沙箱里都会崩（exit 127）。
"""
import os
import re
import sys
import tempfile
import types

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from PyQt6.QtWidgets import QApplication, QMenu, QPushButton, QWidget  # noqa: E402
from PyQt6.QtCore import Qt, QPoint, pyqtSignal  # noqa: E402
from PyQt6.QtGui import QContextMenuEvent  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402

app = QApplication.instance() or QApplication([])

# ── 桩掉 MarkdownPreview：真 QWebEngineView 在 Bash 沙箱里 setHtml 必崩 ──
_mp = types.ModuleType("ui.widgets.markdown_preview")


class MarkdownPreview(QWidget):
    """只补 schedule_editor 用到的信号与方法（不渲染、不联网）。"""

    save_requested = pyqtSignal(object)
    task_toggle_requested = pyqtSignal(str, str)
    task_followup_save_requested = pyqtSignal(str, str)
    # (流水线名, 任务标题, 节点 id, 状态名) / (流水线名, 任务标题) —— 状态跟随调用处
    flow_toggle_requested = pyqtSignal(str, str, str, str)
    flow_run_requested = pyqtSignal(str, str)
    # ↻ 重新执行（真实现 ui/widgets/markdown_preview.py / schedule_editor 同名信号）
    flow_restart_requested = pyqtSignal(str, str)
    # 循环语句插件（core/md_plugins/loop*）的动作请求 (loop_key, action)
    loop_action_requested = pyqtSignal(str, str)
    task_run_requested = pyqtSignal(str)
    # Typora 式就地编辑：提交信号 + 开关（真实实现在 ui/widgets/markdown_preview.py）
    edit_block_committed = pyqtSignal(str, str, str)
    edit_block_drafted = pyqtSignal(str, str, str)
    edit_block_cancelled = pyqtSignal(str)

    def __init__(self, *a, **k):
        super().__init__()

    def clear(self):
        pass

    def set_execution_scope(self, scope):
        pass

    def enable_inline_edit(self):
        pass

    def set_document_provider(self, provider):
        # schedule_editor 构造即挂 document_text（跨步骤定义回查），桩须补齐
        pass

    def set_markdown(self, md=""):
        self._md = md

    def set_project_path(self, path=""):
        pass

    def update_task_item_status(self, *a):
        pass

    def update_flow_node_status(self, *a):
        pass

    def update_flow_pipeline_state(self, *a):
        pass


_mp.MarkdownPreview = MarkdownPreview
sys.modules["ui.widgets.markdown_preview"] = _mp

from models.data_models import WorkStep  # noqa: E402
from core.md_plugins.templates import TEMPLATES, template_for  # noqa: E402
from core.ai_module import ai_usage  # noqa: E402
from ui.components.work_tree_widget import WorkTreeWidget  # noqa: E402
from ui.components.work_tree_menu import (  # noqa: E402
    CONTEXT_ACTIONS,
    CONTEXT_HINTS,
    build_menu,
    build_plugin_submenu,
)
from ui.components.skills_picker_dialog import SkillsPickerDialog  # noqa: E402
from ui.components.schedule_editor import ScheduleEditor  # noqa: E402
from ui.components.plugin_templates_view import PluginTemplatesView  # noqa: E402
from ui.components.step_ai_view_dialog import StepAIViewDialog  # noqa: E402
from ui.components.usage_dialog import USAGE_COLUMNS, UsageDialog  # noqa: E402
import ui.start_work as start_work  # noqa: E402

_TMP = tempfile.mkdtemp(prefix="wb_tree_menu_")
_passed = 0


def ok(cond, msg):
    global _passed
    assert cond, msg
    _passed += 1
    print(f"  [OK] {msg}")


def read_src(rel):
    with open(os.path.join(_ROOT, rel), "r", encoding="utf-8") as f:
        return f.read()


def func_src(src, name):
    """取方法 `name` 的整段源码。

    段尾 = 之后第一个**缩进不深于本 def** 的 ``def``（函数体内的嵌套 def
    不能当段尾，否则像 `_run_ai_with_prompt` 这种带内联回调的会只截到一半）。
    """
    m = re.search(rf"\n(?P<ind>[ \t]*)def {re.escape(name)}\(", src)
    assert m, f"找不到 {name}"
    body_from = m.end()
    for nxt in re.finditer(r"\n(?P<ind>[ \t]*)def ", src[body_from:]):
        if len(nxt.group("ind")) <= len(m.group("ind")):
            return src[m.start() + 1:body_from + nxt.start()]
    return src[m.start() + 1:]


def code_only(body):
    """去掉首段 docstring —— 文档/注释里提到某个 API 不算真的用了它。"""
    m = re.search(r'"""(?:.|\n)*?"""', body)
    return body if m is None else body[:m.start()] + body[m.end():]


def make_tree(widget):
    root = WorkStep(level=0, title="项目根", content=[])
    root.children = [
        WorkStep(level=1, title="步骤甲", content=["做甲"]),
        WorkStep(level=1, title="步骤乙", content=["做乙"]),
    ]
    widget.resize(400, 300)
    widget.show()
    widget.build("proj", root)
    return root


# ============================================================
# A. 树 / 菜单
# ============================================================
print("=== A. 树 / 菜单 ===")
view = WorkTreeWidget()
make_tree(view)
ok(
    view.contextMenuPolicy() == Qt.ContextMenuPolicy.CustomContextMenu,
    "树控件策略为 CustomContextMenu",
)

model = view.model()
child_a = model.index(0, 0, model.index(0, 0))
pos_a = view.visualRect(child_a).center()
hit = view.step_at(pos_a)
ok(hit is not None and hit.title == "步骤甲", "step_at 命中该行的 WorkStep")
ok(view.step_at(QPoint(394, 294)) is None, "空白处 step_at 返回 None")

events: list = []
clicks: list = []
view.step_context_requested.connect(lambda s, p: events.append((s, p)))
view.step_clicked.connect(lambda s: clicks.append(s.title))

# 先选中根节点，验证右键会把命中行设为当前行（后续插入/查看任务都以它为准）
view.setCurrentIndex(model.index(0, 0))
ok(view.currentIndex().row() == 0, "预置：当前行是根节点")

QApplication.sendEvent(
    view.viewport(),
    QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse, pos_a, view.viewport().mapToGlobal(pos_a)
    ),
)
ok(len(events) == 1, "发到 viewport 的右键事件恰好触发一次 step_context_requested")
ok(events[0][0].title == "步骤甲", "信号携带的是命中行的步骤")
ok(isinstance(events[0][1], QPoint), "信号携带全局坐标（QPoint）")
ok(clicks == [], "右键不触发 step_clicked")
ok(view.currentIndex() == child_a, "右键把命中行设为当前行（后续操作以它为准）")
ok(events[0][1] == view.viewport().mapToGlobal(pos_a), "信号坐标是 viewport 系转出的全局坐标")

QApplication.sendEvent(
    view,
    QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse, pos_a, view.viewport().mapToGlobal(pos_a)
    ),
)
ok(len(events) == 1, "发到 view 本身的右键事件不再触发（只认 viewport）")

events.clear()
QApplication.sendEvent(
    view.viewport(),
    QContextMenuEvent(
        QContextMenuEvent.Reason.Mouse, QPoint(394, 294),
        view.viewport().mapToGlobal(QPoint(394, 294)),
    ),
)
ok(events == [], "空白处右键不发信号（step_at 为 None 直接返回）")

QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                 Qt.KeyboardModifier.NoModifier, pos_a)
ok(clicks == ["步骤甲"], "左键恰好触发一次 step_clicked")
QTest.mouseClick(view.viewport(), Qt.MouseButton.RightButton,
                 Qt.KeyboardModifier.NoModifier, pos_a)
ok(clicks == ["步骤甲"], "右键仍不触发 step_clicked")

# 菜单清单
ok(
    [k for k, _ in CONTEXT_ACTIONS]
    == ["add_task", "insert_task", "delete_task", "create_subproject", "add_plugin", "predefined_tasks", "view_task", "skill_list", "add_dir", "usage"],
    "CONTEXT_ACTIONS 十项顺序与需求文档一致（含创建子项目）",
)
ok(
    [label for _, label in CONTEXT_ACTIONS]
    == ["添加任务", "插入任务", "删除任务", "创建子项目", "🧩 添加插件", "预定义工作流", "👁 查看任务", "📋 技能列表", "📁 添加附加目录", "💰 token消费"],
    "十项菜单中文标签逐字一致",
)
ok(all(CONTEXT_HINTS.get(k) for k, _ in CONTEXT_ACTIONS), "每项都有悬停说明")
ok("add_skill" not in dict(CONTEXT_ACTIONS) and "add_skill" not in CONTEXT_HINTS,
   "「添加技能」在清单与说明里都不复存在")

fired: list = []
# 注意 `triggered` 带 checked 参数：handler 必须显式吃掉它，否则 key 会被覆盖成 False
# （生产代码里的 `lambda: self._on_tree_xxx()` 是零参 lambda，PyQt 不会传参）
menu = build_menu(
    view, {k: (lambda _checked=False, key=k: fired.append(key)) for k, _ in CONTEXT_ACTIONS}
)
ok(len(menu.actions()) == 10, "菜单恰好 10 个动作")
ok([a.data() for a in menu.actions()] == [k for k, _ in CONTEXT_ACTIONS],
   "动作 data 键与清单同序")
ok([a.text() for a in menu.actions()] == [label for _, label in CONTEXT_ACTIONS],
   "动作文字与清单一致")
ok(menu.toolTipsVisible(),
   "主菜单打开 toolTipsVisible（QMenu 默认不显示 tooltip，CONTEXT_HINTS 才可见）")
for action in menu.actions():
    action.trigger()
ok(fired == [k for k, _ in CONTEXT_ACTIONS], "逐项触发各命中自己的 handler（同序）")

empty_menu = build_menu(view, {})
ok(len(empty_menu.actions()) == 10, "缺 handler 时菜单项仍在（结构恒定）")
ok(not any(a.isEnabled() for a in empty_menu.actions()), "缺 handler 的项全部置灰")
for action in empty_menu.actions():  # 触发禁用项不崩、无副作用
    action.trigger()
ok(True, "触发禁用项不崩")

# ---- 子菜单：装了 submenu 的项改用子菜单，不因缺 handler 被误灰 ----
sub_fired: list = []
menu_sub = build_menu(
    view,
    {"view_task": lambda: sub_fired.append("view_task")},
    {"add_plugin": lambda sub: build_plugin_submenu(sub, sub_fired.append)},
)
by_key = {a.data(): a for a in menu_sub.actions()}
ok(by_key["add_plugin"].menu() is not None, "装配了 submenu 的项挂上子菜单")
ok(by_key["add_plugin"].isEnabled(), "有子菜单的项不因缺 handler 被置灰")
ok(by_key["skill_list"].menu() is None and not by_key["skill_list"].isEnabled(),
   "未装配 submenu 的项仍按缺 handler 置灰")
# 子菜单结构 = [❓ 帮助, 分隔线, 插件名…]：第 3 条模板名在动作位 4
next(action for action in by_key["add_plugin"].menu().actions()
     if action.data() == TEMPLATES[2].name).trigger()
ok(sub_fired == [TEMPLATES[2].name], "子菜单项触发回传到宿主（就是第 3 条模板名）")

# ---- 插件子菜单：帮助入口 + 名称下方的功能说明 ----
picked_names: list = []
help_fired: list = []
sub_plugin = QMenu(view)
build_plugin_submenu(sub_plugin, picked_names.append, lambda: help_fired.append(1))
acts = sub_plugin.actions()
ok(acts[0].text() == "❓ 插件使用帮助…" and acts[0].data() == "plugin_help",
   "插件子菜单首项是「❓ 插件使用帮助…」入口")
ok(acts[1].isSeparator(), "帮助入口与插件清单之间是分隔线")
ok(sub_plugin.toolTipsVisible(),
   "插件子菜单打开 toolTipsVisible（QMenu 默认不显示 tooltip，说明不可见）")
name_acts = acts[2::2]
description_acts = acts[3::2]
ok([a.text() for a in name_acts] == [t.name for t in TEMPLATES],
   "插件名称数量与顺序同 TEMPLATES")
ok([a.text() for a in description_acts] == [t.menu_description for t in TEMPLATES],
   "每个插件名下方都有简短功能说明")
ok(all(a.property('pluginMenuDescription') and not a.isEnabled() and
       a.defaultWidget().objectName() == 'mutedText' for a in description_acts),
   "说明行不参与选择，使用全局次要文字样式")
ok(all(a.toolTip() == f"{t.summary}\n\n{t.usage}" for a, t in zip(name_acts, TEMPLATES)),
   "每个插件项 tooltip = 说明 + 用法（完整配置不塞进菜单）")
ok(all(a.data() == t.name for a, t in zip(name_acts, TEMPLATES)),
   "插件项 data = 模板名")
acts[0].trigger()
ok(help_fired == [1], "「❓ 插件使用帮助…」回传 on_help")
for action in name_acts:
    action.trigger()
ok(picked_names == [t.name for t in TEMPLATES], "逐项触发各回传自己的模板名（同序）")

sub_plugin_nohelp = QMenu(view)
build_plugin_submenu(sub_plugin_nohelp, lambda n: None)
ok(sub_plugin_nohelp.actions()[0].isEnabled() is False,
   "on_help 缺省时帮助入口置灰（结构恒定，不消失）")

ok(all(t.usage.strip() for t in TEMPLATES),
   "全部模板都配了用法说明（usage 非空，帮助内容不缺项）")

# ---- ❓ 插件使用帮助对话框（右键菜单与「帮助」菜单共用同一份）----
from ui.components.plugin_help_dialog import PluginHelpDialog  # noqa: E402

help_dlg = PluginHelpDialog(view)
ok(help_dlg.plugin_names() == [t.name for t in TEMPLATES],
   "帮助对话框左列覆盖全部插件（与 TEMPLATES 同序）")
ok(help_dlg.current_template().name == TEMPLATES[0].name, "默认选中首个插件")
ok(help_dlg.usage_text() == TEMPLATES[0].usage
   and help_dlg.fence_text() == TEMPLATES[0].fence,
   "右侧 = 当前插件的用法说明 + 围栏原文（与模板逐字同源）")
help_dlg.select_plugin("flowref")
ok(help_dlg.current_template().name == "flowref"
   and help_dlg.fence_text() == template_for("flowref").fence,
   "select_plugin 切换右侧内容（按名选中）")
help_dlg.select_plugin("不存在的插件")
ok(help_dlg.current_template().name == "flowref", "未知名忽略（选中态不变）")

# ---- 场景示例 + 源码/渲染切换查看（用户拍板「帮助里要把各种使用场景也加上
# ——- 各场景下如何使用……应要给出文本和渲染切换查看」）----
from core.md_plugins.scenarios import scenarios_for  # noqa: E402

ok(all(len(scenarios_for(t.name)) >= 1 for t in TEMPLATES),
   "全部插件都配了使用场景示例（scenarios 无缺项）")
_fc_titles = [s.title for s in scenarios_for("flowchart")]
ok(any("定义" in t for t in _fc_titles)
   and any("tasklist" in t or "任务列表" in t for t in _fc_titles)
   and any("正文" in t or "直接引用" in t for t in _fc_titles)
   and any("状态" in t for t in _fc_titles),
   "flowchart 场景覆盖 定义/tasklist 调用/正文直接引用/查看状态（用户点名的四类）")


class _FakeHelpPreview(QWidget):
    """MarkdownPreview 桩：只记录 set_markdown 调用（离屏防 WebEngine）。"""

    def __init__(self):
        super().__init__()
        self.fed: list[str] = []

    def set_markdown(self, text, *args, **kwargs):
        self.fed.append(text)


_help_previews: list[_FakeHelpPreview] = []


def _fake_help_factory():
    p = _FakeHelpPreview()
    _help_previews.append(p)
    return p


help_dlg2 = PluginHelpDialog(view, preview_factory=_fake_help_factory)
ok(_help_previews == [], "帮助对话框构造零 WebEngine（渲染页惰性：工厂零调用）")
ok(help_dlg2.detail_tabs.currentIndex() == 0, "默认落在「📖 使用场景」页")
help_dlg2.select_plugin("flowchart")
ok(help_dlg2.scenario_titles() == _fc_titles
   and help_dlg2.scenario_text() == scenarios_for("flowchart")[0].md,
   "场景页 = 场景下拉 + 源码页默认显示首个场景全文")
help_dlg2.scenario_toggle_btn.click()
ok(len(_help_previews) == 1 and help_dlg2.scenario_stack.currentIndex() == 1
   and help_dlg2.scenario_toggle_btn.text() == "📝 源码",
   "首次切渲染 → 工厂建页 + 切页 + 按钮显示目标「📝 源码」")
ok(_help_previews[0].fed
   and _help_previews[0].fed[-1] == scenarios_for("flowchart")[0].md,
   "切到渲染页即喂入当前场景文档")
help_dlg2.select_scenario(_fc_titles[1])
ok(help_dlg2.scenario_text() == scenarios_for("flowchart")[1].md
   and _help_previews[0].fed[-1] == scenarios_for("flowchart")[1].md,
   "渲染模式下切场景实时喂渲染页（渲染态不丢）")
help_dlg2.scenario_toggle_btn.click()
ok(help_dlg2.scenario_stack.currentIndex() == 0
   and help_dlg2.scenario_toggle_btn.text() == "👁 渲染",
   "切回源码页（按钮回到「👁 渲染」）")
help_dlg2.select_plugin("inout")
ok(help_dlg2.scenario_titles() == [s.title for s in scenarios_for("inout")],
   "切插件重载场景下拉（数据随模板换）")
help_dlg2.scenario_toggle_btn.click()
ok(len(_help_previews) == 1
   and _help_previews[0].fed[-1] == scenarios_for("inout")[0].md,
   "再切渲染复用同一渲染页（工厂仍只调一次）")
help_dlg2.select_plugin("output")
ok(help_dlg2.fence_text() == template_for("output").fence,
   "场景页为默认页时模板原文仍随选择更新（fence 数据同源）")
help_dlg2.select_scenario("不存在的场景")
ok(help_dlg2.scenario_text() == scenarios_for("output")[0].md,
   "未知场景标题忽略（显示态不变）")

# ---- 技能多选对话框：勾选态 = 本次生效技能，可一次勾/取消多个 ----
applied: list = []
picker = SkillsPickerDialog(
    view, ["s1", "s2", "s3"], ["s1"], lambda: applied.append("edit")
)
ok(picker.windowTitle().startswith("可用技能"), "技能对话框标题（临时语义）")
item_texts = [picker._list.item(i).text() for i in range(picker._list.count())]
ok(item_texts == ["s1", "s2", "s3"], "对话框列出全部已配置技能")
item_states = [picker._list.item(i).checkState() for i in range(picker._list.count())]
ok(item_states == [Qt.CheckState.Checked, Qt.CheckState.Unchecked, Qt.CheckState.Unchecked],
   "初始勾选态 = 本次生效技能（_skills_for_run）")
picker.applied.connect(applied.append)
# 一次取消 s1、勾上 s2 与 s3 → 确定后**一次**回传全部改动
# （旧子菜单时代 QMenu 点完即收，一次只能动一个——用户要求改多选）
for i in (1, 2):
    picker._list.item(i).setCheckState(Qt.CheckState.Checked)
picker._list.item(0).setCheckState(Qt.CheckState.Unchecked)
ok(picker.checked_skills() == ["s2", "s3"], "checked_skills 保持列表原序")
picker._on_ok()
ok(applied[-1] == ["s2", "s3"], "多改动经 applied 信号一次回传（确定）")

picker_all = SkillsPickerDialog(view, ["a", "b", "c"], ["a"])
picker_all._set_all_checked(False)
ok(picker_all.checked_skills() == [], "全不选：一次清空全部勾选")
picker_all._set_all_checked(True)
ok(picker_all.checked_skills() == ["a", "b", "c"], "全选：一次勾上全部技能")
picker_all._search.setText(" B ")
ok(picker_all._list.item(0).isHidden() and not picker_all._list.item(1).isHidden(),
   "搜索忽略大小写与首尾空格，只显示匹配技能")
ok(picker_all.checked_skills() == ["a", "b", "c"],
   "搜索不丢失隐藏项的选择，应用仍包含完整勾选结果")
picker_all._search.clear()
ok(all(not picker_all._list.item(i).isHidden() for i in range(3)),
   "清除搜索后恢复完整列表")

applied_reset: list = []
picker_reset = SkillsPickerDialog(view, ["x"], ["x"])
picker_reset.applied.connect(applied_reset.append)
picker_reset._on_reset()
ok(applied_reset == [None], "「♻ 恢复默认」回传 None（清除临时覆盖，回配置层）")

picker_cancel = SkillsPickerDialog(view, ["x"], [])
fired_cancel: list = []
picker_cancel.applied.connect(fired_cancel.append)
picker_cancel.reject()
ok(fired_cancel == [], "取消/Esc 不发 applied（不动任何状态）")

picker_empty = SkillsPickerDialog(view, [], [])
ok(picker_empty._list.count() == 1
   and "未启用技能" in picker_empty._list.item(0).text()
   and not (picker_empty._list.item(0).flags() & Qt.ItemFlag.ItemIsUserCheckable),
   "无已配置技能 → 一条不可勾选的占位行，而不是空列表")
picker_empty._set_all_checked(True)
ok(picker_empty.checked_skills() == [], "占位行不被全选误勾")

edit_fired: list = []
picker_edit = SkillsPickerDialog(view, ["x"], ["x"], lambda: edit_fired.append(1))
edit_btn = next(
    b for b in picker_edit.findChildren(QPushButton) if b.text().startswith("⚙️"))
edit_btn.click()
ok(edit_fired == [1], "「⚙️ 在 AI 配置中编辑…」回传 on_edit（零参语义）")
picker_noedit = SkillsPickerDialog(view, ["x"], ["x"])
edit_btn_off = next(
    b for b in picker_noedit.findChildren(QPushButton) if b.text().startswith("⚙️"))
ok(edit_btn_off.isEnabled() is False, "on_edit 缺省时编辑入口置灰（结构恒定）")

# ============================================================
# B. 插入语义
# ============================================================
print("=== B. 插入语义 ===")
proj = os.path.join(_TMP, "insert_proj")
os.makedirs(proj, exist_ok=True)
sched = os.path.join(proj, "schedule.md")
open(sched, "w", encoding="utf-8").close()  # 空文件

tpl = template_for("flowchart_ai")
fence, anchor = tpl.fence, tpl.anchor

editor = ScheduleEditor()
skill_requests = []
editor.skills_picker_requested.connect(lambda: skill_requests.append(True))
before_skill_pick = editor.editor_text
next(b for b in editor.findChildren(QPushButton) if b.text() == "🛠️ SKILL").click()
ok(skill_requests == [True] and editor.editor_text == before_skill_pick,
   "SKILL 按钮请求临时会话选择，不插入正文标记")
root_step = WorkStep(level=0, title="根", content=[])
editor.set_step(root_step, sched)
ok(editor._caret_active is False, "刚 set_step 时 _caret_active 为 False（走文末追加）")
ok(editor.detail_edit.toPlainText() == "", "空 schedule.md → 编辑区为空")

editor.insert_plugin_template(fence, anchor)
ok(editor.detail_edit.toPlainText() == fence, "空文档插入 == 模板原文逐字相同")
ok(editor.detail_tabs.currentIndex() == 0, "插入前切回「📝 源码」页（渲染页在前台也可见）")
ok(editor.detail_edit.textCursor().selectedText() == anchor, "插入后 anchor 被选中")
with open(sched, "r", encoding="utf-8") as f:
    ok(f.read() == "", "插入不落盘（文件仍为空，由用户按 💾 决定）")

# 非空文档、末尾无换行 → 补空行分隔
editor2 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("# 标题\n内容")
editor2.set_step(root_step, sched)
editor2.insert_plugin_template(fence)
text = editor2.detail_edit.toPlainText()
ok(text.startswith("# 标题\n内容"), "非空文档原内容完整保留")
ok(text.endswith("\n\n" + fence), "末尾无换行 → 补一个空行再插模板")

# 非空文档、末尾单换行 → 只补一个换行（不重复）
editor3 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("# 标题\n内容\n")
editor3.set_step(root_step, sched)
editor3.insert_plugin_template(fence)
ok(editor3.detail_edit.toPlainText() == "# 标题\n内容\n\n" + fence,
   "末尾单换行 → 只补一个换行（不吞也不重复）")

# 光标在非空行中间 → 落到下一行、原行完整
editor4 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("# 标题\nABCD\n尾行\n")
editor4.set_step(root_step, sched)
editor4.detail_edit.setPlainText("# 标题\nABCD\n尾行\n")
cur = editor4.detail_edit.textCursor()
cur.setPosition(6)  # "ABCD" 行内（"# 标题\n" 之后的字符 AB 之间）
editor4.detail_edit.setTextCursor(cur)
ok(editor4._caret_active is True, "用户动过光标 → _caret_active 为 True（走光标插入）")
editor4.insert_plugin_template("```wsl\necho hi\n```")
lines = editor4.detail_edit.toPlainText().split("\n")
ok(lines[0] == "# 标题", "光标所在行的上一行不受影响")
ok(lines[1] == "ABCD", "光标所在行原样完整（插入落到下一行）")
ok(lines[2] == "```wsl", "模板插到光标所在行的下一行")
ok("尾行" in lines and lines.index("尾行") > 2, "后续内容仍在模板之后")

# 光标在空白行 → 原地插入、不额外空行
editor5 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("X\n\nY\n")
editor5.set_step(root_step, sched)
cur = editor5.detail_edit.textCursor()
cur.setPosition(2)  # 空行的行首
editor5.detail_edit.setTextCursor(cur)
editor5.insert_plugin_template("```gitbash\nls\n```")
ok(editor5.detail_edit.toPlainText() == "X\n```gitbash\nls\n```\nY\n",
   "光标在空白行 → 原地插入（不产生新空行）")

# 老路径 _insert_at_cursor 仍插入且返回 cursor（🛠️ SKILL / 📚 LESSON 不回归）
editor6 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("内容\n")
editor6.set_step(root_step, sched)
returned = editor6._insert_at_cursor(">>> 占位")
ok(returned is not None and hasattr(returned, "position"), "_insert_at_cursor 仍返回 cursor")
ok(editor6.detail_edit.toPlainText() == "内容\n>>> 占位\n",
   "_insert_at_cursor 语义不变（有字行 → 另起一行插，原末尾换行保留）")

# 无当前步骤 / 空模板 → 安全 no-op
fresh = ScheduleEditor()
fresh.insert_plugin_template(fence)
ok(fresh.detail_edit.toPlainText() == "", "没有当前步骤时插入是 no-op")
editor3.insert_plugin_template("")
ok(editor3.detail_edit.toPlainText() == "# 标题\n内容\n\n" + fence,
   "空模板不改变文档")

# ---- 源码/渲染单页化（双标签合并为一个渲染页 + 切换按钮 + Ctrl+S）----
ed7 = ScheduleEditor()
with open(sched, "w", encoding="utf-8") as f:
    f.write("# 标题\n内容\n")
ed7.set_step(root_step, sched)
ok(ed7.detail_tabs.currentIndex() == 1,
   "单页化：默认落在渲染页（用户只看渲染，源码经切换进入）")
ok(ed7.detail_tabs.tabBar().isHidden(),
   "标签栏隐藏（切换走「📋 会话管理」左侧的「源码/渲染切换」按钮）")
ok(ed7.is_source_view() is False, "is_source_view() 默认 False（渲染）")
modes: list = []
ed7.view_mode_changed.connect(modes.append)
ok(ed7.toggle_view() is True and ed7.detail_tabs.currentIndex() == 0,
   "toggle_view() 切到源码页（返回 True = 源码）")
ok(modes == [True], "切页经 view_mode_changed 广播（宿主同步切换按钮文案）")
ok(ed7.toggle_view() is False and ed7.detail_tabs.currentIndex() == 1,
   "再切回渲染页（返回 False = 渲染）")
ok(modes == [True, False], "切回渲染也广播（False = 渲染）")
modes.clear()
ed7.insert_plugin_template("```gitbash\nls\n```")
ok(ed7.detail_tabs.currentIndex() == 0 and modes == [True],
   "插入插件自动切到源码视图并广播（用户能看到刚插的内容、按钮换文案）")

# Ctrl+S 也保存（焦点在编辑器区域内任意位置都触发；渲染页另有 eventFilter 路径）
from PyQt6.QtGui import QKeySequence  # noqa: E402
with open(sched, "w", encoding="utf-8") as f:
    f.write("")
ed8 = ScheduleEditor()
ed8.set_step(root_step, sched)
ed8.detail_edit.setPlainText("# Ctrl+S 改动\n")
ok(ed8._save_shortcut.key() == QKeySequence.StandardKey.Save
   and ed8._save_shortcut.context() == Qt.ShortcutContext.WidgetWithChildrenShortcut,
   "Ctrl+S 快捷键挂在编辑器上（WidgetWithChildrenShortcut：源码页/按钮栏/渲染页都吃）")
ed8._save_shortcut.activated.emit()
with open(sched, "r", encoding="utf-8") as f:
    ok(f.read() == "# Ctrl+S 改动\n", "Ctrl+S 触发保存（activated 与按键同路）")

# ============================================================
# C. 对话框 / 视图
# ============================================================
print("=== C. 对话框 / 视图 ===")

# ---- 「查看任务」= 只看当前步骤贡献的两段（与 _build_ai_prompt 同源）----
_STEP_TEXT = (
    "# 步骤甲\n"
    "@SKILLS s1,s2\n"
    "做甲的事情\n\n"
    "#### 📋 任务列表\n- [ ] 甲任务\n<!-- /tasks -->\n\n"
    "```flowchart_ai { name: \"甲的流程\" }\n[ ] 构建: 编译\n构建 --> 测试\n[ ] 测试: 跑用例\n```\n"
)


class _EditorStub:
    """只补 `_build_step_ai_parts` 用到的两个属性（不建真编辑器）。"""

    def __init__(self, step, text):
        self.current_step = step
        self.editor_text = text


class _PanelStub:
    """借用真实 `_process_step_content`（不实例化 StartWorkPanel，太重）。"""

    _process_step_content = start_work.StartWorkPanel._process_step_content

    def __init__(self, editor):
        self.editor = editor


step_a = WorkStep(level=1, title="步骤甲", content=_STEP_TEXT.splitlines())
parts = start_work.StartWorkPanel._build_step_ai_parts(
    _PanelStub(_EditorStub(step_a, _STEP_TEXT)), step_a
)
# 待确认答复段不再出现在「查看任务」里（所见即所发）：用户拍板非阻塞卡片的
# 答复只能由「▶ 立即处理」主动注入，普通 run 提示词不带该段 → 这里只剩两段。
ok(len(parts) == 2, "查看任务：步骤贡献两段（正文 / 任务列表；答复段已随自动注入路径删除）")
ok([p["label"][:1] for p in parts] == ["①", "②"]
   and "正文" in parts[0]["label"] and "任务列表" in parts[1]["label"],
   "查看任务：两段标签固定（正文 / 任务列表）")
ok(all("待确认" not in p["label"] for p in parts),
   "查看任务：不含待确认答复段（只能由 ▶ 立即处理主动触发，勿回退成三段）")
body = parts[0]["text"]
ok("做甲的事情" in body, "① 正文含步骤内容")
ok("@SKILLS" not in body and "相关技能" in body, "① 正文里 @SKILLS 已展开成技能行")
ok("#### 📋 任务列表" not in body and "甲任务" not in body,
   "① 正文已剥离任务章节（避免与②重复注入）")
ok("flowchart_ai" not in body and "构建" not in body, "① 正文已剥离流水线围栏")
ok("甲任务" in parts[1]["text"], "② 任务列表按 AI 版给出（未解决项在）")
# 流水线不进提示词（用户明确要求）：任何一段都不含流程定义/调用处清单
ok(all("flowchart_ai" not in p["text"] and "甲的流程" not in p["text"]
       and "构建" not in p["text"] for p in parts),
   "查看任务：任何一段都不含流水线（定义/清单不投递，由宿主本地执行）")
ok(all(int(p["tokens"]) >= 0 for p in parts) and all("hint" in p for p in parts),
   "查看任务：每段都带 token 估算与空段提示语")

empty_parts = start_work.StartWorkPanel._build_step_ai_parts(
    _PanelStub(_EditorStub(None, "")), None
)
ok(len(empty_parts) == 2 and all(not p["text"] for p in empty_parts),
   "查看任务：没有步骤时两段都为空（不崩）")

svd = StepAIViewDialog()
svd.set_step("步骤甲", 1, parts)
first, second = (svd.part_list.visualItemRect(svd.part_list.item(i)) for i in range(2))
ok(first.height() >= 52 and second.top() - first.bottom() - 1 >= 4,
   "查看任务：标题与用量分两行，两个选项间留出真实间隔")
ok(svd.part_count() == 2, "查看任务：左列两条 = 两段")
ok(all("tok" in lbl for lbl in svd.part_labels()), "查看任务：每条标签带 token 数")
ok("步骤：# 步骤甲" in svd.step_label.text(), "查看任务：标题行给出层级与步骤名")
ok(svd.total_tokens() == sum(int(p["tokens"]) for p in parts),
   "查看任务：合计 token == 两段之和")
ok("做甲的事情" in svd.current_text(), "查看任务：默认显示①正文的**原文**")
svd.part_list.setCurrentRow(1)
ok("甲任务" in svd.current_text(), "查看任务：切到② → 右侧换成任务列表原文")
svd.set_step("步骤乙", 2, empty_parts)
ok("## 步骤乙" in svd.step_label.text(), "查看任务：换步骤后标题跟着换（层级 =2）")
svd.part_list.setCurrentRow(0)
ok("没有" in svd.current_text(), "查看任务：空段给出提示语而不是空白")

# ---- 设置页·插件模板查看器（只读全文，不实例化任何渲染器）----
ptv = PluginTemplatesView()
ok(ptv.template_list.count() == len(TEMPLATES), "插件模板查看：行数 == TEMPLATES 条数")
ok(ptv.preview_text() == TEMPLATES[0].fence, "插件模板查看：默认预览 == 首条模板原文")
ok(ptv.selected_template() is not None
   and ptv.selected_template().name == TEMPLATES[0].name,
   "插件模板查看：selected_template 与预览一致")
ptv.template_list.setCurrentRow(2)
ok(ptv.preview_text() == TEMPLATES[2].fence, "插件模板查看：切换行 → 预览跟着换")
ok(ptv.preview_edit.minimumHeight() >= 200, "插件模板查看：预览框够高（原文看得全）")
ok(all(t.name in ptv.template_list.item(i).text()
       for i, t in enumerate(TEMPLATES)),
   "插件模板查看：每行都带名称（名称 + 一句话说明）")

usage_dir = os.path.join(_TMP, "usage_proj")
os.makedirs(usage_dir, exist_ok=True)
ud = UsageDialog(usage_dir)
ok(ud.row_count() == 0, "token消费：无记录时 0 行不崩")
ok("运行 0 次" in ud.total_text(), "token消费：累计行显示 0 次")
ok("还没有用量记录" in ud.empty_label.text(), "token消费：空态给出提示与文件路径")

for i in (1, 2):
    ai_usage.append_usage(
        usage_dir,
        ai_usage.make_record(
            {"model": "m", "input_tokens": 100 * i, "output_tokens": 10 * i,
             "cache_read_tokens": 50, "cache_creation_tokens": 5, "num_turns": i},
            step=f"步骤{i}", cost_usd=0.5, cost_basis="配置单价计算",
        ),
    )
ud.refresh()
ok(ud.row_count() == 2, "token消费：两次 append → 明细 2 行")
ok([ud.table.horizontalHeaderItem(i).text() for i in range(len(USAGE_COLUMNS))]
   == USAGE_COLUMNS, "token消费：表头与 USAGE_COLUMNS 一致")
agg = ai_usage.aggregate(ai_usage.read_usage(usage_dir))
ok(f"运行 {agg['runs']} 次" in ud.total_text(), "token消费：累计行与 aggregate 同口径")
ok(f"{agg['total_input_tokens']:,}" in ud.total_text(),
   "token消费：累计输入含新增+缓存读写")
ok(ud.table.item(0, 3).text() == f"{100:,}", "token消费：首行输入列格式化")
ok(ud.table.item(0, USAGE_COLUMNS.index("单价来源")).text() == "配置单价计算", "token消费：单价来源列透出")

# ============================================================
# D. 源码断言（接线不回归）
# ============================================================
print("=== D. 源码断言 ===")
src = read_src("ui/start_work.py")
_run_body = func_src(src, "_run_ai_with_prompt")
cost_at = _run_body.index('if extra_args.get("cost"):')
build_at = _run_body.index("self._build_ai_prompt(")
ok(cost_at < build_at,
   "/cost 提前返回在首次 _build_ai_prompt( 调用之前（否则会真跑一次 AI）")
ok("return" in _run_body[cost_at:build_at], "/cost 分支里直接 return（不再往下走）")

sks_body = func_src(src, "_skills_for_run")
reads = re.findall(r"self\._temp_skills(?!\s*[:=])", src)
in_helper = re.findall(r"self\._temp_skills(?!\s*[:=])", sks_body)
ok(len(reads) == len(in_helper) == 2,
   f"self._temp_skills 的读取全部落在 _skills_for_run 里（全文件 {len(reads)} 处）")
ok("self._temp_skills is not None" in sks_body,
   "_skills_for_run 是唯一的临时技能读取点（run 与快照都经它，天然一致）")
run_body = func_src(src, "_run_ai_with_prompt")
dispatch_body = func_src(src, "_dispatch_ai_run")
snap_body = func_src(src, "_assemble_context_snapshot")
# 真实 run 的路径是 _run_ai_with_prompt → _dispatch_ai_run（流水线节点也走后者），
# 技能解析落在共用的 _dispatch_ai_run 里，故两处都要接上才算「真实 run 生效」
ok("self._skills_for_run(" in dispatch_body,
   "真实 run 走 _skills_for_run（临时技能生效）")
ok("self._dispatch_ai_run(" in run_body,
   "_run_ai_with_prompt 仍经 _dispatch_ai_run（与流水线节点共用同一发 run 路径）")
ok("self._skills_for_run(" in snap_body,
   "查看任务的组装走同一函数（所见即所发，与 run 一致）")

temp_body = code_only(func_src(src, "_on_temp_skills_changed"))
for bad in ("save_config", ".save(", "json.dump", "open("):
    ok(bad not in temp_body, f"临时技能不落盘：_on_temp_skills_changed 里没有 {bad}")

ctx_body = code_only(func_src(src, "_on_tree_context_menu"))
ok("current_step is not step" in ctx_body and "_on_step_clicked(step)" in ctx_body,
   "右键时只在「当前编辑的不是该步骤」才切步骤（不丢未保存改动）")
ok(ctx_body.index("current_step is not step") < ctx_body.index("_on_step_clicked(step)"),
   "守卫在前、切换在后")
ok("viewport" not in ctx_body and "mapToGlobal" not in ctx_body,
   "坐标已由控件侧 mapToGlobal（start_work 不再自己转坐标）")

# 漂移守卫：菜单项由「直接 handler」+「子菜单」两部分装配，两边合起来必须**恰好**
# 覆盖 CONTEXT_ACTIONS 的全部键（多一个少一个都会红）。
h_body = ctx_body[ctx_body.index("handlers = {"):ctx_body.index("submenus = {")]
s_body = ctx_body[ctx_body.index("submenus = {"):]
handler_keys = re.findall(r'"(\w+)": lambda', h_body)
submenu_keys = re.findall(r'"(\w+)": lambda', s_body)
ok(sorted(handler_keys + submenu_keys) == sorted(k for k, _ in CONTEXT_ACTIONS),
   f"菜单键 = handlers {handler_keys} + submenus {submenu_keys}，与 CONTEXT_ACTIONS 完全对应")
ok(submenu_keys == ["predefined_tasks", "add_plugin"],
   "仅「添加插件」走子菜单（技能列表已改多选对话框 = 直接 handler）")

ok("on_usage=" in dispatch_body, "run_ai 传了 on_usage 回调（用量落盘）")
ok("self._record_usage(" in dispatch_body, "on_usage 指向 _record_usage")
rec_body = func_src(src, "_record_usage")
ok("ai_usage.append_usage(" in rec_body, "_record_usage 追加到 usage.jsonl")
ok("usage_cost(" in rec_body,
   "落盘前按项目单价重算费用（与「用量统计」同口径）")
ok("try" in rec_body and "except" in rec_body, "写盘失败不影响 run（有兜底）")

ok("def _open_ai_config(self, initial_page" in src,
   "_on_ai_config 重构为 _open_ai_config(initial_page)（「技能列表」跳页复用）")
ok('self._open_ai_config("技能")' in src, "「技能列表」跳到 AI 配置的技能页")
ok("editor.insert_plugin_template(" in src, "「添加插件」走 schedule_editor 的插入方法")
ins_tree_body = code_only(func_src(src, "_on_tree_insert_plugin"))
ok("PluginInsertDialog(self, plugin_name=tpl.name," in ins_tree_body
   and "definition_provider=self.editor.definition_document" in ins_tree_body
   and "dlg.exec()" in ins_tree_body,
   "「添加插件」弹引导式填写对话框（不再裸插模板原文）")
ok("template_for(name)" in ins_tree_body,
   "「添加插件」按模板名规范化（别名 → 规范名预选对话框）")
ok("dlg.result_fence()" in ins_tree_body
   and "self.editor.insert_plugin_template(fence, anchor)" in ins_tree_body,
   "确定后插入生成内容（result_fence → insert_plugin_template）")
ok("self._build_step_ai_parts(step)" in code_only(func_src(src, "_on_tree_view_task")),
   "「查看任务」只看当前步骤贡献的两段（整份载荷视图已下线）")
pick_body = code_only(func_src(src, "pick_temp_skills"))
ok("self.editor.skills_picker_requested.connect(self.pick_temp_skills)" in src,
   "SKILL 按钮与右键技能列表接入同一个会话选择入口")
ok("SkillsPickerDialog(" in pick_body
   and "self._configured_skills()" in pick_body
   and "self._skills_for_run()" in pick_body,
   "「技能列表」弹多选对话框（候选 = 配置层，初始勾选 = 当前生效）")
ok('self._open_ai_config("技能")' in pick_body,
   "对话框「在 AI 配置中编辑」跳 AI 配置技能页")
ok("dlg.applied.connect(self._on_skills_picker_applied)" in pick_body
   and "dlg.exec()" in pick_body,
   "确认结果接 _on_skills_picker_applied（右键与代码开发页共用入口）")
skills_applied_body = code_only(func_src(src, "_on_skills_picker_applied"))
ok("self._on_temp_skills_changed(None)" in skills_applied_body
   and "self._on_temp_skills_changed(" in skills_applied_body,
   "多选结果复用 _on_temp_skills_changed（None=恢复默认 / 清单=临时覆盖）")
ok("_on_temp_skill_toggle" not in src,
   "旧的单技能 toggle 处理器已删（子菜单时代的单选语义）")
ok("_on_tree_add_skill" not in src, "「添加技能」处理器已整体删除")
ok("self.work_tree.step_context_requested.connect(self._on_tree_context_menu)" in src,
   "树信号已接到菜单处理器（右键链路闭合）")
ok("build_menu(self.work_tree, handlers, submenus)" in src and "menu.exec(global_pos)" in src,
   "菜单用全局坐标 exec 且带子菜单（右键链路闭合）")
ok("_task_view_dialog" not in src, "旧的整份载荷对话框残留已清干净")

# 源码/渲染单页化 + 「源码/渲染切换」按钮接线（用户要求的三件套）
se_src = read_src("ui/components/schedule_editor.py")
ok("tabBar().setVisible(False)" in se_src and "setCurrentIndex(1)" in se_src,
   "编辑器标签栏隐藏且默认渲染页（双标签合并为单页）")
ok("def toggle_view(" in se_src and "view_mode_changed = pyqtSignal(bool)" in se_src,
   "编辑器提供 toggle_view + view_mode_changed（切换按钮的数据源）")
ok("QShortcut(QKeySequence.StandardKey.Save" in se_src
   and "WidgetWithChildrenShortcut" in se_src,
   "编辑器挂 Ctrl+S 保存快捷键（含子控件焦点）")
ok("self.view_toggle_btn = bind(QPushButton()" in src
   and "insert_leading_widget(self.view_toggle_btn)" in src,
   "「源码/渲染切换」按钮插在 AI 面板最前（「📋 会话管理」左侧）")
ok("self.editor.view_mode_changed.connect(self._sync_view_toggle_btn)" in src
   and "self.editor.toggle_view()" in code_only(func_src(src, "_on_view_toggle_clicked")),
   "切换按钮与编辑器双向接线（点击切换 / 编辑器内部切页同步按钮文案）")

# 💀 强制停止按钮已删（单一 ⏹️ 停止入口；client 层强断保留在 stop 内）
aa_src = read_src("ui/components/ai_assistant.py")
ok("force_stop" not in aa_src and "force_kill_claude" not in aa_src,
   "AI 面板无 💀 强杀残留（温和 stop 内部 join 超时本就升级强断）")

# 前提守卫：段切分（context_breakdown 的 split_markdown_sections）
# **只认标题行**，首个标题之前的前言不算任何段。真实两个 prompt 都以标题开头
# （用户提示词 `## 用户请求` / `## 当前任务步骤：…`，系统提示词 `--- xxx ---`），
# 故不会丢内容；一旦有人把开头改成散文，这里就会红——避免「查看任务」静默少一段。
user_body = func_src(src, "_build_ai_prompt")
first_append = re.search(r"prompt_parts\.append\(\s*(f?\"[^\"]*\")", user_body).group(1)
ok(first_append.lstrip('f"').startswith("## "),
   f"用户提示词以 ## 标题开头（{first_append[:20]}…）")
ok("## 当前任务步骤：" in user_body and "## 针对上述任务的补充要求" in user_body,
   "用户提示词的其余段也都是 ## 标题（段切分认得）")
sys_body = func_src(src, "_build_system_prompt")
sys_first = re.search(r"prompt_parts\.append\(\s*(f?\"[^\"]*\")", sys_body).group(1)
ok("---" in sys_first, f"系统提示词以 --- 段名 --- 开头（{sys_first[:24]}…）")
ok('"--- 项目信息 ---"' in sys_body and "---------- 项目规格" in sys_body,
   "系统提示词各段都是 --- 段名 --- 形态")

mw = read_src("ui/main_window.py")
ok("on_usage=on_usage" in mw, "main_window.run_ai → ctx.begin_run 仍透传 on_usage")
ok("if rs.on_usage is not None:" in mw and "rs.on_usage(usage)" in mw,
   "main_window._handle_ai_usage 末尾仍回调用量回调（唯一入口，RunState 版）")

# 插件使用帮助：两个入口（右键菜单 / 「帮助」菜单）共用主窗一份实例
help_body = code_only(func_src(src, "_on_tree_plugin_help"))
ok("show_plugin_help()" in help_body,
   "右键「❓ 插件使用帮助」转主窗 show_plugin_help（两入口共用一份）")
ok("build_plugin_submenu(" in s_body and "self._on_tree_plugin_help" in s_body,
   "「添加插件」子菜单装配时接了帮助入口")
ok('bind(QAction(self), "📖 围栏插件使用帮助")' in mw and "act_plugin_help.triggered.connect(self.show_plugin_help)" in mw,
   "「帮助」菜单加了围栏插件使用帮助入口")
show_help_body = code_only(func_src(mw, "show_plugin_help"))
ok("PluginHelpDialog(self)" in show_help_body and "self._plugin_help_dialog" in show_help_body,
   "主窗懒持有帮助对话框（非模态可复用，show/raise 复开）")
ok("setToolTipsVisible(True)" in read_src("ui/components/work_tree_menu.py"),
   "菜单显式打开 toolTipsVisible（QMenu 默认不显示，说明才能悬停可见）")

ins_body = code_only(
    func_src(read_src("ui/components/schedule_editor.py"), "insert_plugin_template")
)

ok("hasFocus" not in ins_body, "插入判定不用 hasFocus()（右键后焦点在树上，会永远插到文末）")
ok("_caret_active" in ins_body, "插入判定用 _caret_active 标志")
ok("setCurrentIndex(0)" in ins_body, "插入前切回编辑页")

ok(all(callable(getattr(start_work.StartWorkPanel, n, None)) for n in (
    "_on_tree_context_menu", "_on_tree_insert_plugin", "_on_tree_plugin_help",
    "_on_tree_view_task",
    "_on_tree_add_dir", "_on_tree_usage", "pick_temp_skills",
    "_on_skills_picker_applied",
    "_on_temp_skills_changed", "_record_usage",
    "_skills_for_run", "_configured_skills", "_open_ai_config", "_build_step_ai_parts",
    "_pending_answers_section", "_consume_pending_answers", "handle_pending_answers",
)), "StartWorkPanel 上五个菜单处理器与配套方法都在（接线可调用）")

for rel in (
    "ui/components/plugin_templates_view.py",
    "ui/components/plugin_insert_dialog.py",
    "ui/components/plugin_help_dialog.py",
    "ui/components/step_ai_view_dialog.py",
    "ui/components/notification_placement.py",
    "ui/components/usage_dialog.py",
    "ui/components/work_tree_menu.py",
    "ui/components/skills_picker_dialog.py",
    "core/ai_module/ai_usage.py",
    "core/md_plugins/templates.py",
    "core/md_plugins/scenarios.py",
):
    body = code_only(read_src(rel))
    if rel.endswith(("plugin_insert_dialog.py", "plugin_help_dialog.py")):
        # 渲染页 = 源码/渲染双模式（插入对话框底部预览 / 帮助对话框场景页），
        # 渲染页是真正的 MarkdownPreview 但经 preview_factory **惰性创建**——
        # markdown_preview 只许出现在 _default_preview 工厂体内（离屏测试传
        # Fake 桩，构造零 WebEngine）；QWebEngine 仍然一个字都不许有
        ok("QWebEngine" not in body
           and "from ui.widgets.markdown_preview" not in body.split("def _default_preview")[0],
           f"{rel} 渲染页只经惰性工厂（构造零 WebEngine）")
        continue
    ok("QWebEngine" not in body and "markdown_preview" not in body,
       f"{rel} 零 WebEngine 依赖")

ok("setStyleSheet" not in code_only(read_src("ui/components/work_tree_menu.py")),
   "菜单不硬编码颜色（跟随全局主题 QSS）")

# Exercise the real structural menu handler with a real editor/tree and temporary file.
from unittest.mock import patch
from models.data_models import Project
from core.project.schedule_parser import parse_schedule

class StructurePanel(QWidget):
    ai_output_signal = pyqtSignal(str)
    _on_tree_edit_task = start_work.StartWorkPanel._on_tree_edit_task
    _on_step_saved = start_work.StartWorkPanel._on_step_saved
    _on_step_clicked = start_work.StartWorkPanel._on_step_clicked

    def __init__(self, filename):
        super().__init__()
        self._project = Project("test", "", _TMP, filename, parse_schedule(filename))
        self.editor = ScheduleEditor()
        self.work_tree = WorkTreeWidget()
        self.work_tree.build("test", self._project.root_step)
        self.editor.saved.connect(self._on_step_saved)
        self.messages = []
        self.ai_output_signal.connect(self.messages.append)

with tempfile.TemporaryDirectory() as directory:
    filename = os.path.join(directory, "schedule.md")
    original = "# Parent\n## Same\nfirst body\n## Same\nsecond body\n### Nested\nnested body\n# Other\nkeep\n"
    with open(filename, "w", encoding="utf-8") as stream:
        stream.write(original)
    panel = StructurePanel(filename)
    second = panel._project.root_step.children[0].children[1]
    panel._on_step_clicked(second)
    ok("second body" in panel.editor.editor_text and "first body" not in panel.editor.editor_text,
       "同名标题按树路径加载正确任务")
    panel.editor.detail_edit.setPlainText(panel.editor.editor_text.replace("second body", "edited body"))
    with patch.object(start_work.QInputDialog, "getText", return_value=("Before", True)):
        panel._on_tree_edit_task(second, "insert")
    saved = read_src(filename)
    ok("first body" in saved and "edited body" in saved and "second body" not in saved,
       "结构操作前保存未保存内容且不误改同名任务")
    ok(saved.index("## Before") < saved.index("edited body"), "插入位于所选同级任务前")
    ok(panel.editor.current_step.title == "Before", "插入后编辑区选中新任务")
    ok(panel.work_tree.currentIndex().data(Qt.ItemDataRole.UserRole).title == "Before",
       "插入后树同步选中新任务")
    parent = panel._project.root_step.children[0]
    panel._on_step_clicked(parent)
    with patch.object(start_work.QInputDialog, "getText", return_value=("Last", True)):
        panel._on_tree_edit_task(parent, "add")
    ok([c.title for c in panel._project.root_step.children[0].children] == ["Same", "Before", "Same", "Last"],
       "一级标题添加任务落在子级末尾")
    second = panel._project.root_step.children[0].children[2]
    panel._on_step_clicked(second)
    panel._on_tree_edit_task(second, "delete")
    saved = read_src(filename)
    ok("edited body" not in saved and "nested body" not in saved and "### Nested" not in saved,
       "删除任务连同全部正文与下级内容一起删除")
    ok("first body" in saved and "# Other\nkeep" in saved, "删除保留同名兄弟和后续项目")
    ok(panel.editor.current_step.title == "Parent", "删除后编辑区切回父任务")
    before = saved
    with patch.object(start_work.QInputDialog, "getText", return_value=("Cancelled", False)):
        panel._on_tree_edit_task(panel.editor.current_step, "add")
    ok(read_src(filename) == before, "取消添加不修改文件")
    # A failed pre-save must stop structural edits rather than dropping the draft.
    with patch.object(panel.editor, "save_if_modified", return_value=False):
        panel._on_tree_edit_task(panel.editor.current_step, "delete")
    ok(read_src(filename) == before, "保存失败时不执行删除")
    ok(not panel.messages, "结构编辑成功无错误日志")

print(f"\n=== ALL VERIFICATIONS PASSED ({_passed} passed) ===")

# Project-wide flow definitions must materialize state locally, never copy definitions.
from core.ai_module.ai_config import AIProjectConfig, save_config
from core.md_plugins.flowchart_ai import find_flowchart_by_name
project = tempfile.mkdtemp(prefix="wb_global_definitions_")
save_config(project, AIProjectConfig(predefined_tasks='```flowchart { name: "global" }\n[]A: Check\n```'))
schedule = os.path.join(project, '.worknode', 'schedule.md')
with open(schedule, 'w', encoding='utf-8') as stream:
    stream.write('# Test\n```flowref { name: "global" }\n```\n')
ed_global = ScheduleEditor()
ed_global.set_step(WorkStep(title='root', level=0), schedule)
ok(ed_global.save_if_modified(), 'workflow reference saves before running')
ok(find_flowchart_by_name(ed_global.definition_document(), 'global') is not None, 'editor resolves project flowchart')
ok(ed_global.materialize_flow_state('global'), 'global flowchart materializes local execution state')
with open(schedule, encoding='utf-8') as stream:
    persisted = stream.read()
ok('flow_status' in persisted and 'flowchart' not in persisted, 'only reference state saved into schedule')
ed_global.set_step(WorkStep(title='root', level=0), schedule)
ok(ed_global.editor_text == persisted, 'reopening preserves materialized workflow reference')
