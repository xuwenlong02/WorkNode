"""验证：SystemMessage 信息在 AI 输出面板可见。

覆盖三层：
1. message_handler.handle_system_message：每种 subtype 都产出可见输出，
   未知 subtype 兜底打印 data（不再静默丢弃）。
2. client.py 把 SystemMessage 子类（TaskStartedMessage 等）也路由到 handler
   （此前类名不是 SystemMessage，被静默丢弃）。
3. main_window._handle_ai_output：system 行渲染为引用块；status/progress
   高频行按时间节流，其余子类型始终展示。
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# GBK 控制台编码不了 ⏳/🔐 等输出里的符号（仓库既有约定，见其他 verify 脚本）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core.ai_module.message_handler import handle_system_message
import core.ai_module.claude.client as client_mod
import tempfile
from claude_agent_sdk import ClaudeAgentOptions


class FakeSystemMsg:
    """伪造 SystemMessage（任意类名，handler 只看 subtype/data）"""

    def __init__(self, subtype, data):
        self.subtype = subtype
        self.data = data


class TaskStartedMessage:
    """类名必须叫 TaskStartedMessage，走 client.py 的类型名分发"""

    def __init__(self, subtype, data, description=""):
        self.subtype = subtype
        self.data = data
        self.description = description


class SystemMessage:
    """类名必须叫 SystemMessage，走 client.py 的类型名分发"""

    def __init__(self, subtype, data):
        self.subtype = subtype
        self.data = data


class ResultMessage:
    def __init__(self, result="", subtype="success"):
        self.result = result
        self.is_error = False
        self.subtype = subtype
        self.usage = {}


def emit_capture():
    out = []
    return out, (lambda text, subtype="": out.append((subtype, text)))


# ── 1. handle_system_message 各 subtype 输出 ──
def _emit(msg):
    out, emit = emit_capture()
    handle_system_message(msg, emit)
    return out


# 1.1 init
out = _emit(FakeSystemMsg("init", {"session_id": "s-1", "cwd": "E:/p", "model": "m"}))
assert any("📡 会话已建立: s-1" in t for _, t in out), f"init 应显示会话建立，实际 {out}"
assert any("cwd: E:/p" in t for _, t in out), f"init 应显示 cwd/model，实际 {out}"
print("[OK] init → 会话建立 + cwd/model")

# 1.2 status
out = _emit(FakeSystemMsg("status", {"status": "Sampling"}))
assert out and out[0][1] == "⏳ Sampling", f"status 应显示，实际 {out}"
print("[OK] status → ⏳ Sampling")

# 1.3 compact
out = _emit(FakeSystemMsg("compact", {"text": "已压缩历史"}))
assert any("已压缩历史" in t for _, t in out), f"compact 应显示，实际 {out}"
print("[OK] compact → 压缩文本")

# 1.4 informational（字段是 message 而非 text）
out = _emit(FakeSystemMsg("informational", {"message": "模型无法恢复，已用默认"}))
assert any("ℹ️" in t and "模型无法恢复" in t for _, t in out), f"informational 应显示，实际 {out}"
print("[OK] informational → ℹ️ message")

# 1.5 progress（高频，带费用/令牌）
out = _emit(FakeSystemMsg("progress", {"cost": {"total_cost_usd": 0.0123}, "tokens": {"input": 100, "output": 50}}))
assert out and out[0][1] == "📈 cost=$0.0123 in=100 out=50", f"progress 应显示费用/令牌，实际 {out}"
print("[OK] progress → 📈 费用/令牌")

# 1.6 usage
out = _emit(FakeSystemMsg("usage", {"cost": {"total_cost_usd": 0.5}, "tokens": {"input": 1, "output": 2}}))
assert out and out[0][1] == "📊 cost=$0.5000 in=1 out=2", f"usage 应显示，实际 {out}"
print("[OK] usage → 📊 费用/令牌")

# 1.7 input
out = _emit(FakeSystemMsg("input", {"prompt": "请修改 xxx.py"}))
assert out and "✏️ 输入: 请修改 xxx.py" in out[0][1], f"input 应显示，实际 {out}"
print("[OK] input → ✏️ 输入")

# 1.8 mirror_error
out = _emit(FakeSystemMsg("mirror_error", {"key": "k1", "error": "磁盘满"}))
assert out and "⚠️ SessionStore 镜像失败" in out[0][1] and "磁盘满" in out[0][1], f"mirror_error 应显示，实际 {out}"
print("[OK] mirror_error → ⚠️ 镜像失败")

# 1.9 task_*（子类走 handler，desc 字段）
out = _emit(TaskStartedMessage("task_started", {"description": "后台跑测试"}, "后台跑测试"))
assert any("⏳ 后台任务: 后台跑测试" in t for _, t in out), f"task_started 应显示，实际 {out}"
print("[OK] task_started → ⏳ 后台任务")

# 1.10 thinking_tokens（高频遥测）→ 紧凑单行，不输出原始 JSON
out = _emit(FakeSystemMsg("thinking_tokens", {"estimated_tokens": 25, "estimated_tokens_delta": 1, "uuid": "u1"}))
assert out and out[0][1] == "💭 思考中 (25 tokens)", f"thinking_tokens 应输出紧凑行，实际 {out}"
assert out[0][0] == "system:thinking_tokens", f"thinking_tokens 子类型应保留，实际 {out[0][0]}"
assert "estimated_tokens_delta" not in out[0][1], "thinking_tokens 不应输出原始 JSON"
print("[OK] thinking_tokens → 💭 紧凑单行（不输出原始 JSON）")

# 1.11 未知 subtype 带文本 → 显示文本
out = _emit(FakeSystemMsg("weird", {"text": "奇怪的消息"}))
assert any("奇怪的消息" in t for _, t in out), f"未知 subtype 应显示 text，实际 {out}"
print("[OK] 未知 subtype + text → 显示文本")

# 1.12 未知 subtype 无文本 → 兜底打印 data（信息不丢）
out = _emit(FakeSystemMsg("weird2", {"foo": 1, "bar": "baz"}))
assert any("weird2" in t and "baz" in t for _, t in out), f"未知 subtype 应兜底打印 data，实际 {out}"
print("[OK] 未知 subtype 无 text → 兜底打印 data")

# ── 2. client.py 分发：SystemMessage 子类也被路由 ──
assert "TaskStartedMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "TaskStartedMessage 应被路由"
assert "TaskProgressMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "TaskProgressMessage 应被路由"
assert "TaskNotificationMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "TaskNotificationMessage 应被路由"
assert "TaskUpdatedMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "TaskUpdatedMessage 应被路由"
assert "MirrorErrorMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "MirrorErrorMessage 应被路由"
assert "HookEventMessage" in client_mod._SYSTEM_MESSAGE_CLASS_NAMES, "HookEventMessage 应被路由"
print("[OK] _SYSTEM_MESSAGE_CLASS_NAMES 含全部子类")


class _FakeSDKClient:
    def __init__(self, options):
        self.options = options
        self.messages = list(_FakeSDKClient._msgs)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def query(self, prompt):
        pass

    async def receive_response(self):
        for m in self.messages:
            yield m

    async def receive_messages(self):
        for m in self.messages:
            yield m

    async def interrupt(self):
        pass


import asyncio


async def _run(messages):
    outputs = []
    _FakeSDKClient._msgs = messages
    orig = client_mod.ClaudeSDKClient
    client_mod.ClaudeSDKClient = _FakeSDKClient
    try:
        client = client_mod.ClaudeAIClient()  # 多项目并行后不再有模块级 _client
        with tempfile.TemporaryDirectory() as directory:
            await client._run_query(
                "hello", ClaudeAgentOptions(cwd=directory),
                emit_output=lambda t, s="": outputs.append((s, t)),
                emit_error=lambda t: None,
            )
    finally:
        client_mod.ClaudeSDKClient = orig
    return outputs


async def _main():
    # 2.1 TaskStartedMessage（子类）不再被静默丢弃
    out = await _run([TaskStartedMessage("task_started", {"description": "后台跑测试"}, "后台跑测试")])
    assert any("⏳ 后台任务" in t for _, t in out), f"TaskStartedMessage 应被路由显示，实际 {out}"
    print("[OK] _run_query 路由 TaskStartedMessage 子类 → 显示")
    # 2.2 普通 SystemMessage 仍正常 + session_id 捕获不受影响
    out = await _run([SystemMessage("init", {"session_id": "s-9"})])
    assert any("📡 会话已建立: s-9" in t for _, t in out), f"init 应显示，实际 {out}"
    print("[OK] _run_query 路由 SystemMessage 正常")

asyncio.run(_main())

# ── 3. main_window._handle_ai_output 系统行节流 ──
from PyQt6.QtCore import QObject
import ui.main_window as mw_mod
from ui.project_workspace import ProjectWorkspace


class _FakeOutput:
    """AI 输出目标桩：只记录 display 调用（不触碰 MarkdownPreview/WebEngine）。

    兼任会话标签容器桩（协议方法 + 唯一子 preview = 自身）：begin_run/
    display_target 走真实现，只调容器协议方法。``chips`` 记录运行状态芯片
    调用（status/progress/thinking_tokens/api_retry 改道 update_run_status）。
    """
    def __init__(self):
        self.shown = []
        self.transients = []
        self.chips = []

    def append_markdown(self, t):
        self.shown.append(("md", t))

    def update_transient(self, key, text):
        self.transients.append((key, text))

    def update_run_status(self, run_id, text):
        self.chips.append((run_id, text))

    # —— 容器协议（AIOutputTabs 形状）——
    def ensure_run_view(self, run_id, session_id="", label_hint=""):
        return self

    def bind_run_session(self, run_id, session_id, label_hint=""):
        return self

    def main_preview(self):
        return self

    def owns(self, target):
        return target is self

    def append_shared(self, text):
        self.append_markdown(text)

    def show_view(self, target=None):
        pass

    def load_sessions(self, project_dir, mainline_sid="", titles=None):
        pass


class _FakeCtx(ProjectWorkspace):
    """真 ProjectWorkspace 的 run 级状态机 + 假输出控件。

    **不写镜像假件**：去重行/节流时间戳（``last_system_line``/``last_system_ts``）
    已从 ctx 单值字段迁到 **每个 run 一份**——同项目两条 run 并发时，A 的状态行
    不能把 B 的同名状态行吃掉，也不能让 B 的节流窗口被 A 顶掉。手抄单值字段的
    假 ctx 恰好会把这件事掩盖掉。不调 super().__init__()：真实现会实例化
    QWebEngineView（Bash 沙箱必崩，见 CLAUDE.md 验证约定）。
    """

    def __init__(self):
        # 初始化 sip 侧（QObject），否则 sip.isdeleted(ctx) 判为已删除 → _ws_alive 恒假
        QObject.__init__(self)
        self.key = "_default"
        self.main_window = None
        self.panel = None
        self.lightweight = False
        self.ai_output = _FakeOutput()
        self.log_output = None
        self.terminals = {}
        self.editor_panel = None
        self.ai_out_project_dir = None
        self.ai_output_shown = True  # 首次输出不 raise dock
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None


def _make_win():
    """MainWindow 壳 + FakeCtx（多项目并行后输出槽首参是 workspace ctx）。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    ctx = _FakeCtx()
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win._pending_ask_meta = {}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    for name in ("_ws_alive", "_active_workspace", "_display_ai", "_take_run",
                 "_append_ai_output_ctx", "_handle_ai_output", "_set_output_phase",
                 "_is_task_tool_summary"):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    win._ctx = ctx
    return win


win = _make_win()
ctx = win._ctx
# run 级状态（去重行/节流戳）按 run 存，故先 begin_run 拿到 run_id
run_id = ctx.begin_run().run_id
rs = ctx.run(run_id)


def _out(text, subtype):
    win._handle_ai_output(ctx, run_id, text, subtype)


# 3.1 status/progress/thinking_tokens/api_retry 改道「运行状态芯片」：
#     只 update_run_status 就地翻，不进输出流（shown 不长）、不换行堆积
_out("⏳ Sampling", "system:status")
assert ctx.ai_output.chips and ctx.ai_output.chips[-1] == (run_id, "⏳ Sampling"), \
    f"status 应改道 update_run_status，实际 {ctx.ai_output.chips}"
assert not ctx.ai_output.shown, "status 不应 append 进输出流"
# 3.2 芯片路径不节流：重复行/不同行立即重发（就地翻状态，重复无害）
n = len(ctx.ai_output.chips)
_out("⏳ Sampling", "system:status")
_out("⏳ Processing", "system:status")
assert len(ctx.ai_output.chips) == n + 2 and \
    ctx.ai_output.chips[-1] == (run_id, "⏳ Processing"), "芯片路径不应有时间节流"
# 但去重账本仍按 run 记（其他 system 子类型的去重比较用同一基线）
assert rs.last_system_line == "⏳ Processing"
# 3.3 informational 不受影响：始终走 "> " 引用块展示（仅行内容去重）
_out("ℹ️ 模型警告", "system:informational")
assert ctx.ai_output.shown and ctx.ai_output.shown[-1][1].strip() == "> ℹ️ 模型警告", \
    "informational 应走引用块展示"
n_info = len(ctx.ai_output.shown)
_out("ℹ️ 模型警告", "system:informational")
assert len(ctx.ai_output.shown) == n_info, "informational 相同行应去重"
# 3.4 thinking_tokens 同改道芯片（不再走 transient / 不换行堆积）
_out("💭 思考中 (25 tokens)", "system:thinking_tokens")
assert ctx.ai_output.chips[-1] == (run_id, "💭 思考中 (25 tokens)"), \
    "thinking_tokens 应改道 update_run_status"
assert not ctx.ai_output.transients, "thinking_tokens 不应再走 update_transient"
# 3.5 空行 → 芯片清空（update_run_status(run_id, '')），仍不进输出流
_out("", "system:status")
assert ctx.ai_output.chips[-1] == (run_id, ""), "空行应清空芯片"
# 3.6 informational 与 status 共用去重基线（status 改道后仍照记 last_system_line）

# 3.7 同 ctx 第二条 run：芯片/去重账本**互不覆盖**（旧单值字段的病灶）
rid2 = ctx.begin_run().run_id
rs2 = ctx.run(rid2)
line1_before = rs.last_system_line
ts1_before = dict(rs.last_system_ts)
win._handle_ai_output(ctx, rid2, "⏳ Sampling", "system:status")
assert ctx.ai_output.chips[-1] == (rid2, "⏳ Sampling"), \
    "run2 的 status 应带着自己的 run_id 进芯片"
assert rs.last_system_line == line1_before and rs.last_system_ts == ts1_before, \
    "run2 的状态行不得写进 run1 的账本（同 ctx 两 run 各记各的）"
# assistant 正文到来 → 该 run 的芯片清空（状态行让位于正文）
win._handle_ai_output(ctx, rid2, "正文来了", "assistant")
assert ctx.ai_output.chips[-1] == (rid2, ""), "assistant 应清空芯片"
assert rs2.last_system_line == "⏳ Sampling", "run2 应记自己的去重行"
assert rs.last_system_line == line1_before and rs.last_system_ts == ts1_before, \
    "run2 的输出不得覆写 run1 的去重行/节流戳（旧单值字段的病灶）"
assert rs2.last_system_ts is not rs.last_system_ts, "节流时间戳必须按 run 各一份"
win._handle_ai_output(ctx, rid2, "💭 思考中 (7 tokens)", "system:thinking_tokens")
assert ctx.ai_output.chips[-1] == (rid2, "💭 思考中 (7 tokens)"), \
    "run2 的芯片调用必须带自己的 run_id（就地翻互不串行）"
print("[OK] _handle_ai_output 系统行渲染：高频改道运行状态芯片（不节流不进流）+ 低频始终展示 + 按 run 隔离")

print("\n=== ALL VERIFICATIONS PASSED ===")
