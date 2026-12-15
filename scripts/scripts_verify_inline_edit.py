"""验证：Typora 式预览双击就地编辑（Request H）。

覆盖三层，全程不实例化 QWebEngineView、不调 processEvents：

1. 渲染标记层（`MarkdownPreview.__new__` 桩直调 `_markdown_to_html`）：
   - 关闭时输出零 `data-wb-edit`（只读预览行为逐字节不变）；
   - 开启时插件块（token_spans 同源登记）/任务章节（原文偏移登记）/普通代码块
     （内容匹配标记）三类可编辑块都拿到唯一索引，raw 是**原始围栏全文**；
   - 提交写回的 find-and-splice 往返（含 nth 同文去重、任务正文里嵌插件围栏、
     tasklist 载体整块一个单元、未闭合围栏不产出单元、~~~ 围栏算 code）；
2. 交互层：`_on_edit_block` 门控与 JS 注入、`editable_source` 越界、
   `_apply_pending_scroll` 一次性恢复、`set_markdown(restore_scroll=…)`、
   `_JsBridge` 新信号（含本地执行任务的 onTaskRun）；
3. 编辑器接线层（`ui.widgets.markdown_preview` 桩注入后构造真 ScheduleEditor）：
   提交信号 → find-and-splice → blockSignals 写回 → save() → 带滚动恢复的
   set_markdown；源码已变化的保守分支（不盲写、提示、刷新预览）。
"""
import os
import re
import sys
import tempfile
import types
from unittest.mock import patch

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
os.chdir(_ROOT)

# QtWebEngineWidgets 必须先于 QCoreApplication 导入（真 QApplication 建在后面）
import ui.widgets.markdown_preview as mdp  # noqa: E402

from PyQt6.QtWidgets import QApplication, QWidget  # noqa: E402
from PyQt6.QtCore import pyqtSignal  # noqa: E402

app = QApplication.instance() or QApplication([])

_passed = 0


def ok(cond, msg):
    global _passed
    assert cond, msg
    _passed += 1
    print(f"  [OK] {msg}")


def read_src(rel):
    with open(os.path.join(_ROOT, rel), "r", encoding="utf-8") as f:
        return f.read()


# ────────────────────────────────────────────────────────────────
# 桩：MarkdownPreview.__new__ + 手工装字段（照 scripts_verify_ai_output_display.make_md）
# ────────────────────────────────────────────────────────────────


class FakePage:
    def __init__(self):
        self.js_calls = []

    def runJavaScript(self, js, *a):
        self.js_calls.append(js)


class FakeWeb:
    def __init__(self):
        self._page = FakePage()

    def page(self):
        return self._page


def make_md(inline=True):
    m = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    m._code_blocks = []
    m._lesson_cache = {}
    m._lesson_counter = 0
    m._action_placeholders = {}
    m._project_path = ""
    m._edit_sources = []
    m._inline_edit = inline
    m._restore_scroll_y = None
    m.web = FakeWeb()
    return m


def render(m, text):
    """一次干净的渲染：登记表与代码块清零后直调 _markdown_to_html"""
    m._edit_sources = []
    m._code_blocks = []
    return m._markdown_to_html(text)


# ────────────────────────────────────────────────────────────────
# 1. 渲染标记层
# ────────────────────────────────────────────────────────────────

DOC = """# 标题

```gitbash
echo hello
```

```python
print("hi")
```

~~~text
波浪线围栏
~~~

#### 📋 任务列表

- [ ] 1. 第一项

  正文文字

- [✓] 2. 第二项

<!-- /tasks -->

收尾正文。
"""

GITBASH_FENCE = "```gitbash\necho hello\n```"
PYTHON_FENCE = '```python\nprint("hi")\n```'
TILDE_FENCE = "~~~text\n波浪线围栏\n~~~"

print("== 1. 渲染标记 ==")

md_off = make_md(inline=False)
html_off = render(md_off, DOC)
ok("data-wb-edit" not in html_off, "关闭时就地编辑：输出零 data-wb-edit")
ok(md_off._edit_sources == [], "关闭时登记表为空")
# 关闭路径的输出与从前逐字节一致（无标记注入即无扰动）
ok("collapsible-code-block" in html_off and "task-list-block" in html_off, "关闭时插件/任务块照常渲染")

md = make_md(inline=True)
html = render(md, DOC)
srcs = md._edit_sources
kinds = [e["kind"] for e in srcs]
ok(kinds.count("plugin") == 1 and kinds.count("task") == 1 and kinds.count("code") == 2,
   f"登记表三类齐全（plugin/task/code=1/1/2），实际 {kinds}")
plug = next(e for e in srcs if e["kind"] == "plugin")
task = next(e for e in srcs if e["kind"] == "task")
codes = [e for e in srcs if e["kind"] == "code"]
heading = next(e for e in srcs if e["kind"] == "heading")
ok(heading["raw"] == "# 标题" and re.search(r'<h1 data-wb-edit="\d+"', html) is not None,
   "步骤标题独立可编辑，范围仅首行")
ok(plug["raw"] == GITBASH_FENCE, "插件单元 raw = 原始围栏全文（含首尾标记行）")
ok(any(c["raw"].rstrip("\n") == PYTHON_FENCE for c in codes), "python 围栏登记为 code 单元")
ok(any(c["raw"].rstrip("\n") == TILDE_FENCE for c in codes), "~~~ 围栏同样登记为 code 单元")
ok(task["raw"].startswith("####"), "任务单元 raw 从章节标题行起")
ok("第一项" in task["raw"] and "第二项" in task["raw"] and "正文文字" in task["raw"],
   "任务单元 raw 覆盖整个章节内容（含任务正文）")
ok("/tasks" not in task["raw"], "结束标记行不在任务 raw 里（结构性标记不被就地编辑误删）")
ok("```" not in task["raw"] or "CODE_BLOCK" not in task["raw"], "任务 raw 是原文（无 CODE_BLOCK 占位符泄漏）")
ok(all(e["nth"] == 0 for e in srcs), "无重复时 nth 全 0")

for i, e in enumerate(srcs):
    ok(f'data-wb-edit="{i}"' in html, f"登记 #{i}（{e['kind']}）在 HTML 中有对应标记")
ok(len(re.findall(r"data-wb-edit=\"\d+\"", html)) == len(srcs), "标记数与登记数一致（无多余注入）")
ok('<div data-wb-edit=' in html and 'class="task-list-block"' in html, "任务卡片根元素被标记")
ok(re.search(r'<pre data-wb-edit="\d+"', html) is not None, "普通代码块的 <pre> 被标记")

# ── 提交写回往返（照 ScheduleEditor._on_preview_edit_committed 的算法）──
from ui.components.schedule_editor import ScheduleEditor  # noqa: E402

find_nth = ScheduleEditor._find_nth


def splice(doc, old, new, nth=0):
    pos = find_nth(doc, old, nth)
    assert pos >= 0, f"找不到原始块: {old[:40]!r}"
    return doc[:pos] + new + doc[pos + len(old):]


print("== 2. 提交写回往返 ==")
renamed_doc = splice(DOC, heading["raw"], "# 新标题", heading["nth"])
ok(renamed_doc.startswith("# 新标题\n") and "echo hello" in renamed_doc,
   "编辑标题只替换首行，保留任务正文")
new_doc = splice(DOC, plug["raw"], GITBASH_FENCE.replace("hello", "world"), plug["nth"])
ok("echo world" in new_doc and "echo hello" not in new_doc, "插件块编辑写回生效")
new_doc = splice(DOC, task["raw"], task["raw"].replace("第一项", "第一项（改）"), task["nth"])
ok("第一项（改）" in new_doc, "任务章节编辑写回生效")
c = next(x for x in codes if x["raw"].rstrip("\n") == PYTHON_FENCE)
new_doc = splice(DOC, c["raw"], PYTHON_FENCE.replace("hi", "bye"), c["nth"])
ok('print("bye")' in new_doc, "普通代码块编辑写回生效")
ok("收尾正文" in new_doc and "波浪线围栏" in new_doc, "其余内容不受影响")

# ── nth 同文去重：两段一模一样的围栏，编辑第二个不动第一个 ──
print("== 3. nth 同文去重 ==")
DUP = f"A\n\n{PYTHON_FENCE}\n\nB\n\n{PYTHON_FENCE}\n\nC"
md2 = make_md()
html2 = render(md2, DUP)
dups = [e for e in md2._edit_sources if e["kind"] == "code" and e["raw"].rstrip("\n") == PYTHON_FENCE]
ok(len(dups) == 2, "两段同文围栏各登记一个单元")
ok(sorted(e["nth"] for e in dups) == [0, 1], "nth 分别为 0/1")
ok(len(re.findall(r'<pre data-wb-edit="\d+"', html2)) == 2, "两个 <pre> 都有标记")
ok(sum(entry['kind'] == 'prose' for entry in md2._edit_sources) == 3,
   "围栏前、围栏间与围栏后的普通文字均可独立编辑")
second = next(e for e in dups if e["nth"] == 1)
after = splice(DUP, PYTHON_FENCE, '```python\nprint("第二个")\n```', second["nth"])
ok(after.count('print("第二个")') == 1 and after.count('print("hi")') == 1,
   "编辑第二处只改第二处（第一处原样保留）")
first = next(e for e in dups if e["nth"] == 0)
after2 = splice(DUP, PYTHON_FENCE, '```python\nprint("第一个")\n```', first["nth"])
ok(after2.count('print("第一个")') == 1 and after2.count('print("hi")') == 1,
   "编辑第一处只改第一处")

# ── 任务正文里嵌插件围栏：插件块单独可编辑（extract 不认章节）+ 章节整体可编辑 ──
print("== 4. 任务正文里嵌插件围栏 ==")
NESTED = "#### 任务\n\n- [ ] 1. 跑命令\n\n  ```gitbash\n  echo inner\n  ```\n\n<!-- /tasks -->\n"
md3 = make_md()
render(md3, NESTED)
kinds3 = [e["kind"] for e in md3._edit_sources]
ok(kinds3.count("plugin") == 1 and kinds3.count("task") == 1,
   f"嵌套文档 = 插件单元 + 任务单元，实际 {kinds3}")
inner = next(e for e in md3._edit_sources if e["kind"] == "plugin")
# 行锚定后 span 从行首起（含缩进空白——与 _scan_plain_code_fences 的 code 单元
# 同一约定：raw 是完整原文行），去掉缩进后才见 opener
ok("echo inner" in inner["raw"] and inner["raw"].lstrip(" \t").startswith("```gitbash"),
   "内层插件围栏的 raw 完整（不是 CODE_BLOCK 占位符）")
ok(find_nth(NESTED, inner["raw"], inner["nth"]) > 0, "内层插件 raw 能在原文中定位（可写回）")
tk = next(e for e in md3._edit_sources if e["kind"] == "task")
ok(inner["raw"] in tk["raw"], "章节单元 raw 包含内层围栏（整章节编辑也成立）")

# ── tasklist 载体（4 反引号）整块一个单元；内层 3 反引号围栏不单独登记 ──
print("== 5. tasklist 载体嵌套 ==")
CARRIER = (
    "# 步骤\n\n````tasklist\n任务清单\n- [ ] 1. 适配\n\n"
    "  ```python\n  print(1)\n  ```\n\n````\n\n尾文\n"
)
md4 = make_md()
html4 = render(md4, CARRIER)
carrier_units = [e for e in md4._edit_sources if e["kind"] == "plugin"]
ok(len(carrier_units) == 1, "载体围栏 = 一个插件单元（内层不进顶层 token 表）")
ok(carrier_units[0]["raw"].startswith("````tasklist"), "载体 raw 从 4 反引号 opener 起")
ok("print(1)" in carrier_units[0]["raw"] and carrier_units[0]["raw"].rstrip().endswith("````"),
   "载体 raw 完整包住内层围栏（未提前截断）")
ok(all(e["raw"].rstrip("\n") != "```python\n  print(1)\n  ```" for e in md4._edit_sources),
   "内层 3 反引号围栏没有独立的 code 单元（在载体内，随载体整体编辑）")

# ── 未闭合围栏：不产出单元、不崩 ──
print("== 6. 未闭合围栏 ==")
UNCLOSED = "正文\n\n```python\nprint(1)\n"
md5 = make_md()
html5 = render(md5, UNCLOSED)
ok(all("print(1)" not in e["raw"] for e in md5._edit_sources), "未闭合围栏不产出可编辑单元")
ok(isinstance(html5, str) and any(entry['kind'] == 'prose' for entry in md5._edit_sources),
   "未闭合围栏前的普通正文仍可编辑，围栏内部不误标")

# ── 内容对不上就不标（_mark_plain_code_blocks 保守分支）──
print("== 7. 内容匹配保守分支 ==")
md6 = make_md()
units6 = [{"raw": "```x\n不存在\n```", "body": "不存在", "offset": 0, "nth": 0}]
out6 = mdp.MarkdownPreview._mark_plain_code_blocks(
    md6, "```x\n不存在\n```", "```x\n不存在\n```", units6
)
ok("<pre" not in out6 or "data-wb-edit" not in out6, "html 里没有对应 <pre> 时不标不崩")
ok(md6._edit_sources == [], "未命中的单元不进登记表")

# ── _protect_code_blocks 行锚定（用户报「// 注释里出现 ``` 截断围栏」的修复）──
print("== 7b. _protect_code_blocks 行锚定 ==")
for inline_code in ('`# // [a] {b} "c"`', '``# // `inner` [a] {b}``',
                    '```# // ``inner`` [a] {b}```'):
    protector = make_md()
    source = 'before ' + inline_code + ' after'
    protected, mapping = protector._protect_code_blocks(source)
    ok(list(mapping.values()) == [inline_code], '行内代码按等长反引号整体保护')
    ok(protector._restore_code_blocks(protected, mapping) == source, '特殊符号代码保护往返不丢字符')
md6b = make_md()
doc_p = "```python\ncd x // 见```备注\n# 不是文档标题\n```\n\n# 真标题\n"
text_p, ph_p = md6b._protect_code_blocks(doc_p)
ok(len(ph_p) == 1, "行中 ``` 不再截断：整块只占一个占位符")
ok("# 不是文档标题" not in text_p and "# 真标题" in text_p,
   "块内 # 不暴露给预处理、块外 # 照常保留")
_round = text_p
for _k, _v in ph_p.items():
    _round = _round.replace(_k, _v)
ok(_round == doc_p, "protect → restore 往返逐字节一致")
# 行中的 ~~~ 同理不被当闭合
doc_t = "~~~text\n注释里 ~~~ 波浪\n真内容\n~~~\n"
_t2, _ph2 = md6b._protect_code_blocks(doc_t)
ok(len(_ph2) == 1 and "真内容" not in _t2, "行中 ~~~ 不截断波浪线围栏")

# ── _mark_editable 幂等 ──
print("== 8. _mark_editable 幂等 ==")
md7 = make_md()
once = mdp.MarkdownPreview._mark_editable(md7, '<div class="a">', 3)
twice = mdp.MarkdownPreview._mark_editable(md7, once, 9)
ok(once == '<div data-wb-edit="3" class="a">', "首次标记注入在标签名之后")
ok(twice == once, "已带标记的 html 不重复注入")

# ────────────────────────────────────────────────────────────────
# 2. 交互层
# ────────────────────────────────────────────────────────────────
print("== 9. 交互层 ==")

md8 = make_md(inline=False)
md8._edit_sources = [{"kind": "code", "raw": "```x\n1\n```", "nth": 0}]
mdp.MarkdownPreview._on_edit_block(md8, "0")
ok(md8.web.page().js_calls == [], "未开启 inline_edit：双击请求被忽略（ai_out 等只读预览）")

md9 = make_md(inline=True)
md9._edit_sources = [{"kind": "code", "raw": "```x\n1\n```", "nth": 0}]
mdp.MarkdownPreview._on_edit_block(md9, "0")
ok(len(md9.web.page().js_calls) == 1 and md9.web.page().js_calls[0].startswith("wbBeginEdit(0,"),
   "开启后双击注入 wbBeginEdit 调用")
ok('"```x\\n1\\n```"' in md9.web.page().js_calls[0], "raw 以 JSON 字符串字面量安全嵌入")
mdp.MarkdownPreview._on_edit_block(md9, "abc")
mdp.MarkdownPreview._on_edit_block(md9, "99")
ok(len(md9.web.page().js_calls) == 1, "非法/越界索引不注入（不崩）")

ok(mdp.MarkdownPreview.editable_source(md9, 0) == md9._edit_sources[0], "editable_source 命中")
ok(mdp.MarkdownPreview.editable_source(md9, 1) is None, "editable_source 越界返回 None")
ok(mdp.MarkdownPreview.editable_source(md9, -1) is None, "editable_source 负索引返回 None")

md9._restore_scroll_y = 123.4
mdp.MarkdownPreview._apply_pending_scroll(md9)
ok(md9.web.page().js_calls[-1] == "window.scrollTo(0, 123)", "待恢复滚动位置转成 scrollTo 调用")
mdp.MarkdownPreview._apply_pending_scroll(md9)
ok(len(md9.web.page().js_calls) == 2, "滚动恢复一次性（清空后不再重复）")
md9._restore_scroll_y = 0
mdp.MarkdownPreview._apply_pending_scroll(md9)
ok(len(md9.web.page().js_calls) == 2, "y=0 不发 scrollTo（页面本就在顶）")
anchor = {"y": 900, "idx": "3", "top": 140}
md9._restore_scroll_y = anchor
mdp.MarkdownPreview._apply_pending_scroll(md9)
anchor_js = md9.web.page().js_calls[-1]
ok('[data-wb-edit=\\"3\\"]' in anchor_js and 'getBoundingClientRect().top - 140' in anchor_js,
   "重渲按编辑块的视口位置恢复，不只恢复绝对 scrollY")
ok(mdp.MarkdownPreview.decode_scroll_restore('{"y":900,"idx":"3","top":140}') == anchor,
   "Web 页面滚动锚点 JSON 可解码")
ok(mdp.MarkdownPreview.decode_scroll_restore("77") == 77.0,
   "旧的数值滚动位置保持兼容")

import inspect  # noqa: E402

sig = inspect.signature(mdp.MarkdownPreview.set_markdown)
ok("restore_scroll" in sig.parameters, "set_markdown 带 restore_scroll 可选参")
md10 = make_md()
md10._render = lambda: None  # 只验证参数落位，不真正渲染
md10._buffer = ""
md10._lesson_cache = {}
md10._lesson_counter = 0
md10._rendered_buffer = ""
md10._append_log = []
md10._needs_render = False
md10._last_task_items = []
md10._last_pipeline_states = {}
md10._active_run_id = ""
md10._run_labels = {}
md10._last_marker_run_id = ""
md10._temp_html_path = None
mdp.MarkdownPreview.set_markdown(md10, "x", restore_scroll=88)
ok(md10._restore_scroll_y == 88, "set_markdown 记录 restore_scroll")
ok(md10._append_log == [("md", "x")], "set_markdown 追加日志照常")

# ── _JsBridge 信号（含本地执行任务 onTaskRun）──
bridge = mdp._JsBridge()
got = {}
bridge.edit_block_requested.connect(lambda i: got.__setitem__("req", i))
bridge.edit_block_committed.connect(lambda i, v, s: got.__setitem__("cmt", (i, v, s)))
bridge.edit_block_drafted.connect(lambda i, v, s: got.__setitem__("draft", (i, v, s)))
bridge.edit_block_cancelled.connect(lambda i: got.__setitem__("cancel", i))
bridge.task_run_requested.connect(lambda t: got.__setitem__("run", t))
bridge.onEditBlock("5")
bridge.onEditBlockCommit("5", "新源码", "321")
bridge.onEditBlockDraft("5", "草稿源码", "322")
bridge.onEditBlockCancel("5")
bridge.onTaskRun("跑构建")
ok(got.get("req") == "5", "onEditBlock 转发 edit_block_requested")
ok(got.get("cmt") == ("5", "新源码", "321"), "onEditBlockCommit 转发 (idx, value, scroll)")
ok(got.get("draft") == ("5", "草稿源码", "322"), "输入草稿实时转发给宿主")
ok(got.get("cancel") == "5", "Esc/未修改还原会通知宿主丢弃草稿")
ok(got.get("run") == "跑构建", "onTaskRun 转发本地执行任务标题")

# ────────────────────────────────────────────────────────────────
# 3. 编辑器接线层（桩 ui.widgets.markdown_preview 后构造真 ScheduleEditor）
# ────────────────────────────────────────────────────────────────
print("== 10. ScheduleEditor 提交接线 ==")

_mp = types.ModuleType("ui.widgets.markdown_preview")


class MarkdownPreviewStub(QWidget):
    """只补 schedule_editor 用到的信号与方法（不渲染、不联网）"""

    save_requested = pyqtSignal(object)
    task_toggle_requested = pyqtSignal(str, str)
    flow_toggle_requested = pyqtSignal(str, str, str, str)
    flow_run_requested = pyqtSignal(str, str)
    flow_restart_requested = pyqtSignal(str, str, str)
    loop_action_requested = pyqtSignal(str, str)
    task_run_requested = pyqtSignal(str)
    edit_block_committed = pyqtSignal(str, str, str)
    edit_block_drafted = pyqtSignal(str, str, str)
    edit_block_cancelled = pyqtSignal(str)

    def __init__(self, *a, **k):
        super().__init__()
        self._md = ""
        self._scroll = None
        self._enabled = False
        self._sources: dict = {}
        self.failed_commits = []

    def clear(self):
        self._md = ""

    def set_markdown(self, md="", restore_scroll=None):
        self._md = md
        self._scroll = restore_scroll

    def set_project_path(self, path=""):
        pass

    def set_execution_scope(self, scope):
        pass

    def enable_inline_edit(self):
        self._enabled = True

    def set_document_provider(self, provider):
        # 记录注入的供给者（schedule_editor 构造即挂 document_text，跨步骤定义回查）
        self._document_provider = provider

    def editable_source(self, idx):
        return self._sources.get(idx)

    def inline_edit_commit_failed(self, idx):
        self.failed_commits.append(idx)

    @staticmethod
    def decode_scroll_restore(value):
        try:
            return float(value)
        except ValueError:
            return __import__('json').loads(value)

    def update_task_item_status(self, *a):
        pass

    def update_flow_node_status(self, *a):
        pass

    def update_flow_pipeline_state(self, *a):
        pass


_mp.MarkdownPreview = MarkdownPreviewStub
_real_mp = sys.modules.get("ui.widgets.markdown_preview")
sys.modules["ui.widgets.markdown_preview"] = _mp
try:
    import ui.components.schedule_editor as se_mod  # noqa: E402

    se_mod.ScheduleEditor  # 确认导入成功

    from models.data_models import WorkStep  # noqa: E402

    tmp = tempfile.mkdtemp(prefix="wb_inline_edit_")
    sched = os.path.join(tmp, "schedule.md")
    OLD_FENCE = "```python\nprint('old')\n```"
    with open(sched, "w", encoding="utf-8") as f:
        f.write("# 根\n\n正文甲\n\n" + OLD_FENCE + "\n\n正文乙\n")

    editor = se_mod.ScheduleEditor()
    pv = editor.detail_preview
    ok(pv._enabled, "构造即开启预览就地编辑（enable_inline_edit）")
    # 构造即挂整篇供给者：跨步骤定义回查（ctx.document）用，见 scripts_verify_flowchart_ai §11
    # （bound method 每次访问都是新对象，恒等须用 == 比 __self__ + __func__）
    ok(getattr(pv, "_document_provider", None) == editor.definition_document,
       "构造即注入 document_text 供给者（flow_status 跨步骤回查定义）")

    editor.set_step(WorkStep(title="根", level=0), sched)
    ok("print('old')" in editor.detail_edit.toPlainText(), "根步骤装载文件全文")

    logs = []
    editor.log_message.connect(lambda s: logs.append(s))
    pv._sources = {0: {"kind": "code", "raw": OLD_FENCE, "nth": 0}}

    NEW_FENCE = "```python\nprint('new')\n```"
    pv.edit_block_committed.emit("0", NEW_FENCE, "77")
    ok("print('new')" in editor.detail_edit.toPlainText(), "提交后编辑区文本已更新")
    ok("print('old')" not in editor.detail_edit.toPlainText(), "旧围栏被替换（不是追加）")
    ok("正文甲" in editor.detail_edit.toPlainText() and "正文乙" in editor.detail_edit.toPlainText(),
       "块外正文不受影响")
    ok(pv._md == editor.detail_edit.toPlainText(), "预览收到重渲（set_markdown）")
    ok(pv._scroll == 77.0, "重渲带滚动恢复位置")
    with open(sched, "r", encoding="utf-8") as f:
        on_disk = f.read()
    ok("print('new')" in on_disk and "print('old')" not in on_disk, "save() 已把新源码落盘")
    ok(any("已保存" in s for s in logs), "保存日志照常")

    # 复现真实竞态：输入事件已到宿主，但 WebEngine 的 blur/commit 还没到，用户立即
    # 点击任务树触发 set_step。set_step 必须先把暂存草稿写入当前步骤再加载。
    pv._sources = {0: {"kind": "code", "raw": NEW_FENCE, "nth": 0}}
    FAST_DRAFT = "```python\nprint('fast-click')\n```"
    pv.edit_block_drafted.emit("0", FAST_DRAFT, "78")
    editor.set_step(WorkStep(title="根", level=0), sched)
    with open(sched, "r", encoding="utf-8") as f:
        ok("print('fast-click')" in f.read(), "输入后立即点外部切步骤，草稿仍先保存")
    ok(editor._pending_preview_edit is None, "草稿成功落盘后清除暂存态")

    # 磁盘短暂失败时 textarea 不能被锁死；继续输入后应以新草稿重试成功。
    pv._sources = {0: {"kind": "code", "raw": FAST_DRAFT, "nth": 0}}
    FAILED_DRAFT = "```python\nprint('disk-failed')\n```"
    with patch.object(editor, 'save', side_effect=OSError('disk unavailable')):
        pv.edit_block_drafted.emit("0", FAILED_DRAFT, "79")
        pv.edit_block_committed.emit("0", FAILED_DRAFT, "79")
    ok(editor._pending_preview_edit is not None and pv.failed_commits[-1:] == ["0"],
       "写盘失败时保留 textarea 草稿并解除提交锁")
    RETRIED_DRAFT = "```python\nprint('retry-ok')\n```"
    pv.edit_block_drafted.emit("0", RETRIED_DRAFT, "80")
    pv.edit_block_committed.emit("0", RETRIED_DRAFT, "80")
    with open(sched, "r", encoding="utf-8") as f:
        ok("print('retry-ok')" in f.read(), "写盘恢复后继续编辑可成功重试")

    # 源码已变化：不盲写
    logs.clear()
    before = editor.detail_edit.toPlainText()
    before_scroll = pv._scroll
    pv._sources = {1: {"kind": "code", "raw": "```x\n不存在的旧块\n```", "nth": 0}}
    pv.edit_block_committed.emit("1", "```x\n改\n```", "0")
    ok(editor.detail_edit.toPlainText() == before, "源码已变化时不写编辑区")
    ok(pv._md == before, "源码已变化时预览刷新回真实状态")
    ok(pv._scroll == before_scroll, "冲突时不重渲页面，textarea 草稿保持可见")
    ok(any("暂未保存" in s for s in logs), "冲突时保留草稿并给出提示日志")
    ok(pv.failed_commits[-1:] == ["1"], "冲突时解除提交锁，编辑框可继续重试")
    pv.edit_block_cancelled.emit("1")
    ok(editor._pending_preview_edit is None, "冲突草稿按 Esc 后正确丢弃")

    from PyQt6.QtCore import QEvent
    editor._caret_active = False
    editor.insert_plugin_template('```tasklist\n- [ ] 新插入的普通任务\n```')
    draft = editor.editor_text
    editor.eventFilter(editor.detail_edit, QEvent(QEvent.Type.FocusOut))
    with open(sched, encoding='utf-8') as f:
        ok('新插入的普通任务' in f.read(), '插入 tasklist 后源码失焦会保存普通任务')
    editor.set_step(WorkStep(title='根', level=0), sched)
    ok('新插入的普通任务' in editor.editor_text, '重新选择步骤不会丢失 tasklist')
    editor._caret_active = False
    editor.insert_plugin_template('```tasklist\n- [ ] 切换前新增任务\n```')
    editor.set_step(WorkStep(title='根', level=0), sched)
    ok('切换前新增任务' in editor.editor_text, '未触发失焦时切换步骤也先保存')
    editor._caret_active = False
    editor.insert_plugin_template('```tasklist\n- [ ] 保存失败时保留任务\n```')
    draft = editor.editor_text
    with patch.object(editor, 'save', side_effect=OSError('disk unavailable')):
        editor.set_step(WorkStep(title='别的步骤', level=1), sched)
        ok(editor.editor_text == draft and editor.current_step.level == 0,
           '写盘失败保留草稿和原步骤，不用磁盘旧内容覆盖')
    ok(editor.save_if_modified(), '可在保存失败后重试')
    with open(sched, 'a', encoding='utf-8') as f:
        f.write('\n外部追加内容\n')
    ok(editor.save_if_modified(), '无修改的编辑器无需重新保存')
    with open(sched, encoding='utf-8') as f:
        ok('外部追加内容' in f.read(), '未修改时不覆盖外部磁盘更新')
    editor.deleteLater()
finally:
    sys.modules["ui.widgets.markdown_preview"] = _real_mp

# ────────────────────────────────────────────────────────────────
# 4. 源码断言（模板 JS/CSS、接线、Tab 改名、core 的 token_spans）
# ────────────────────────────────────────────────────────────────
print("== 11. 源码断言 ==")

mp_src = read_src("ui/widgets/markdown_preview.py")
mp_src += read_src("ui/markdown_assets/inline_edit.js")
for needle, what in [
    ("function wbBeginEdit(", "模板含 wbBeginEdit"),
    ("function wbCommitEdit(", "模板含 wbCommitEdit"),
    ("function wbRestoreEdit(", "模板含 wbRestoreEdit"),
    ("document.addEventListener('dblclick'", "模板含双击监听"),
    ("closest('[data-wb-edit]')", "双击按 data-wb-edit 定位"),
    ("bridge.onEditBlockCommit(", "提交经桥上报宿主"),
    (".wb-edit-area", "编辑态 textarea 样式"),
    ("[data-wb-edit]:not([data-wb-document]):hover", "可编辑块悬停提示样式"),
    ("function onTaskRunClick(", "本地执行任务按钮 JS"),
    (".local-run-btn", "本地执行按钮 CSS"),
    (".task-local-badge", "本地执行徽章 CSS"),
    ('def onEditBlockCommit(self, idx: str, value: str, scroll_y: str)', "桥槽 onEditBlockCommit"),
    ("task_run_requested = pyqtSignal(str)", "本地执行任务信号"),
]:
    ok(needle in mp_src, what)
ok(".task-status-local" not in mp_src, "task-status-local 旧样式已随第六状态移除（方案②返工）")

se_src = read_src("ui/components/schedule_editor.py")
ok('addTab(edit_widget, "📝 源码")' in se_src, "编辑页 Tab 更名「📝 源码」")
ok('addTab(preview_widget, "👁 渲染")' in se_src, "预览页 Tab 更名「👁 渲染」")
ok("📝 编辑" not in se_src and "👁 预览" not in se_src, "旧 Tab 名无残留")
ok("enable_inline_edit()" in se_src, "构造开启就地编辑")
ok("edit_block_committed.connect(self._on_preview_edit_committed)" in se_src, "提交信号接线")
ok("task_run_requested.connect(self.task_run_requested)" in se_src, "本地执行信号转发")

proc_src = read_src("core/md_plugins/process.py")
ok("token_spans: list | None = None" in proc_src, "extract_plugin_fences 可选 token_spans")
ok('if token_spans is not None:' in proc_src, "仅产 token 的围栏收集 span")

# core 纯逻辑：token 与 span 同源对齐
from core.md_plugins import PluginContext, extract_plugin_fences  # noqa: E402

ctx = PluginContext(project_path="", code_blocks=[], document="")
sample = "前文\n\n```gitbash\necho a\n```\n\n```python\nx\n```\n\n后文\n"
spans: list = []
_prose, toks = extract_plugin_fences(sample, ctx, token_spans=spans)
ok(len(toks) == 1 and len(spans) == 1, "未注册围栏不产 token 也不进 spans")
ok(sample[spans[0][0]:spans[0][1]] == "```gitbash\necho a\n```", "span 切出的就是原始围栏全文")

# _find_nth 纯函数
ok(find_nth("abcabcabc", "abc", 0) == 0, "_find_nth 第 1 次出现")
ok(find_nth("abcabcabc", "abc", 2) == 6, "_find_nth 第 3 次出现")
ok(find_nth("abcabc", "abc", 5) == -1, "_find_nth 次数不足返回 -1")
ok(find_nth("abc", "", 0) == -1, "_find_nth 空串返回 -1")

# AI conclusions are applied without re-rendering: source IDs must remain editable.
from core.md_plugins.tasklist_edit import edit_tasklist
from core.md_plugins.task_list import parse_tasklist_fences

with tempfile.TemporaryDirectory() as directory:
    filename = os.path.join(directory, "schedule.md")
    source = "# Task\n\n```tasklist\n- [ ] Original\nbody\n```\n\n```python\nprint('keep')\n```\n"
    with open(filename, "w", encoding="utf-8") as stream:
        stream.write(source)
    with patch.dict(sys.modules, {"ui.widgets.markdown_preview": _mp}):
        editor = ScheduleEditor()
    editor.set_step(WorkStep(level=1, title="Task"), filename)
    preview = make_md()
    preview._buffer = editor.editor_text
    preview._page_ready = True
    render(preview, preview._buffer)
    task_idx = next(i for i, entry in enumerate(preview._edit_sources) if "tasklist" in entry["raw"])
    old_entry = dict(preview.editable_source(task_idx))
    original_count = len(preview._edit_sources)
    editor.detail_preview.update_task_ai_result = preview.update_task_ai_result
    editor.detail_preview.editable_source = preview.editable_source
    ok(editor.set_task_ai_result("Original", "First conclusion"), "AI 结论回填成功")
    ok("First conclusion" in preview.editable_source(task_idx)["raw"], "就地回填同步右键编辑源码")
    ok(old_entry != preview.editable_source(task_idx), "过期菜单快照可检测到结论变化")
    ok(editor.set_task_ai_result("Original", "Revised conclusion"), "重复回填替换结论")
    entry = preview.editable_source(task_idx)
    ok("Revised conclusion" in entry["raw"] and "First conclusion" not in entry["raw"], "二次回填后源码索引仍正确")
    ok(len(preview._edit_sources) == original_count, "就地回填保留 DOM 编辑索引数量与顺序")
    added = edit_tasklist(entry["raw"], "add", 0, "New task\nnew details")
    editor.detail_preview.edit_block_committed.emit(str(task_idx), added, "120")
    with open(filename, encoding="utf-8") as stream:
        saved = stream.read()
    ok([t.title for t in parse_tasklist_fences(saved)] == ["Original", "New task"], "结论回填后立即添加任务成功落盘")
    ok("Revised conclusion" in saved and "new details" in saved and "print('keep')" in saved,
       "添加任务保留 AI 结论、新任务正文及后续代码块")
    editor.set_step(WorkStep(level=1, title="Task"), filename)
    ok("New task" in editor.editor_text, "重新打开步骤后新增任务仍在")

    # Both receipts use the dispatch-time snapshots.  Saving the first result
    # must not make the second task stale or overwrite the first conclusion.
    source = '# Task\n\n```tasklist\n- [ ] First\nfirst details\n- [ ] Second\nsecond details\n```\n'
    with open(filename, 'w', encoding='utf-8') as stream:
        stream.write(source)
    editor.set_step(WorkStep(level=1, title='Task'), filename)
    snapshots = parse_tasklist_fences(editor.editor_text)
    for task in snapshots:
        ok(editor.set_task_ai_result(task.title, task.title + ' completed', expected_task=task),
           '同轮两任务按原始快照依次回填：' + task.title)
    with open(filename, encoding='utf-8') as stream:
        saved = stream.read()
    results = parse_tasklist_fences(saved)
    ok([task.status for task in results] == ['ai_done', 'ai_done'], '同轮两任务的 AI完成 状态均实际落盘')
    ok('First completed' in results[0].body and 'Second completed' in results[1].body,
       '同轮两任务的结论均保留，后写不覆盖先写')

# Blank-area menus use the same commit path as inline edits, without switching tabs.
from types import SimpleNamespace
from PyQt6.QtWidgets import QMenu
from core.md_plugins.templates import TEMPLATES
import ui.components.plugin_dialogs as insert_dialog

class AppendDialog:
    accepted = True
    during_exec = staticmethod(lambda: None)

    def __init__(self, parent, plugin_name):
        ok(plugin_name == TEMPLATES[0].name, "空白菜单传递所选插件类型")

    def exec(self):
        self.during_exec()
        return self.accepted

    def result_fence(self):
        return '```gitbash\necho added\n```', ''

def choose_plugin(menu, *_):
    return menu.actions()[0].menu().actions()[0]

with tempfile.TemporaryDirectory() as directory:
    filename = os.path.join(directory, 'schedule.md')
    for source in ('', '# Task\n\nKeep body.\n\n```python\nprint(1)\n```'):
        with open(filename, 'w', encoding='utf-8') as stream:
            stream.write(source)
        with patch.dict(sys.modules, {'ui.widgets.markdown_preview': _mp}):
            editor = ScheduleEditor()
        editor.set_step(WorkStep(level=0, title='Root'), filename)
        pv = editor.detail_preview
        entry = {'kind': 'document', 'raw': source, 'nth': 0}
        pv._sources = {0: entry}
        view = SimpleNamespace(
            _inline_edit=True, _last_render_token=1, editable_source=pv.editable_source,
            edit_block_committed=pv.edit_block_committed,
        )
        view._on_document_context = lambda *args: mdp.MarkdownPreview._on_document_context(view, *args)
        # A source caret left at the start must not affect rendered blank-area insertion.
        editor._caret_active = True
        with patch.object(mdp, 'QMenu', side_effect=lambda _: QMenu()), \
             patch.object(QMenu, 'exec', choose_plugin), \
             patch.object(insert_dialog, 'create_plugin_insert_dialog', AppendDialog):
            mdp.MarkdownPreview._on_task_context(view, '0', -1, '120')
            expected = source + ('\n\n' if source else '') + '```gitbash\necho added\n```'
            with open(filename, encoding='utf-8') as stream:
                ok(stream.read().rstrip('\n') == expected, '空任务和普通任务均追加插件并保存，原内容完整保留')
            ok(editor.detail_tabs.currentIndex() == 1 and pv._scroll == 120,
               '空白处添加后保持渲染模式和滚动位置')
            # Cancellation and switching tasks while the dialog is open must not write.
            count = []
            view.edit_block_committed = SimpleNamespace(emit=lambda *args: count.append(args))
            with patch.object(AppendDialog, 'accepted', False):
                mdp.MarkdownPreview._on_task_context(view, '0', -1, '120')
            ok(not count, '取消添加不写入')
            with patch.object(AppendDialog, 'during_exec', staticmethod(lambda: setattr(view, '_last_render_token', 2))), \
                 patch.object(mdp.QMessageBox, 'information') as notice:
                mdp.MarkdownPreview._on_task_context(view, '0', -1, '120')
                ok(not count and notice.called, '对话框期间切换任务拒绝过期写入')
            view._inline_edit = False
            mdp.MarkdownPreview._on_task_context(view, '0', -1, '120')
            ok(not count, '只读预览不提供添加功能')
        editor.deleteLater()

# Delete a duplicated top-level plugin through the real editor commit/save path.
with tempfile.TemporaryDirectory() as directory:
    filename = os.path.join(directory, 'schedule.md')
    command = '```gitbash\necho keep\n```'
    source = '# Root\n\nFirst\n' + command + '\n\nSecond\n' + command + '\n\nAfter\n'
    with open(filename, 'w', encoding='utf-8') as stream:
        stream.write(source)
    with patch.dict(sys.modules, {'ui.widgets.markdown_preview': _mp}):
        editor = ScheduleEditor()
    editor.set_step(WorkStep(level=0, title='Root'), filename)
    pv = editor.detail_preview
    pv._sources = {0: {'kind': 'plugin', 'raw': command, 'nth': 1}}
    view = SimpleNamespace(
        _inline_edit=True, _last_render_token=1, editable_source=pv.editable_source,
        edit_block_committed=pv.edit_block_committed,
    )
    def choose_delete(menu, *_):
        return next(action for action in menu.actions() if action.text() == '删除当前插件')
    with patch.object(mdp, 'QMenu', side_effect=lambda _: QMenu()), \
         patch.object(QMenu, 'exec', choose_delete):
        mdp.MarkdownPreview._on_task_context(view, '0', -1, '120')
    with open(filename, encoding='utf-8') as stream:
        saved = stream.read()
    at = source.rfind(command)
    expected = source[:at] + source[at + len(command):]
    ok(saved.rstrip('\n') == expected.rstrip('\n'), '删除重复插件只移除所点的第二个，并保存原有正文')
    ok(editor.detail_tabs.currentIndex() == 1 and pv._scroll == 120, '删除插件后保持渲染模式和滚动位置')
    editor.set_step(WorkStep(level=0, title='Root'), filename)
    ok(editor.editor_text.count(command) == 1, '重新打开任务后插件删除结果仍在')
    editor.deleteLater()

# Settings use the same real persistence path as inline edits, including nth and scroll.
from ui.components.plugin_edit_dialog import PluginEditDialog
def verify_plugin_settings_persistence(lesson, canonical=None):
    with tempfile.TemporaryDirectory() as directory:
        filename = os.path.join(directory, 'schedule.md')
        source = '# Root\n\nFirst\n' + lesson + '\n\nSecond\n' + lesson + '\n\nAfter\n'
        with open(filename, 'w', encoding='utf-8') as stream:
            stream.write(source)
        with patch.dict(sys.modules, {'ui.widgets.markdown_preview': _mp}):
            editor = ScheduleEditor()
        editor.set_step(WorkStep(level=0, title='Root'), filename)
        pv = editor.detail_preview
        pv._sources = {0: {'kind': 'plugin', 'raw': lesson, 'nth': 1}}
        if canonical:
            pv._sources[0]['plugin_source'] = canonical
        view = QWidget()
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = pv.editable_source
        view.edit_block_committed = pv.edit_block_committed
        def choose_settings(menu, *_):
            return next(action for action in menu.actions() if action.text() == '插件设置')
        def save_settings(dialog):
            dialog.inputs['param'].setText('E:/new project')
            dialog.save()
            return dialog.result()
        with patch.object(mdp, 'QMenu', side_effect=lambda _: QMenu()), \
             patch.object(QMenu, 'exec', choose_settings), \
             patch.object(PluginEditDialog, 'exec', save_settings):
            mdp.MarkdownPreview._on_plugin_context(view, '0', canonical or lesson, -1, '120')
        updated_lesson = '```lesson { name: flutter_test, param: "E:/new project" }\n```'
        at = source.rfind(lesson)
        with open(filename, encoding='utf-8') as stream:
            saved = stream.read()
        expected = source[:at] + updated_lesson + source[at + len(lesson):]
        ok(saved.rstrip('\n') == expected.rstrip('\n'), '插件设置只修改并保存第二个同文插件的参数')
        ok(editor.detail_tabs.currentIndex() == 1 and pv._scroll == 120, '保存插件设置后保留渲染模式和滚动位置')
        editor.set_step(WorkStep(level=0, title='Root'), filename)
        ok(updated_lesson in editor.editor_text and lesson in editor.editor_text, '重新打开任务后参数修改仍在，另一插件不受影响')
        view.close()
        editor.deleteLater()

canonical = '```lesson { name: flutter_test, param: "E:/old" }\n```'
verify_plugin_settings_persistence(canonical)
verify_plugin_settings_persistence('@LESSON flutter_test(project=E:/old)', canonical)

# Prose edits use their own source range, even when identical text surrounds a plugin.
with tempfile.TemporaryDirectory() as directory:
    filename = os.path.join(directory, 'schedule.md')
    prose = '重复正文 **加粗**，包含 `内联代码`。'
    command = '```powershell\nWrite-Output keep\n```'
    source = '# Root\n\n' + prose + '\n\n' + command + '\n\n' + prose + '\n'
    with open(filename, 'w', encoding='utf-8') as stream:
        stream.write(source)
    with patch.dict(sys.modules, {'ui.widgets.markdown_preview': _mp}):
        editor = ScheduleEditor()
    editor.set_step(WorkStep(level=0, title='Root'), filename)
    rendered = make_md()
    render(rendered, editor.editor_text)
    index, entry = next((i, item) for i, item in enumerate(rendered._edit_sources)
                        if item['kind'] == 'prose' and item['nth'] == 1)
    pv = editor.detail_preview
    pv._sources = {index: entry}
    editor._on_preview_edit_drafted(str(index), '取消的输入', '120')
    editor._on_preview_edit_cancelled(str(index))
    ok(editor.editor_text == source and editor._pending_preview_edit is None,
       '取消散文编辑保留原文和插件，不写入草稿')
    pv.edit_block_committed.emit(str(index), '修改后的第二段正文。', '120')
    expected = source[:source.rfind(prose)] + source[source.rfind(prose):].replace(prose, '修改后的第二段正文。', 1)
    with open(filename, encoding='utf-8') as stream:
        saved = stream.read()
    ok(saved == expected, '散文提交只修改第二处同文段落，插件和第一段逐字保留')
    ok(editor.detail_tabs.currentIndex() == 1 and pv._scroll == 120,
       '散文提交后保留渲染模式和滚动位置')
    editor.set_step(WorkStep(level=0, title='Root'), filename)
    ok(editor.editor_text == expected, '重新打开任务后散文修改仍在')
    editor.deleteLater()

# New prose can be inserted from empty tasks or between source-owned blocks.
from core.markdown.prose import add_prose_gaps, prose_gap_value
command = '```powershell\nWrite-Output keep\n```'
for source in ('', '# Root\n', '# Root\n\n' + command + '\n\n' + command + '\n'):
    with tempfile.TemporaryDirectory() as directory:
        filename = os.path.join(directory, 'schedule.md')
        with open(filename, 'w', encoding='utf-8') as stream:
            stream.write(source)
        with patch.dict(sys.modules, {'ui.widgets.markdown_preview': _mp}):
            editor = ScheduleEditor()
        editor.set_step(WorkStep(level=0, title='Root'), filename)
        renderer = make_md()
        renderer._buffer = editor.editor_text
        html = render(renderer, renderer._buffer)
        add_prose_gaps(html, renderer._buffer, renderer._edit_sources, renderer._register_prose_gap)
        gaps = [(index, entry) for index, entry in enumerate(renderer._edit_sources) if entry['kind'] == 'prose-gap']
        index, entry = gaps[1] if source.count(command) == 2 else gaps[-1]
        pv = editor.detail_preview
        pv._sources = {index: entry}
        editor._on_preview_edit_drafted(str(index), '未保存的正文', '120')
        ok(editor._materialize_pending_preview_edit(), '新增散文草稿可合并到源码，支持空任务')
        editor._on_preview_edit_drafted(str(index), '继续输入的正文', '120')
        editor._on_preview_edit_cancelled(str(index))
        ok(editor.editor_text == source, '取消新增散文还原原始空白和两侧插件')
        text = '新增 **正文**\n中文第二行'
        pv.edit_block_committed.emit(str(index), text, '120')
        expected = source[:entry['offset']] + prose_gap_value(entry, text) + source[entry['end']:]
        with open(filename, encoding='utf-8') as stream:
            saved = stream.read()
        ok(saved == expected, '渲染页新增散文成功保存，换行和插件完整保留')
        editor.set_step(WorkStep(level=0, title='Root'), filename)
        ok(editor.editor_text == expected, '重新打开任务后新增散文仍在')
        editor._on_preview_edit_drafted(str(index), '过期草稿', '120')
        with patch.object(se_mod.QApplication, 'beep'):
            ok(not editor._materialize_pending_preview_edit(), '旧页面插入位置失效时拒绝覆盖新文档')
        ok(editor.editor_text == expected, '位置冲突后保留原文和输入草稿')
        editor._pending_preview_edit = None
        editor.deleteLater()

print(f"\n=== ALL VERIFICATIONS PASSED ({_passed}) ===")
