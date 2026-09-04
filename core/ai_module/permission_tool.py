"""can_use_tool 权限桥：CLI 权限请求 → AI 输出内联卡片 → 用户批准/拒绝 → 回传 CLI。

背景（勿回退）：headless SDK（stream-json）里权限评估为 "ask" 的工具调用
（acceptEdits 模式 + 白名单只有 Bash(git/npm/pip/python) 前缀，hdc 等命令
不命中任何规则）会以 control request 询问宿主；未注册 can_use_tool 时
SDK 直接抛 "canUseTool callback is not provided" → CLI 视为拒绝 →
AI 表现为「requires approval / 无法执行」，用户在聊天里同意也没用
（聊天内容不进入 CLI 权限系统）。

实现与 ask_user_tool 同构：handler 在 SDK 的 asyncio 事件循环中 await 一个
Future，UI（Qt 主线程）在 MarkdownPreview 里渲染权限卡片（append_permission，
用户点击后经 QWebChannel 回传）拿用户决定后用 call_soon_threadsafe 唤醒它，
把 PermissionResult 返回给 CLI。模块自包含、无 Qt 依赖。
"""

from __future__ import annotations

import asyncio
import json
import uuid
import warnings
from typing import Any, Callable, Optional

from claude_agent_sdk import (
    ClaudeAgentOptions,
    PermissionResult,
    PermissionResultAllow,
    PermissionResultDeny,
    ToolPermissionContext,
)

from .logger import logger

# 类型别名：(request_id, payload_dict) -> None，把权限请求推送到 UI
PermissionRequestCallback = Callable[[str, dict], None]

# 单个权限请求最长等待时间（秒）；超时按拒绝返回，避免会话永久挂起
PERMISSION_TIMEOUT_SEC = 3600

# 设计上 Read/Write/Edit 等整工具白名单在 can_use_tool 之前自动放行，
# SDK 对此发出的 CanUseToolShadowedWarning 只是提示，抑制掉避免刷屏
warnings.filterwarnings(
    "ignore", message=r"can_use_tool will not be invoked.*"
)


class PermissionBridge:
    """桥接 SDK can_use_tool（asyncio 线程）与 UI（Qt 主线程）。

    - ``ask`` 在 can_use_tool 回调中调用：展示请求并 await 用户决定。
    - ``resolve`` 在 UI 线程中调用：提交决定，唤醒对应的 Future。
    - ``set_allow_all`` / ``cancel_all``：本次运行内全部放行 / 取消挂起请求。
    """

    def __init__(self) -> None:
        self._on_request: Optional[PermissionRequestCallback] = None
        self._pending: dict[str, asyncio.Future] = {}
        # 本次运行内用户勾选「全部允许」后，后续请求不再弹窗直接放行
        self._allow_all = False

    def configure(self, on_request: Optional[PermissionRequestCallback]) -> None:
        """每次运行前由 client 调用，绑定本轮的请求推送回调并重置状态。"""
        self._on_request = on_request
        self._allow_all = False

    @property
    def allow_all(self) -> bool:
        return self._allow_all

    def set_allow_all(self) -> None:
        """本次运行内全部放行（用户勾选「不再询问」）。"""
        self._allow_all = True

    async def ask(self, tool_name: str, tool_input: dict, context: ToolPermissionContext) -> PermissionResult:
        """在 can_use_tool 回调中调用：展示请求并等待用户决定。"""
        if self._allow_all:
            logger.info("权限请求自动放行(本次运行全部允许): %s", tool_name)
            return PermissionResultAllow()

        request_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[request_id] = future

        payload = {
            "tool_name": tool_name,
            "input": tool_input,
            "title": getattr(context, "title", None) or f"AI 想使用 {tool_name}",
            "display_name": getattr(context, "display_name", None) or tool_name,
            "description": getattr(context, "description", None) or "",
            "blocked_path": getattr(context, "blocked_path", None) or "",
            "decision_reason": getattr(context, "decision_reason", None) or "",
        }
        logger.info("权限请求触发: id=%s tool=%s", request_id, tool_name)
        if self._on_request is not None:
            try:
                self._on_request(request_id, payload)
            except Exception as e:  # UI 回调异常不应卡死 AI
                logger.warning("权限请求 on_request 回调异常: %s", e)

        try:
            decision = await asyncio.wait_for(future, timeout=PERMISSION_TIMEOUT_SEC)
        except asyncio.TimeoutError:
            logger.warning("权限请求超时未响应，按拒绝: id=%s tool=%s", request_id, tool_name)
            return PermissionResultDeny(message="用户未在超时时间内响应权限请求")
        except asyncio.CancelledError:
            logger.info("权限请求被取消: id=%s tool=%s", request_id, tool_name)
            return PermissionResultDeny(message="AI 运行已停止，权限请求取消")
        finally:
            self._pending.pop(request_id, None)

        if isinstance(decision, dict) and decision.get("allow"):
            return PermissionResultAllow()
        message = (decision or {}).get("message") if isinstance(decision, dict) else None
        return PermissionResultDeny(message=message or "用户拒绝了本次工具调用")

    def resolve(self, request_id: str, decision: dict) -> bool:
        """从 UI 线程调用：提交用户决定。返回是否成功唤醒。

        decision: {"allow": bool, "always": bool, "message": str（拒绝时可选）}
        always=True 时同时记录「本次运行内全部放行」。
        """
        if isinstance(decision, dict) and decision.get("always"):
            self._allow_all = True
        future = self._pending.get(request_id)
        if future is None or future.done():
            return False
        loop = future.get_loop()
        loop.call_soon_threadsafe(_set_future_result, future, decision)
        return True

    def cancel_all(self) -> None:
        """取消所有挂起的权限请求（用于停止/中断 AI 运行）。

        跨线程安全：future 属于 SDK 的 asyncio 循环，本方法从 UI 线程调用；
        直接 future.cancel() 不会唤醒阻塞中的循环（取消事件永远不被处理，
        can_use_tool 挂到 3600s 超时），必须经 call_soon_threadsafe 投递。
        """
        for future in list(self._pending.values()):
            if not future.done():
                loop = future.get_loop()
                if not loop.is_closed():
                    try:
                        loop.call_soon_threadsafe(_cancel_future, future)
                    except RuntimeError:
                        pass  # 竞态：循环刚好关闭，future 随循环作废
        self._pending.clear()


def _set_future_result(future: asyncio.Future, decision: dict) -> None:
    """在事件循环线程中安全地设置 Future 结果。"""
    if not future.done():
        future.set_result(decision)


def _cancel_future(future: asyncio.Future) -> None:
    """在事件循环线程中安全地取消 Future。"""
    if not future.done():
        future.cancel()


# 全局单例：SDK can_use_tool 回调与 UI 共享同一个桥接器（legacy 兼容口，
# 多项目并行的新链路走 per-run bridge + 注册表，见 resolve_any）
_bridge = PermissionBridge()


def get_bridge() -> PermissionBridge:
    """获取全局 PermissionBridge 单例（legacy 兼容口）。"""
    return _bridge


# ── 多实例桥注册表：多项目并行时每 run 一个 bridge，UI 按 request_id 路由 ──
# request_id 是 uuid4 全局唯一，resolve_any 遍历活跃桥找到持有该 id 的那个。
_active_bridges: list[PermissionBridge] = []


def register_bridge(bridge: PermissionBridge) -> None:
    """client 每 run 开始时登记自己的 bridge（幂等）。"""
    if bridge is not None and bridge not in _active_bridges:
        _active_bridges.append(bridge)


def unregister_bridge(bridge: PermissionBridge) -> None:
    """run 结束/异常时摘除（_run_async 的 finally 统一调用，防注册表漂移）。"""
    if bridge in _active_bridges:
        _active_bridges.remove(bridge)


def resolve_any(request_id: str, decision: dict) -> bool:
    """按 request_id 在所有活跃桥中提交决定，返回是否成功唤醒。

    UI 侧统一入口：无需知道决定属于哪个 run/项目。
    """
    for bridge in list(_active_bridges):
        if bridge.resolve(request_id, decision):
            return True
    # 兜底：老链路（未走 per-run bridge）仍打 legacy 单例
    return _bridge.resolve(request_id, decision)


def format_tool_input(tool_input: Any, max_chars: int = 800) -> str:
    """把工具输入格式化为可读文本（JSON 缩进，超长截断），供权限卡片展示。"""
    try:
        text = json.dumps(tool_input, ensure_ascii=False, indent=2)
    except Exception:
        text = str(tool_input)
    if len(text) > max_chars:
        text = text[:max_chars] + f"\n... (已截断，共 {len(text)} 字符)"
    return text


def register_permission_callback(
    options: ClaudeAgentOptions,
    config,
    bridge: PermissionBridge | None = None,
) -> None:
    """config.on_permission_request 存在时，把桥接器挂到 options.can_use_tool。

    由 client.py 在每次构建/重建 options 后调用（hook 重建与 resume 降级
    重建的路径都要带上，否则权限卡片在那些路径下失效）。

    Args:
        bridge: 本 run 专属桥（多项目并行，_allow_all/回调随实例隔离）；
            None 时走 legacy 全局单例（tests/旧调用方兼容）。
    """
    if not getattr(config, "on_permission_request", None):
        return
    target = bridge if bridge is not None else _bridge
    target.configure(config.on_permission_request)
    options.can_use_tool = target.ask
    logger.info("已注册 can_use_tool 权限桥%s", "（per-run）" if bridge is not None else "")
