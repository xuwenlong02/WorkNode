"""验证：session_id 捕获 — SystemMessage subtype="init" + data.session_id → on_session_id。

不连接真实 SDK：mock core.ai_module.claude.client.ClaudeSDKClient 为假客户端，
只验证 _run_query 的分支逻辑。
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.claude.client as client_mod
import tempfile
from claude_agent_sdk import ClaudeAgentOptions


class SystemMessage:
    def __init__(self, subtype, data):
        self.subtype = subtype
        self.data = data


class ResultMessage:
    def __init__(self, result, is_error=False, subtype="success"):
        self.result = result
        self.is_error = is_error
        self.subtype = subtype
        self.usage = {}


class FakeSDKClient:
    """假 SDK 客户端：receive_response 按需 yield 消息序列"""

    def __init__(self, options):
        self.options = options
        self.messages = []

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


async def run_once(messages):
    captured = []
    errors = []
    outputs = []
    client_mod.ClaudeSDKClient = FakeSDKClient

    async def _make():
        FakeSDKClient.messages = messages
        return FakeSDKClient

    # 直接替换 __enter__ 用注入的实例：用 factory 形式
    orig = client_mod.ClaudeSDKClient

    class _FakeFactory(FakeSDKClient):
        _instances = messages

        def __init__(self, options):
            super().__init__(options)
            self.messages = list(_FakeFactory._instances)

    client_mod.ClaudeSDKClient = _FakeFactory
    try:
        client = client_mod.ClaudeAIClient()  # 多项目并行后不再有模块级 _client
        with tempfile.TemporaryDirectory() as directory:
            await client._run_query(
                "hello", ClaudeAgentOptions(cwd=directory),
                emit_output=lambda t, s="": outputs.append((s, t)),
                emit_error=lambda t: errors.append(t),
                on_session_id=lambda sid: captured.append(sid),
            )
    finally:
        client_mod.ClaudeSDKClient = orig
    return captured, errors, outputs


async def main():
    # 1. init 携带 session_id → 捕获
    captured, errors, _ = await run_once(
        [SystemMessage("init", {"session_id": "abc-123", "cwd": "E:/proj"})]
    )
    assert captured == ["abc-123"], f"应捕获 session_id，实际 {captured}"
    assert errors and errors[-1] == "", "正常结束应触发 finished（emit_error('')）"
    print("[OK] SystemMessage init + session_id → on_session_id 捕获")

    # 2. init 无 session_id → 不捕获
    captured, _, _ = await run_once([SystemMessage("init", {"cwd": "E:/proj"})])
    assert captured == [], f"无 session_id 不应捕获，实际 {captured}"
    print("[OK] init 无 session_id 不捕获")

    # 3. 非 init subtype → 不捕获
    captured, _, _ = await run_once([SystemMessage("status", {"status": "Sampling"})])
    assert captured == [], f"非 init 不应捕获，实际 {captured}"
    print("[OK] 非 init subtype 不捕获")

    # 4. 混合：多个消息（真实流中 init 在前）
    captured, _, _ = await run_once(
        [
            SystemMessage("status", {"status": "Processing"}),
            SystemMessage("init", {"session_id": "real-id-1"}),
            ResultMessage("完成", subtype="success"),
        ]
    )
    assert captured == ["real-id-1"], f"应捕获流中的 init session_id，实际 {captured}"
    print("[OK] 混合消息流中捕获 init session_id")


asyncio.run(main())
print("\n=== ALL VERIFICATIONS PASSED ===")
