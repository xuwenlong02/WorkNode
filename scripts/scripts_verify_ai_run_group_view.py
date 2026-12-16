"""验证：MarkdownPreview 的 AI 输出按 run 分组（视图侧接线）。

WebEngine 在沙箱里必崩（exit 127），这里把 ``QWebEngineView`` / ``QWebChannel``
换成桩——但**用的是真的 MarkdownPreview 类**（真模板、真正则、真 `_render`），
只把「页面」这一步换成记录器，故能抓到真回归（比 duck-typed 全假件强）。

覆盖：
- 模板哨兵：分组 CSS 由 `core/ai_run_group.RUN_COLORS` 生成、无残留哨兵
- `begin_run_group` 写标记进 `_buffer`/`_append_log`，页面只注入**容器**（不注入注释）
- `_inject_dom` 按 `_active_run_id` 走 `wbAppendTarget`（并发 run 各归各组）
- `end_run_group` 补结束标记 + 就地改 `data-state`
- `_render` 从标记重建分组（含 `_append_log` 被塌成单条的情形）
- `set_markdown`/`clear` 复位 `_active_run_id`
- 无标记文档不产生任何分组（不回归既有渲染）
- **§10：标记是「归属切换」声明**——`set_active_run` 在归属变化时补写标记并
  把同一行返回给 `MainWindow._display_ai` 落盘，故 `_buffer` 与 `ai_out.md` 逐字
  同源；交错输出（A1 B1 A2）**往返装载后归属不变**（用户报的渲染错乱即此处）
"""
import os
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 分组前缀（🅰🅱…）在 GBK 控制台里编不出来，先切 UTF-8（其余 verify 脚本同款）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PyQt6.QtWidgets import QApplication, QWidget

import ui.widgets.markdown_preview as mdp
from core.ai_module.ai_run_group import RUN_COLORS, build_run_end_marker, build_run_marker

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


def count(hay: str, needle: str) -> int:
    return hay.count(needle)


class FakeSignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot, *args):
        self._slots.append(slot)


class FakePage:
    def __init__(self):
        self.js_calls: list[str] = []

    def setWebChannel(self, ch):
        pass

    def runJavaScript(self, js):
        self.js_calls.append(js)


class FakeWeb(QWidget):
    """QWidget 子类（QVBoxLayout.addWidget 要求），只记录加载与 JS。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._page = FakePage()
        self.loadStarted = FakeSignal()
        self.loadFinished = FakeSignal()
        self.renderProcessTerminated = FakeSignal()
        self.examples_requested = FakeSignal()
        self.loaded_html: list[str] = []

    def page(self):
        return self._page

    def settings(self):
        return self

    def setAttribute(self, *args):
        pass

    def setPage(self, page):
        self._page_of_page = page

    def setHtml(self, html):
        self.loaded_html.append(html)

    def setUrl(self, url):
        self.loaded_html.append("URL:" + url.toString())


class FakeLinkPage:
    """PreviewLinkPage 桩：_init_ui 会建真 QWebEnginePage，沙箱必崩，换掉。"""

    def __init__(self, parent=None):
        self.link_activated = FakeSignal()

    def consume_rejected_link_load(self):
        return False


class FakeChannel:
    def __init__(self, parent=None):
        self.registered: dict = {}

    def registerObject(self, name, obj):
        self.registered[name] = obj


mdp.QWebEngineView = FakeWeb
mdp.QWebChannel = FakeChannel
import ui.components.diagram_web_view as _diagram_view
_diagram_view.DiagramWebView = FakeWeb

# _init_ui 里 from ui.preview_link_page import PreviewLinkPage 是**真 QWebEnginePage**，
# 不在 mdp 桩覆盖面内——不换掉的话 offscreen 下构造即原生中止（exit 127）。
import ui.preview_link_page as _plp

_plp.PreviewLinkPage = FakeLinkPage

app = QApplication.instance() or QApplication([sys.argv[0]])


def make_preview() -> "mdp.MarkdownPreview":
    """用真类构造（真模板/真正则/真 _render），只换掉页面。"""
    md = mdp.MarkdownPreview()
    md.web.loaded_html.clear()
    md.web._page.js_calls.clear()
    return md


def last_js(md) -> str:
    calls = md.web._page.js_calls
    return calls[-1] if calls else ""


def loaded(md) -> str:
    if md.web.loaded_html and md.web.loaded_html[-1].startswith('URL:'):
        with open(md._temp_html_path, encoding='utf-8') as stream:
            return stream.read()
    return md.web.loaded_html[-1] if md.web.loaded_html else ""


def content_of(md) -> str:
    """只取 #content-container 内的渲染结果。

    整页 HTML 里**模板自带** `.ai-run-group[data-state="done"]` 之类的 CSS 规则，
    直接在整页上 count 会把样式规则当成渲染结果（假阳性）。
    """
    html = loaded(md)
    start = html.index('<div id="content-container">') + len('<div id="content-container">')
    return html[start : html.rindex("</div>")]


def main() -> None:
    # ── 1. 模板：颜色 CSS 由 RUN_COLORS 生成，无残留哨兵 ──────────────────
    md0 = make_preview()
    tmpl = md0._html_template
    # 内联资源（markdown css / highlight.js）自己可能含 "@@"，故只查哨兵形态
    leftover = re.findall(r"@@[A-Z_0-9]+@@", tmpl)
    eq("模板无残留哨兵", leftover, [])
    check("模板含分组样式", ".ai-run-group" in tmpl and ".ai-run-body" in tmpl)
    for idx, color in enumerate(RUN_COLORS):
        check(f"模板含 data-color={idx} 的配色 {color}",
              f'.ai-run-group[data-color="{idx}"]' in tmpl and color in tmpl)
    eq("配色条数 = 模板选择器条数",
       count(tmpl, ".ai-run-group[data-color="),
       count(mdp.build_run_color_css(), ".ai-run-group[data-color="))
    check("模板含 status 收尾文案",
          "✅ 已完成" in tmpl and "⛔ 已中断" in tmpl)
    check("模板含 wbAppendTarget 帮助函数",
          "function wbAppendTarget(" in tmpl, tmpl[-3000:])
    check("wbAppendTarget 按 data-run-id 定位分组体",
          ".ai-run-group[data-run-id=" in tmpl and ".ai-run-body" in tmpl)

    # ── 2. begin_run_group：标记进累积区，页面只注入容器 ───────────────────
    md = make_preview()
    md.set_markdown("<p>历史输出</p>\n")  # 真实路径：打开项目已先装载 ai_out.md
    md._page_ready = True  # 桩页面不会真的 loadFinished，手动补上（真实环境由信号触发）
    md.begin_run_group("run001", "适配补全", 0)
    eq("开始标记写进 _buffer",
       md._buffer.endswith(build_run_marker("run001", "适配补全", 0)), True)
    eq("开始标记写进 _append_log", md._append_log[-1][0], "md")
    eq(" _append_log 记的是同一条标记",
       md._append_log[-1][1], build_run_marker("run001", "适配补全", 0))
    eq("begin_run_group 设定活跃 run", md._active_run_id, "run001")
    js = last_js(md)
    # 注入的 HTML 经 json.dumps 编码（引号变 \"），故断言不带引号的记号
    check("注入的分组容器带 class/data-run-id/data-color/open",
          "ai-run-group" in js and "data-run-id=" in js and "run001" in js
          and "data-color=" in js and " open" in js, js[:400])
    check("注入的分组容器带 summary 与空 body（body 标签已闭合）",
          "ai-run-head" in js and "ai-run-body" in js
          and js.count("</details>") >= 1, js[:400])
    check("注释标记**不**注入实时 DOM（避免留空段落）",
          "<!-- AI_RUN" not in js and "AI_RUN" not in js, js[:400])
    check("注入容器时自身走内容容器（分组还不存在）",
          'wbAppendTarget("run001")' in js)

    # 页面从未初始化时走整页渲染，分组同样出现（不能只有增量路径会开组）
    md_fresh = make_preview()
    md_fresh.begin_run_group("run009", "新组", 0)
    check("首帧（未初始化）也建出分组",
          'data-run-id="run009"' in content_of(md_fresh), content_of(md_fresh)[:300])
    eq("首帧不残留标记注释", "AI_RUN" in content_of(md_fresh), False)

    # ── 3. 后续 append 落到该 run 的分组体 ────────────────────────────────
    md._page_ready = True
    md.set_active_run("run001")
    md.append_markdown("A1\n")
    check("set_active_run 后 append 指向本 run 的分组体",
          'wbAppendTarget("run001")' in last_js(md), last_js(md)[:300])
    md.set_active_run("")
    md.append_markdown("游离\n")
    check("set_active_run(\"\") 后 append 退回容器",
          'wbAppendTarget("")' in last_js(md), last_js(md)[:300])

    # 未就绪（加载中）只标记，不发 JS —— 与既有 append 语义一致
    md2 = make_preview()
    md2.begin_run_group("run002", "乙", 1)
    n_before = len(md2.web._page.js_calls)
    md2._page_ready = False
    md2.append_markdown("加载中\n")
    eq("页面未就绪时不发 JS", len(md2.web._page.js_calls), n_before)
    check("页面未就绪时标记待重渲", md2._needs_render)

    # ── 4. end_run_group：补结束标记 + 就地改 data-state ──────────────────
    md3 = make_preview()
    md3.set_markdown("<p>历史</p>\n")
    md3._page_ready = True
    md3.begin_run_group("run003", "丙", 2)
    loads_before = len(md3.web.loaded_html)
    md3.end_run_group("run003", "halted")
    check("结束标记写进 _buffer", build_run_end_marker("halted").strip() in md3._buffer)
    eq("收尾后清空活跃 run", md3._active_run_id, "")
    js3 = last_js(md3)
    check("收尾就地改 data-state 并折叠分组（不整页重渲）",
          'setAttribute' in js3 and 'data-state' in js3 and 'halted' in js3
          and 'group.open = false' in js3, js3)
    check("收尾按 data-run-id 定位",
          '.ai-run-group[data-run-id="' in js3 and "run003" in js3, js3)
    eq("收尾不整页重渲（没有新的加载）", len(md3.web.loaded_html), loads_before)

    # ── 5. _render 从标记重建分组（两条 run 交错）──────────────────────────
    md4 = make_preview()
    md4._append_log = [
        ("md", "<p>领头</p>\n"),
        ("md", build_run_marker("run00a", "甲", 0)),
        ("md", "<p>A1</p>\n"),
        ("md", build_run_marker("run00b", "乙", 1)),
        ("md", "<p>B1</p>\n"),
        ("md", build_run_marker("run00a", "甲", 0)),
        ("md", "<p>A2</p>\n"),
        ("md", build_run_end_marker("done")),
        ("md", build_run_end_marker("halted")),
    ]
    md4._buffer = "".join(p for _, p in md4._append_log)
    md4._render()
    html4 = loaded(md4)
    eq("重渲产出 2 个分组", count(html4, 'class="ai-run-group"'), 2)
    eq("run00a 只 1 个块", count(html4, 'data-run-id="run00a"'), 1)
    eq("run00b 只 1 个块", count(html4, 'data-run-id="run00b"'), 1)
    a_seg = html4[html4.index('data-run-id="run00a"'): html4.index('data-run-id="run00b"')]
    check("交错输出 A1/A2 同组", "<p>A1</p>" in a_seg and "<p>A2</p>" in a_seg, a_seg)
    check("B1 不在 A 组", "<p>B1</p>" not in a_seg)
    check("重渲后不残留标记注释",
          "<!-- AI_RUN" not in html4 and "<!-- /AI_RUN" not in html4, html4[:200])
    check("重渲后 details 配平", count(html4, "<details") == count(html4, "</details>"))
    check("组前顶层内容留在组外",
          html4.index("<p>领头</p>") < html4.index('data-run-id="run00a"'))

    # ── 6. _append_log 被塌成单条（update_task_item_status 的塌陷路径）────
    md5 = make_preview()
    collapsed = (
        "<!-- AI_RUN:run001|甲|0 -->\n<p>正文</p>\n<!-- /AI_RUN done -->\n"
    )
    md5._append_log = [("md", collapsed)]
    md5._buffer = collapsed
    md5._render()
    html5 = content_of(md5)
    eq("塌成单条后仍还原 1 个分组", count(html5, 'class="ai-run-group"'), 1)
    eq("塌成单条后回填 state", count(html5, 'data-state="done"'), 1)
    check("塌成单条后正文在组内", "<p>正文</p>" in html5)

    # ── 7. 无标记文档不产生分组（不回归既有渲染）──────────────────────────
    md6 = make_preview()
    plain = "<h1>标题</h1>\n<p>正文</p>\n<!-- /tasks -->\n"
    md6._append_log = [("md", plain)]
    md6._buffer = plain
    md6._render()
    c6 = content_of(md6)
    check("无标记文档不产生分组", "ai-run-group" not in c6, c6[:200])
    check("无标记文档正文原样渲染", "<p>正文</p>" in c6 and "<h1>标题</h1>" in c6)

    # ── 8. set_markdown / clear 复位活跃 run ──────────────────────────────
    md7 = make_preview()
    md7.begin_run_group("run007", "丁", 3)
    eq("先把活跃 run 设上", md7._active_run_id, "run007")
    md7.set_markdown("<p>换文档</p>\n")
    eq("set_markdown 复位 _active_run_id", md7._active_run_id, "")
    md7.begin_run_group("run008", "戊", 4)
    md7.clear()
    eq("clear 复位 _active_run_id", md7._active_run_id, "")
    eq("clear 清空累积区", md7._append_log, [])

    # ── 9. 瞬态行按 run 归属（两条并发 run 不再抢同一行）──────────────────
    md8 = make_preview()
    md8.begin_run_group("run00a", "甲", 0)
    md8._page_ready = True
    md8.set_active_run("run00a")
    md8.update_transient("run00a:system:thinking_tokens", "💭 25")
    js_a = last_js(md8)
    md8.set_active_run("run00b")
    md8.update_transient("run00b:system:thinking_tokens", "💭 30")
    js_b = last_js(md8)
    check("A 的瞬态 key 带 A 的 run 前缀", "run00a:system:thinking_tokens" in js_a)
    check("B 的瞬态 key 带 B 的 run 前缀", "run00b:system:thinking_tokens" in js_b)
    check("瞬态行按 run 定位分组体",
          'wbAppendTarget("run00a")' in js_a and 'wbAppendTarget("run00b")' in js_b)
    check("两个 run 的瞬态 JS 互不相同", js_a != js_b)
    check("瞬态行不写 _buffer", "thinking_tokens" not in md8._buffer)
    eq("瞬态行不写 _append_log 的文本块",
       [p for k, p in md8._append_log if "transient" in p], [])

    # ── 10. 标记是「归属切换」声明（勿回退为只在起跑时写一行）──────────────
    # 真实并发输出是交错的（A1 B1 A2）。实时路径若只在 begin_run_group 写一行
    # 标记，文本自身就无从判断 A2 属于 A——`core.ai_module.ai_run_group._scan` 按「最近一个
    # 开标记」归属，于是重渲/重开项目会把 A2 挂进 B 组（用户实际看到的渲染错乱）。
    # 故**每次归属变化都要补一行标记**，同名标记由 `_scan` 合并回同一组。
    def out(md, run_id: str, text: str) -> str:
        """等价于 MainWindow._display_ai：先切归属再追加，返回补写的标记行。"""
        marker = md.set_active_run(run_id)
        md.append_markdown(text)
        return marker

    md9 = make_preview()
    md9.set_markdown("<p>历史</p>\n")
    md9._page_ready = True
    md9.begin_run_group("run00a", "甲", 0)
    m_a1 = out(md9, "run00a", "<p>A1</p>\n")
    md9.begin_run_group("run00b", "乙", 1)
    m_b1 = out(md9, "run00b", "<p>B1</p>\n")
    m_a2 = out(md9, "run00a", "<p>A2</p>\n")
    md9.end_run_group("run00a", "done")
    md9.end_run_group("run00b", "done")
    eq("begin_run_group 后同 run 首次 set_active_run 不重复补标记", m_a1, "")
    eq("B 起跑后 B 的 set_active_run 也不重复补标记", m_b1, "")
    check("切回 A 时补写了 A 的标记（交错输出据此复原归属）", m_a2 != "")
    eq("补写的标记 = A 首次那条（label/color 由 _run_labels 还原）",
       m_a2, build_run_marker("run00a", "甲", 0))
    eq("_buffer 里 A 的标记出现 2 次（起跑一次 + 切回一次）",
       count(md9._buffer, "AI_RUN:run00a"), 2)
    eq("_buffer 里 B 的标记出现 1 次", count(md9._buffer, "AI_RUN:run00b"), 1)
    eq("补写的标记进 _append_log（重渲据此复原）",
       m_a2 in [p for _, p in md9._append_log], True)

    # ★ 往返：_buffer 就是 ai_out.md 的内容，重新装载后归属必须一模一样
    # （等价于「切走项目再切回来 / 重开应用」——用户报的渲染问题正出在这里）
    rt = make_preview()
    rt.set_markdown(md9._buffer)
    rt_html = content_of(rt)
    a_at = rt_html.index('data-run-id="run00a"')
    b_at = rt_html.index('data-run-id="run00b"')
    a_seg = rt_html[a_at:b_at]
    b_seg = rt_html[b_at: rt_html.index("</details>", b_at)]
    eq("往返装载后仍是 2 个分组", count(rt_html, 'class="ai-run-group"'), 2)
    eq("往返后 A 只 1 个块", count(rt_html, 'data-run-id="run00a"'), 1)
    eq("往返后 B 只 1 个块", count(rt_html, 'data-run-id="run00b"'), 1)
    check("往返后 A1 与 A2 同属 A 组", "<p>A1</p>" in a_seg and "<p>A2</p>" in a_seg, a_seg)
    check("往返后 B1 没被塞进 A 组", "<p>B1</p>" not in a_seg, a_seg)
    check("往返后 B1 在 B 组里", "<p>B1</p>" in b_seg, b_seg)
    check("往返后 A2 不在 B 组里", "<p>A2</p>" not in b_seg, b_seg)
    check("往返后 details 配平", count(rt_html, "<details") == count(rt_html, "</details>"))
    check("往返后不残留标记注释",
          "<!-- AI_RUN" not in rt_html and "<!-- /AI_RUN" not in rt_html, rt_html[:200])
    check("组前的历史内容留在组外", rt_html.index("<p>历史</p>") < a_at)
    eq("A 组回填 state=done", 'data-state="done"' in rt_html, True)

    # ── 10b. 收尾后迟到输出仍归回同组（运行被强杀/尾部回调）────────────────
    md10 = make_preview()
    md10._page_ready = True
    md10.begin_run_group("run00a", "甲", 0)
    out(md10, "run00a", "<p>A1</p>\n")
    md10.end_run_group("run00a", "halted")
    eq("收尾后活跃归属复位", md10._active_run_id, "")
    eq("收尾后最近标记复位", md10._last_marker_run_id, "")
    late = out(md10, "run00a", "<p>A2</p>\n")
    eq("迟到输出重新补标记", late, build_run_marker("run00a", "甲", 0))
    rt10 = make_preview()
    rt10.set_markdown(md10._buffer)
    h10 = content_of(rt10)
    eq("迟到输出仍合并回同一分组（不新开组）", count(h10, 'class="ai-run-group"'), 1)
    check("迟到输出在组内",
          h10.index("<p>A1</p>") < h10.index("<p>A2</p>") < h10.index("</details>"), h10)

    # ── 10c. append 兜底补标记（不经 set_active_run 的调用方，如 ai_output_signal）──
    md11 = make_preview()
    md11._page_ready = True
    md11.begin_run_group("run00a", "甲", 0)
    md11.begin_run_group("run00b", "乙", 1)
    out(md11, "run00a", "<p>A1</p>\n")
    out(md11, "run00b", "<p>B1</p>\n")
    out(md11, "run00a", "<p>A2</p>\n")
    md11.end_run_group("run00b", "done")  # B 收尾时 A 才是活跃归属
    eq("B 收尾不动 A 的活跃归属", md11._active_run_id, "run00a")
    eq("B 收尾仍复位最近标记（文本里 A 已被 B 的结束标记闭合）",
       md11._last_marker_run_id, "")
    n_before = count(md11._buffer, "AI_RUN:run00a")
    md11.append_markdown("<p>A3</p>\n")  # 不经 set_active_run（ai_output_signal 的路）
    eq("append 兜底补回 A 的标记", count(md11._buffer, "AI_RUN:run00a"), n_before + 1)
    md11._append_html("<div>卡片</div>\n")
    eq("兜底按归属去重，不是每次 append 都补",
       count(md11._buffer, "AI_RUN:run00a"), n_before + 1)
    n_b = count(md11._buffer, "AI_RUN:run00b")
    md11.set_active_run("run00b")
    md11._append_html("<div>B 的卡片</div>\n")
    eq("切到 B 后 _append_html 的追加补 B 的标记",
       count(md11._buffer, "AI_RUN:run00b"), n_b + 1)

    # ── 10d. 换文档 / 清空时标记归属一并复位（新文档第一条输出自带标记）────
    md12 = make_preview()
    md12.begin_run_group("run00a", "甲", 0)
    out(md12, "run00a", "<p>A1</p>\n")
    md12.set_markdown("<p>换项目文档</p>\n")
    eq("set_markdown 复位最近标记", md12._last_marker_run_id, "")
    eq("set_markdown 清空标签登记表", md12._run_labels, {})
    check("新文档第一条输出自带标记",
          md12.set_active_run("run00b") != "", repr(md12._buffer[-80:]))
    md12.clear()
    eq("clear 复位最近标记", md12._last_marker_run_id, "")
    eq("clear 清空标签登记表", md12._run_labels, {})

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if not FAILED else 'FAILURES'} "
          f"({PASSED} passed, {FAILED} failed) ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
