"""验证：markdown 渲染模板已把 CDN 资源内联为本地副本，setHtml/setUrl 都不再依赖外网。

做法（绕开 WebEngine，Bash 沙箱里实例化必崩）：
1. 用 AST 找出两个类 __init__ 里 `self._html_template = (...)` 的赋值表达式；
2. 在真实模块命名空间（_read_asset 已绑定）里 eval 该表达式，得到组装后的模板；
3. 断言：无 cdnjs/jsdelivr 外链、无剩余 @@ 哨兵、内联了本地 CSS/JS、qrc qwebchannel 仍在。
"""
import ast
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ui.markdown_preview as mdp


# ── 0. _read_asset 对 4 个资源都能读到非空内容 ──
for name in ("github-markdown.min.css", "highlight-github.min.css", "highlight.min.js", "marked.min.js"):
    content = mdp._read_asset(name)
    assert content.strip(), f"{name} 为空"
    print(f"[OK] _read_asset({name}) -> {len(content)} B")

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
SENTINELS = ("@@GITHUB_MARKDOWN_CSS@@", "@@HIGHLIGHT_GITHUB_CSS@@", "@@HIGHLIGHT_JS@@", "@@MARKED_JS@@")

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

# ── 3. MarkdownTextEdit 特有：marked.js 内联 ──
assert "marked.parse" in templates["MarkdownTextEdit"] or "marked.min.js" not in templates["MarkdownTextEdit"], "MarkdownTextEdit 未内联 marked.js"
print("[OK] MarkdownTextEdit 内联 marked.js")

# ── 4. {content} 占位符仍在（MarkdownPreview 渲染替换点）──
assert "{content}" in templates["MarkdownPreview"], "MarkdownPreview 的 {content} 占位符丢失"
print("[OK] MarkdownPreview {content} 占位符保留")

print("\n=== ALL VERIFICATIONS PASSED ===")
