# -*- coding: utf-8 -*-
r"""CLI stderr 捕获验证：core/ai_module/claude/client.py。

SDK 只在宿主注册 options.stderr 回调时才管道 CLI 子进程 stderr，且
ProcessError 退出码非 0 时 .stderr 只带占位符 "Check stderr output for
details"——不挂回调，CLI 真实报错（会话占用/网关 4xx/认证失败…）永远到
不了宿主，_is_session_conflict 等模式判错全部失明（真机事故：E:\ohos_ijkplayer
同一会话 glm 与 opus 两次 run 均只见 "Command failed with exit code 1"）。

本验证（纯逻辑，零 Qt、零真 SDK 调用；_run_query 打桩）：

  1. 回调缓冲语义：CRLF 剥除 / 空行跳过 / 单行截断 500 / maxlen 80 / tail 拼接
  2. options 挂接（源码断言）：_run_query 单点挂回调（先于 ClaudeSDKClient）；
     降级重建走同一 _run_query；_run_with_sdk 入口清缓冲；降级重试前清缓冲
  3. _error_display：SDK 占位符剔除 / 真实 stderr 属性保留 / 尾部带行数头
  4. _handle_run_error 非 resume 分支：用户可见错误文本含真实 stderr
  5. 会话占用自愈复明：占位符 ProcessError + 尾部 "already in use" → 命中
     降级分支（recorder 收到重建 options，且调用时缓冲已清）
"""
import asyncio
import os
import sys

PASS = []
FAIL = []


def check(name, cond, detail=""):
    tag = "PASS" if cond else "FAIL"
    (PASS if cond else FAIL).append(name)
    print(f"[{tag}] {name}" + (f" — {detail}" if detail and not cond else ""))


class _FakeProcessError(Exception):
    """复刻 claude_agent_sdk.ProcessError 的形态（message 已并入 Error output）。"""

    def __init__(self, message, exit_code=1, stderr=""):
        super().__init__(message + (f"\nError output: {stderr}" if stderr else ""))
        self.exit_code = exit_code
        self.stderr = stderr


class _Recorder:
    """双参输出/单参错误通道的记录器（list.append 只收单参）。"""

    def __init__(self):
        self.items = []

    def __call__(self, *args):
        self.items.append(tuple(args))
        return None

    def texts(self):
        return [t[0] if t else "" for t in self.items]


def main() -> int:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:  # Windows 控制台默认 GBK，Git Bash 按 UTF-8 读
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    from core.ai_module.claude.client import (
        ClaudeAIClient,
        _CLI_STDERR_MAX_LINES,
        _CLI_STDERR_LINE_MAX,
        _CLI_STDERR_PLACEHOLDER,
    )
    from core.ai_module.config import ClaudeConfig

    # ── 1. 回调缓冲语义 ─────────────────────────────────────────────
    client = ClaudeAIClient()
    client._on_cli_stderr("Session ID abc is already in use\r\n")
    client._on_cli_stderr("\n")
    client._on_cli_stderr("   \r\n")
    client._on_cli_stderr("x" * (_CLI_STDERR_LINE_MAX + 50))
    lines = list(client._cli_stderr_lines)
    check("1a CRLF 剥除 + 空白行跳过",
          lines[0] == "Session ID abc is already in use" and len(lines) == 2,
          f"lines={lines!r}")
    check("1b 单行截断到上限", len(lines[1]) == _CLI_STDERR_LINE_MAX)
    for i in range(_CLI_STDERR_MAX_LINES + 30):
        client._on_cli_stderr(f"L{i}")
    check("1c 环形缓冲 maxlen 封顶",
          len(client._cli_stderr_lines) == _CLI_STDERR_MAX_LINES
          and client._cli_stderr_lines[-1] == f"L{_CLI_STDERR_MAX_LINES + 29}")
    check("1d tail 按行拼接", client._cli_stderr_tail().splitlines()[-1]
          == f"L{_CLI_STDERR_MAX_LINES + 29}")
    client._cli_stderr_lines.clear()
    check("1e 清空后 tail 为空串", client._cli_stderr_tail() == "")

    # ── 2. options 挂接（源码断言）─────────────────────────────────
    src_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "core", "ai_module", "claude", "client.py")
    with open(src_path, "r", encoding="utf-8") as fh:
        src = fh.read()
    q_start = src.index("async def _run_query")
    sdk_open = src.index("async with ClaudeSDKClient")
    attach = "options.stderr = self._on_cli_stderr"
    check("2a _run_query 挂回调（先于 ClaudeSDKClient，单点覆盖主/降级/spec 路径）",
          q_start < src.index(attach) < sdk_open)
    run_with_sdk = src.index("async def _run_with_sdk")
    handle_err = src.index("async def _handle_run_error")
    check("2b _run_with_sdk 入口清缓冲",
          src.index("self._cli_stderr_lines.clear()", run_with_sdk) < handle_err)
    degrade = src.index("降级重试从头收集 stderr", handle_err)
    retry_call = src.index("await self._run_query(", degrade)
    check("2c 降级重试前清缓冲（e2 报告只含重试自身的 stderr）",
          src.index("self._cli_stderr_lines.clear()", handle_err) < retry_call)
    check("2d 判错文本并入小写尾部（is_buffer_overflow 等不做大小写归一）",
          'error_full + "\\n" + cli_tail.lower()' in src)
    check("2e _error_display 剔除 SDK 占位符", "_CLI_STDERR_PLACEHOLDER not in" in src)

    # ── 3. _error_display ──────────────────────────────────────────
    client2 = ClaudeAIClient()
    err = _FakeProcessError(
        "Command failed with exit code 1 (exit code: 1)",
        stderr=_CLI_STDERR_PLACEHOLDER)
    disp = client2._error_display(err)
    check("3a 无捕获时展示不额外起段",
          disp == "Command failed with exit code 1 (exit code: 1)"
                  "\nError output: " + _CLI_STDERR_PLACEHOLDER)
    client2._on_cli_stderr("Error: gateway 502 bad gateway")
    disp = client2._error_display(err)
    check("3b 尾部带行数头并入展示",
          "CLI stderr（最近 1 行）:" in disp
          and "gateway 502 bad gateway" in disp)
    err_real = _FakeProcessError("boom", stderr="real stderr from attr")
    disp = client2._error_display(err_real)
    check("3c 真实 stderr 属性保留（非占位符不剔除）",
          "real stderr from attr" in disp)

    # ── 4. _handle_run_error 非 resume 分支：用户可见错误含真实 stderr ──
    async def run_plain_error():
        c = ClaudeAIClient()
        c._on_cli_stderr("API Error (Request timed out)")
        cfg = ClaudeConfig(cwd=os.getcwd(), resume=False)
        errors, outputs = [], _Recorder()
        await c._handle_run_error(
            _FakeProcessError("Command failed with exit code 1 (exit code: 1)",
                              stderr=_CLI_STDERR_PLACEHOLDER),
            "prompt", cfg, True,
            outputs, errors.append)
        return errors, outputs

    errors, _outputs = asyncio.run(run_plain_error())
    check("4a 非 resume 错误文本含捕获的 CLI stderr",
          len(errors) == 1 and "API Error (Request timed out)" in errors[0]
          and "CLI stderr（最近 1 行）:" in errors[0], f"errors={errors!r}")

    # ── 5. 会话占用自愈复明（占位符 + 尾部 already in use → 降级）──
    async def run_session_conflict():
        from core.bridge.permission import PermissionBridge
        c = ClaudeAIClient()
        c._on_cli_stderr("Error: Session ID sess-1 is already in use")
        cfg = ClaudeConfig(cwd=os.getcwd(), resume=True, session_id="sess-1",
                           enable_session_store=False)
        errors, outputs = [], _Recorder()
        calls = []

        async def fake_run_query(user_prompt, options, emit_output, emit_error,
                                 emit_usage=None, on_session_id=None,
                                 max_retries=3):
            calls.append(dict(options=options, tail_at_call=c._cli_stderr_tail()))
            emit_output("[fake] new session started", "")

        c._run_query = fake_run_query  # 实例属性遮蔽，绝不真跑 SDK
        await c._handle_run_error(
            _FakeProcessError("Command failed with exit code 1 (exit code: 1)",
                              stderr=_CLI_STDERR_PLACEHOLDER),
            "prompt", cfg, True,
            outputs, errors.append, perm_bridge=PermissionBridge())
        return calls, errors, outputs

    calls, errors, outputs = asyncio.run(run_session_conflict())
    check("5a 占位符 stderr + 捕获尾部命中会话占用 → 走降级分支",
          len(calls) == 1, f"calls={len(calls)} errors={errors!r} outputs={outputs.texts()!r}")
    check("5b 降级重跑调用时缓冲已清（e2 语义隔离）",
          calls and calls[0]["tail_at_call"] == "")
    check("5c 降级分支预告横幅经 error 通道送达",
          any("创建新会话" in t for t in errors), f"errors={errors!r}")

    total, ok = len(PASS) + len(FAIL), len(PASS)
    print(f"\n===== CLI stderr 捕获验证: {ok}/{total} 通过 =====")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
