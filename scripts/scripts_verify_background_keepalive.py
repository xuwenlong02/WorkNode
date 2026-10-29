"""验证：AI「在后台运行、完成后给结论」时，_run_query 不关停 Claude 会话。

根因：client.py 原用 ClaudeSDKClient.receive_response()，它在首个 ResultMessage
返回即终止；随即退出 async with 断开关闭 CLI 进程 → AI 把工具挂到后台
（ResultMessage.deferred_tool_use 非空）或后台 subagent（task_* 消息）时，
后续完成通知与最终结论全部丢失。修复后改为 receive_messages() 持续读取：

  - 普通响应：ResultMessage 且无后台任务（无 deferred_tool_use 且 active_tasks==0）
    → 结束（与原行为一致）。
  - 后台任务：首个 ResultMessage 带 deferred_tool_use（或 active_tasks>0）时继续
    读取，直到收到无 deferred 且无在跑 task 的 ResultMessage；期间 task_*/结论
    继续流入 UI。静默超时兜底防挂死。

本脚本纯 mock，不连真实 SDK、不用 WebEngine。
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.claude.client as client_mod
from claude_agent_sdk import AssistantMessage, TextBlock, ClaudeAgentOptions


# ---- 伪造消息（类名须与 SDK 一致，走 client.py 的类型名分发） ----
class SystemMessage:
    def __init__(self, subtype, data):
        self.subtype = subtype
        self.data = data


class TaskStartedMessage:
    def __init__(self, subtype, data, description=""):
        self.subtype = subtype
        self.data = data
        self.description = description


class TaskNotificationMessage:
    def __init__(self, subtype, data, status="", description=""):
        self.subtype = subtype
        self.data = data
        self.status = status
        self.description = description


class ResultMessage:
    """带 deferred_tool_use / result / is_error 关键字段的 ResultMessage。"""

    def __init__(self, result="", is_error=False, subtype="success",
                 deferred_tool_use=None):
        self.result = result
        self.is_error = is_error
        self.subtype = subtype
        self.usage = {}
        self.deferred_tool_use = deferred_tool_use


class _DeferredStub:
    """deferred_tool_use 的非 None 占位（只有 getattr(...) is not None 有意义）"""
    id = "task-1"
    name = "Bash"
    input = {}


class FakeSDKClient:
    """假 SDK 客户端：receive_messages 按序 yield 消息，走 client.py 新读取路径。"""

    def __init__(self, options):
        self.options = options
        self.messages = list(FakeSDKClient._messages)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def query(self, prompt):
        pass

    async def interrupt(self):
        pass

    async def receive_messages(self):
        for m in self.messages:
            yield m


async def run_once(messages):
    outputs, errors = [], []
    orig = client_mod.ClaudeSDKClient

    class _Factory(FakeSDKClient):
        _messages = messages

        def __init__(self, options):
            self.options = options
            self.messages = list(self._messages)

    client_mod.ClaudeSDKClient = _Factory
    try:
        client = client_mod.ClaudeAIClient()
        await client._run_query.__wrapped__(
            client, "hello", ClaudeAgentOptions(setting_sources=[]),
            emit_output=lambda t, s="": outputs.append((s, t)),
            emit_error=lambda t: errors.append(t),
        )
    finally:
        client_mod.ClaudeSDKClient = orig
    # _run_query 成功结束时 emit_error("") 恰好 1 次（finished 哨兵）；error 串非空
    return outputs, errors


async def main():
    # ── 1. 后台任务：首个 ResultMessage 挂起(deferred)，后续消息必须继续处理 ──
    msgs = [
        SystemMessage("init", {"session_id": "s-1"}),
        AssistantMessage(content=[TextBlock("在后台运行，完成后给结论")], model="test"),
        # turn-1 结束：把 Bash 挂到后台
        ResultMessage(result="", deferred_tool_use=_DeferredStub()),
        # 后台任务推进/完成（都晚于首个 ResultMessage）
        TaskStartedMessage("task_started", {"description": "后台跑测试"}, "后台跑测试"),
        TaskNotificationMessage("task_notification", {"description": "完成"},
                                status="completed", description="完成"),
        AssistantMessage(content=[TextBlock("结论：4 个任务全部完成")], model="test"),
        # turn-2 结束：无 deferred、无在跑 task → 正常结束
        ResultMessage(result="", deferred_tool_use=None),
    ]
    outputs, errors = await run_once(msgs)

    texts = [t for _, t in outputs]
    # 1.1 init 仍显示
    assert any("📡 会话已建立: s-1" in t for t in texts), f"init 应显示，实际 {texts}"
    # 1.2 首个 ResultMessage 之后的后台任务消息仍被处理（旧 receive_response 会在此丢失）
    assert any("后台跑测试" in t for t in texts), \
        f"deferred ResultMessage 后的 task_* 不应丢失，实际 {texts}"
    # 1.3 后台任务完成后的最终结论仍被处理
    assert any("结论：4 个任务全部完成" in t for t in texts), \
        f"后台任务完成后的结论不应丢失，实际 {texts}"
    # 1.4 finished 只触发一次（在最后的干净 ResultMessage）——即没有提前在 RM1 处收尾
    assert errors == [""], f"应正常 finish 恰好一次，实际 errors={errors}"
    print("[OK] 后台任务：deferred ResultMessage 后的 task_*/结论继续流入，finish 一次")


    # ── 2. 普通响应：干净 ResultMessage 无后台任务 → 正常结束（不退化） ──
    msgs2 = [
        SystemMessage("init", {"session_id": "s-2"}),
        ResultMessage(result="普通完成", deferred_tool_use=None),
    ]
    outputs2, errors2 = await run_once(msgs2)
    texts2 = [t for _, t in outputs2]
    assert any("普通完成" in t for t in texts2), f"普通响应结果应显示，实际 {texts2}"
    assert errors2 == [""], f"普通响应 finish 一次，实际 errors={errors2}"
    print("[OK] 普通响应：干净 ResultMessage 正常结束")


    # ── 3. 后台任务靠 task_started（无 deferred）也保持存活 ──
    msgs3 = [
        SystemMessage("init", {"session_id": "s-3"}),
        AssistantMessage(content=[TextBlock("创建 4 个任务并并行")], model="test"),
        TaskStartedMessage("task_started", {"description": "子任务A"}, "子任务A"),
        # 首个 RM 无 deferred，但 active_tasks>0（子代理在 turn 内已启动）→ 不应提前结束
        ResultMessage(result="已创建任务", deferred_tool_use=None),
        TaskNotificationMessage("task_notification", {"description": "A完成"},
                                status="completed", description="A完成"),
        AssistantMessage(content=[TextBlock("全部完成")], model="test"),
        ResultMessage(result="", deferred_tool_use=None),
    ]
    outputs3, errors3 = await run_once(msgs3)
    texts3 = [t for _, t in outputs3]
    # 首个 RM 无 deferred 但有 task_started 后续到达 → active_tasks>0，不提前结束
    assert any("子任务A" in t for t in texts3), f"task_started 后的子任务应显示，实际 {texts3}"
    assert any("全部完成" in t for t in texts3), f"task 完成后结论应显示，实际 {texts3}"
    assert errors3 == [""], f"场景3 finish 一次，实际 errors={errors3}"
    print("[OK] 后台任务（无 deferred，靠 task_started）也保持存活")
    print("\n=== ALL VERIFICATIONS PASSED ===")


if __name__ == "__main__":
    asyncio.run(main())
