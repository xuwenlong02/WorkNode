"""Claude AI 客户端 - 纯业务逻辑，无 Qt 依赖"""

from __future__ import annotations

import asyncio
import threading
from typing import Callable, Optional

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

from core.ai_module.config import ClaudeConfig
from core.ai_module.utils import format_api_error
from core.ai_module.logger import logger, _truncate
from core.ai_module.options_builder import (
    check_input_length,
    check_session_exists,
    build_options,
)
from core.ai_module.message_handler import (
    handle_system_message,
    handle_assistant_message,
    handle_user_message,
    handle_result_message,
)


# 类型别名
OutputCallback = Callable[[str, str], None]
ErrorCallback = Callable[[str], None]
FinishedCallback = Callable[[int], None]
SessionIdCallback = Callable[[str], None]
StatusCallback = Callable[[str], None]
UsageCallback = Callable[[dict], None]


class ClaudeAIClient:
    """Claude AI 客户端封装类。纯业务逻辑，无 Qt 依赖。"""

    def __init__(self):
        self._cancelled = False
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._client: Optional[ClaudeSDKClient] = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 公共属性
    # ------------------------------------------------------------------
    @property
    def is_cancelled(self) -> bool:
        return self._cancelled

    # ------------------------------------------------------------------
    # 内部异步方法
    # ------------------------------------------------------------------
    async def _run_query(
        self,
        user_prompt: str,
        options: ClaudeAgentOptions,
        emit_output: OutputCallback,
        emit_error: ErrorCallback,
    ) -> None:
        """执行 SDK 查询并分发消息"""
        logger.info("SDK 连接开始")
        async with ClaudeSDKClient(options=options) as client:
            with self._lock:
                self._client = client
                self._loop = asyncio.get_running_loop()

            logger.info("发送 query: %s", _truncate(user_prompt, 300))
            await client.query(user_prompt)

            async for message in client.receive_response():
                msg_type = type(message).__name__
                if self._cancelled:
                    logger.warning("收到取消信号，中断; 当前消息类型=%s", msg_type)
                    await client.interrupt()
                    from claude_agent_sdk import ResultMessage
                    if isinstance(message, ResultMessage):
                        result = getattr(message, "result", "")
                        is_err = getattr(message, "is_error", False)
                        subtype = getattr(message, "subtype", "")
                        if result:
                            if is_err:
                                emit_error(result)
                            else:
                                emit_output(result, subtype)
                        emit_error("")  # 占位，触发 finished
                    return

                from claude_agent_sdk import (
                    SystemMessage, AssistantMessage,
                    UserMessage, ResultMessage,
                )

                logger.debug("收到 SDK 消息: %s", msg_type)

                if isinstance(message, SystemMessage):
                    handle_system_message(message, emit_output)
                    continue

                if isinstance(message, AssistantMessage):
                    handle_assistant_message(message, emit_output)
                    continue

                if isinstance(message, UserMessage):
                    handle_user_message(message, emit_output)
                    continue

                if isinstance(message, ResultMessage):
                    handle_result_message(message, emit_output, emit_error)
                    continue

        logger.info("SDK 流正常结束")
        # 正常完成
        emit_error("")  # 占位，触发 finished

    async def _run_with_sdk(
        self,
        user_prompt: str,
        config: ClaudeConfig,
        emit_output: OutputCallback,
        emit_error: ErrorCallback,
    ) -> None:
        """带完整错误处理的 SDK 调用"""
        # init 模式替换提示词
        if config.init:
            user_prompt = (
                "请扫描项目代码，完善 CLAUDE.md 中的技术栈和关键信息。"
                "增加约束：不可以读取.workbuddy/schedule.md"
            )

        # ===== 关键日志：入口（提示词、系统提示词、核心配置）=====
        logger.info(
            "=== AI 调用入口 ===\n"
            "  model=%s\n"
            "  cwd=%s\n"
            "  permission_mode=%s\n"
            "  max_turns=%s strict=%s init=%s\n"
            "  session_id=%s resume=%s\n"
            "  system_prompt=%s\n"
            "  user_prompt=%s",
            config.model, config.cwd, config.permission_mode,
            config.max_turns, config.strict, config.init,
            config.session_id, config.resume,
            _truncate(config.system_prompt, 500),
            _truncate(user_prompt, 1000),
        )

        # 输入长度检查
        ok, error_msg = check_input_length(user_prompt, config.system_prompt)
        if not ok:
            logger.warning("输入长度超限，中止: %s", _truncate(error_msg, 200))
            emit_error(error_msg)
            return

        # 检查 session 存在性
        session_exists, _ = check_session_exists(config, emit_output)

        # 构建选项
        options = build_options(config, session_exists, emit_output)

        # ===== 关键日志：最终传给 SDK 的 options 关键字段 =====
        logger.info(
            "构建 ClaudeAgentOptions:\n"
            "  allowed_tools=%s\n"
            "  disallowed_tools=%s\n"
            "  setting_sources=%s settings=%s\n"
            "  has model=%s has resume=%s has session_id=%s has cwd=%s",
            getattr(options, 'allowed_tools', None),
            getattr(options, 'disallowed_tools', None),
            getattr(options, 'setting_sources', None),
            getattr(options, 'settings', None),
            bool(getattr(options, 'model', None)),
            bool(getattr(options, 'resume', None)),
            bool(getattr(options, 'session_id', None)),
            bool(getattr(options, 'cwd', None)),
        )

        # 执行查询（带降级重试）
        try:
            await self._run_query(user_prompt, options, emit_output, emit_error)
        except asyncio.CancelledError:
            logger.info("查询被取消 (CancelledError)")
            pass
        except Exception as e:
            logger.error("_run_query 抛异常: %s", e, exc_info=True)
            await self._handle_run_error(
                e, user_prompt, config, session_exists,
                emit_output, emit_error,
            )

    async def _handle_run_error(
        self,
        error: Exception,
        user_prompt: str,
        config: ClaudeConfig,
        session_exists: Optional[bool],
        emit_output: OutputCallback,
        emit_error: ErrorCallback,
    ) -> None:
        """处理运行错误，支持 resume 降级"""
        error_str = str(error)
        logger.error("进入错误处理: %s", _truncate(error_str, 300))
        if (
            session_exists is None
            and config.resume
            and config.session_id
            and ("resume" in error_str.lower() or "session" in error_str.lower())
        ):
            logger.warning("resume 失败，降级为创建新会话: %s", config.session_id)
            emit_error(
                f"[WARN] 会话 {config.session_id} 不存在（resume 失败），"
                f"创建新会话..."
            )
            # 重建选项，去掉 resume
            from core.ai_module.options_builder import build_base_opts, add_optional_opts
            opts = build_base_opts(config)
            add_optional_opts(opts, config)
            opts["session_id"] = config.session_id
            options = ClaudeAgentOptions(**opts)
            try:
                await self._run_query(user_prompt, options, emit_output, emit_error)
            except Exception as e2:
                logger.error("降级重试也失败: %s", e2, exc_info=True)
                emit_error(format_api_error(str(e2)))
        else:
            logger.error("非 resume 错误，直接报错")
            emit_error(format_api_error(error_str))

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------
    def run(
        self,
        user_prompt: str,
        config: ClaudeConfig,
        *,
        on_output: Optional[OutputCallback] = None,
        on_error: Optional[ErrorCallback] = None,
        on_finished: Optional[FinishedCallback] = None,
        on_session_id: Optional[SessionIdCallback] = None,
        on_status: Optional[StatusCallback] = None,
        on_usage: Optional[UsageCallback] = None,
    ) -> None:
        """启动异步调用线程"""
        self._cancelled = False

        if self.is_running():
            self.stop()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=10)

        # 构建内部回调
        def _emit_output(text: str, subtype: str = "") -> None:
            if on_output:
                on_output(text, subtype)

        def _emit_error(text: str) -> None:
            if on_error:
                on_error(text)
            if on_finished:
                on_finished(1 if text else 0)

        def _run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    self._run_with_sdk(
                        user_prompt=user_prompt,
                        config=config,
                        emit_output=_emit_output,
                        emit_error=_emit_error,
                    )
                )
            finally:
                loop.close()

        self._thread = threading.Thread(target=_run_async, daemon=True)
        self._thread.start()

    def _schedule_interrupt(self) -> bool:
        """在事件循环线程中调度中断"""
        with self._lock:
            client = self._client
            loop = self._loop
        if client and loop and not loop.is_closed():
            asyncio.run_coroutine_threadsafe(client.interrupt(), loop)
            return True
        return False

    def stop(self) -> bool:
        """停止当前调用"""
        self._cancelled = True
        interrupted = self._schedule_interrupt()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        self._thread = None
        return interrupted

    def force_kill(self) -> bool:
        """强制终止"""
        return self.stop()

    def is_running(self) -> bool:
        """检查是否正在运行"""
        if self._thread and self._thread.is_alive():
            return True
        return False


# ------------------------------------------------------------------------------
# 全局单例客户端
# ------------------------------------------------------------------------------
_client = ClaudeAIClient()


def run_claude(
    user_prompt: str,
    config: ClaudeConfig,
    *,
    on_output: Optional[OutputCallback] = None,
    on_error: Optional[ErrorCallback] = None,
    on_finished: Optional[FinishedCallback] = None,
    on_session_id: Optional[SessionIdCallback] = None,
    on_status: Optional[StatusCallback] = None,
    on_usage: Optional[UsageCallback] = None,
) -> None:
    _client.run(
        user_prompt=user_prompt,
        config=config,
        on_output=on_output,
        on_error=on_error,
        on_finished=on_finished,
        on_session_id=on_session_id,
        on_status=on_status,
        on_usage=on_usage,
    )


def stop_claude() -> bool:
    return _client.stop()


def force_kill_claude() -> bool:
    return _client.force_kill()


def is_claude_running() -> bool:
    return _client.is_running()
