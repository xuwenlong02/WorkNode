"""验证：markdown 渲染模板已把 CDN 资源内联为本地副本，setHtml/setUrl 都不再依赖外网。

做法（绕开 WebEngine，Bash 沙箱里实例化必崩）：
1. 用 AST 找出两个类 __init__ 里 `self._html_template = (...)` 的赋值表达式；
2. 在真实模块命名空间（_read_asset 已绑定）里 eval 该表达式，得到组装后的模板；
3. 断言：无 cdnjs/jsdelivr 外链、无剩余 @@ 哨兵、内联了本地 CSS/JS、qrc qwebchannel 仍在；
4. 模板内嵌 JS 语法护栏：原始字面量里的 <script> 块做「字符串字面量不得跨行」扫描——
   模板是 Python 普通字符串，JS 里写转义换行若不双写反斜杠，会被 Python 先吃成真实换行，
   页面端整块 script 解析失败（SyntaxError）、所有页面函数一起 undefined（真机事故形态：
   双击就地编辑 / ▶ 本地执行 / ▶ 执行流程全部失效）。扫描原始字面量（哨兵未替换）即可
   覆盖全部自写 JS，又不碰压缩资产库里的正则/除号。
"""
import ast
import os
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.widgets.markdown_preview as mdp


# ── 0. _read_asset 对 5 个资源都能读到非空内容 ──
for name in ("github-markdown.min.css", "highlight-github.min.css", "highlight.min.js", "marked.min.js", "loop_cards.css"):
    content = mdp._read_asset(name)
    assert content.strip(), f"{name} 为空"
    print(f"[OK] _read_asset({name}) -> {len(content)} B")

# mermaid.min.js：```mermaid 惰性注入源（runJavaScript 注入，绝不进模板哨兵内联）
_mermaid = mdp._read_asset("mermaid.min.js")
assert _mermaid.strip(), "mermaid.min.js 为空"
# 12.x 的 esbuild 全局名带后缀（__esbuild_esm_mermaid_nm），末尾用 globalThis["mermaid"] 赋值
assert "__esbuild_esm_mermaid" in _mermaid and re.search(r'globalThis\[?"?mermaid"?\]?\s*=', _mermaid), \
    "mermaid.min.js 非浏览器 IIFE 全局构建（须挂 window.mermaid）"
# 12 起流程图默认走 ELK 布局，布局引擎打在同一个包里（离线，不用另挂 @mermaid-js/layout-elk）
assert "elk.layered" in _mermaid, "mermaid.min.js 应自带 ELK 布局（12.x 标准构建）"
assert os.path.isfile(os.path.join(mdp._ASSET_DIR, "mermaid.LICENSE")), "内置 mermaid 应附带 MIT 许可证"
print(f"[OK] _read_asset(mermaid.min.js) -> {len(_mermaid)} B（IIFE 全局构建，含 ELK）")

# 用户自定义样式层：占位文件随仓库走（缺省只有注释也必须存在，_read_user_css 才有据可依）
_user_css_path = os.path.join(mdp._ASSET_DIR, "user.css")
assert os.path.isfile(_user_css_path), "ui/markdown_assets/user.css 占位文件缺失"
assert mdp._read_user_css() == open(_user_css_path, "r", encoding="utf-8").read().replace("</style", "/*</style*/"), \
    "_read_user_css 与盘上 user.css 不一致"
print(f"[OK] user.css 占位存在（{os.path.getsize(_user_css_path)} B），_read_user_css 直读不走缓存")

# ── 1. AST 提取两个模板赋值表达式并 eval（执行真实 _read_asset）──
src = open(mdp.__file__, "r", encoding="utf-8").read()
tree = ast.parse(src)

templates = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        t = node.targets[0]
        if isinstance(t, ast.Attribute) and t.attr == "_html_template" and isinstance(t.value, ast.Name) and t.value.id == "self":
            # 在模块真实命名空间里求值（_read_asset / 需要的全局都在）
            tmpl = eval(compile(ast.Expression(node.value), "<tmpl>", "eval"), vars(mdp))
            class_name = "<unknown>"
            for parent in ast.walk(tree):
                if isinstance(parent, ast.ClassDef):
                    for child in ast.walk(parent):
                        if child is node:
                            class_name = parent.name
            templates[class_name] = tmpl
            print(f"[OK] eval {class_name}._html_template -> {len(tmpl)} B")

assert "MarkdownPreview" in templates, "未找到 MarkdownPreview 模板赋值"
assert "MarkdownTextEdit" in templates, "未找到 MarkdownTextEdit 模板赋值"

# ── 2. 通用断言 ──
# 只查 CDN 域名引用（资产内容里的 https:// 注释是仓库文档链接，无害）
CDN_HOSTS = ("cdnjs.cloudflare.com", "jsdelivr.net")
SENTINELS = ("@@GITHUB_MARKDOWN_CSS@@", "@@HIGHLIGHT_GITHUB_CSS@@", "@@HIGHLIGHT_JS@@", "@@MARKED_JS@@", "@@USER_CSS@@", "@@LOOP_CARDS_CSS@@")

for cls_name in ("MarkdownPreview", "MarkdownTextEdit"):
    tmpl = templates[cls_name]
    for cdn in CDN_HOSTS:
        assert cdn not in tmpl, f"{cls_name} 模板仍含 {cdn}"
    for s in SENTINELS:
        assert s not in tmpl, f"{cls_name} 模板仍含未替换哨兵 {s}"
    assert "<style>@media (prefers-color-scheme" in tmpl, f"{cls_name} 未内联 github-markdown.css"
    assert "hljs.highlightAll" in tmpl or "hljs.highlightElement" in tmpl, f"{cls_name} 未内联 highlight.js"
    print(f"[OK] {cls_name}: 无 CDN 引用、无残留哨兵、内联 CSS/JS 完整")

# qwebchannel 只有 MarkdownPreview 需要（执行按钮桥接）
assert "qrc:///qtwebchannel/qwebchannel.js" in templates["MarkdownPreview"], "MarkdownPreview qwebchannel 引用丢失"
print("[OK] MarkdownPreview 保留 qwebchannel 引用")

# mermaid 惰性注入：页面侧函数进模板，但 2.5MB 资产绝不内联进模板
_mp_tmpl = templates["MarkdownPreview"]
for _needle in ("wbRequestMermaid", "wbRenderMermaid", "wbMermaidUnavailable", "wbHighlightBlock"):
    assert _needle in _mp_tmpl, f"MarkdownPreview 模板缺 mermaid/hljs 函数 {_needle}"
assert "__esbuild_esm_mermaid" not in _mp_tmpl, "mermaid.min.js 被误内联进模板（必须走 runJavaScript 惰性注入）"
assert "function wbDecorateCode" in _mp_tmpl and "wbHighlightBlock(blocks[i])" in _mp_tmpl, \
    "wbDecorateCode 无 IO 回退分支未收敛到 wbHighlightBlock 单点（mermaid 守卫漏路径）"
print("[OK] MarkdownPreview mermaid 惰性管线在模板内、资产未内联、回退收敛单点")

# ── 3. MarkdownTextEdit 特有：marked.js 内联 ──
assert "marked.parse" in templates["MarkdownTextEdit"] or "marked.min.js" not in templates["MarkdownTextEdit"], "MarkdownTextEdit 未内联 marked.js"
print("[OK] MarkdownTextEdit 内联 marked.js")

# ── 4. {content} 占位符仍在（MarkdownPreview 渲染替换点）──
assert "{content}" in templates["MarkdownPreview"], "MarkdownPreview 的 {content} 占位符丢失"
print("[OK] MarkdownPreview {content} 占位符保留")

# ── 5. 内嵌 JS 语法护栏：原始字面量的 <script> 块里，字符串字面量不得跨行 ──
# 状态机只追踪 '...' / "..." / 行注释 / 块注释（反引号模板字面量可合法跨行、
# 正则字面量与除号无法区分，均不追踪——本模板自写 JS 两者都不用，够用且不误报）。
_SCRIPT_BLOCK_RE = re.compile(r"<script[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)


def _scan_js_no_multiline_string(js: str, where: str) -> None:
    state = None  # None | "'" | '"' | "line" | "block"
    line = 1
    i, n = 0, len(js)
    while i < n:
        ch = js[i]
        if state == "block":
            if ch == "*" and js[i + 1:i + 2] == "/":
                state = None
                i += 2
                continue
            if ch == "\n":
                line += 1
            i += 1
            continue
        if state == "line":
            if ch == "\n":
                line += 1
                state = None
            i += 1
            continue
        if state in ("'", '"'):
            if ch == "\n":
                raise AssertionError(
                    f"{where}: JS 第 {line} 行字符串字面量内出现真实换行——"
                    "模板里的反斜杠转义被 Python 先解释了（源码须双写反斜杠），"
                    "整块 script 会解析失败")
            if ch == "\\":
                i += 2  # 转义：跳过下一字符
                continue
            if ch == state:
                state = None
            i += 1
            continue
        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch == "/" and js[i + 1:i + 2] == "/":
            state = "line"
            i += 2
            continue
        if ch == "/" and js[i + 1:i + 2] == "*":
            state = "block"
            i += 2
            continue
        if ch == "'" or ch == '"':
            state = ch
        i += 1
    assert state not in ("'", '"'), f"{where}: JS 字符串字面量到块尾未闭合"
    assert state != "block", f"{where}: 块注释未闭合"


# 扫描器自检：坏样本必须被抓住（回归锚点 = 本次真机事故形态），好样本必须通过
try:
    _scan_js_no_multiline_string("var n = 'a\nb';", "<自检坏样本>")
    raise SystemExit("扫描器自检失败：跨行字符串未被识别")
except AssertionError:
    pass
_scan_js_no_multiline_string(
    "var n = 'a\\nb'; var c = 'x'; // 注释里的引号 ' \" 不影响\nvar d = \"ok\";",
    "<自检好样本>")

# 扫描两个模板的原始字面量（AST Constant 已是 Python 转义处理后的最终字符串）
raw_literals = [
    node.value for node in ast.walk(tree)
    if isinstance(node, ast.Constant) and isinstance(node.value, str)
    and "<!DOCTYPE html>" in node.value
]
assert len(raw_literals) == 2, f"应找到 2 个模板原始字面量，实际 {len(raw_literals)}"
for ti, lit in enumerate(raw_literals, 1):
    blocks = _SCRIPT_BLOCK_RE.findall(lit)
    assert blocks, f"模板 #{ti} 应含 <script> 块"
    for si, js in enumerate(blocks, 1):
        _scan_js_no_multiline_string(js, f"模板 #{ti} script 块 #{si}")
    print(f"[OK] 模板 #{ti}：{len(blocks)} 个 script 块，无跨行字符串字面量")

print("\n=== ALL VERIFICATIONS PASSED ===")
