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

from core.ai_module.message_handler import handle_system_message
import core.ai_module.client as client_mod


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
        await client._run_query(
            "hello", {"fake": True},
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
import ui.main_window as mw_mod


class _FakeOutput:
    """AI 输出目标桩：只记录 display 调用（不触碰 MarkdownPreview/WebEngine）"""
    def __init__(self):
        self.shown = []
        self.transients = []

    def append_markdown(self, t):
        self.shown.append(("md", t))

    def update_transient(self, key, text):
        self.transients.append((key, text))


def _make_win():
    """MainWindow 壳 + FakeCtx（多项目并行后输出槽首参是 workspace ctx）。"""
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)

    class _FakeCtx:
        key = "_default"
        panel = None
        lightweight = False

        def __init__(self):
            self.ai_output = _FakeOutput()
            self.output_target = None
            self.ai_out_project_dir = None
            self.ai_output_shown = True  # 首次输出不 raise dock
            self.task_tool_ids = set()
            self.last_system_line = ""
            self.last_system_ts = {}
            self.ai_result_parts = []
            self.ai_on_result = None
            self.ai_on_usage = None

        def display_target(self):
            return self.output_target or self.ai_output

    ctx = _FakeCtx()
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    win._ws_alive = mw_mod.MainWindow._ws_alive.__get__(win)
    win._active_workspace = mw_mod.MainWindow._active_workspace.__get__(win)
    win._display_ai = mw_mod.MainWindow._display_ai.__get__(win)
    win._append_ai_output_ctx = mw_mod.MainWindow._append_ai_output_ctx.__get__(win)
    win._handle_ai_output = mw_mod.MainWindow._handle_ai_output.__get__(win)
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary.__get__(win)
    win._ctx = ctx
    return win


win = _make_win()
ctx = win._ctx


def _out(text, subtype):
    win._handle_ai_output(ctx, text, subtype)


# 3.1 首条 status 显示；相同行去重
_out("⏳ Sampling", "system:status")
assert ctx.ai_output.shown and "> ⏳ Sampling" in ctx.ai_output.shown[-1][1], "status 首条应显示"
n = len(ctx.ai_output.shown)
_out("⏳ Sampling", "system:status")
assert len(ctx.ai_output.shown) == n, "相同 status 应去重"
# 3.2 不同 status 在 1.2s 节流窗口内被抑制
_out("⏳ Processing", "system:status")
assert len(ctx.ai_output.shown) == n, "节流窗口内不同 status 应抑制"
# 3.3 超过节流窗口后展示
ctx.last_system_ts["status"] = time.monotonic() - 5
_out("⏳ Processing", "system:status")
assert len(ctx.ai_output.shown) == n + 1, "超窗后 status 应展示"
# 3.4 informational 不受节流影响，始终展示（仅行内容去重）
_out("ℹ️ 模型警告", "system:informational")
assert len(ctx.ai_output.shown) == n + 2, "informational 应始终展示"
_out("ℹ️ 模型警告", "system:informational")
assert len(ctx.ai_output.shown) == n + 2, "informational 相同行应去重"
# 3.5 thinking_tokens：走 update_transient（原地更新），不追加、不持久化
_out("💭 思考中 (25 tokens)", "system:thinking_tokens")
assert ctx.ai_output.transients and ctx.ai_output.transients[-1][0] == "system:thinking_tokens", \
    "thinking_tokens 应路由到 update_transient"
assert ctx.ai_output.transients[-1][1] == "💭 思考中 (25 tokens)", "瞬态内容应原样传入"
shown_after = len(ctx.ai_output.shown)
assert shown_after == n + 2, "thinking_tokens 不应走 append（不持久化、不换行堆积）"
# 3.6 同一行在节流窗口内去重（只更新一次）
_out("💭 思考中 (26 tokens)", "system:thinking_tokens")
assert len(ctx.ai_output.transients) == 1, "节流窗口内不同 thinking_tokens 应抑制"
# 3.7 超窗后继续原地更新（仍只走 transient，不 append）
ctx.last_system_ts["thinking_tokens"] = time.monotonic() - 5
_out("💭 思考中 (26 tokens)", "system:thinking_tokens")
assert len(ctx.ai_output.transients) == 2, "超窗后 thinking_tokens 应更新"
assert len(ctx.ai_output.shown) == n + 2, "超窗后仍不 append"
print("[OK] _handle_ai_output 系统行渲染 + 高频节流 + 低频始终展示 + thinking_tokens 原地更新")

print("\n=== ALL VERIFICATIONS PASSED ===")
