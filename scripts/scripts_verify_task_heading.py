"""验证：任务列表章节标题用实际 #### 标题文字显示（不实例化 QWebEngineView）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# GBK 控制台编码不了 📋 等输出里的符号（仓库既有约定，见其他 verify 脚本）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from ui.widgets.markdown_preview import MarkdownPreview


def build():
    m = MarkdownPreview.__new__(MarkdownPreview)
    m.web = None  # _process_task_sections/_build_task_list_html 不触碰 web
    return m


pv = build()

# 1. 各种标题应原样显示
samples = [
    ("#### 任务清单\n\n- [ ] 1. 修复登录\n", "任务清单"),
    ("#### PF review问题:\n\n- [ ] A\n", "PF review问题:"),
    ("#### 📋 任务列表\n\n- [ ] A\n", "📋 任务列表"),
    ("#### 任务:\n\n- [ ] A\n\n- [✓] B\n", "任务:"),
]
for text, expected in samples:
    out, tokens = pv._process_task_sections(text, {})
    assert tokens, f"应识别任务章节: {text!r}"
    html = tokens[0][1]
    assert expected in html, f"标题应为 {expected!r}，实际 HTML: {html[:200]}"
    assert 'class="task-list-header"' in html
    print(f"[OK] 标题原样显示: {expected!r}")

# 2. 无标题回退默认（直接测 _build_task_list_html 的空 heading_text 分支）
from core.md_plugins.task_list import parse_task_sections
html0 = pv._build_task_list_html(parse_task_sections("#### 任务\n\n- [ ] A\n"), {}, heading_text="")
assert "📋 任务列表" in html0, html0
print("[OK] 空标题回退 📋 任务列表")

# 3. 标题 HTML 转义（防止注入）
out, tokens = pv._process_task_sections("#### <b>任务</b>\n\n- [ ] A\n", {})
assert tokens and "&lt;b&gt;" in tokens[0][1], tokens
assert "<b>任务</b>" not in tokens[0][1], tokens
print("[OK] 标题 HTML 转义")

# 4. 非任务章节（无勾选项）不 token 化
out, tokens = pv._process_task_sections("#### 普通章节\n\n只是文字\n", {})
assert not tokens, "无勾选项不应视为任务章节"
assert "#### 普通章节" in out, out
print("[OK] 无勾选项章节不受影响")

# 5. 统计徽标保留（多状态：非零分组展示）
out, tokens = pv._process_task_sections("#### 任务清单\n\n- [ ] A\n\n- [✓] B\n", {})
assert "1 未解决 · 1 已完成" in tokens[0][1], tokens[0][1]
print("[OK] 统计徽标保留")

print("\n=== ALL VERIFICATIONS PASSED ===")
