"""验证：任务列表多状态 + 章节显式结束标记（不实例化 QWebEngineView）。

覆盖：
1. 状态解析（规范字符 + 别名 + 本地执行 `- ()`）与 status_mark 写回规范字符
2. `<!-- /tasks -->` / `<!-- /任务列表 -->` 结束标记：其后的内容不再被吞进任务章节
3. toggle_task_status_in_text 全状态写回
4. render_tasks_for_ai 按新状态分组（AI完成单独标注；本地执行整条不投递）
5. _build_task_list_html 状态下拉框（直选目标状态，非循环点击）与统计行
6. 页面模板注入的 TASK_STATUS_ORDER/LABELS 与 core.STATUS_ALL 一致
7. update_task_item_status 就地更新 DOM（不整页重渲，保持滚动位置）
8. schedule_editor 切换状态不触发 _refresh_preview 整页重渲
9. 本地执行 `- ()`：小括号家族（状态字符放括号内，五态复用；AI 投递整条剔除、卡片徽章/按钮）
"""
import ast
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.md_plugins import task_list as tl
from core.md_plugins.exec_fences import extract_exec_fences
from ui import markdown_preview as mp


def build_preview():
    m = mp.MarkdownPreview.__new__(mp.MarkdownPreview)
    m.web = None  # _build_task_list_html 不触碰 web
    return m


# ── 1. 五种状态解析（规范 + 别名）──
md = (
    "#### 📋 任务列表\n"
    "- [ ] T-pending\n"
    "- [] T-pending2\n"
    "- [▶] T-prog\n"
    "- [~] T-prog2\n"
    "- [⏳] T-prog3\n"
    "- [🤖] T-ai\n"
    "- [A] T-ai2\n"
    "- [✓] T-done\n"
    "- [x] T-done2\n"
    "- [√] T-done3\n"
    "- [!] T-blocked\n"
    "- [⛔] T-blocked2\n"
)
tasks = {t.title: t.status for t in tl.parse_task_sections(md)}
assert tasks.get("T-pending") == "pending", tasks
assert tasks.get("T-pending2") == "pending", tasks
assert tasks.get("T-prog") == "in_progress", tasks
assert tasks.get("T-prog2") == "in_progress", tasks
assert tasks.get("T-prog3") == "in_progress", tasks
assert tasks.get("T-ai") == "ai_done", tasks
assert tasks.get("T-ai2") == "ai_done", tasks
assert tasks.get("T-done") == "done", tasks
assert tasks.get("T-done2") == "done", tasks
assert tasks.get("T-done3") == "done", tasks
assert tasks.get("T-blocked") == "blocked", tasks
assert tasks.get("T-blocked2") == "blocked", tasks
# 标签 / 规范字符 / 循环
assert tl.status_label("in_progress") == "进行中"
assert tl.status_label("ai_done") == "AI完成"
assert tl.status_label("blocked") == "阻塞"
assert tl.status_mark("pending") == " "
assert tl.status_mark("in_progress") == "▶"
assert tl.status_mark("ai_done") == "🤖"
assert tl.status_mark("done") == "✓"
assert tl.status_mark("blocked") == "!"
# 六状态/STATUS_LOCAL 已随方案②删除：小括号里放的是五态状态字符本身
assert not hasattr(tl, "STATUS_LOCAL"), "STATUS_LOCAL 已删除（小括号=五态复用，非第六状态）"
assert "local" not in tl.STATUS_ALL, tl.STATUS_ALL
assert tl.next_status("pending") == "in_progress"
assert tl.next_status("in_progress") == "ai_done"
assert tl.next_status("ai_done") == "done"
assert tl.next_status("done") == "blocked"
assert tl.next_status("blocked") == "pending"
assert tl.next_status("bogus") == "in_progress"
print("[OK] 五种状态解析（规范字符 + 别名）+ 标签/循环")

# ── 1b. 本地执行 `- ()`：小括号家族，五态复用，整条不提交给 AI ──
# 方案②（用户拍板）：小括号里放状态字符（`-( )` → `-(▶)` → `-(✓)`，五态/别名
# 与中括号完全一致）；「小括号就不要交给AI了」——tasks_for_ai 整条剔除。
_m = tl.match_task_item("- ( ) T-local")
assert _m is not None and _m.re is tl._LOCAL_TASK_ITEM_RE
assert _m.group(1) == " " and _m.group("title") == "T-local"
assert tl.match_task_item("- (▶) T-prog").re is tl._LOCAL_TASK_ITEM_RE
assert tl.match_task_item("- (x) T-done-alias").re is tl._LOCAL_TASK_ITEM_RE
assert tl.match_task_item("* (✓) T-star") is not None  # `*` 前缀也认（正则 [-*]）
assert tl.match_task_item("- (随便写) T-not-task") is None, "非状态字符不是任务"
assert tl.match_task_item("- (word) x") is None
# 中括号在前优先；parse_task_line 只认中括号（flow_status 清单复用，勿放宽）
assert tl.match_task_item("- [ ] T").re is tl._TASK_ITEM_RE
assert tl.parse_task_line("- () T-local") is None, "parse_task_line 保持 bracket-only"
assert tl.parse_task_line("- ( ) T-local") is None
md_local = (
    "#### 任务\n"
    "- ( ) T-local\n"
    "\n"
    "  本地正文：跑 flutter build apk\n"
    "\n"
    "- (✓) T-local-done\n"
    "\n"
    "- [ ] T-pending\n"
)
_local_tasks = tl.parse_task_sections(md_local)
assert [(t.status, t.local) for t in _local_tasks] == [
    ("pending", True), ("done", True), ("pending", False),
], [(t.status, t.local) for t in _local_tasks]
assert "本地正文" in _local_tasks[0].body, "本地任务的正文应照常解析（卡片要渲染）"
# 纯本地任务的章节也要成立（只认中括号会把整段漏成正文）
_pure_local = tl.parse_task_sections("#### 任务\n- ( ) A\n- (▶) B\n")
assert [t.title for t in _pure_local] == ["A", "B"] and all(t.local for t in _pure_local)
# 写回：只换括号内字符、**不换括号形态**（`[x] ↔ ()` 整组互换的旧语义已废弃）
assert tl.replace_task_mark("- ( ) T", "in_progress") == "- (▶) T"
assert tl.replace_task_mark("- ( ) T", "done") == "- (✓) T"
assert tl.replace_task_mark("- (▶) T", "pending") == "- ( ) T"
assert tl.replace_task_mark("- (✓) T", "blocked") == "- (!) T"
assert tl.replace_task_mark("- [x] T", "in_progress") == "- [▶] T", "中括号形态不得变成小括号"
assert tl.replace_task_mark("- [ ] T", "done") == "- [✓] T"
assert tl.replace_task_mark("- 普通正文", "done") == "- 普通正文"  # 非任务行不动
assert tl.replace_task_mark("  - ( ) 缩进任务", "done") == "  - (✓) 缩进任务"
# toggle 全链路往返（下拉框/本地执行链写回走的正是这条链）
_rt = tl.toggle_task_status_in_text("#### 任务\n- ( ) T\n", "T", "in_progress")
assert "- (▶) T" in _rt, _rt
_rt2 = tl.toggle_task_status_in_text(_rt, "T", "done")
assert "- (✓) T" in _rt2, _rt2
# AI 投递：render_tasks_for_ai 是**纯渲染器**（本地剔除在 tasks_for_ai 上游做）
_ai_all = render_tasks_for_ai(_local_tasks)
assert "T-local" in _ai_all, "纯渲染器不做剔除（调用方须传 tasks_for_ai 的产物）"
_ai_local = render_tasks_for_ai(tasks_for_ai(md_local))
assert "T-local" not in _ai_local and "T-local-done" not in _ai_local, _ai_local
assert "本地正文" not in _ai_local and "flutter build" not in _ai_local, _ai_local
assert "T-pending" in _ai_local and "**尚未解决**" in _ai_local, "普通任务分组不受影响"
print("[OK] 本地执行 `- ()` 五态解析/写回保形态/toggle 往返/AI 整条剔除")

# 卡片渲染：task-local-badge 徽章 + local-run-btn 按钮（正文有 exec 围栏才有）
md_local_btn = (
    "#### 任务\n"
    "- ( ) T-local\n"
    "\n"
    "  ```gitbash\n"
    "  npm install\n"
    "  ```\n"
    "\n"
    "- ( ) T-noexec\n"
    "\n"
    "  纯文字正文\n"
)
pv_local = build_preview()
_local_html = pv_local._build_task_list_html(
    tl.parse_task_sections(md_local_btn), {}, heading_text="任务",
    raw_section=md_local_btn,
)
assert 'class="task-local-badge"' in _local_html, "本地任务应有 💻 徽章"
assert "💻 本地执行" in _local_html
# data-status 是五态之一（pending），不是 local；无第六个下拉选项
assert 'data-status="pending"' in _local_html
assert '<option value="local">' not in _local_html
assert 'task-status-local' not in _local_html, "第六状态 CSS 类已废弃"
# 按钮只挂在有 exec 围栏的任务上；契约：class local-run-btn + data-task-title
assert 'class="local-run-btn"' in _local_html, _local_html
assert 'data-task-title="T-local"' in _local_html
assert 'data-task-title="T-noexec"' not in _local_html, "无 exec 围栏不得渲染按钮"
_btn_chunk = _local_html.split('local-run-btn')[1].split('task-item-head')[0]
assert "onTaskRunClick(this)" in _btn_chunk, _btn_chunk
# 无 raw_section（旧调用形态）→ 按钮判定无原料，不渲染（不崩）
_no_raw = pv_local._build_task_list_html(
    tl.parse_task_sections(md_local_btn), {}, heading_text="任务"
)
assert 'local-run-btn' not in _no_raw and 'task-local-badge' in _no_raw
# 本地任务不折叠（执行按钮/正文要可见）；统计行走五态分组
# （卡片根 div 的属性序是 data-title → data-status，select 上的 data-title 无后者，
#  用这个组合锚定才不会切进 select 标签里）
_local_item = _local_html.split('data-title="T-local" data-status="pending"')[1].split(
    'data-title="T-noexec" data-status="pending"'
)[0]
assert '<details class="task-item-body" open>' in _local_item, "本地任务不应折叠"
assert "2 未解决" in _local_html, _local_html
# CSS 有徽章/按钮样式，第六状态配色已删
_mp_src = open(mp.__file__, "r", encoding="utf-8").read()
assert ".task-local-badge" in _mp_src and ".local-run-btn" in _mp_src, "缺徽章/按钮配色"
assert ".task-item.task-status-local" not in _mp_src, "第六状态配色应已删除"
print("[OK] 本地执行卡片渲染（徽章/按钮有无/无第六选项/不折叠/配色）")

# ── 2. 结束标记：其后内容不被吞进任务章节 ──
md_end = (
    "## 步骤一\n"
    "一些前置说明\n"
    "#### 任务清单\n"
    "- [ ] 任务A\n"
    "\n"
    "  任务A的正文表格\n"
    "\n"
    "<!-- /tasks -->\n"
    "\n"
    "这里是任务列表之后的普通正文，带 - [ ] 也不算任务。\n"
)
secs = tl.split_task_sections(md_end)
assert len(secs) == 1, secs
tasks = tl.parse_task_sections(md_end)
assert len(tasks) == 1 and tasks[0].title == "任务A", tasks
assert "普通正文" not in tasks[0].body, "结束标记后的内容不应进入任务正文"
# 中文变体
md_end_cn = "#### 任务\n- [ ] A\n<!-- /任务列表 -->\n后续内容 - [ ] 不算任务\n"
assert len(tl.parse_task_sections(md_end_cn)) == 1, "中文结束标记应生效"
# 后续内容里再出现 #### + 勾选项 = 新章节（不受结束标记影响）
md_two = "#### 任务\n- [ ] A\n<!-- /tasks -->\n普通段落\n#### 另一个清单\n- [✓] B\n"
assert len(tl.parse_task_sections(md_two)) == 2
# 无标记时维持旧行为（吞到下一个标题/EOF）
md_old = "#### 任务\n- [ ] A\n后续段落\n"
tasks_old = tl.parse_task_sections(md_old)
assert len(tasks_old) == 1 and "后续段落" in tasks_old[0].body
# 代码围栏里的结束标记不算
md_fence = "#### 任务\n- [ ] A\n```\n<!-- /tasks -->\n```\n围栏后正文\n"
tasks_fence = tl.parse_task_sections(md_fence)
assert len(tasks_fence) == 1 and "围栏后正文" in tasks_fence[0].body, "围栏内的结束标记应忽略"
print("[OK] 结束标记 <!-- /tasks -->（中英变体、围栏忽略、旧行为兼容）")

# ── 3. toggle_task_status_in_text 全状态写回规范字符 ──
for status, mark in (
    ("pending", "[ ]"),
    ("in_progress", "[▶]"),
    ("ai_done", "[🤖]"),
    ("done", "[✓]"),
    ("blocked", "[!]"),
):
    src = "#### 任务\n- [~] 旧状态任务\n"
    out = tl.toggle_task_status_in_text(src, "旧状态任务", status)
    assert f"- {mark} 旧状态任务" in out, (status, out)
# 别名写回时替换为规范字符
out = tl.toggle_task_status_in_text("#### 任务\n- [x] T\n", "T", "in_progress")
assert "- [▶] T" in out, out
# 未知状态兜底 pending
out = tl.toggle_task_status_in_text("#### 任务\n- [▶] T\n", "T", "bogus")
assert "- [ ] T" in out, out
print("[OK] toggle_task_status_in_text 全状态写回规范字符")

# 行尾换行逐字保留（流水线每跑一个节点写两次，吃掉末尾换行会造成无谓文件改动）
_lf = "# s\n\n```tasklist { name: \"T\" }\n- [] a\n```\n"
assert tl.toggle_task_status_in_text(_lf, "a", "done") == (
    "# s\n\n```tasklist { name: \"T\" }\n- [✓] a\n```\n"
), "写回吃掉了文件末尾换行"
_crlf = "# s\r\n\r\n```tasklist { name: \"T\" }\r\n- [] a\r\n```\r\n"
assert tl.toggle_task_status_in_text(_crlf, "a", "done") == (
    "# s\r\n\r\n```tasklist { name: \"T\" }\r\n- [✓] a\r\n```\r\n"
), "CRLF 行尾须逐字保留"
_eof = "# s\n\n```tasklist { name: \"T\" }\n- [] a\n```"   # 本来就没有末尾换行 → 不得凭空加一个
assert tl.toggle_task_status_in_text(_eof, "a", "done") == (
    "# s\n\n```tasklist { name: \"T\" }\n- [✓] a\n```"
), "无末尾换行时不得凭空补一个"
# 写回只改那一行：把目标行摘掉后其余部分须逐字节相同
_before, _after = _lf.splitlines(True), tl.toggle_task_status_in_text(_lf, "a", "done").splitlines(True)
assert len(_before) == len(_after) and [
    i for i in range(len(_before)) if _before[i] != _after[i]
] == [3], "只应改动目标行"
assert tl.toggle_task_status_in_text(_lf, "不存在的任务", "done") == _lf, "未命中须原样返回"
print("[OK] toggle_task_status_in_text 行尾换行/未命中逐字保留")

# ── 4. render_tasks_for_ai 分组 ──
md_ai = (
    "#### 任务\n"
    "- [ ] 未解决任务\n"
    "- [▶] 进行中任务\n"
    "- [🤖] AI完成任务\n"
    "- [✓] 已解决任务\n"
    "- [!] 阻塞任务\n"
)
out = render_tasks_for_ai(tl.parse_task_sections(md_ai))
assert "**尚未解决**" in out and "未解决任务" in out, out
assert "**正在进行中**" in out and "进行中任务" in out, out
assert "**AI 已完成、待人工验证**" in out and "AI完成任务" in out, out
assert "**阻塞中**" in out and "阻塞任务" in out, out
assert "**已解决**" in out and "已解决任务" in out, out
# @STATUS 行带新标签
assert "@STATUS 进行中" in out and "@STATUS AI完成" in out and "@STATUS 阻塞" in out, out
print("[OK] render_tasks_for_ai 五状态分组注入")

# ── 5. _build_task_list_html 状态下拉框 ──
pv = build_preview()
tasks = tl.parse_task_sections(md_ai)
html = pv._build_task_list_html(tasks, {}, heading_text="任务")
# 下拉框直选（非循环点击）+ task-item 携带 data-title/data-status（就地更新定位用）
assert 'onchange="onTaskStatusChange(this)"' in html, html
assert 'onclick="onTaskToggle' not in html, "循环点击徽章已改为下拉框直选"
assert 'data-title="进行中任务"' in html and 'data-title="阻塞任务"' in html, html
assert 'data-status="in_progress"' in html and 'data-status="ai_done"' in html, html
assert 'data-status="blocked"' in html and 'data-status="done"' in html, html
# 五种状态各一个选项；当前状态 selected（五个任务恰好各占一种状态）
for st, label in (
    ("pending", "未解决"),
    ("in_progress", "进行中"),
    ("ai_done", "AI完成"),
    ("done", "已完成"),
    ("blocked", "阻塞"),
):
    assert f'<option value="{st}" selected>{label}</option>' in html, (st, html)
# 下拉框选项顺序与 STATUS_ALL 一致
sel_block = html.split('<select class="task-toggle"', 2)[1].split("</select>")[0]
order = [chunk.split('"')[0] for chunk in sel_block.split('<option value="')[1:]]
assert order == list(tl.STATUS_ALL), order
# 统计行：非零状态分组
assert "1 未解决 · 1 进行中 · 1 AI完成 · 1 已完成 · 1 阻塞" in html, html
# 已完成/AI完成默认折叠正文，其余展开
done_item = html.split('task-status-done"')[1].split('task-item task-status-')[0]
ai_item = html.split('task-status-ai_done"')[1].split('task-item task-status-')[0]
prog_item = html.split('task-status-in_progress"')[1].split('task-item task-status-')[0]
assert '<details class="task-item-body">' in done_item, done_item
assert '<details class="task-item-body">' in ai_item, ai_item
assert '<details class="task-item-body" open>' in prog_item, prog_item
print("[OK] _build_task_list_html 状态下拉框（直选）+ 统计 + 折叠策略")

# ── 6. 模板注入的 TASK_STATUS_ORDER/LABELS 与 core.STATUS_ALL 一致 ──
src = open(mp.__file__, "r", encoding="utf-8").read()
tree = ast.parse(src)
tmpl = None
for node in ast.walk(tree):
    if (isinstance(node, ast.Assign) and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Attribute)
            and node.targets[0].attr == "_html_template"
            and isinstance(node.targets[0].value, ast.Name)
            and node.targets[0].value.id == "self"):
        val = eval(compile(ast.Expression(node.value), "<tmpl>", "eval"), vars(mp))
        if "TASK_STATUS_ORDER" in val:  # MarkdownPreview 的模板（MarkdownTextEdit 没有）
            tmpl = val
assert tmpl is not None, "未找到 MarkdownPreview 模板"
expected_order = f"var TASK_STATUS_ORDER = {json.dumps(list(tl.STATUS_ALL))};"
expected_labels = (
    "var TASK_STATUS_LABELS = "
    f"{json.dumps({s: tl.status_label(s) for s in tl.STATUS_ALL})};"
)
assert expected_order in tmpl, f"JS 顺序应与 STATUS_ALL 一致: {expected_order}"
assert expected_labels in tmpl, "JS 标签映射应来自 status_label"
# 下拉框 onchange 直选当前值回传 Python；循环切换逻辑已移除
assert "sel.value" in tmpl and "bridge.onTaskToggle(title, status)" in tmpl, tmpl
assert "TASK_STATUS_CYCLE" not in tmpl, "循环切换已废弃"
print("[OK] 页面模板 TASK_STATUS_ORDER/LABELS 与 core.md_plugins.task_list 一致")

# ── 7. update_task_item_status 就地更新（不整页重渲）──
class _FakePage:
    def __init__(self):
        self.js_calls = []

    def runJavaScript(self, js, *args):
        self.js_calls.append(js)


class _FakeWeb:
    def __init__(self):
        self._page = _FakePage()

    def page(self):
        return self._page


def build_preview_fake_web():
    m = mp.MarkdownPreview.__new__(mp.MarkdownPreview)
    m._edit_sources = []
    m.web = _FakeWeb()
    m._page_ready = True
    m._needs_render = False
    m._buffer = "old"
    m._append_log = [("md", "old")]
    m._rendered_buffer = "old"
    return m


m = build_preview_fake_web()
m.update_task_item_status("任务A", "done", updated_markdown="new")
assert m._buffer == "new" and m._append_log == [("md", "new")], "buffer 应同步新文本"
assert m._rendered_buffer == "new"
assert len(m.web._page.js_calls) == 1, "应只跑一次 JS 修补（不重建文档）"
js = m.web._page.js_calls[0]
# 就地修补目标项（状态类/下拉框值/data-status）+ 重算统计行
assert "querySelectorAll('.task-list-block .task-item')" in js
assert "setAttribute('data-status', newStatus)" in js
assert "sel.value = newStatus" in js
assert "task-list-count" in js and "window.TASK_STATUS_ORDER" in js
# 不触碰滚动位置（整页重渲的跳顶根因）
assert "window.scrollTo" not in js, "就地更新不应改动滚动位置"
# 页面未就绪：不执行 JS，标记待重渲（buffer 已同步，重放内容正确）
m2 = build_preview_fake_web()
m2._page_ready = False
m2.update_task_item_status("任务A", "done", updated_markdown="new")
assert m2._needs_render is True, "未就绪时应标记待重渲"
assert len(m2.web._page.js_calls) == 0
print("[OK] update_task_item_status 就地更新（buffer 同步 + 未就绪回退标记）")

# ── 8. schedule_editor 接线：切换状态不触发整页重渲 ──
se_src = open(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "ui", "components", "schedule_editor.py",
    ),
    encoding="utf-8",
).read()
assert "blockSignals(True)" in se_src and "blockSignals(False)" in se_src, (
    "更新编辑器文本须阻断 textChanged（其处理链会整页重渲预览）"
)
assert "update_task_item_status" in se_src, "预览应走就地更新"
toggle_fn = se_src.split("def _on_task_toggle")[1].split("\n    def ")[0]
assert "self._refresh_preview()" not in toggle_fn, "切换状态不应整页重渲（滚动会跳顶）"
assert "self.detail_preview.set_markdown(" not in toggle_fn
print("[OK] schedule_editor 切换状态走就地更新（不整页重渲）")

# ── 9. set_task_status：程序化写回入口（流水线任务状态回传走它）──
# 下拉框（_on_task_toggle）与宿主流水线执行器共用同一份实现，避免两套漂移。
assert "def set_task_status(" in se_src and 'step_title: str = ""' in se_src, (
    "缺程序化任务状态写回入口（流水线回传任务状态要用）"
)
set_fn = se_src.split("def set_task_status")[1].split("\n    def ")[0]
assert "toggle_task_status_in_text(text, title, status)" in set_fn, "应复用 core 的写回"
# 阻断 textChanged 在文档级写回底座里（编辑区就地更新的唯一入口）
wd_fn = se_src.split("def _write_document_transform")[1].split("\n    def ")[0]
assert "blockSignals(True)" in wd_fn and "self.save()" in set_fn, (
    "写回须阻断 textChanged 并落盘"
)
assert "update_task_item_status(" in set_fn, "预览须就地更新"
assert "return True" in set_fn and "return False" in set_fn, "须返回是否真的改了文本"
# 下拉框委托给它（不写平行实现）
assert "if self.set_task_status(title, status):" in toggle_fn, (
    "_on_task_toggle 应委托 set_task_status"
)
print("[OK] set_task_status 程序化写回（下拉框复用同一实现）")

# 流水线起跑 / 全部完成时回传任务状态（start_work 接线）
sw_src = open(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "ui", "start_work.py",
    ),
    encoding="utf-8",
).read()
# 任务标题按流水线实例（pr）持有——同项目多条流水线并发时，单值字段会让第一条的
# 标题被第二条覆盖，状态写进别人的任务里（勿回退）。
assert "if pr.task_title and self.editor.set_task_status(\n" in sw_src, (
    "流水线起跑时任务应回传「正在进行」"
)
assert "self.editor.set_task_ai_result(" in sw_src and (
    "pr.task_title, conclusion, step_title=pr.origin_step" in sw_src
), (
    "流水线全部完成时任务应原子回传「AI完成 + AI 结论」"
)
assert "if ok and pr.task_title:" in sw_src, "中断时不得谎报 AI完成（保持正在进行）"
print("[OK] 流水线起跑/完成回传任务状态与结论（进行中 → AI完成）")

# ── 10. 嵌套围栏：外层反引号多、内层少（任务卡片里的 flow_status 状态清单正是这种）──
# 「外层必须比内层反引号多」是 Markdown 的硬规则：_PLUGIN_FENCE_RE 的闭合是**精确等长**，
# 且正则能在反引号串中间起匹配（外 3 内 4 时外层必被内层截断）。所以载体升到 4 个、
# 内层块恒用 3 个。这里锁死载体闭合行定位与「围栏内的勾选行不是任务」。
NESTED = (
    "前注\n"
    "\n"
    "````tasklist { name: \"任务列表\" }\n"
    "- [] 按流程完成flutter_2d_amap\n"
    "\n"
    "  @FLOW 适配测试流程\n"
    "\n"
    "  ```flow_status { name: \"适配测试流程\", task: \"按流程完成flutter_2d_amap\" }\n"
    "  - [🤖] 适配补全\n"
    "  - [▶] 修复文档\n"
    "  ```\n"
    "\n"
    "  代码路径和库名： flutter_2d_amap\n"
    "- [] 按流程完成\n"
    "````\n"
    "尾注\n"
)
spans = tl.extract_tasklist_fences(NESTED)
assert spans == [(2, 14)], f"载体闭合行定位错（内层 3 反引号被当成关闭行）: {spans}"
titles = [t.title for t in tl.parse_tasklist_fences(NESTED)]
assert titles == ["按流程完成flutter_2d_amap", "按流程完成"], titles
first = tl.parse_tasklist_fences(NESTED)[0]
assert "```flow_status" in first.body, "内层块应完整留在任务正文里"
assert "- [🤖] 适配补全" in first.body and "代码路径和库名" in first.body, first.body
# 围栏内的勾选行**不是任务**（与 parse_task_sections 同判据），任务状态写回不得命中它
assert tl.toggle_task_status_in_text(NESTED, "适配补全", "done") == NESTED, (
    "围栏内的节点状态清单行被任务状态写回命中"
)
# 真任务仍只改一行、保行尾
out = tl.toggle_task_status_in_text(NESTED, "按流程完成", "done")
_b, _a = NESTED.splitlines(True), out.splitlines(True)
assert len(_b) == len(_a) and [i for i in range(len(_b)) if _b[i] != _a[i]] == [13], (
    "写回应只改目标行"
)
assert _a[13] == "- [✓] 按流程完成\n", _a[13]
stripped = tl.strip_task_sections(NESTED)
assert "适配补全" not in stripped and "按流程完成" not in stripped, stripped
assert "前注" in stripped and "尾注" in stripped, stripped

# 修正前的两处朴素实现：跑一遍确认它们**确实错**（否则本回归可能只是「本来就对」）
_NAIVE_FENCE_RE = re.compile(r"^\s*(```+|~~~+)")


class _NaiveFenceState:
    """修正前的实现：见围栏行就翻转（三重以上嵌套时才暴露，故一直被掩盖）。"""

    def __init__(self):
        self.in_fence = False

    def update(self, line):
        if _NAIVE_FENCE_RE.match(line):
            self.in_fence = not self.in_fence
            return True
        return False


def _naive_extract_tasklist_fences(text):
    """修正前的实现：任何围栏行都当成载体闭合行。"""
    lines = text.splitlines()
    out, i, n = [], 0, len(lines)
    while i < n:
        if re.match(r"^\s*`{3,}\s*tasklist", lines[i]):
            opener = i
            i += 1
            while i < n and not _NAIVE_FENCE_RE.match(lines[i]):
                i += 1
            if i < n:
                out.append((opener, i))
                i += 1
            else:
                out.append((opener, n - 1))
                break
        else:
            i += 1
    return out


_orig_extract, _orig_state = tl.extract_tasklist_fences, tl._FenceState
try:
    tl.extract_tasklist_fences = _naive_extract_tasklist_fences
    assert tl.extract_tasklist_fences(NESTED) == [(2, 7)], (
        "朴素实现本应在内层开口处截断载体"
    )
    assert [t.title for t in tl.parse_tasklist_fences(NESTED)] == [
        "按流程完成flutter_2d_amap"
    ], "朴素实现本应丢掉载体里的第二个任务"
finally:
    tl.extract_tasklist_fences = _orig_extract
print("[OK] extract_tasklist_fences 嵌套感知（内层块不再截断载体）")

# _FenceState：三层的任务正文（外层块里再嵌一个更少反引号的块，块内有勾选行）
DEEP = (
    "#### 任务\n"
    "- [] 外层任务\n"
    "\n"
    "  ````flow_status { name: \"名\", task: \"外层任务\" }\n"
    "  - [ ] 节点\n"
    "  ```gitbash\n"
    "  - [ ] 这行是代码，不是任务\n"
    "  ```\n"
    "  ````\n"
    "\n"
    "- [] 后一个任务\n"
)
_deep = [t.title for t in tl.parse_task_sections(DEEP)]
assert _deep == ["外层任务", "后一个任务"], f"三层嵌套下任务正文被提前切断: {_deep}"
assert "- [ ] 这行是代码，不是任务" in tl.parse_task_sections(DEEP)[0].body
try:
    tl._FenceState = _NaiveFenceState
    assert [t.title for t in tl.parse_task_sections(DEEP)] == [
        "外层任务", "这行是代码，不是任务", "后一个任务"
    ], "朴素 _FenceState 本应把内层块里的代码行当成新任务"
finally:
    tl._FenceState = _orig_state
assert [t.title for t in tl.parse_task_sections(DEEP)] == ["外层任务", "后一个任务"]
print("[OK] _FenceState 嵌套感知（内层块内的勾选行不再切断正文）")

print("\n=== ALL VERIFICATIONS PASSED ===")
