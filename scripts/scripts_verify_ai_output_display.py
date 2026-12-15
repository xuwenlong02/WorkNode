"""验证：AI 输出界面显示 — 页面加载期间增量 append 不再丢失。

WebEngine 在沙箱中会崩（exit 127），这里用 FakeWeb 桩替换 web，
只验证 MarkdownPreview 的状态机：setHtml 异步加载期间 append_markdown
必须回退全量重渲（_buffer 全量），不能走增量 runJavaScript。
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QUrl

import ui.widgets.markdown_preview as mdp


class FakeSignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        for s in list(self._slots):
            s(*args)


class FakePage:
    def __init__(self):
        self.js_calls = []
        self.web_channel = None

    def setWebChannel(self, ch):
        self.web_channel = ch

    def runJavaScript(self, js):
        self.js_calls.append(js)


class FakeWeb:
    def __init__(self, parent=None):
        self.loadStarted = FakeSignal()
        self.loadFinished = FakeSignal()
        self.html_calls = []
        self.url_calls = []  # setUrl 记录
        self._page = FakePage()

    def page(self):
        return self._page

    def setHtml(self, html):
        self.html_calls.append(html)

    def setUrl(self, url):
        self.url_calls.append(url)

    def installEventFilter(self, obj):
        pass


def make_md():
    obj = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    obj._code_blocks = []
    obj._buffer = ""
    obj._page_initialized = False
    obj._page_ready = True
    obj._load_count = 0
    obj._needs_render = False
    obj._rendered_buffer = ""
    obj._append_log = []
    obj._lesson_cache = {}
    obj._lesson_counter = 0
    obj._action_placeholders = {}
    obj._project_path = ""
    obj._document_path = ""
    obj._last_task_items = []
    obj._last_pipeline_states = {}
    # 当前 run 归组键（并发 run 各归各组），等效真类 __init__ 的默认值
    obj._active_run_id = ""
    obj._run_labels = {}
    obj._run_statuses = {}
    obj._running_phase_runs = set()
    obj._temp_html_path = None
    obj._last_render_token = 0
    obj._html_template = "<html><body>{content}</body></html>"
    obj.web = FakeWeb()
    obj._markdown_to_html = mdp.MarkdownPreview._markdown_to_html.__get__(obj)
    obj._render = mdp.MarkdownPreview._render.__get__(obj)
    obj._load_html = mdp.MarkdownPreview._load_html.__get__(obj)
    obj._on_render_watchdog = mdp.MarkdownPreview._on_render_watchdog.__get__(obj)
    obj.set_markdown = mdp.MarkdownPreview.set_markdown.__get__(obj)
    obj.append_markdown = mdp.MarkdownPreview.append_markdown.__get__(obj)
    obj._append_html = mdp.MarkdownPreview._append_html.__get__(obj)
    obj._inject_dom = mdp.MarkdownPreview._inject_dom.__get__(obj)
    obj._on_web_load_started = mdp.MarkdownPreview._on_web_load_started.__get__(obj)
    obj._on_web_load_finished = mdp.MarkdownPreview._on_web_load_finished.__get__(obj)
    obj.update_task_list = mdp.MarkdownPreview.update_task_list.__get__(obj)
    obj._build_task_board_html = mdp.MarkdownPreview._build_task_board_html.__get__(obj)
    return obj


def _html_text(html):
    """从 setHtml 的 HTML 里粗略取 body 文本（只验证包含关系）"""
    return html


# ── 场景 1：重启后加载旧内容 + 加载期间流式追加 ──
# 契约（避免大文档 + 加载期间持续流式输出把 UI 线程冻结）：
# 加载期间追加只累积标记（_needs_render），不逐块整文档重渲；
# 加载完成时统一重渲一次，内容不丢失。
md = make_md()
md.set_markdown("## 旧记录\n")
assert md.web.html_calls and "旧记录" in md.web.html_calls[0], "set_markdown 应触发 setHtml"
assert md._page_ready is False, "setHtml 后页面应标记为未就绪"

md._on_web_load_started()              # 加载 #1 开始（set_markdown 的 setHtml）
md.append_markdown("初始化消息\n")      # 页面未就绪 → 只累积标记，不立即重渲
assert md._page_ready is False, "加载中不应恢复就绪"
assert len(md.web.html_calls) == 1, f"加载中追加不应立即重渲，实际 {len(md.web.html_calls)}"
assert md._needs_render is True, "加载中追加应标记 needs_render"
assert len(md.web._page.js_calls) == 0, "加载中不应走增量 runJavaScript"
# 加载 #1 完成 → 统一重渲一次（含旧记录 + 初始化消息）
md._on_web_load_finished(True)
assert len(md.web.html_calls) == 2, f"加载完成应统一重渲一次，实际 {len(md.web.html_calls)}"
assert "旧记录" in md.web.html_calls[1] and "初始化消息" in md.web.html_calls[1], \
    "加载中追加的内容必须包含进统一重渲"
assert md._page_ready is False, "重渲已开始新加载，页面回到未就绪"
# 重渲的新加载完成 → 就绪，且显示已与 buffer 一致
md._on_web_load_started()
md._on_web_load_finished(True)
assert md._page_ready is True, "全部加载完成后应就绪"
assert md._rendered_buffer == md._buffer, "显示应与 buffer 一致"

# 页面就绪后再追加 → 走增量 runJavaScript（不再全量重渲）
js_before = len(md.web._page.js_calls)
md.append_markdown("新输出A\n")
assert len(md.web._page.js_calls) == js_before + 1, "就绪后应走增量 append"
assert len(md.web.html_calls) == 2, "就绪后不应再全量重渲"
assert md._buffer == "## 旧记录\n初始化消息\n新输出A\n", f"buffer 应完整累积，实际 {md._buffer!r}"
print("[OK] 场景1：旧内容加载 + 加载期间流式追加延迟统一重渲，内容不丢失")

# ── 场景 2：setHtml 后页面一直未就绪（极端慢），追加只累积，加载完成统一渲染 ──
md2 = make_md()
md2.set_markdown("# 旧\n")
md2._on_web_load_started()             # 加载 #1（set_markdown 的 setHtml）
for chunk in ("a\n", "b\n", "c\n"):
    md2.append_markdown(chunk)         # 加载中 → 只累积标记
assert len(md2.web.html_calls) == 1, f"加载期间追加不应重渲，实际 {len(md2.web.html_calls)}"
assert md2._needs_render is True, "应有未渲染的累积内容"
assert md2._buffer == "# 旧\na\nb\nc\n", "加载期间内容应完整累积（不丢失）"
assert len(md2.web._page.js_calls) == 0, "未就绪时不应走增量"
# 加载完成 → 一次统一重渲含全部内容
md2._on_web_load_finished(True)
assert len(md2.web.html_calls) == 2, f"加载完成应统一重渲一次，实际 {len(md2.web.html_calls)}"
assert all(k in md2.web.html_calls[-1] for k in ("旧", "a", "b", "c")), \
    "统一重渲应含全部累积内容"
assert md2._load_count == 0
print("[OK] 场景2：页面长期未就绪时内容累积，加载完成统一渲染，不冻结")

# ── 场景 3：clear 复位后状态干净 ──
md.clear()
assert md._buffer == "" and md._page_ready is True and md._load_count == 0 \
    and md._rendered_buffer == "" and md._page_initialized is False \
    and md._append_log == []
print("[OK] 场景3：clear 复位状态")

# ── 场景 4：正常流式（无 set_markdown 干扰），页面就绪时增量不退化 ──
md3 = make_md()
md3.append_markdown("首个文本\n")  # 首次 append：页面未初始化 → 全量渲染
assert len(md3.web.html_calls) == 1, "首次 append 应全量渲染"
assert len(md3.web._page.js_calls) == 0
# 模拟该次加载完成
md3._on_web_load_finished(True)
js_before = len(md3.web._page.js_calls)
md3.append_markdown("后续文本\n")
assert len(md3.web._page.js_calls) == js_before + 1, "就绪后应走增量"
print("[OK] 场景4：就绪后增量路径不受影响")

# ── 场景 5：加载期间到达的操作结果 HTML 块（_append_html 直调）不丢失 ──
md5 = make_md()
md5.set_markdown("分析开始\n")          # setHtml #1
md5._on_web_load_started()
md5.append_markdown("检查代码\n")        # 未就绪 → 累积标记，不立即重渲
assert len(md5.web.html_calls) == 1, f"加载中 markdown 追加不应立即重渲，实际 {len(md5.web.html_calls)}"
md5._append_html('<div class="action-result-block">✅ Bash: git status</div>')  # 未就绪 → 累积标记
assert len(md5.web.html_calls) == 1, "加载中 HTML 块不应立即重渲"
assert md5._needs_render is True, "加载期间应有未渲染的累积内容"
assert len(md5.web._page.js_calls) == 0, "未就绪时不应走增量 runJavaScript"
# 加载完成 → 一次统一重渲含全部
md5._on_web_load_finished(True)
assert len(md5.web.html_calls) == 2, f"加载完成应统一重渲一次，实际 {len(md5.web.html_calls)}"
assert "action-result-block" in md5.web.html_calls[1], "重渲必须包含 HTML 块"
assert "检查代码" in md5.web.html_calls[1], "重渲必须包含此前的 markdown 内容"
# 重渲的新加载完成 → 就绪
md5._on_web_load_started()
md5._on_web_load_finished(True)
assert md5._page_ready is True, "全部加载完成应就绪"
# 就绪后再追加 HTML 块 → 增量 runJavaScript
js_before = len(md5.web._page.js_calls)
md5._append_html('<div class="action-result-block">✅ Bash: git log</div>')
assert len(md5.web._page.js_calls) == js_before + 1, "就绪后 HTML 块应走增量"
print("[OK] 场景5：加载期间 HTML 块按日志延迟统一重放不丢失")

# ── 场景 6：加载期间到达的任务看板快照在加载完成后补渲染 ──
md6 = make_md()
md6.set_markdown("任务\n")
md6._on_web_load_started()
items = [{"id": "t1", "subject": "修复登录", "status": "running", "status_label": "进行中", "order": 0}]
md6.update_task_list(items)   # 加载中该 runJavaScript 在真实 WebEngine 会被顶掉
assert md6._last_task_items == items, "看板快照应缓存"
assert len(md6.web._page.js_calls) == 1, "首次 update_task_list 应调用 runJavaScript"
md6._on_web_load_finished(True)
assert sum('task-board-container' in js for js in md6.web._page.js_calls) == 2, "加载完成后应补渲任务看板（幂等）"
print("[OK] 场景6：加载期间任务看板快照补渲染")

# ── 场景 7：set_markdown 切换项目时清空旧项目任务看板快照 ──
# 回归：项目 A 有任务看板，切到项目 B 后 B 的页面不能注入 A 的看板。
md7 = make_md()
md7.set_markdown("A 项目内容\n")
old_items = [{"id": "a1", "subject": "A 的任务", "status": "running", "status_label": "进行中", "order": 0}]
md7.update_task_list(old_items)
assert md7._last_task_items == old_items, "A 项目看板快照应已缓存"
# 切到 B：set_markdown 必须清空旧看板快照
md7.set_markdown("B 项目内容\n")
assert md7._last_task_items == [], f"set_markdown 应清空旧项目看板快照，实际 {md7._last_task_items}"
# B 加载完成：不应补渲 A 的看板（无 _last_task_items）
js_before = sum('task-board-container' in js for js in md7.web._page.js_calls)
md7._on_web_load_started()
md7._on_web_load_finished(True)
assert sum('task-board-container' in js for js in md7.web._page.js_calls) == js_before, "切到新项目后不得补渲旧项目看板"
print("[OK] 场景7：set_markdown 清空旧项目任务看板快照，不注入新页面")

# ── 场景 8：大文档用临时文件 + setUrl(file://)，避免 setHtml 的 data URL 长度限制 ──
md8 = make_md()
md8.set_markdown("大文档开始\n")     # 小内容 → setHtml（初始小渲染）
big = "x" * (1100 * 1024)             # 远超 1MB 阈值（模板本体已 ~200KB，阈值升到 1MB）
md8.append_markdown(big)
md8.append_markdown("\n结束\n")       # 加载中追加 → 只累积标记
md8._on_web_load_finished(True)       # 加载完成 → 统一重渲（此时才超过阈值）→ setUrl
assert md8.web.url_calls, f"大文档应走 setUrl 临时文件路径，实际 html_calls={len(md8.web.html_calls)} url_calls={len(md8.web.url_calls)}"
assert md8.web.url_calls[-1].isLocalFile(), "setUrl 应为本地 file:// 路径"
assert md8._temp_html_path, "应记录临时文件路径"
import os as _os
assert _os.path.exists(md8._temp_html_path), "临时文件应存在于磁盘"
# 大内容重渲用的是 setUrl（最后一步是 setUrl，不是 setHtml）
assert md8.web.url_calls[-1] == QUrl.fromLocalFile(md8._temp_html_path), "最后一次加载应为临时文件 setUrl"
# 再次渲染小内容 → 回退 setHtml，且旧临时文件被清理
md8.set_markdown("小内容\n")
assert md8.web.html_calls, "小内容应走 setHtml"
assert md8._temp_html_path is None, "切回小内容后旧临时文件应被清理"
print("[OK] 场景8：大文档临时文件 + setUrl 加载，替换时清理旧临时文件")

# ── 场景 9：loadFinished 丢失（导航失败）时看门狗强制恢复 ──
md9 = make_md()
md9.set_markdown("内容\n")       # _render → token=1，调度看门狗
md9._on_web_load_started()       # loadStarted 已到
# 模拟 loadFinished 永久丢失：_page_ready 仍为 False，append 只累积标记
md9.append_markdown("追加A\n")
assert md9._page_ready is False, "加载未完成不应就绪"
assert md9._needs_render is True, "加载中追加应累积标记"
# 看门狗触发（当前令牌）：显示与 buffer 不一致 → 发起重渲
md9._on_render_watchdog(md9._last_render_token)
assert md9._needs_render is False, "看门狗重渲应消费累积标记"
assert md9._rendered_buffer == md9._buffer, "重渲应覆盖全部累积内容"
assert md9.web.url_calls, "看门狗应切到本地文件重渲，避开 data URL 加载失败"
assert md9._page_ready is False, "重渲发起新加载，页面进入未就绪（等新 loadFinished）"
# 重渲的新加载完成 → 就绪且内容一致
md9._on_web_load_started()
md9._on_web_load_finished(True)
assert md9._page_ready is True, "重渲加载完成应就绪"
assert md9._rendered_buffer == md9._buffer, "显示应与 buffer 一致"
# 令牌过期（更新的渲染已发生）→ 旧看门狗不动作
md9.set_markdown("新内容\n")
md9._on_web_load_started()
md9._on_render_watchdog(md9._last_render_token - 1)   # 过期令牌
assert md9._page_ready is False, "过期看门狗不应强制就绪（有新渲染在途）"
print("[OK] 场景9：看门狗在 loadFinished 丢失时触发重渲并恢复，过期令牌不动作")

md10 = make_md()
md10.set_markdown("```tasklist\n- [ ] 普通任务\n```\n")
md10._on_web_load_started()
md10.append_markdown("已经输出的前半段\n")
md10._append_html('<div class="action-result-block">工具结果</div>')
md10.update_task_list(items)
saved_buffer = md10._buffer
md10._on_web_load_finished(False)
assert not md10._page_ready, "加载失败不能被标记为就绪"
assert md10._buffer == saved_buffer and md10._last_task_items == items
assert md10.web.url_calls
with open(md10._temp_html_path, encoding='utf-8') as f:
    recovered = f.read()
assert '普通任务' in recovered and '已经输出的前半段' in recovered and '工具结果' in recovered, recovered[:2500]
md10._on_web_load_started()
md10._on_web_load_finished(True)
assert md10._page_ready and md10._last_task_items == items
assert any('task-board' in js for js in md10.web._page.js_calls)
md10._on_render_process_terminated('Crashed', 1)
assert not md10._page_ready and md10._buffer == saved_buffer
md10._on_web_load_finished(False)
count = len(md10.web.url_calls)
md10._on_web_load_finished(False)
assert len(md10.web.url_calls) == count and not md10._page_ready
md10.append_markdown('失败期间继续输出\n')
assert '失败期间继续输出' in md10._buffer
md10._retry_render()
with open(md10._temp_html_path, encoding='utf-8') as f:
    assert '失败期间继续输出' in f.read()
md10._cleanup_temp_html()
print('[OK] 加载失败/进程退出保留正文、任务看板和工具卡片；重试有上限且可手动恢复')

md11 = make_md()
md11.set_markdown('中文' * 120000)
assert md11.web.url_calls, '中文 percent-encoding 超过 data URL 上限时必须走文件加载'
md11._cleanup_temp_html()
print('[OK] 中文编码膨胀按实际 URL 长度判断，避免小于 1MB 的正文加载成空白')
print("\n=== ALL VERIFICATIONS PASSED ===")
