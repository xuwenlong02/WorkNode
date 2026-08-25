"""Claude AI 客户端 - 纯业务逻辑，无 Qt 依赖"""

from __future__ import annotations

import asyncio
import threading
from typing import Callable, Optional

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

import json

from core.ai_module.config import ClaudeConfig
from core.ai_module.utils import format_api_error
from core.ai_module.logger import logger, _truncate, _to_json_serializable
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
        emit_usage: Optional[UsageCallback] = None,
        max_retries: int = 3,
    ) -> None:
        """执行 SDK 查询并分发消息，支持初始化超时重试"""
        last_exception = None
        for attempt in range(1, max_retries + 1):
            if self._cancelled:
                logger.warning("查询已取消，跳过重试")
                return

            logger.info("SDK 连接开始 (尝试 %d/%d)", attempt, max_retries)
            try:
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

                        # 用 type name 判断，避免不同模块的类导致 isinstance 失败
                        msg_type_name = type(message).__name__
                        logger.debug("收到 SDK 消息: %s", msg_type_name)

                        if msg_type_name == "SystemMessage":
                            handle_system_message(message, emit_output)
                            continue

                        if msg_type_name == "AssistantMessage":
                            handle_assistant_message(message, emit_output)
                            continue

                        if msg_type_name == "UserMessage":
                            handle_user_message(message, emit_output)
                            continue

                        if msg_type_name == "ResultMessage":
                            handle_result_message(message, emit_output, emit_error, emit_usage)
                            continue

                logger.info("SDK 流正常结束")
                # 正常完成
                emit_error("")  # 占位，触发 finished
                return

            except asyncio.CancelledError:
                logger.info("查询被取消 (CancelledError)")
                raise  # 用户取消，不再重试
            except Exception as e:
                last_exception = e
                error_str = str(e)
                if "timeout" in error_str.lower() and "initialize" in error_str.lower():
                    if attempt < max_retries:
                        wait_time = 2 ** attempt  # 指数退避: 2, 4, 8 秒
                        logger.warning(
                            "初始化超时，%d 秒后重试 (%d/%d): %s",
                            wait_time, attempt, max_retries, error_str
                        )
                        await asyncio.sleep(wait_time)
                        continue
                # 非初始化超时错误或重试耗尽，抛出异常
                raise

        # 重试耗尽
        if last_exception:
            raise last_exception

    async def _run_with_sdk(
        self,
        user_prompt: str,
        config: ClaudeConfig,
        emit_output: OutputCallback,
        emit_error: ErrorCallback,
        emit_usage: Optional[UsageCallback] = None,
    ) -> None:
        """带完整错误处理的 SDK 调用"""
        # init 模式替换提示词
        if config.init:
            user_prompt = (
                "请扫描项目代码，完善 CLAUDE.md 中的技术栈和关键信息。"
                "增加约束：不可以读取.workbuddy/schedule.md"
            )

        # ===== 关键日志：入口（ClaudeConfig JSON 格式）=====
        try:
            config_dict = _to_json_serializable(config)
            logger.info(
                "=== AI 调用入口 (ClaudeConfig JSON):\n%s",
                json.dumps(config_dict, ensure_ascii=False, indent=2),
            )
        except Exception:
            logger.warning("ClaudeConfig JSON 序列化失败，降级为 repr")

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

        # ===== 注册 Task 工具 hook（维护任务队列）=====
        # 不再依赖 strict 开关：任务队列始终跟踪，UI 侧展示完整任务列表
        try:
            from claude_agent_sdk import HookMatcher
            from core.ai_module.task_queue import get_task_queue, TASK_TOOLS

            task_queue = get_task_queue()
            task_queue.set_callback(config.on_task_list)

            async def _task_post_hook(input_data, *_unused):
                tn = input_data.get("tool_name", "")
                if tn in TASK_TOOLS:
                    task_queue.handle_event(
                        tn,
                        input_data.get("tool_input", {}),
                        input_data.get("tool_response", {}),
                    )
                return {}

            # 直接操作 options 字典（ClaudeAgentOptions 支持 hooks 参数）
            options_dict = {
                "allowed_tools": options.allowed_tools,
                "permission_mode": options.permission_mode,
                "system_prompt": options.system_prompt,
            }
            # 复制可选属性
            for attr in ["model", "cwd", "add_dirs", "settings", "setting_sources", "max_turns", "resume", "session_id", "fork_session", "disallowed_tools"]:
                if hasattr(options, attr):
                    val = getattr(options, attr)
                    if val is not None:
                        options_dict[attr] = val
            # 添加 hooks
            options_dict["hooks"] = {
                "PostToolUse": [
                    HookMatcher(
                        matcher="|".join(TASK_TOOLS),
                        hooks=[_task_post_hook]
                    )
                ]
            }
            # 重建 options
            options = ClaudeAgentOptions(**options_dict)
        except Exception as e:
            logger.warning("注册 Task hook 失败: %s", e)

        # ===== 注册 AskUserQuestion MCP 工具 =====
        if config.on_ask_user:
            try:
                from core.ai_module.ask_user_tool import (
                    ASK_USER_FULL_NAME,
                    MCP_SERVER_NAME,
                    build_ask_user_mcp_server,
                    get_bridge,
                )
                # 绑定本轮问题推送回调，并注入进程内 MCP 服务器
                get_bridge().configure(on_ask=config.on_ask_user)
                if ASK_USER_FULL_NAME not in options.allowed_tools:
                    options.allowed_tools.append(ASK_USER_FULL_NAME)
                mcp_servers = dict(options.mcp_servers) if options.mcp_servers else {}
                mcp_servers[MCP_SERVER_NAME] = build_ask_user_mcp_server()
                options.mcp_servers = mcp_servers
                logger.info("已注册 AskUserQuestion MCP 工具: %s", ASK_USER_FULL_NAME)
            except Exception as e:
                logger.warning("注册 AskUserQuestion 工具失败: %s", e)

        # ===== 关键日志：最终传给 SDK 的 options（JSON 格式递归展开）=====
        try:
            opts_dict = _to_json_serializable(options)
            logger.info(
                "构建 ClaudeAgentOptions (JSON):\n%s",
                json.dumps(opts_dict, ensure_ascii=False, indent=2),
            )
        except Exception:
            logger.warning("options JSON 序列化失败，降级为 repr: %r", options)

        # 执行查询（带降级重试）
        try:
            await self._run_query(user_prompt, options, emit_output, emit_error, emit_usage)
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

        def _emit_usage(usage: dict) -> None:
            if on_usage:
                on_usage(usage)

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
                        emit_usage=_emit_usage,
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
        # 取消所有挂起的 AskUserQuestion，避免 handler 永久阻塞
        try:
            from core.ai_module.ask_user_tool import get_bridge
            get_bridge().cancel_all()
        except Exception as e:
            logger.warning("取消挂起的 AskUserQuestion 失败: %s", e)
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
