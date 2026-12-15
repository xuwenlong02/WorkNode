# -*- coding: utf-8 -*-
"""添加插件引导对话框验证（ui/components/plugin_insert_dialog.py）。

用户原话：「添加插件不能只是插入插件模板，而是弹出一个对话框，引导用户填入
插件的内容。因为有些插件让用户手动输文本还是很麻烦，界面上的控件不要太小，
按钮高度至少30」；「标签文字没必要占左侧，直接独自一行，下面是输入内容」；
「将插入内容输入框改成 markdown_preview，可以切换源码和渲染」。

覆盖：
A. 纯函数 ``build_fence``：全部内置插件的字段值 → 围栏原文（必填缺失
   返回空串）；参数区一律**新语法**（经 format_fence_info：name/direction/
   task/param/output/path 进 ``{...}``，含空格值自动加引号）；flowchart
   节点行已带状态括号时原样保留；flowref 引用形态；tasklist 多任务行。
B. 对话框（离屏 QtWidgets + Fake 渲染桩）：左列与 TEMPLATES 同源、预选插件、
   引导字段与 PLUGIN_FORMS 一致、实时预览、必填缺失 → 插入置灰、切插件缓存
   已填值、兜底形态（未配表单 → 编辑模板原文）、result_fence 取值。
C. 尺寸契约（用户明确要求）：按钮最小高 ≥ 30、单行输入 ≥ 30、多行框 ≥ 100、
   对话框最小尺寸、标签独占一行（无 QFormLayout）。
D. 源码断言：start_work 的「添加插件」接线（弹对话框而不是裸插模板原文）+
   preview_factory 注入点（渲染页惰性创建，构造零 WebEngine）。
E. 源码/渲染双预览：默认源码页、首次切渲染才建渲染页、输入实时喂渲染页、
   切回复用同一渲染页。
"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from PyQt6.QtWidgets import (  # noqa: E402
    QApplication, QLineEdit, QPlainTextEdit, QWidget,
)

app = QApplication.instance() or QApplication([])

from core.md_plugins.templates import TEMPLATES, template_for  # noqa: E402
from ui.components.plugin_insert_dialog import (  # noqa: E402
    PLUGIN_FORMS, FormField, build_fence, PluginInsertDialog, TaskItemsEditor,
)

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


# ============================================================
# A. build_fence 纯函数
# ============================================================
print("=== A. build_fence 纯函数 ===")

# 每个内置插件都有引导表单（兜底形态只留给未来新增的未配表单插件）
check("A0 全部内置插件都配了引导表单",
      all(any(t.name == k for k in PLUGIN_FORMS) for t in TEMPLATES),
      f"缺表单：{[t.name for t in TEMPLATES if t.name not in PLUGIN_FORMS]}")
check("A0b PLUGIN_FORMS 里的键都是真实模板名（无漂移）",
      all(k in {t.name for t in TEMPLATES} for k in PLUGIN_FORMS),
      f"多余键：{sorted(set(PLUGIN_FORMS) - {t.name for t in TEMPLATES})}")

# exec 家族：命令多行 → 围栏；空命令 → 拒绝；输出路径可选进参数区
for nm in ("gitbash", "wsl", "powershell"):
    fence, anchor = build_fence(nm, {"command": "npm run build\nnpm test"})
    check(f"A1 {nm} 命令围栏逐行保留（无输出路径 → 裸 info）",
          fence == f"```{nm}\nnpm run build\nnpm test\n```" and anchor == "",
          fence)
    fence_e, _ = build_fence(nm, {"command": "   \n  "})
    check(f"A1b {nm} 空命令返回空串（不插坏围栏）", fence_e == "")
    fence_o, _ = build_fence(nm, {"command": "echo hi", "output": "out a.md"})
    check(f"A1c {nm} 输出路径进参数区（含空格自动加引号）",
          fence_o == f"```{nm} {{ output: \"out a.md\" }}\necho hi\n```", fence_o)
    fence_o2, _ = build_fence(nm, {"command": "echo hi", "output": "a.log"})
    check(f"A1d {nm} 无空格输出路径裸写",
          fence_o2 == f"```{nm} {{ output: a.log }}\necho hi\n```", fence_o2)

# tasklist：标题进 info string 参数区（新语法，正文纯任务内容——旧「正文首行
# = 标题」会吞掉首个任务）+ 每行任务 → `- [ ]` 前缀
fence, _ = build_fence("tasklist", {"title": "", "tasks": "修复登录\n\n优化首页\n"})
check("A2 tasklist 标题空 → 默认「任务列表」写参数区 name、任务逐行加 `- [ ]`",
      fence == "```tasklist { name: 任务列表 }\n- [ ] 修复登录\n- [ ] 优化首页\n```", fence)
check("A2b tasklist 无任务 → 空串", build_fence("tasklist", {"tasks": ""})[0] == "")
fence_t, _ = build_fence("tasklist", {"title": "我的 清单", "tasks": "任务1"})
check("A2c tasklist 标题含空格 → 值加引号（§3.1 最小引号）",
      fence_t == '```tasklist { name: "我的 清单" }\n- [ ] 任务1\n```', fence_t)

# flowchart（主名，flowchart_ai 是别名）：name/direction 进参数区、
# 节点自动补 `[ ] ` 前缀、已带状态括号原样保留、边行透传
fence, _ = build_fence("flowchart", {
    "name": "适配补全",
    "nodes": "build: 构建项目\n[✓] test: 跑测试",
    "edges": "build --> test",
})
check("A3 flowchart 裸节点自动补 `[ ] `、带括号节点原样保留、边透传；name 进参数区",
      fence == ("```flowchart { name: 适配补全 }\ngraph TD\n"
                "[ ] build: 构建项目\n[✓] test: 跑测试\nbuild --> test\n```"),
      fence)
fence_d, _ = build_fence("flowchart",
                         {"name": "适配", "direction": "LR", "nodes": "a: x"})
check("A3b flowchart direction 进参数区",
      fence_d == "```flowchart { name: 适配, direction: LR }\ngraph TD\n[ ] a: x\n```",
      fence_d)
fence_q, _ = build_fence("flowchart", {"name": "适配 补全", "nodes": "a: x"})
check("A3c flowchart 含空格名自动加引号",
      fence_q.startswith("```flowchart { name: \"适配 补全\" }"), fence_q)
check("A3d flowchart 缺流水线名 → 空串",
      build_fence("flowchart", {"nodes": "a: x"})[0] == "")
check("A3e flowchart 无节点 → 空串（只写名字的空流程没意义）",
      build_fence("flowchart", {"name": "n", "nodes": "", "edges": ""})[0] == "")

# flowref：任意位置引用流水线（task 可选、空体围栏）
check("A3f flowref 基本形态（name 进参数区）",
      build_fence("flowref", {"name": "发布流程"})[0]
      == "```flowref { name: 发布流程 }\n```")
check("A3g flowref 显式 task 同入参数区",
      build_fence("flowref", {"name": "发布流程", "task": "任务甲"})[0]
      == "```flowref { name: 发布流程, task: 任务甲 }\n```")
check("A3h flowref 缺名 → 空串", build_fence("flowref", {})[0] == "")
# 私有提示词（可选字段）：围栏正文承载，缺省不写正文
check("A3i flowref 私有提示词进围栏正文",
      build_fence("flowref", {"name": "发布流程", "prompt": "只跑 List 组件"})[0]
      == "```flowref { name: 发布流程 }\n只跑 List 组件\n```")
check("A3j flowref 空白私有提示词不产生正文行",
      build_fence("flowref", {"name": "发布流程", "prompt": "   "})[0]
      == "```flowref { name: 发布流程 }\n```")
_form_src = open(os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "ui", "components", "plugin_insert_dialog.py"),
    encoding="utf-8").read()
check("A3k flowref 表单含私有提示词字段（多行、可选）",
      '"prompt", "私有提示词' in _form_src and "multiline=True" in _form_src)

# flow_status：name/task 进参数区（task 空则省键）、节点行可空
fence, _ = build_fence("flow_status", {"flow_name": "F", "task_title": "T", "nodes": "build"})
check("A4 flow_status 参数区与节点行",
      fence == "```flow_status { name: F, task: T }\n- [ ] build\n```", fence)
fence2, _ = build_fence("flow_status", {"flow_name": "F", "task_title": "", "nodes": ""})
check("A4b flow_status task/节点留空省键（▶ 执行流程会自动物化清单）",
      fence2 == "```flow_status { name: F }\n```", fence2)
check("A4c flow_status 缺流水线名 → 空串",
      build_fence("flow_status", {"task_title": "T"})[0] == "")

# lesson：name/param 进参数区（param 替换文件内 {{project}} 占位）
check("A5 lesson 无参数",
      build_fence("lesson", {"lesson_name": "经验", "param": ""})[0]
      == "```lesson { name: 经验 }\n```")
check("A5b lesson 带参数",
      build_fence("lesson", {"lesson_name": "经验", "param": "a=1"})[0]
      == "```lesson { name: 经验, param: a=1 }\n```")
check("A5c lesson 缺名 → 空串", build_fence("lesson", {})[0] == "")

# output / output_show：path 进参数区
for nm in ("output", "output_show"):
    check(f"A6 {nm} 路径进参数区",
          build_fence(nm, {"path": "a/b.md"})[0] == f"```{nm} {{ path: a/b.md }}\n```")
    check(f"A6b {nm} 缺路径 → 空串", build_fence(nm, {})[0] == "")

# inout：标题 + IN:/OUT: 两段
fence, _ = build_fence("inout", {"title": "", "inputs": "i1", "outputs": "o1\no2"})
check("A7 inout 标题默认「输入输出」、IN/OUT 分段",
      fence == "```inout\n输入输出\nIN:\ni1\nOUT:\no1\no2\n```", fence)
check("A7b inout 两段全空 → 空串",
      build_fence("inout", {"inputs": "", "outputs": ""})[0] == "")

# action：摘要 + 可选详情
check("A8 action 无详情",
      build_fence("action", {"summary": "✅ 完成", "detail": ""})[0]
      == "```action\n✅ 完成\n```")
check("A8b action 带详情",
      build_fence("action", {"summary": "✅ 完成", "detail": "两行\n详情"})[0]
      == "```action\n✅ 完成\n两行\n详情\n```")
check("A8c action 缺摘要 → 空串", build_fence("action", {})[0] == "")

# 未知插件 → 空串（对话框里走兜底形态，不经 build_fence）
check("A9 未知插件返回空串", build_fence("不存在的插件", {})[0] == "")

# 生成的围栏都能被模板注册表按名认领（info string 规范名没写错）
for nm in ("gitbash", "wsl", "powershell", "tasklist", "flowchart", "flowref",
           "flow_status", "lesson", "output", "output_show", "inout", "action"):
    val = {"command": "x", "output": "o.log", "title": "t", "tasks": "t1",
           "name": "n", "direction": "LR", "nodes": "a: b", "edges": "",
           "task": "tk", "flow_name": "f", "task_title": "tt", "lesson_name": "l",
           "param": "pv", "path": "p.md", "inputs": "i", "outputs": "o",
           "summary": "s", "detail": ""}
    fence, _ = build_fence(nm, val)
    if not fence:
        continue
    info = fence.splitlines()[0].strip("`").split()[0]
    check(f"A10 {nm} 生成围栏的 info string 能被模板注册表认领",
          template_for(info) is not None and template_for(info).name == nm, info)

# ============================================================
# B. 对话框（离屏）
# ============================================================
print("=== B. 对话框 ===")
dlg = PluginInsertDialog(plugin_name="flowchart")
check("B1 左列与 TEMPLATES 同源同序",
      [dlg.template_list.item(i).text() for i in range(dlg.template_list.count())]
      == [t.name for t in TEMPLATES])
check("B2 预选插件生效（规范名 flowchart，flowchart_ai 只是别名）",
      TEMPLATES[dlg.template_list.currentRow()].name == "flowchart")

# 预选的 flowchart 表单字段齐、预览为空（必填未填 → 按钮置灰）
vals = dlg.collect_values()
fields = PLUGIN_FORMS["flowchart"]
check("B3 引导字段与 PLUGIN_FORMS 一致（键序同：name/direction/nodes/edges）",
      list(vals) == [f.key for f in fields]
      == ["name", "direction", "nodes", "edges"], f"{list(vals)}")
check("B4 必填未填 → 插入置灰", dlg.insert_btn.isEnabled() is False)

# 填完必填 → 预览即时更新、插入点亮
for w in dlg.findChildren(QPlainTextEdit):
    if w.property("wb_field_key") == "nodes":
        w.setPlainText("build: 构建项目")
for w in dlg.findChildren(QLineEdit):
    if w.property("wb_field_key") == "name":
        w.setText("适配补全")
check("B5 必填填完 → 插入点亮", dlg.insert_btn.isEnabled() is True)
check("B6 预览 == build_fence 产物",
      dlg.preview_edit.toPlainText()
      == build_fence("flowchart", dlg.collect_values())[0])
check("B7 collect_values 读回已填值",
      dlg.collect_values().get("name") == "适配补全")

# 模拟确定：result_fence 拿到围栏
dlg._on_insert()
fence, anchor = dlg.result_fence()
check("B8 确定后 result_fence 给出围栏（参数区新语法、anchor 空：引导已填完最终内容）",
      fence.startswith("```flowchart { name: 适配补全 }") and anchor == "", fence)

# 切插件缓存已填值：切走再切回来，输入不丢
dlg2 = PluginInsertDialog(plugin_name="tasklist")
tasks_edit = [w for w in dlg2.findChildren(TaskItemsEditor)
              if w.property("wb_field_key") == "tasks"][0]
tasks_edit.editor.setPlainText("任务一\n多行正文")
tasks_edit.add_button.click()
check('B9a 添加后清空固定输入框', tasks_edit.editor.toPlainText() == '')
tasks_edit.add_task("任务二")
dlg2.template_list.setCurrentRow(dlg2._row_of("lesson"))
check("B9 切插件后表单重建为 lesson（字段键跟着换）",
      set(dlg2.collect_values()) == {f.key for f in PLUGIN_FORMS["lesson"]})
dlg2.template_list.setCurrentRow(dlg2._row_of("tasklist"))
tasks_edit2 = dlg2._form_box.itemAt(3).widget()
check("B10 切回 tasklist 已填任务仍在（值缓存生效）",
      tasks_edit2.tasks() == ["任务一\n多行正文", "任务二"])

# 兜底形态：没配表单的插件（临时造一个假名走 TEMPLATES 之外不可行，直接验证
# 行为分支 —— 用 monkeypatch 给一个真实插件摘掉表单）
PLUGIN_FORMS.pop("inout", None)
dlg3 = PluginInsertDialog(plugin_name="inout")
raw_edits = [w for w in dlg3.findChildren(QPlainTextEdit)
             if w is not dlg3.preview_edit]
check("B11 未配表单 → 兜底「编辑模板原文」多行框（预填模板 fence）",
      len(raw_edits) == 1 and raw_edits[0].toPlainText() == template_for("inout").fence)
raw_edits[0].setPlainText("```inout\n自定义\n```")
check("B11b 兜底框改内容 → 预览/确定走原文", dlg3._current_fence()[0] == "```inout\n自定义\n```")
dlg3._on_insert()
check("B11c 兜底形态 result_fence 原样透传", dlg3.result_fence()[0] == "```inout\n自定义\n```")
PLUGIN_FORMS["inout"] = [
    FormField("title", "标题", default="输入输出"),
    FormField("inputs", "IN 输入内容", "输入内容", multiline=True),
    FormField("outputs", "OUT 输出内容", "输出内容", multiline=True),
]

# ============================================================
# C. 尺寸契约（用户明确要求：控件别太小、按钮高度至少 30）
# ============================================================
print("=== C. 尺寸契约 ===")
dlg4 = PluginInsertDialog(plugin_name="tasklist")
check("C1 对话框最小尺寸不小于 620×520",
      dlg4.minimumWidth() >= 620 and dlg4.minimumHeight() >= 520,
      f"{dlg4.minimumWidth()}x{dlg4.minimumHeight()}")
check("C2 插入/取消按钮最小高 ≥ 30",
      dlg4.insert_btn.minimumHeight() >= 30 and dlg4.cancel_btn.minimumHeight() >= 30,
      f"insert={dlg4.insert_btn.minimumHeight()} cancel={dlg4.cancel_btn.minimumHeight()}")
line_edits = [w for w in dlg4.findChildren(QLineEdit)]
plain_edits = [w for w in dlg4.findChildren(QPlainTextEdit)
               if w is not dlg4.preview_edit]
check("C3 单行输入框最小高 ≥ 30",
      line_edits and all(w.minimumHeight() >= 30 for w in line_edits),
      f"{[w.minimumHeight() for w in line_edits]}")
check("C4 多行输入框最小高 ≥ 100（大段内容好编辑）",
      plain_edits and all(w.minimumHeight() >= 100 for w in plain_edits),
      f"{[w.minimumHeight() for w in plain_edits]}")
check("C5 预览框最小高 ≥ 100（围栏原文看得全）",
      dlg4.preview_edit.minimumHeight() >= 100)
check("C6 左列最小宽 ≥ 160（插件名不挤）", dlg4.template_list.minimumWidth() >= 160)
_dlg_src_c = open(os.path.join(
    _ROOT, "ui", "components", "plugin_insert_dialog.py"),
    encoding="utf-8").read()
check("C7 标签独占一行（用户原话「没必要占左侧」）——表单不用 QFormLayout 实例",
      type(dlg4._form_box).__name__ == "QVBoxLayout"
      and "QFormLayout(" not in _dlg_src_c)

# ============================================================
# D. 源码断言（start_work 接线：右键点名 → 弹对话框 → 插生成内容）
# ============================================================
print("=== D. 源码断言 ===")
import re

with open(os.path.join(_ROOT, "ui", "start_work.py"), encoding="utf-8") as f:
    sw = f.read()


def func_src(src, name):
    m = re.search(rf"\n(?P<ind>[ \t]*)def {re.escape(name)}\(", src)
    assert m, f"找不到 {name}"
    body_from = m.end()
    for nxt in re.finditer(r"\n(?P<ind>[ \t]*)def ", src[body_from:]):
        if len(nxt.group("ind")) <= len(m.group("ind")):
            return src[m.start() + 1:body_from + nxt.start()]
    return src[m.start() + 1:]


ins_body = func_src(sw, "_on_tree_insert_plugin")
check("D1 「添加插件」经共用工厂选择流程画布或引导式表单",
      "PluginInsertDialog(self, plugin_name=tpl.name" in ins_body
      and 'create_plugin_insert_dialog' in ins_body
      and "dlg.exec()" in ins_body)
check("D2 确定后插入生成内容（result_fence → insert_plugin_template）",
      "dlg.result_fence()" in ins_body
      and "self.editor.insert_plugin_template(fence, anchor)" in ins_body)
check("D3 不再裸插模板原文（tpl.fence 不进 insert_plugin_template）",
      "insert_plugin_template(tpl.fence" not in ins_body)
check("D4 取消/内容不完整不插入",
      "DialogCode.Accepted" in ins_body and 'if not fence:' in ins_body)

# 渲染页经 preview_factory 注入 + 惰性创建（离屏测试防 WebEngine 的注入点）
with open(os.path.join(_ROOT, "ui", "components", "plugin_insert_dialog.py"),
          encoding="utf-8") as f:
    dlg_src = f.read()
check("D5 零 QWebEngine 依赖；markdown_preview 只在 _default_preview 内惰性 import",
      "QWebEngine" not in dlg_src
      and "from ui.widgets.markdown_preview" not in dlg_src.split("def _default_preview")[0])
check("D5b preview_factory 注入点存在（构造参数 + 渲染页惰性创建标记）",
      "preview_factory" in dlg_src and "self._render_page = None" in dlg_src)

# ============================================================
# E. 源码/渲染双预览（FakePreview 工厂，零 WebEngine）
# ============================================================
print("=== E. 源码/渲染双预览 ===")


class FakePreview(QWidget):
    """MarkdownPreview 桩：只记录 set_markdown 调用。"""

    def __init__(self):
        super().__init__()
        self.calls: list[str] = []

    def set_markdown(self, text, *args, **kwargs):
        self.calls.append(text)


made: list[FakePreview] = []


def fake_factory():
    p = FakePreview()
    made.append(p)
    return p


dlgE = PluginInsertDialog(plugin_name="tasklist", preview_factory=fake_factory)
check("E1 默认源码模式（stack 页 0）", dlgE.preview_stack.currentIndex() == 0)
check("E2 构造不建渲染页（惰性：工厂零调用防 WebEngine）", made == [])
title_edit = [w for w in dlgE.findChildren(QLineEdit)
              if w.property("wb_field_key") == "title"][0]
task_editorE = dlgE.findChild(TaskItemsEditor)
tasks_editE = task_editorE.editor
tasks_editE.setPlainText("任务一")
task_editorE.add_button.click()
check("E3 源码模式下输入只刷新源码页（不逐键喂渲染页）",
      made == [] and "```tasklist" in dlgE.preview_edit.toPlainText())
dlgE._toggle_preview_mode()
check("E4 首次切渲染 → 工厂建页 + 切到渲染页 + 按钮显示目标「📝 源码」",
      len(made) == 1 and dlgE.preview_stack.currentIndex() == 1
      and dlgE.preview_toggle_btn.text() == "📝 源码")
check("E5 切到渲染页即喂入当前围栏",
      made[0].calls and made[0].calls[-1].startswith("```tasklist"),
      made[0].calls)
task_editorE.preview.setCurrentRow(0)
tasks_editE.setPlainText("任务一\n任务二")
check("E6 渲染模式下输入实时喂渲染页",
      made[0].calls[-1] == build_fence("tasklist", {
          "title": "", "tasks": ["任务一\n任务二"]})[0],
      made[0].calls[-1])
dlgE._toggle_preview_mode()
check("E7 切回源码：页 0 + 按钮显示目标「👁 渲染」",
      dlgE.preview_stack.currentIndex() == 0
      and dlgE.preview_toggle_btn.text() == "👁 渲染")
dlgE._toggle_preview_mode()
check("E8 再切渲染复用同一渲染页（工厂仍只调一次）",
      len(made) == 1 and dlgE.preview_stack.currentIndex() == 1)
check("E9 渲染页是表单容器的同级页（预览独立于表单重建）",
      dlgE.preview_stack.widget(1) is made[0])
dlgE.template_list.setCurrentRow(dlgE._row_of("lesson"))
lname_edit = [w for w in dlgE.findChildren(QLineEdit)
              if w.property("wb_field_key") == "lesson_name"][0]
lname_edit.setText("经验名")
check("E10 切插件后渲染页跟随刷新（仍在渲染模式，输入即喂；lesson 参数区新语法）",
      dlgE.preview_stack.currentIndex() == 1
      and made[0].calls[-1] == "```lesson { name: 经验名 }\n```",
      made[0].calls[-1])

print('=== F. 单输入框任务编辑 ===')
editor = TaskItemsEditor()
editor.resize(500, 400)
editor.show()
editor.editor.setPlainText('one\n**details**')
editor.add_button.click()
editor.editor.setPlainText('two')
editor.add_button.click()
check('F1 两个任务仍只有一个输入框，添加后清空',
      len(editor.findChildren(QPlainTextEdit)) == 1 and editor.editor.toPlainText() == '')
app.processEvents()
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
QTest.mouseClick(editor.preview.viewport(), Qt.MouseButton.LeftButton,
                 pos=editor.preview.visualItemRect(editor.preview.item(0)).center())
check('F2 点击渲染任务回到固定输入框', editor.editor.toPlainText() == 'one\n**details**')
editor.editor.setPlainText('edited\nbody')
check('F3 修改已选任务，不增加重复项', editor.tasks() == ['edited\nbody', 'two'])
editor.remove_button.click()
check('F4 删除只影响选中任务', editor.tasks() == ['two'])
editor.editor.setPlainText('pending draft')
editor.preview.setCurrentRow(0)
editor.new_button.click()
check('F5 编辑旧任务再返回新建，未添加输入仍在', editor.editor.toPlainText() == 'pending draft')
check('F6 添加删除按钮处于同一行且等高',
      editor.add_button.y() == editor.remove_button.y() and editor.add_button.height() == editor.remove_button.height())
editor.close()
print('=== G. 右键直接录入任务列表 ===')
direct = PluginInsertDialog(plugin_name='tasklist', preview_factory=fake_factory)
direct.show()
app.processEvents()
task_input = direct.findChild(TaskItemsEditor)
check('G1 专用入口隐藏插件列表和重复预览', direct.template_list.isHidden() and direct.preview_stack.isHidden())
check('G2 打开即聚焦输入框', task_input.editor.hasFocus())
task_input.editor.setPlainText('last task\nbody')
check('G3 最后一项可直接插入，无需多点一次增加', direct.insert_btn.isEnabled())
direct._on_insert()
check('G4 直接插入包含完整的未添加输入', 'last task\nbody' in direct.result_fence()[0])
direct.close()

# ============================================================
# H. web：测试请求（按当前参数真发一次，结果占预览区第三页；假发送器不联网）
#    用户原话「web的配置界面，能不能增加一个测试功能。比如我配好了参数之后，
#    我需要测试一下通不通啊，需要调试啊」
# ============================================================
print('=== H. web：测试请求 ===')
import threading
import time
from PyQt6.QtWidgets import QComboBox
from core.md_plugins.params import parse_info_rest
from ui.components.plugin_insert_dialog import web_form_spec
from ui.components.web_request_tester import WebRequestTester


class FakeSend:
    """假发送器：记下作业；``gate`` 置了 Event 就卡到它被放行（模拟在途的慢请求）。"""

    def __init__(self):
        self.jobs = []
        self.gate = None
        self.interrupted = 0

    def __call__(self, job):
        self.jobs.append(job)
        job.interrupt = self._interrupt
        if self.gate is not None:
            self.gate.wait(5)
        job.subject = f'请求: {job.request.method} {job.request.url}'
        if job.cancelled.is_set():
            return '⏹ 请求已停止', -1
        job.status_text = '✅ HTTP 200 OK · 0.01 秒'
        return ('HTTP 200 OK · 0.01 秒 · 18 B · application/json\n响应头:\n'
                '  Content-Type: application/json\n\n{"ok": true}'), 0

    def _interrupt(self):
        self.interrupted += 1


def wait_until(test, timeout=5.0):
    """转事件循环直到条件成立（测试结果经排队信号回 UI 线程）。"""
    deadline = time.monotonic() + timeout
    while not test() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    return bool(test())


def fill(dialog, key, text):
    """给引导表单里键为 key 的字段填值。"""
    widgets = [dialog._form_box.itemAt(i).widget() for i in range(dialog._form_box.count())]
    widget = next(w for w in widgets if w is not None and w.property('wb_field_key') == key)
    if isinstance(widget, QPlainTextEdit):
        widget.setPlainText(text)
    elif isinstance(widget, QComboBox):
        widget.setCurrentText(text)
    else:
        widget.setText(text)
    return widget


fake = FakeSend()
testers: list[WebRequestTester] = []


def tester_factory(parent):
    tester = WebRequestTester(parent, sender=fake)
    testers.append(tester)
    return tester


dlgH = PluginInsertDialog(plugin_name='web', preview_factory=fake_factory, tester_factory=tester_factory)
dlgH.show()
app.processEvents()
check('H1 web 表单显示「🧪 测试请求」（最小高 ≥ 30）',
      not dlgH.test_btn.isHidden() and dlgH.test_btn.minimumHeight() >= 30
      and dlgH.test_btn.text() == '🧪 测试请求')
check('H1b 构造不建测试面板（惰性：第一次点测试才建）', dlgH._tester is None and testers == [])

# 参数有误：不发请求，把原因摆出来
dlgH.test_btn.click()
tester = dlgH._tester
check('H2 点测试 → 预览区切到第三页（测试结果），标题行与切换按钮同步',
      len(testers) == 1 and dlgH.preview_stack.currentIndex() == 2
      and dlgH.preview_stack.currentWidget() is tester
      and dlgH.preview_label.text().startswith('测试结果') and dlgH.preview_toggle_btn.text() == '📝 源码')
check('H2b 地址没填 → 状态行「参数有误：…address…」，没有发请求，按钮仍是「测试请求」',
      tester.status.text().startswith('参数有误：') and 'address' in tester.status.text()
      and fake.jobs == [] and dlgH.test_btn.text() == '🧪 测试请求')

# 按当前参数真发：表单值 → 请求规格（method / 地址 / 请求头 / 请求体 / 解析配置）原样送达
fill(dlgH, 'protocol', 'https')
fill(dlgH, 'method', 'POST')
fill(dlgH, 'address', 'https://device.example.com/api/report')
fill(dlgH, 'headers', 'Content-Type: application/json\nX-Token: t1')
fill(dlgH, 'body', '{"a": 1}')
fill(dlgH, 'fields', '名称: $.list[*].name')
fake.gate = threading.Event()
dlgH.test_btn.click()
check('H3 发送中：按钮变「⏹ 停止」、状态行「⏳ 正在发送 POST …」',
      tester.is_busy() and dlgH.test_btn.text() == '⏹ 停止'
      and tester.status.text().startswith('⏳ 正在发送 POST https://device.example.com/api/report'))
sent = fake.jobs[-1]
check('H3b 发出去的就是表单里的请求（方法 / 地址 / 请求头 / 请求体 / 表格列）',
      (sent.request.method, sent.request.url, sent.request.headers, sent.request.body, sent.request.fields)
      == ('POST', 'https://device.example.com/api/report',
          (('Content-Type', 'application/json'), ('X-Token', 't1')), '{"a": 1}', (('名称', '$.list[*].name'),))
      and sent.command == '{"a": 1}'
      and sent.payload['request'] == web_form_spec(dlgH.collect_values()).request.payload())
# 在飞时再点 = 停止（不等慢接口自己返回）
wait_until(lambda: sent.interrupt is not None)      # 工作线程已登记打断函数
dlgH.test_btn.click()
check('H4 在飞时再点 = ⏹：作业记下已停止并调用打断函数', sent.cancelled.is_set() and fake.interrupted >= 1)
fake.gate.set()
check('H4b 停止后收尾：状态「⏹ 已停止」，按钮换回「测试请求」',
      wait_until(lambda: not tester.is_busy()) and tester.status.text() == '⏹ 已停止'
      and dlgH.test_btn.text() == '🧪 测试请求')
fake.gate = None

dlgH.test_btn.click()
check('H5 发完显示执行器的状态行和完整输出（请求行 + 响应头 + 响应体）',
      wait_until(lambda: not tester.is_busy())
      and tester.status.text() == '✅ HTTP 200 OK · 0.01 秒'
      and tester.output.toPlainText().startswith(
          '请求: POST https://device.example.com/api/report\n\nHTTP 200 OK · 0.01 秒')
      and tester.output.toPlainText().endswith('{"ok": true}'))

# 调试解析配置：写错了在预览占位里看到原因，测试也不发
fill(dlgH, 'fields', '名称: $[?(')
check('H6 表格列的 JSONPath 写错 → 插入置灰 + 预览占位「参数有误：…」',
      not dlgH.insert_btn.isEnabled() and dlgH.preview_edit.placeholderText().startswith('参数有误：')
      and build_fence('web', dlgH.collect_values()) == ('', ''))
sent_count = len(fake.jobs)
dlgH.test_btn.click()
check('H6b 参数有误时测试不发请求，原因显示在状态行',
      len(fake.jobs) == sent_count and tester.status.text().startswith('参数有误：')
      and 'JSONPath' in tester.status.text())
fill(dlgH, 'fields', '名称: $.list[*].name')
check('H6c 改对后恢复：能插入、占位清空；参数区同围栏原文（单一映射）',
      dlgH.insert_btn.isEnabled() and dlgH.preview_edit.placeholderText() == ''
      and web_form_spec(dlgH.collect_values()).error == ''
      and parse_info_rest(dlgH._current_fence()[0].splitlines()[0][len('```web'):].strip())[0]
      == web_form_spec(dlgH.collect_values()).params)
dlgH.preview_toggle_btn.click()
check('H7 测试结果页点「📝 源码」回到源码页（标题行、切换按钮复位）',
      dlgH.preview_stack.currentIndex() == 0 and dlgH.preview_label.text() == '将插入的内容：'
      and dlgH.preview_toggle_btn.text() == '👁 渲染')
dlgH.preview_toggle_btn.click()
check('H7b 源码 → 渲染照旧（测试页不影响源码/渲染切换）', dlgH.preview_stack.currentIndex() == 1)

# 换插件：测试页不该留着，在飞的请求停掉
fake.gate = threading.Event()
dlgH.test_btn.click()
on_test_page = dlgH.preview_stack.currentIndex() == 2 and tester.is_busy()
dlgH.template_list.setCurrentRow(dlgH._row_of('lesson'))
check('H8 换插件：回到源码页、测试按钮隐藏、在飞的测试请求被停',
      on_test_page and dlgH.preview_stack.currentIndex() == 0 and dlgH.test_btn.isHidden()
      and fake.jobs[-1].cancelled.is_set())
fake.gate.set()
wait_until(lambda: not tester.is_busy())
fake.gate = None

# 关对话框：不留还在发的测试请求
dlgH.template_list.setCurrentRow(dlgH._row_of('web'))
fake.gate = threading.Event()
dlgH.test_btn.click()
dlgH.reject()
check('H9 关闭对话框时停掉在飞的测试请求', fake.jobs[-1].cancelled.is_set())
fake.gate.set()
wait_until(lambda: not tester.is_busy())
dlgH.close()

with open(os.path.join(_ROOT, "ui", "components", "plugin_insert_dialog.py"), encoding="utf-8") as f:
    dlg_src_h = f.read()
check('H10 表单 → 请求的映射与校验只有一份（build_fence 与对话框都走 web_form_spec）',
      dlg_src_h.count('parse_web(') == 1 and 'web_form_spec(' in dlg_src_h.split('def build_fence')[1]
      and 'tester_factory' in dlg_src_h and '_TEST_PAGE' in dlg_src_h)
head_h = dlg_src_h.split('def _default_tester')[0].replace(
    '    from ui.components.web_request_tester import WebRequestTester\n', '')   # TYPE_CHECKING 块不算运行期 import
check('H10b 测试面板惰性 import（只在 _default_tester 工厂体内，其它插件不碰执行器）',
      'from ui.components.web_request_tester' not in head_h
      and 'from ui.components.web_request_tester import WebRequestTester'
      in dlg_src_h.split('def _default_tester')[1].split('def _field')[0])

# 协议跟地址走：表单默认 http，地址写 https:// 时下拉自动改过去（否则插入/测试都被判「参数有误」）
from core.md_plugins.web import address_scheme  # noqa: E402   # 单一实现：两个对话框（添加插件 / 插件设置）共用

dlgP = PluginInsertDialog(plugin_name='web', preview_factory=fake_factory, tester_factory=tester_factory)
dlgP.show()
app.processEvents()
protocol_combo = fill(dlgP, 'protocol', 'http')
check('H11a 初始：协议下拉是默认的 http', protocol_combo.currentText() == 'http')
fill(dlgP, 'address', 'https://api.gitcode.com/api/v5/repos/o/r/pulls/1/comments')
check('H11 地址写 https:// → 「协议」下拉自动改成 https，围栏可插入、参数区与之一致',
      protocol_combo.currentText() == 'https' and dlgP.insert_btn.isEnabled()
      and dlgP.preview_edit.placeholderText() == ''
      and web_form_spec(dlgP.collect_values()).params
      == {'protocol': 'https', 'method': 'GET', 'format': 'auto',
          'address': 'https://api.gitcode.com/api/v5/repos/o/r/pulls/1/comments'})
dlgP.test_btn.click()
sent_p = fake.jobs[-1] if fake.jobs else None
check('H11b 测试请求按联动后的协议发（https）',
      sent_p is not None and sent_p.request.protocol == 'https'
      and sent_p.request.url == 'https://api.gitcode.com/api/v5/repos/o/r/pulls/1/comments')
wait_until(lambda: not dlgP._tester.is_busy())
fill(dlgP, 'address', 'http://192.168.1.100:8080/api/status')
check('H11c 地址改成 http:// → 下拉跟着回 http', protocol_combo.currentText() == 'http')
fill(dlgP, 'address', '192.168.1.100:8080/api/status')
protocol_combo.setCurrentText('https')
check('H11d 地址不带协议（IP:端口/路径）→ 下拉不动，按用户选的协议发',
      protocol_combo.currentText() == 'https' and dlgP.insert_btn.isEnabled()
      and web_form_spec(dlgP.collect_values()).request.url == 'https://192.168.1.100:8080/api/status')
fill(dlgP, 'address', 'mqtt://broker.example.com/topic')
check('H11e 地址是暂未实现的协议 → 下拉不动，原因照常提示',
      protocol_combo.currentText() == 'https' and not dlgP.insert_btn.isEnabled()
      and dlgP.preview_edit.placeholderText().startswith('参数有误：协议 mqtt'))
check('H11f address_scheme 取地址开头的协议（大小写不敏感；没写协议 / 中间才出现的不算）',
      [address_scheme(x) for x in ('HTTPS://a.example.com', '  http://1.2.3.4/x', 'ftp://files.example.com',
                                   '192.168.1.100:8080/api', 'a.example.com http://x', '', None)]
      == ['https', 'http', 'ftp', '', '', '', ''])
dlgP.template_list.setCurrentRow(dlgP._row_of('lesson'))
dlgP.template_list.setCurrentRow(dlgP._row_of('web'))
protocol_combo = dlgP._field_widget('protocol')
check('H11g 换插件再切回来：表单重建后联动照常',
      dlgP.template_list.currentRow() == dlgP._row_of('web') and protocol_combo.currentText() == 'https'
      and fill(dlgP, 'address', 'http://device.example.com/api') is not None
      and protocol_combo.currentText() == 'http' and dlgP.insert_btn.isEnabled())
dlgP.close()
check('H11h 协议联动挂在 _refresh_preview 开头（先于现算围栏）；address_scheme 的实现在 web.py（不在对话框里另抄一份）',
      '_sync_web_protocol()' in func_src(dlg_src_h, '_refresh_preview')
      and dlg_src_h.index('def _sync_web_protocol') < dlg_src_h.index('def _refresh_preview')
      and dlg_src_h.count('setCurrentText(scheme)') == 1
      and 'def address_scheme' not in dlg_src_h and 'from core.md_plugins.web import address_scheme' in dlg_src_h
      and hasattr(address_scheme, '__module__') and address_scheme.__module__ == 'core.md_plugins.web')

# 占位符的尖括号没去（真机 2026-12-04：示例写的是 Bearer <令牌>，换了里面的字、尖括号留着 → 服务端只回 401）
dlgB = PluginInsertDialog(plugin_name='web', preview_factory=fake_factory, tester_factory=tester_factory)
dlgB.show()
app.processEvents()
fill(dlgB, 'address', 'https://api.gitcode.com/api/v5/repos/t/r/pulls/1/comments')
fill(dlgB, 'headers', 'Authorization: Bearer <demo-token-0003>')
check('H12 请求头的值两头带着占位符的尖括号 → 插入置灰 + 预览占位说明原因（不用等服务端报 401）',
      not dlgB.insert_btn.isEnabled() and '尖括号' in dlgB.preview_edit.placeholderText()
      and dlgB.preview_edit.placeholderText().startswith('参数有误：请求头 Authorization')
      and build_fence('web', dlgB.collect_values()) == ('', ''))
sent_n = len(fake.jobs)
dlgB.test_btn.click()
check('H12b 这时点测试不发请求，状态行说明原因',
      len(fake.jobs) == sent_n and '尖括号' in dlgB._tester.status.text())
fill(dlgB, 'headers', 'Authorization: Bearer demo-token-0003')
check('H12c 去掉尖括号后恢复：能插入', dlgB.insert_btn.isEnabled() and dlgB.preview_edit.placeholderText() == '')
dlgB.close()

# 内容多的两个开关：cell_width（表格单元最宽多少列，0 = 不截断）、output（完整响应体另存成文件）
dlgW = PluginInsertDialog(plugin_name='web', preview_factory=fake_factory, tester_factory=tester_factory)
dlgW.show()
app.processEvents()
fill(dlgW, 'address', 'https://api.gitcode.com/api/v5/repos/t/r/pulls/1/comments')
fill(dlgW, 'fields', '评论人: $[*].user.name')
check('H13 cell_width / output 留空时参数区里不出现这两项', 'cell_width' not in web_form_spec(dlgW.collect_values()).params
      and 'output' not in web_form_spec(dlgW.collect_values()).params)
fill(dlgW, 'cell_width', '0')
fill(dlgW, 'output', '.worknode/output/pr_comments.json')
check('H13b 填了就进参数区、围栏原文与之一致（单一映射）',
      web_form_spec(dlgW.collect_values()).params['cell_width'] == '0'
      and web_form_spec(dlgW.collect_values()).params['output'] == '.worknode/output/pr_comments.json'
      and 'cell_width: 0' in dlgW._current_fence()[0]
      and 'output: .worknode/output/pr_comments.json' in dlgW._current_fence()[0])
fill(dlgW, 'cell_width', 'wide')
check('H13c cell_width 写错 → 插入置灰、原因写在预览占位', not dlgW.insert_btn.isEnabled()
      and 'cell_width 要是 0 或正整数' in dlgW.preview_edit.placeholderText())
fill(dlgW, 'cell_width', '80')
fill(dlgW, 'output', 'E:/tmp/x.json')
check('H13d output 写成项目外的路径 → 同样拦住并说明', not dlgW.insert_btn.isEnabled()
      and 'output 要是项目内的相对路径' in dlgW.preview_edit.placeholderText())
fill(dlgW, 'output', '.worknode/output/pr_comments.json')
check('H13e 改对后能插入', dlgW.insert_btn.isEnabled() and dlgW.preview_edit.placeholderText() == '')

# 输出版式：表格是默认值不写进参数区；逐条要自己选；填了条目模板就按自定义
fill(dlgW, 'fields', '名称: $.list[*].name\n状态: $.list[*].status')
spec = lambda: web_form_spec(dlgW.collect_values())  # noqa: E731
check('H14 版式留在默认的「表格」→ 参数区里不出现 layout / template',
      'layout' not in spec().params and 'template' not in spec().params and dlgW.insert_btn.isEnabled())
fill(dlgW, 'layout', 'list')
check('H14b 选「逐条」→ layout: list 进围栏，请求规格的版式是 list',
      spec().params['layout'] == 'list' and 'layout: list' in dlgW._current_fence()[0]
      and spec().request.layout == 'list')
fill(dlgW, 'layout', 'custom')
check('H14c 选「自定义」却没填模板 → 插入置灰并说明', not dlgW.insert_btn.isEnabled()
      and '时要写 template' in dlgW.preview_edit.placeholderText())
fill(dlgW, 'template', '- {{名称}}（{{状态}}）')
check('H14d 填了模板 → 模板进参数区，解析出的版式是自定义',
      spec().params['template'] == ['- {{名称}}（{{状态}}）'] and spec().request.layout == 'custom'
      and dlgW.insert_btn.isEnabled())
fill(dlgW, 'template', '- {{不存在}}')
check('H14e 模板里的标签不在输出字段里 → 拦住并指名', not dlgW.insert_btn.isEnabled()
      and '{{不存在}} 不是 fields 里定义的标签' in dlgW.preview_edit.placeholderText())
fill(dlgW, 'template', '- {{名称}}\n  {{状态}}')
check('H14f 多行模板逐行进参数区（列表），每行一条',
      spec().params['template'] == ['- {{名称}}', '  {{状态}}']
      and 'template: ["- {{名称}}", "  {{状态}}"]' in dlgW._current_fence()[0] and dlgW.insert_btn.isEnabled())
dlgW.close()

print(f"\n=== plugin_insert_dialog: {PASSED} passed, {FAILED} failed ===")
sys.exit(1 if FAILED else 0)
