"""验证：can_use_tool 权限桥（白名单外工具调用 → UI 批准 → 真正执行）。

背景：headless SDK 未注册 can_use_tool 时，权限评估为 "ask" 的调用
（acceptEdits + 白名单外的 hdc 等命令）被自动拒绝 —— 用户「同意」无效。

覆盖（无 Qt / 无子进程）：
1. PermissionBridge.ask/resolve 往返（allow / deny / always）
2. allow_all 短路（本次运行内不再弹窗）
3. cancel_all → 拒绝（停止 AI 时不卡死）
4. register_permission_callback：有回调才挂 can_use_tool
5. client.py 接线：hook 重建/降级重建保留 can_use_tool、stop 取消挂起请求
6. ClaudeConfig 默认不开启（旧行为不受影响）
"""
import asyncio
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_agent_sdk import ClaudeAgentOptions, PermissionResultAllow, PermissionResultDeny

from core.ai_module.config import ClaudeConfig
from core.ai_module.permission_tool import (
    PermissionBridge,
    format_tool_input,
    get_bridge,
    register_permission_callback,
)


async def _roundtrip(decision: dict, pre_callback=None):
    """ask() 挂起 → resolve(decision) → 返回 PermissionResult。"""
    bridge = PermissionBridge()
    pushed = []

    def on_request(req_id, payload):
        pushed.append((req_id, payload))

    bridge.configure(on_request)
    if pre_callback:
        pre_callback(bridge)

    async def resolver():
        await asyncio.sleep(0.02)  # 等 ask 完成注册 future
        for req_id, payload in pushed:
            bridge.resolve(req_id, decision)

    task = asyncio.create_task(
        bridge.ask("Bash", {"command": "hdc shell bm dump -n com.x"}, None)
    )
    await asyncio.gather(task, resolver())
    return task.result(), pushed


# ── 1. 往返：允许 / 拒绝 ──
result, pushed = asyncio.run(_roundtrip({"allow": True}))
assert isinstance(result, PermissionResultAllow), result
assert pushed and pushed[0][1]["tool_name"] == "Bash", pushed
assert pushed[0][1]["title"], "payload 应带 title（无 context 时回退默认）"

result, _ = asyncio.run(_roundtrip({"allow": False}))
assert isinstance(result, PermissionResultDeny), result
assert "拒绝" in result.message, result.message

result, _ = asyncio.run(_roundtrip({"allow": False, "message": "用户拒绝"}))
assert isinstance(result, PermissionResultDeny) and result.message == "用户拒绝"
print("[OK] ask/resolve 往返（允许/拒绝/自定义拒绝消息）")

# ── 2. allow_all 短路 + always 自动开启 ──
result, pushed = asyncio.run(_roundtrip(
    {"allow": True, "always": True},
))
assert isinstance(result, PermissionResultAllow), result
# always=True 已记录：同桥后续请求不再推送到 UI，直接放行
bridge = PermissionBridge()
bridge.configure(lambda *a: (_ for _ in ()).throw(AssertionError("不应再推送 UI")))
bridge.set_allow_all()
result = asyncio.run(bridge.ask("Bash", {"command": "hdc list targets"}, None))
assert isinstance(result, PermissionResultAllow), result
print("[OK] always/allow_all：本次运行内全部放行，不再弹窗")


# ── 3. cancel_all → 拒绝 ──
async def _cancel_case():
    bridge = PermissionBridge()
    bridge.configure(lambda *a: None)
    task = asyncio.create_task(bridge.ask("Bash", {"command": "hdc shell ls"}, None))
    await asyncio.sleep(0.02)
    bridge.cancel_all()
    return await task

result = asyncio.run(_cancel_case())
assert isinstance(result, PermissionResultDeny), result
print("[OK] cancel_all → 按拒绝返回（停止 AI 不卡死）")

# ── 4. register_permission_callback ──
opts = ClaudeAgentOptions()
register_permission_callback(opts, ClaudeConfig())
assert opts.can_use_tool is None, "无回调不应挂 can_use_tool"

calls = []
opts2 = ClaudeAgentOptions()
register_permission_callback(opts2, ClaudeConfig(on_permission_request=lambda rid, p: calls.append(rid)))
assert opts2.can_use_tool is not None, "有回调应挂 can_use_tool"
# 绑定方法每次访问生成新对象，用 __func__/__self__ 比较同一性
assert opts2.can_use_tool.__func__ is PermissionBridge.ask, "应挂 PermissionBridge.ask"
assert opts2.can_use_tool.__self__ is get_bridge(), "应挂全局桥单例"
assert calls == [], "configure 不应立即推送"
print("[OK] register_permission_callback 按需注册")

# ── 5. client.py 接线（源码级断言：重建/降级路径不丢 can_use_tool、stop 取消）──
# 多项目并行后 stop() 只取消自身桥（不再走全局 get_bridge().cancel_all，
# 否则 A 项目停止会误杀 B 项目挂起的权限请求），桥的创建/摘除见
# scripts_verify_multi_client.py
src = open(
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core", "ai_module", "claude", "client.py"),
    encoding="utf-8",
).read()
# Task hook 已改为原位追加（options.hooks = hooks），不再重建/复制属性——
# can_use_tool 挂上的 options 对象贯穿整轮 run，无复制清单也不会丢
assert "options.hooks = hooks" in src, (
    "Task hook 应原位追加 hooks（options 对象不换，can_use_tool 不丢）"
)
assert src.count("register_permission_callback") >= 2, (
    "主路径 + 降级重建后都应调用 register_permission_callback"
)
assert "register_permission_callback(options, config, bridge=perm_bridge)" in src, (
    "主路径与降级路径都应传入本 run 的 perm_bridge"
)
assert "self._perm_bridge.cancel_all()" in src, (
    "stop() 应取消自身挂起的权限请求"
)
assert "get_bridge().cancel_all()" not in src, (
    "stop() 不应再走全局单例 cancel（多实例误杀）"
)
print("[OK] client.py 接线（主路径/降级保留 perm_bridge + stop 隔离取消）")

# ── 6. ClaudeConfig 默认关闭 + 弹窗格式化 ──
cfg = ClaudeConfig()
assert getattr(cfg, "on_permission_request", "missing-default") is None, "默认应为 None（不开启）"
fmt = format_tool_input({"command": "x" * 2000}, max_chars=100)
assert len(fmt) < 200 and "已截断" in fmt, fmt
print("[OK] ClaudeConfig 默认不开启 + format_tool_input 截断")

print("\n=== ALL VERIFICATIONS PASSED ===")
