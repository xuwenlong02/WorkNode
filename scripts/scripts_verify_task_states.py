"""验证：任务列表多状态 + 章节显式结束标记（不实例化 QWebEngineView）。

覆盖：
1. 五种状态的解析（规范字符 + 别名）与 status_mark 写回规范字符
2. `<!-- /tasks -->` / `<!-- /任务列表 -->` 结束标记：其后的内容不再被吞进任务章节
3. toggle_task_status_in_text 全状态写回
4. render_tasks_for_ai 按新状态分组（AI完成单独标注）
5. _build_task_list_html 状态下拉框（直选目标状态，非循环点击）与统计行
6. 页面模板注入的 TASK_STATUS_ORDER/LABELS 与 core.STATUS_ALL 一致
7. update_task_item_status 就地更新 DOM（不整页重渲，保持滚动位置）
8. schedule_editor 切换状态不触发 _refresh_preview 整页重渲
"""
import ast
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import task_list as tl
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
assert tl.next_status("pending") == "in_progress"
assert tl.next_status("in_progress") == "ai_done"
assert tl.next_status("ai_done") == "done"
assert tl.next_status("done") == "blocked"
assert tl.next_status("blocked") == "pending"
assert tl.next_status("bogus") == "in_progress"
print("[OK] 五种状态解析（规范字符 + 别名）+ 标签/循环")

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

# ── 4. render_tasks_for_ai 分组 ──
md_ai = (
    "#### 任务\n"
    "- [ ] 未解决任务\n"
    "- [▶] 进行中任务\n"
    "- [🤖] AI完成任务\n"
    "- [✓] 已解决任务\n"
    "- [!] 阻塞任务\n"
)
out = tl.render_tasks_for_ai(tl.parse_task_sections(md_ai))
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
print("[OK] 页面模板 TASK_STATUS_ORDER/LABELS 与 core.task_list 一致")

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

print("\n=== ALL VERIFICATIONS PASSED ===")
