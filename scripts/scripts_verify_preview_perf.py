"""验证：MarkdownPreview 渲染性能优化（Typora 逆向研究落地，research.md §4 P0/P1）。

全部 offscreen + FakeWeb 桩（WebEngine 沙箱必崩，勿实例化真 QWebEngineView）：
1. 模板断言：视口感知高亮子系统——wbDecorateCode / IntersectionObserver(600px
   rootMargin) / wbIsScrolling 60ms 判据 / wbSmartSchedule 空闲调度(含
   requestIdleCallback polyfill) / 8ms 分片工作队列 / 语言分包请求桥(requestHljsLang
   + 页面负缓存) / data-wb-hl 防重复登记；**MarkdownPreview 模板里 hljs.highlightAll(
   调用已删**（MarkdownTextEdit 小文档防抖全量重渲场景有意保留 highlightElement）。
2. 首渲染遮罩：body 初始类 wb-before-first-render + wbReveal + CSS 1.6s 兜底动画
   （JS 全挂也不会永久空白）+ _on_web_load_finished 的 fonts.ready 揭开链。
3. 图片懒加载：_lazy_img_attrs 单测（补属性/幂等/已带 loading 跳过/大小写不敏感）
   + _markdown_to_html 末段接线 + _inject_dom 接线 + MarkdownTextEdit 页内 replace。
4. 语言分包：_hljs_lang_src 名字白名单/路径逃逸拒绝/命中/未命中（临时目录桩）；
   _on_hljs_lang_requested 命中 → 注入源码 + wbApplyHljsLang 回补；未命中/名字非法
   → wbHljsLangUnavailable 回退自动检测（与旧版行为一致）。
4b. mermaid 惰性注入：```mermaid 块在 wbHighlightBlock 顶部单点拦截（页面负缓存
   wbMermaidRequested/wbMermaidMissing）→ 桥 requestMermaid → _on_mermaid_requested
   读本地 mermaid.min.js（5.7MB 的 Mermaid 12 资产走 runJavaScript 注入、绝不进模板哨兵内联）→
   mermaid.render 渲染 SVG（data-wb-edit 迁到渲染容器，双击图仍可编辑源码）；未命中
   → wbMermaidUnavailable 降级普通代码块；渲染失败 → .mermaid-error + 源码可双击修。
5. 用户 CSS 层：_read_user_css 缺省空串/读文件/``</style`` 中和防提前闭合/不走
   _read_asset 进程缓存（改完重开预览即生效）；两模板 @@USER_CSS@@ 哨兵已替换。
6. 源码守卫：_inject_dom 用 wbDecorateCode() 增量登记、不再全量 highlightElement；
   _JsBridge 定义 hljs_lang_requested 信号 + requestHljsLang 槽；__init__ 连接线在。
7. 排版基座（typeset pins）：两模板共享 markdown_base.css——正文雅黑栈 14/1.6、宽度跟随父容器、
   文档阶梯 h1 20 · h2 18 · h3 16 · h4 14 · h5 13 · h6 12 全 700（雅黑只有
   400/700 两档实字重，500/600 虚构中间值勿回流）、等宽两角色（块 13 / 行内 12，
   Consolas+雅黑回退单栈）、统计 tabular-nums；卡片标题 14/700、瞬态行去斜体
   （CJK 合成斜体）；六条阶梯规则 + mono 块只维护一份共享样式。
"""
import ast
import os
import re
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.widgets.markdown_preview as mdp


# ── 公共桩：FakeWeb 捕获 runJavaScript（对齐 scripts_verify_transient_update）──

class FakePage:
    def __init__(self):
        self.js_calls = []

    def setWebChannel(self, ch):
        pass

    def runJavaScript(self, js):
        self.js_calls.append(js)


class FakeWeb:
    def __init__(self, parent=None):
        self._page = FakePage()

    def page(self):
        return self._page

    def setHtml(self, html):
        pass


# ── AST 工具：提取两个模板（在模块命名空间 eval，执行真实 _read_asset/_read_user_css）──
src = open(mdp.__file__, "r", encoding="utf-8").read()
tree = ast.parse(src)

templates = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        t = node.targets[0]
        if isinstance(t, ast.Attribute) and t.attr == "_html_template" and isinstance(t.value, ast.Name) and t.value.id == "self":
            tmpl = eval(compile(ast.Expression(node.value), "<tmpl>", "eval"), vars(mdp))
            for parent in ast.walk(tree):
                if isinstance(parent, ast.ClassDef):
                    for child in ast.walk(parent):
                        if child is node:
                            templates[parent.name] = tmpl

assert "MarkdownPreview" in templates and "MarkdownTextEdit" in templates, "未找到两个模板赋值"

# 类 → 源码段（源码守卫用）
class_src = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.ClassDef)}


def method_src(cls: str, name: str) -> str:
    seg = class_src[cls]
    sub = ast.parse(seg)
    for node in ast.walk(sub):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(seg, node)
    raise AssertionError(f"{cls}.{name} 不存在")


CHECKS = 0


def ok(msg: str):
    global CHECKS
    CHECKS += 1
    print(f"[OK] {msg}")


# ══ 1. 模板断言：视口感知高亮子系统 ══
tmpl = templates["MarkdownPreview"]
for needle, why in [
    ("function wbDecorateCode", "登记/装饰入口"),
    ("IntersectionObserver", "滚到视口才高亮"),
    ("rootMargin: '600px 0px'", "视口上下缓冲"),
    ("function wbIsScrolling", "滚动静止判据"),
    ("< 60", "isScrolling 60ms 阈值（Typora 同款）"),
    ("function wbSmartSchedule", "空闲调度"),
    ("requestIdleCallback", "idle API + polyfill"),
    ("(Date.now() - t0) < 8", "高亮队列 8ms 分片"),
    ("setTimeout(wbHlPump, 60)", "滚动未静止整队推迟"),
    ("wbLangRequested", "语言分包页面侧负缓存"),
    ("bridge.requestHljsLang", "未注册语言 → 请求宿主注入"),
    ("hljs.getLanguage(lang)", "已注册语言不触发请求"),
    ("pre code:not(.hljs):not([data-wb-hl])", "登记选择器：排除已亮块与差异块"),
    ("data-wb-hl", "防重复登记标记"),
]:
    assert needle in tmpl, f"MarkdownPreview 模板缺少 {needle}（{why}）"
assert "hljs.highlightAll(" not in tmpl, "MarkdownPreview 模板不应再有整页 highlightAll 调用"
# 旧版 _inject_dom 全量循环的形态也不得回流进模板（模板侧只允许经 wbDecorateCode）
ok("模板：视口感知高亮子系统完整（IO+60ms 判据+8ms 分片+空闲调度+语言桥），highlightAll 调用已删")

# 无 IO 环境回退整页直亮（不比旧版差）
assert "if (!wbHlObserver)" in tmpl and tmpl.count("hljs.highlightElement(") >= 3, "应保留无 IntersectionObserver 的整页回退"
ok("模板：无 IntersectionObserver 环境回退整页直亮")

# ══ 2. 首渲染遮罩 ══
assert 'class="markdown-body wb-before-first-render"' in tmpl, "body 应带初始遮罩类"
assert "body.wb-before-first-render #content-container" in tmpl, "遮罩 CSS 规则"
assert "opacity: 0" in tmpl, "遮罩期间内容不可见"
assert "@keyframes wb-auto-reveal" in tmpl and "1.6s forwards" in tmpl, "CSS 1.6s 自动揭开兜底动画"
assert "function wbReveal" in tmpl, "wbReveal 揭开函数"
ok("模板：首渲染遮罩（初始类 + opacity:0 + 1.6s CSS 兜底 + wbReveal）")

loadfin = method_src("MarkdownPreview", "_on_web_load_finished")
assert "document.fonts.ready" in loadfin, "_on_web_load_finished 应等字体就绪再揭开"
assert "wbReveal" in loadfin, "_on_web_load_finished 应调 wbReveal"
assert "setTimeout(reveal, 300)" in loadfin, "fonts.ready 挂了应有 300ms 兜底"
# 揭开必须晚于 _needs_render 早退（重渲路径重新遮罩、自己的 loadFinished 再揭开）
assert loadfin.index("_needs_render") < loadfin.index("document.fonts.ready"), \
    "揭开链应在 _needs_render 重渲早退之后"
ok("宿主：loadFinished + fonts.ready 揭开链（位于 _needs_render 早退之后，重渲自然重新遮罩）")

# ══ 3. 图片懒加载 ══
f = mdp._lazy_img_attrs
assert f('<img src="a.png">') == '<img loading="lazy" decoding="async" src="a.png">', "应补懒加载属性"
assert f(f('<img src="a.png">')) == f('<img src="a.png">'), "幂等：二次应用不重复添加"
assert f('<img loading="eager" src="x">') == '<img loading="eager" src="x">', "已带 loading 属性跳过"
assert f('<IMG SRC="x">') == '<img loading="lazy" decoding="async" SRC="x">', \
    "大写标签同样命中（标签名归一为小写，HTML 本不区分大小写）"
assert f("正文没有图片") == "正文没有图片", "无 img 原样返回"
ok("_lazy_img_attrs：补属性/幂等/跳过已有/大小写不敏感")

md_html = method_src("MarkdownPreview", "_markdown_to_html")
assert "return _lazy_img_attrs(html)" in md_html, "_markdown_to_html 末段应套 _lazy_img_attrs"
ok("宿主：_markdown_to_html 末段接线图片懒加载（整页重渲路径）")

inject = method_src("MarkdownPreview", "_inject_dom")
assert "_lazy_img_attrs(html)" in inject, "_inject_dom 应套 _lazy_img_attrs（增量路径）"
ok("宿主：_inject_dom 接线图片懒加载（增量追加路径）")

tmpl2 = templates["MarkdownTextEdit"]
assert "<img(?![^>]*loading=)" in tmpl2, "MarkdownTextEdit 页内应有同款 img 懒加载 replace"
assert 'loading="lazy" decoding="async"' in tmpl2, "MarkdownTextEdit 懒加载属性对齐"
ok("MarkdownTextEdit：renderFullMarkdown 页内 img 懒加载")

# ══ 4. 语言分包按需注入 ══
with tempfile.TemporaryDirectory() as td:
    real_dir = mdp._hljs_langs_dir
    mdp._hljs_langs_dir = lambda: td  # type: ignore[assignment]
    try:
        assert mdp._hljs_lang_src("nope") is None, "不存在的语言返回 None"
        assert mdp._hljs_lang_src("") is None, "空名返回 None"
        assert mdp._hljs_lang_src("../etc/passwd") is None, "路径逃逸被白名单拒绝"
        assert mdp._hljs_lang_src("../../secret") is None, "相对路径拒绝"
        assert mdp._hljs_lang_src("C++") is None, "特殊字符拒绝"
        with open(os.path.join(td, "ets.js"), "w", encoding="utf-8") as fh:
            fh.write("hljs.registerLanguage('ets', function() { return {}; });")
        got = mdp._hljs_lang_src("ets")
        assert got is not None and "registerLanguage('ets'" in got, "命中返回源码"
        assert mdp._hljs_lang_src("ETS") is not None and mdp._hljs_lang_src("Ets ") is not None, \
            "名字小写归一 + 去空白"
    finally:
        mdp._hljs_langs_dir = real_dir  # type: ignore[assignment]
ok("_hljs_lang_src：白名单/逃逸拒绝/命中/大小写归一（临时目录桩）")


def make_md():
    obj = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    obj.web = FakeWeb()
    obj._on_hljs_lang_requested = mdp.MarkdownPreview._on_hljs_lang_requested.__get__(obj)
    obj._on_mermaid_requested = mdp.MarkdownPreview._on_mermaid_requested.__get__(obj)
    return obj


real_src_fn = mdp._hljs_lang_src
mdp._hljs_lang_src = lambda lang: (
    "hljs.registerLanguage('ets', function() { return {}; });" if lang == "ets" else None)
try:
    md = make_md()
    md._on_hljs_lang_requested("ets")
    js = md.web._page.js_calls[0]
    assert "registerLanguage('ets'" in js, "命中应注入语言包源码"
    assert 'wbApplyHljsLang("ets")' in js, "注入后应回调 wbApplyHljsLang 补亮该语言全部块"
    md2 = make_md()
    md2._on_hljs_lang_requested("nope")
    js2 = md2.web._page.js_calls[0]
    assert 'wbHljsLangUnavailable("nope")' in js2, "未命中应通知页面回退自动检测"
    assert "registerLanguage" not in js2, "未命中不应注入任何源码"
    md3 = make_md()
    md3._on_hljs_lang_requested("")
    assert 'wbHljsLangUnavailable("")' in md3.web._page.js_calls[0], "空名走回退分支"
finally:
    mdp._hljs_lang_src = real_src_fn
ok("_on_hljs_lang_requested：命中注入+回补 / 未命中与空名回退自动检测（FakeWeb 桩）")

# ══ 4b. mermaid 惰性注入（```mermaid 块 → 本地 mermaid.min.js → SVG 渲染）══
# 守卫单点：wbHighlightBlock 顶部拦截（IO 队列路径 + 无 IO 回退路径都过它），
# 且守卫在 hljs 语言登记之前（mermaid 块绝不进 hljs）
assert "if (!wbMermaidMissing && wbLangOf(el) === 'mermaid')" in tmpl, \
    "wbHighlightBlock 顶部应有 mermaid 守卫（单点拦截）"
assert tmpl.index("wbLangOf(el) === 'mermaid'") < tmpl.index("var lang = wbLangOf(el);"), \
    "mermaid 守卫应在 wbHighlightBlock 的 hljs 登记逻辑之前"
for needle, why in [
    ("var wbMermaidRequested", "页面级负缓存（每页只请求一次）"),
    ("var wbMermaidMissing", "资产缺失标记（后续块不再请求）"),
    ("function wbRequestMermaid", "请求入口"),
    ("if (window.mermaid) { wbRenderMermaid(); return; }", "已注入直渲不重请求"),
    ("if (wbMermaidMissing || wbMermaidRequested) return;", "负缓存拦截"),
    ("bridge.requestMermaid", "经桥请求宿主注入"),
    ("function wbMermaidUnavailable", "资产缺失降级函数"),
    ('pre[data-wb-mermaid="pending"]', "pending 块扫描"),
    ("mermaid.render(", "真正的渲染调用"),
    ("box.setAttribute('data-wb-edit', editIdx);", "data-wb-edit 迁到渲染容器（双击图仍可编辑源码）"),
    ("classList.add('wb-mermaid-source')", "渲染成功后源码隐藏"),
    ("err.className = 'mermaid-error';", "渲染失败红错误块"),
    (".wb-mermaid {", "渲染容器 CSS"),
    (".wb-mermaid-source { display: none; }", "源码隐藏 CSS"),
    (".mermaid-error {", "失败提示 CSS"),
]:
    assert needle in tmpl, f"MarkdownPreview 模板缺 mermaid 管线 {needle}（{why}）"
assert "setAttribute('data-wb-mermaid', 'plain')" in tmpl, "资产缺失降级应把 pending 块标 plain"
assert "setAttribute('data-wb-mermaid', 'done')" in tmpl and "setAttribute('data-wb-mermaid', 'failed')" in tmpl, \
    "渲染成功/失败都应翻块状态标记"
# 2.5MB 资产绝不进模板哨兵内联（无 mermaid 的页面零开销）
assert "__esbuild_esm_mermaid" not in tmpl, "mermaid.min.js 被误内联进模板（必须走 runJavaScript 惰性注入）"
ok("模板：mermaid 守卫单点（先于 hljs 登记）+ 负缓存 + 渲染/降级/失败三路 + data-wb-edit 迁移 + CSS，资产未内联")

real_read_asset = mdp._read_asset
try:
    # 命中：注入源码 + initialize（手动渲染/strict 消毒）+ 让页面渲染 pending 块
    mdp._read_asset = lambda name: "/*MERMAID_SRC*/" if name == "mermaid.min.js" else ""
    md4 = make_md()
    md4._on_mermaid_requested()
    js4 = md4.web._page.js_calls[0]
    assert "/*MERMAID_SRC*/" in js4, "命中应注入 mermaid 源码"
    assert "mermaid.initialize(" in js4 and "startOnLoad: false" in js4, "应初始化为手动渲染"
    assert "securityLevel: 'strict'" in js4, "应 strict 消毒"
    assert "wbRenderMermaid()" in js4, "注入后应回调 wbRenderMermaid 渲染 pending 块"
    # 未命中：只通知降级，不注入任何源码
    mdp._read_asset = lambda name: ""
    md5 = make_md()
    md5._on_mermaid_requested()
    js5 = md5.web._page.js_calls[0]
    assert "wbMermaidUnavailable()" in js5, "未命中应通知页面降级普通代码块"
    assert "mermaid.initialize" not in js5 and "MERMAID_SRC" not in js5, "未命中不应注入任何源码"
finally:
    mdp._read_asset = real_read_asset
ok("_on_mermaid_requested：命中注入+initialize+wbRenderMermaid / 未命中降级 wbMermaidUnavailable（FakeWeb 桩）")

# ══ 5. 用户 CSS 层 ══
real_dir = mdp._ASSET_DIR
with tempfile.TemporaryDirectory() as td:
    mdp._ASSET_DIR = td
    try:
        assert mdp._read_user_css() == "", "缺省（无 user.css）返回空串"
        with open(os.path.join(td, "user.css"), "w", encoding="utf-8") as fh:
            fh.write("body { font-size: 14px; }")
        assert mdp._read_user_css() == "body { font-size: 14px; }", "命中读回原文"
        with open(os.path.join(td, "user.css"), "w", encoding="utf-8") as fh:
            fh.write("a { color: red } /* 含 </style 的内容 */ x")
        got = mdp._read_user_css()
        # 中和形式是 /*</style*/：字面量还在，但 </style 后紧跟 * ——HTML 分词器
        # 要求结束标签名后跟空白/>// 才闭合，跟 * 不会提前闭合 <style> 块
        import re as _re
        assert not _re.search(r"</style(?![*/\s>])", got) and "</style>" not in got, \
            "未中和的 </style 序列会提前闭合 <style> 块"
        assert "/*</style*/" in got, "应替换为注释形态"
    finally:
        mdp._ASSET_DIR = real_dir
assert not any("user.css" in k for k in mdp._asset_cache), "_read_user_css 不应写入 _read_asset 进程缓存"
src_user_css = ast.get_source_segment(src, [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_read_user_css"][0])
assert "_read_asset(" not in src_user_css, "_read_user_css 不应走 _read_asset 进程缓存（改完即生效）"
ok("_read_user_css：缺省空串/读回原文/</style 中和/不走进程缓存（临时目录桩）")

for cls in ("MarkdownPreview", "MarkdownTextEdit"):
    assert "@@USER_CSS@@" not in templates[cls], f"{cls} 模板 @@USER_CSS@@ 哨兵未替换"
    assert '<style id="wb-user-css">' in templates[cls], f"{cls} 模板应有用户样式层挂载点"
ok("两模板 @@USER_CSS@@ 哨兵替换到位（用户层挂在内置样式之后，优先级天然更高）")

# ══ 6. 源码守卫 ══
assert "wbDecorateCode()" in inject, "_inject_dom 应改调 wbDecorateCode 增量登记"
assert "hljs.highlightElement" not in inject, "_inject_dom 不应再有全量高亮循环"
ok("源码守卫：_inject_dom 增量登记（wbDecorateCode），全量 highlightElement 循环已删")

bridge_src = class_src["_JsBridge"]
assert "hljs_lang_requested = pyqtSignal(str)" in bridge_src, "_JsBridge 应定义 hljs_lang_requested 信号"
assert "def requestHljsLang" in bridge_src, "_JsBridge 应定义 requestHljsLang 槽"
assert "mermaid_requested = pyqtSignal()" in bridge_src, "_JsBridge 应定义 mermaid_requested 信号"
assert "def requestMermaid" in bridge_src, "_JsBridge 应定义 requestMermaid 槽"
init_ui_src = method_src("MarkdownPreview", "_init_ui")
assert "self._bridge.hljs_lang_requested.connect(self._on_hljs_lang_requested)" in init_ui_src, \
    "_init_ui 应连接语言分包请求信号"
assert "self._bridge.mermaid_requested.connect(self._on_mermaid_requested)" in init_ui_src, \
    "_init_ui 应连接 mermaid 注入请求信号"
mermaid_req_src = method_src("MarkdownPreview", "_on_mermaid_requested")
assert '_read_asset("mermaid.min.js")' in mermaid_req_src, \
    "_on_mermaid_requested 应读本地 mermaid.min.js（离线，绝不联网）"
assert "wbMermaidUnavailable" in mermaid_req_src, "未命中应回退 wbMermaidUnavailable"
ok("源码守卫：_JsBridge 信号+槽+__init__ 连接线（hljs 语言分包 + mermaid 注入两链路完整）")

# ══ 7. 排版基座（typeset pins）：两模板同源的字号/字重/字族系统 ══
YH_STACK = "\"Microsoft YaHei\", -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;"
RAMP = [
    (".markdown-body h1 { font-size: 20px; }", "h1 20"),
    (".markdown-body h2 { font-size: 18px; }", "h2 18"),
    (".markdown-body h3 { font-size: 16px; }", "h3 16"),
    (".markdown-body h4 { font-size: 14px; }", "h4 14"),
    (".markdown-body h5 { font-size: 13px; }", "h5 13"),
    (".markdown-body h6 { font-size: 12px; }", "h6 12"),
]

for cls, t in templates.items():
    assert re.search(r'body\.markdown-body\s*\{[^}]*width:\s*100%[^}]*max-width:\s*none', t), \
        f"{cls} 正文宽度应跟随父容器"
    assert YH_STACK in t, f"{cls} 正文应上雅黑栈（vendored github 基座不含雅黑）"
    assert re.search(r"\.markdown-body\s*\{[^}]*font-size:\s*14px[^}]*line-height:\s*1\.6", t), \
        f"{cls} 正文应 14px / 1.6"
    assert ".markdown-body h1, .markdown-body h2, .markdown-body h3," in t and \
        ".markdown-body h4, .markdown-body h5, .markdown-body h6 { font-weight: 700; }" in t, \
        f"{cls} 标题组应统一 700"
    for needle, why in RAMP:
        assert needle in t, f"{cls} 缺文档阶梯规则 {why}"
    assert ".markdown-body pre { font-size: 13px; }" in t, f"{cls} 等宽块角色应 13px"
    assert ".markdown-body code, .markdown-body samp, .markdown-body tt { font-size: 12px; }" in t, \
        f"{cls} 等宽行内角色应 12px"
    assert ".markdown-body kbd { line-height: 1.2; }" in t, f"{cls} kbd 行高修正应在"
    assert "'Consolas', 'Courier New', 'Microsoft YaHei', monospace;" in t, \
        f"{cls} 等宽单栈（Consolas+雅黑回退）应存在"
    assert ".chg-stat, .task-board-count, .task-list-count { font-variant-numeric: tabular-nums; }" in t, \
        f"{cls} 计数统计应 tabular-nums"
    # 虚构中间字重勿回流（只查 app 手写段：vendored github css 的 600 是基座变量，不在此段）
    app_seg = t[t.index("排版基座（typeset）"):]
    assert not re.search(r"font-weight:\s*(300|500|600|800|900)", app_seg), \
        f"{cls} app 手写样式应只有 400/700 两档真实字重（bold≡700）"
ok("两模板：共享自适应宽度 + 雅黑栈 14/1.6 + 阶梯 20/18/16/14/13/12 全 700 + mono 块 13/行内 12 + tabular-nums，无虚构字重")

# 卡片族（仅预览模板有这些组件）：标题 14/700、任务名 weight-only、瞬态行去斜体
for pat, why in [
    (r"\.lesson-title\s*\{(?=[^}]*font-weight:\s*700)(?=[^}]*font-size:\s*14px)", "lesson-title 700/14"),
    (r"\.task-board-header\s*\{[^}]*font-size:\s*14px", "task-board-header 14"),
    (r"\.task-list-header\s*\{[^}]*font-size:\s*14px", "task-list-header 14"),
    (r"\.flow-header\s*\{[^}]*font-size:\s*14px", "flow-header 14"),
    (r"\.perm-title\s*\{[^}]*font-size:\s*14px", "perm-title 14"),
    (r"\.task-item-title\s*\{[^}]*font-weight:\s*700", "task-item-title 700（13px 网格不动）"),
    (r"\.ask-q-text\s*\{[^}]*font-weight:\s*700", "ask-q-text 700"),
    (r"\.exec-result \.exec-status\s*\{[^}]*font-weight:\s*700", "exec-status 700"),
    (r"\.transient-line\s*\{[^}]*font-style:\s*normal", "瞬态行去斜体（CJK 合成斜体）"),
]:
    assert re.search(pat, tmpl), f"MarkdownPreview 模板缺：{why}"
ok("卡片族：五类卡片标题 14px、任务名/问句/执行状态 weight 700、瞬态行去斜体（审阅卡已无卡头标题）")

# 排版只维护一份，两模板通过同一资源加载。
base_css = mdp._read_asset('markdown_base.css')
for needle, _why in RAMP + [(".markdown-body pre { font-size: 13px; }", "mono 块")]:
    assert base_css.count(needle) == 1 and needle not in src, f"{needle} 应只在共享样式维护一次"
# 淘汰碎片：行内 diff pre 与模板 CSS 同栈，Consolas,Monaco / 裸 monospace 勿回流
assert "Consolas,Monaco,monospace" not in src, "行内 diff pre 应与模板同栈（Consolas+雅黑回退）"
assert "font-family: monospace;" not in src and "font-family: Consolas, monospace" not in src, \
    "等宽字族应统一单栈，裸 monospace / 半截 Consolas 栈勿回流"
ok("共享维护守卫：阶梯与 mono 块只有一份；等宽单栈无碎片（含行内 diff pre）")

print(f"\n=== ALL VERIFICATIONS PASSED ({CHECKS} 组) ===")
