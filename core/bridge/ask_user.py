"""Host question delivery, per-run routing and asynchronous answers."""
from __future__ import annotations
import asyncio
import uuid
import logging
from typing import Callable, Optional

logger = logging.getLogger(__name__)
AskUserCallback = Callable[[str, dict], None]
ASK_USER_TIMEOUT_SEC = 3600


class AskUserBridge:
    """桥接 SDK 工具处理器（asyncio 线程）与 UI（Qt 主线程）。

    - ``ask`` 在工具 handler 中调用：展示问题并 await 用户回答（阻塞式），
      或只登记不等待（非阻塞式，见 ``blocking`` 参数）。
    - ``resolve`` 在 UI 线程中调用：提交用户答案，唤醒对应的 Future。
    - ``cancel_all`` 在停止/中断时调用：取消所有挂起的问题。
    """

    def __init__(self) -> None:
        self._on_ask: Optional[AskUserCallback] = None
        self._pending: dict[str, asyncio.Future] = {}
        self._on_stop: Optional[Callable[[], None]] = None

    def configure(self, on_ask: Optional[AskUserCallback], on_stop=None) -> None:
        """每次运行前由 client 调用，绑定本轮的问题推送回调。"""
        self._on_ask = on_ask
        self._on_stop = on_stop

    @property
    def waiting(self) -> bool:
        """有阻塞式请求正在等用户回答（非阻塞卡片不占用 ``_pending``，不算）。"""
        return bool(self._pending)

    def _push(self, question_id: str, payload: dict) -> bool:
        """把问题推给 UI（回调异常不应阻塞 AI）。"""
        if self._on_ask is None:
            return False
        try:
            self._on_ask(question_id, payload)
            return True
        except Exception as e:  # UI 回调异常不应阻塞 AI
            logger.warning("AskUser on_ask 回调异常: %s", e)
            return False

    async def ask(self, payload: dict, blocking: bool = True) -> dict:
        """在工具 handler 中调用：展示问题。

        ``blocking=True``（默认）**等待用户作答**，返回答案字典——行为与
        引入两种模式之前逐字节一致。

        ``blocking=False`` **立刻返回**，不建 Future、不进 ``_pending``：
        问题已推给 UI 登记到「待确认卡片」窗口，用户什么时候处理什么时候再处理，
        本次 run 不挂起（自动化测试等「先留证据、回头再确认」的场景）。
        """
        question_id = payload.get("_question_id") or str(uuid.uuid4())

        if not blocking:
            logger.info("AskUserQuestion 非阻塞登记: id=%s", question_id)
            if not self._push(question_id, payload):
                return {"answered": False, "pending": False, "reason": "卡片推送失败，未登记"}
            # 立刻返回：不等待、不占用 _pending（故 resolve_any 对非阻塞 id
            # 自然返回 False，UI 侧据此走「落盘等下次注入」分支）
            return {
                "answered": False,
                "pending": True,
                "reason": (
                    "已登记到「待确认卡片」窗口，用户会在方便时处理。"
                    "你不要等待，也不要重复提问，继续执行后续工作。"
                ),
            }

        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        self._pending[question_id] = future

        logger.info("AskUserQuestion 触发: id=%s", question_id)
        self._push(question_id, payload)

        try:
            answer = await asyncio.wait_for(future, timeout=ASK_USER_TIMEOUT_SEC)
            return answer
        except asyncio.TimeoutError:
            logger.warning("AskUserQuestion 超时未回答: id=%s", question_id)
            return {"answered": False, "reason": "用户未在超时时间内回答"}
        except asyncio.CancelledError:
            logger.info("AskUserQuestion 被取消: id=%s", question_id)
            raise
        finally:
            self._pending.pop(question_id, None)

    def resolve(self, question_id: str, answer: dict) -> bool:
        """从 UI 线程调用：提交用户答案。返回是否成功唤醒。"""
        future = self._pending.get(question_id)
        if future is None or future.done():
            return False
        from .stop_intent import is_stop_answer
        if is_stop_answer(answer) and self._on_stop is not None:
            self._on_stop()  # Set cancellation before returning the answer to the agent.
        loop = future.get_loop()
        loop.call_soon_threadsafe(_set_future_result, future, answer)
        return True

    def cancel_all(self) -> None:
        """取消所有挂起的问题（用于停止/中断 AI 运行）。

        跨线程安全：future 属于 SDK 的 asyncio 循环，本方法从 UI 线程调用；
        直接 future.cancel() 不会唤醒阻塞中的循环（取消事件永远不被处理，
        handler 挂到 3600s 超时），必须经 call_soon_threadsafe 投递。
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


def _set_future_result(future: asyncio.Future, answer: dict) -> None:
    """在事件循环线程中安全地设置 Future 结果。"""
    if not future.done():
        future.set_result(answer)


def _cancel_future(future: asyncio.Future) -> None:
    """在事件循环线程中安全地取消 Future。"""
    if not future.done():
        future.cancel()


# 全局单例：SDK 工具 handler 与 UI 共享同一个桥接器（legacy 兼容口，
# 多项目并行的新链路走 per-run bridge + 注册表，见 resolve_any）
_bridge = AskUserBridge()


def get_bridge() -> AskUserBridge:
    """获取全局 AskUserBridge 单例（legacy 兼容口）。"""
    return _bridge


# ── 多实例桥注册表：多项目并行时每 run 一个 bridge，UI 按 question_id 路由 ──
# question_id 是 uuid4 全局唯一，resolve_any 遍历活跃桥找到持有该 id 的那个。
_active_bridges: list[AskUserBridge] = []


def register_bridge(bridge: AskUserBridge) -> None:
    """client 每 run 开始时登记自己的 bridge（幂等）。"""
    if bridge is not None and bridge not in _active_bridges:
        _active_bridges.append(bridge)


def unregister_bridge(bridge: AskUserBridge) -> None:
    """run 结束/异常时摘除（_run_async 的 finally 统一调用，防注册表漂移）。"""
    if bridge in _active_bridges:
        _active_bridges.remove(bridge)


def resolve_any(question_id: str, answer: dict) -> bool:
    """按 question_id 在所有活跃桥中提交答案，返回是否成功唤醒。

    UI 侧统一入口：无需知道答案属于哪个 run/项目。
    """
    for bridge in list(_active_bridges):
        if bridge.resolve(question_id, answer):
            return True
    # 兜底：老链路（未走 per-run bridge）仍打 legacy 单例
    return _bridge.resolve(question_id, answer)


