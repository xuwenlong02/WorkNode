"""验证：权限询问内联化（弹窗 PermissionDialog → MarkdownPreview 内联卡片）。

WebEngine 在沙箱中会崩（exit 127），这里用 FakeWeb 桩替换 web，
只验证纯逻辑/生成物：
- _build_permission_html 结构（id/按钮 onclick/全部允许勾选/折叠输入预览）
- 文本 HTML 转义（工具输入含 < > & 时不原样注入）
- 空字段不渲染对应行
- append_permission 走 _append_log 回放保障、不进 _buffer
- _JsBridge.onPermissionAnswered 槽 → permission_answered 信号
- 模板含 onPermissionSelect JS；main_window 不再引用 permission_dialog
- PermissionBridge 桥本身未被破坏（resolve always → allow_all）
"""
import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QCoreApplication

import ui.widgets.markdown_preview as mdp

REPO = Path(__file__).resolve().parent.parent


class FakeWeb:
    """页面桩：只记录 runJavaScript，不真渲染。"""

    def __init__(self, parent=None):
        self._page = self

    def page(self):
        return self

    def runJavaScript(self, js):
        pass


def make_md():
    obj = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    obj._buffer = ""
    obj._append_log = []
    obj._page_initialized = True   # 跳过首次全量渲染分支
    obj._page_ready = False        # _append_html 只累积标记 + 记日志
    obj._needs_render = False
    # run 分组状态：_append_html 会经 _switch_run_marker 补归属标记，故这几个
    # 字段必须与真 __init__ 保持一致（__new__ 造的桩漏一个就抛
    # "super-class __init__() was never called"）
    obj._active_run_id = ""
    obj._last_marker_run_id = ""
    obj._run_labels = {}
    obj.web = FakeWeb()
    obj.append_permission = mdp.MarkdownPreview.append_permission.__get__(obj)
    obj._build_permission_html = mdp.MarkdownPreview._build_permission_html.__get__(obj)
    obj._append_html = mdp.MarkdownPreview._append_html.__get__(obj)
    return obj


PAYLOAD = {
    "tool_name": "Bash",
    "title": "AI 想使用 Bash",
    "description": "执行 shell 命令",
    "blocked_path": "e:\\WorkNode\\x.txt",
    "decision_reason": "不在白名单前缀内",
    "input_preview": '{\n  "command": "hdc -t 127.0.0.1:5555 shell ls"\n}',
}

# ── 1. 卡片 HTML 结构 ──
md = make_md()
html = md._build_permission_html("rid-123", dict(PAYLOAD))
assert 'id="perm-rid-123"' in html, "卡片应有 perm-<request_id> id"
assert 'onclick="onPermissionSelect(this, true)"' in html, "缺少 允许 按钮"
assert 'onclick="onPermissionSelect(this, false)"' in html, "缺少 拒绝 按钮"
assert 'class="perm-always-check"' in html, "缺少 全部允许 复选框"
assert "执行命令" in html and "<details" not in html, "命令应直接展示，无须展开 JSON"
assert "hdc -t 127.0.0.1:5555 shell ls" in html, "输入预览内容应出现"
assert "涉及路径" in html and "触发原因" in html, "元信息行应出现"
print("[OK] 权限卡片 HTML 结构完整（id/按钮/勾选/折叠预览/元信息）")

# ── 2. 标题缺省回退 ──
p2 = dict(PAYLOAD)
del p2["title"]
html2 = md._build_permission_html("r2", p2)
assert "AI 想使用 Bash" in html2, "无 title 时应回退为 AI 想使用 <tool_name>"
print("[OK] 标题缺省回退")

# ── 3. 空字段不渲染 ──
p3 = {"tool_name": "Bash", "input_preview": ""}
html3 = md._build_permission_html("r3", p3)
assert "perm-desc" not in html3, "无 description 不应渲染描述行"
assert "perm-meta" not in html3, "无路径/原因不应渲染元信息行"
assert "<details" not in html3, "无输入预览不应渲染折叠块"
print("[OK] 空字段不渲染对应元素")

# ── 4. HTML 转义 ──
p4 = {"tool_name": "Bash", "title": "<x> & \"t\"", "input_preview": "<script>alert(1)</script>"}
html4 = md._build_permission_html("r4", p4)
assert "&lt;script&gt;" in html4, "输入预览应 HTML 转义"
assert "<script>alert" not in html4, "原始 <script> 不应出现在卡片里"
assert "&amp;" in html4, "& 应转义"
print("[OK] 文本正确 HTML 转义")

# 结构化输入优先于被截断的 JSON 预览，完整保留引号、换行和 shell 运算符。
import html as html_module
command = 'grep -A6 "^  intl:" pubspec.lock; echo "---"\nflutter --version 2>/dev/null | head -2'
command += '\n' + 'x' * 1000
description = '检查 intl 版本 <说明> & Flutter'
rendered = md._build_permission_html('command', {
    'tool_name': 'Bash', 'input': {'command': command, 'description': description},
    'input_preview': '{"command": "truncated...', 'description': 'generic'})
assert html_module.escape(command) in rendered
assert html_module.escape(description) in rendered
assert 'truncated' not in rendered and 'generic' not in rendered
assert '&quot;command&quot;:' not in rendered and '<details' not in rendered
fallback = md._build_permission_html('other', {'tool_name': 'Read', 'input_preview': '{"file_path":"a.txt"}'})
assert '<details' in fallback and 'a.txt' in fallback
print('[OK] 命令和描述直接显示，保留完整命令并转义；其他工具保留详情')

# ── 5. append_permission 走日志回放、不进 buffer ──
md5 = make_md()
md5.append_permission("rid-a", dict(PAYLOAD))
assert md5._append_log and md5._append_log[0][0] == "html", "HTML 块应记入 _append_log"
assert 'id="perm-rid-a"' in md5._append_log[0][1], "日志内容应是权限卡片 HTML"
assert md5._buffer == "", "权限卡片不应写 _buffer（不进 markdown 全量重渲）"
print("[OK] append_permission 记入 _append_log、不进 _buffer")

# ── 6. _JsBridge 槽 → 信号 ──
app = QCoreApplication([])
bridge = mdp._JsBridge()
got = []
bridge.permission_answered.connect(lambda rid, dj: got.append((rid, dj)))
bridge.onPermissionAnswered("rid-x", '{"allow": true, "always": false}')
assert got == [("rid-x", '{"allow": true, "always": false}')], f"信号应携带原样参数: {got}"
print("[OK] _JsBridge.onPermissionAnswered 槽正确发射 permission_answered")

# ── 7. 模板与接线（源文件文本断言） ──
mdp_src = (REPO / "ui" / "widgets" / "markdown_preview.py").read_text(encoding="utf-8")
assert "function onPermissionSelect" in mdp_src, "模板应含 onPermissionSelect JS"
assert "onPermissionAnswered" in mdp_src, "桥应含 onPermissionAnswered"
mw_src = (REPO / "ui" / "main_window.py").read_text(encoding="utf-8")
assert "permission_dialog" not in mw_src, "main_window 不应再引用 permission_dialog"
assert "_connect_target_answer_signals" in mw_src, "应动态连接作答信号"
assert not (REPO / "ui" / "components" / "permission_dialog.py").exists(), "弹窗文件应已删除"
print("[OK] 模板 JS / 信号接线 / 弹窗移除")

# ── 8. PermissionBridge 桥未被破坏（resolve always → allow_all） ──
from core.ai_module.permission_tool import get_bridge, format_tool_input

br = get_bridge()
br._allow_all = False
loop = asyncio.new_event_loop()
fut = loop.create_future()
br._pending["rid-b"] = fut
ok = br.resolve("rid-b", {"allow": True, "always": True, "message": ""})
assert ok is True, "resolve 应成功唤醒"
assert br.allow_all is True, "always=True 应置 allow_all"
# format_tool_input 供卡片预览
preview = format_tool_input({"command": "ls <dir> && echo ok"})
assert '"ls <dir> && echo ok"' in preview, f"输入预览应含命令 JSON: {preview!r}"
loop.close()
br._allow_all = False
br._pending.clear()
print("[OK] PermissionBridge 桥协议未被破坏")

print("\n=== ALL VERIFICATIONS PASSED ===")
