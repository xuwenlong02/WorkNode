"""Claude AI 客户端 - 纯业务逻辑，无 Qt 依赖"""

from __future__ import annotations

import asyncio
import threading
from typing import Callable, Optional

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

import json

from .config import ClaudeConfig
from .constants import is_prompt_too_long, prompt_too_long_message
from .utils import format_api_error
from .logger import logger, _truncate, _to_json_serializable
from .options_builder import (
    check_input_length,
    check_session_exists,
    build_options,
)
from .message_handler import (
    handle_system_message,
    handle_assistant_message,
    handle_user_message,
    handle_result_message,
)
from .task_queue import TaskQueue


# 类型别名
OutputCallback = Callable[[str, str], None]
ErrorCallback = Callable[[str], None]
FinishedCallback = Callable[[int], None]
SessionIdCallback = Callable[[str], None]
StatusCallback = Callable[[str], None]
UsageCallback = Callable[[dict], None]

# SDK 把 task_*/mirror_error/hook_* 等系统消息解析成 SystemMessage 的子类
# （TaskStartedMessage / TaskProgressMessage / TaskNotificationMessage /
# TaskUpdatedMessage / MirrorErrorMessage / HookEventMessage），类名不是
# "SystemMessage"，统一路由到 handle_system_message（它们都带 subtype + data）。
_SYSTEM_MESSAGE_CLASS_NAMES: frozenset = frozenset({
    "SystemMessage",
    "TaskStartedMessage",
    "TaskProgressMessage",
    "TaskNotificationMessage",
    "TaskUpdatedMessage",
    "MirrorErrorMessage",
    "HookEventMessage",
})


def _error_text(error: Exception) -> str:
    """错误 → 合并 str + stderr 的小写文本。

    CLI 把真实原因（如 "Session ID ... is already in use"）写到 stderr，
    SDK 的 ``ProcessError`` 把它存进 ``.stderr`` 而不进 ``str(error)``，
    判错时须两者合并，否则会误判成「非 resume 错误」。
    """
    raw = str(error) + "\n" + (getattr(error, "stderr", "") or "")
    return raw.lower()


def _is_session_conflict(error_text: str) -> bool:
    """判断错误是否提示「会话被占用」（上一个 Claude 子进程未退出）。

    https:// 无关；命中 "already in use" 或 "in use" 且带 session 即可。
    """
    return "already in use" in error_text or (
        "in use" in error_text and "session" in error_text
    )


class ClaudeAIClient:
    """Claude AI 客户端封装类。纯业务逻辑，无 Qt 依赖。"""

    # 后台任务保持会话的静默兜底（秒）：AI 把工具调用挂到后台（deferred_tool_use）
    # 或仍有运行中的后台 subagent（task_* 消息）时，_run_query 持续读取完成通知 /
    # 结论而不在首个 ResultMessage 处终止；若长时间无消息（后台任务从未回告或已结束
    # 但 CLI 未自动续跑），视为会话结束，避免 UI 永久停在“运行中”。
    _STREAM_IDLE_GRACE = 600

    def __init__(self):
        self._cancelled = False
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._client: Optional[ClaudeSDKClient] = None
        self._lock = threading.Lock()
        # 多项目并行：任务队列与 AskUser/权限桥随实例隔离（不再共享模块单例，
        # 否则两个并发 run 的回调互相覆盖、任务互相吞并、stop 互相误杀）
        self._task_queue = TaskQueue()
        self._ask_bridge = None   # 本轮 run 的 AskUserBridge（run() 里创建）
        self._perm_bridge = None  # 本轮 run 的 PermissionBridge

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
        on_session_id: Optional[SessionIdCallback] = None,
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

                    # ===== 后台任务保持会话：不再用 client.receive_response() =====
                    # receive_response 在首个 ResultMessage 返回即终止，随即退出 async with
                    # 断开关闭 CLI 进程 → AI「在后台运行、完成后给结论」的 deferred tool use /
                    # 后台 subagent 消息全部丢失（用户只见 AI 说完就“退出运行”了）。
                    # 改为 receive_messages() 持续读取：
                    #   - 普通响应：ResultMessage 且无后台任务（无 deferred_tool_use 且无在跑
                    #     task）→ 结束（与原行为一致）。
                    #   - 后台任务：首个 ResultMessage 带 deferred_tool_use（或 active_tasks>0）
                    #     时继续读取，直到收到无 deferred 且无在跑 task 的 ResultMessage；
                    #     期间 task_*/最终结论继续流入 UI，Claude 进程保持存活。
                    # 静默兜底：STREAM_IDLE_GRACE 秒无消息→视为会话结束，防后台任务从未回告挂死。
                    active_tasks = 0
                    iter_msgs = client.receive_messages().__aiter__()
                    while True:
                        try:
                            message = await asyncio.wait_for(
                                iter_msgs.__anext__(), timeout=self._STREAM_IDLE_GRACE
                            )
                        except asyncio.TimeoutError:
                            logger.warning("SDK 流静默 %ss，结束", self._STREAM_IDLE_GRACE)
                            break
                        except StopAsyncIteration:
                            break

                        # 用 type name 判断，避免不同模块的类导致 isinstance 失败
                        msg_type_name = type(message).__name__
                        if self._cancelled:
                            logger.warning("收到取消信号，中断; 当前消息类型=%s", msg_type_name)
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

                        logger.debug("收到 SDK 消息: %s", msg_type_name)

                        if msg_type_name in _SYSTEM_MESSAGE_CLASS_NAMES:
                            _sys_subtype = getattr(message, "subtype", "") or ""
                            # 后台任务增减跟踪（CLI subagent）：task_started +1；终态 -1。
                            # 用于 deferred_tool_use 缺省但确有后台 subagent 在跑的情形。
                            if _sys_subtype == "task_started":
                                active_tasks += 1
                            elif _sys_subtype in ("task_notification", "task_updated"):
                                _st = (getattr(message, "status", "") or "").lower()
                                if _st in ("completed", "complete", "done", "failed",
                                           "error", "stopped", "cancelled", "canceled"):
                                    active_tasks = max(0, active_tasks - 1)
                            handle_system_message(message, emit_output)
                            # 捕获 SDK 生成的 session_id（SystemMessage init 携带），
                            # 回传业务层持久化到项目（session_id.txt），供下次 resume
                            if on_session_id:
                                _init_data = getattr(message, "data", None) or {}
                                if getattr(message, "subtype", "") == "init" and _init_data.get("session_id"):
                                    on_session_id(str(_init_data["session_id"]))
                            continue

                        if msg_type_name == "AssistantMessage":
                            handle_assistant_message(message, emit_output)
                            continue

                        if msg_type_name == "UserMessage":
                            handle_user_message(message, emit_output)
                            continue

                        if msg_type_name == "ResultMessage":
                            handle_result_message(message, emit_output, emit_error, emit_usage)
                            # 后台任务保持：本轮把工具调用挂到后台（deferred_tool_use 非空）或
                            # 仍有后台 subagent 在跑时，继续读取后续完成通知/结论；否则结束。
                            if (
                                getattr(message, "deferred_tool_use", None) is not None
                                or active_tasks > 0
                            ):
                                continue
                            break

                logger.info("SDK 流正常结束")
                # 正常完成
                emit_error("")  # 占位，触发 finished
                return

            except asyncio.CancelledError:
                logger.info("查询被取消 (CancelledError)")
                raise  # 用户取消，不再重试
            except Exception as e:
                if self._cancelled:
                    # 用户已取消：stop() 强断传输会触发流关闭异常，
                    # 此处静默返回，不当作运行失败重试/报错。
                    logger.info("查询已取消，忽略异常: %s", _truncate(str(e), 120))
                    return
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
        on_session_id: Optional[SessionIdCallback] = None,
        ask_bridge=None,
        perm_bridge=None,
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

        # ===== 技能扩展：把注册的提示词模板渲染后拼在 user_prompt 前部 =====
        if config.skills:
            try:
                from .skills import get_skill_registry
                skills_prompt = get_skill_registry().build_prompt(
                    config.skills, config.skill_variables,
                )
                if skills_prompt:
                    user_prompt = f"{skills_prompt}\n\n---\n\n{user_prompt}"
                    logger.info("已注入技能提示词: %s", ", ".join(config.skills))
            except Exception as e:
                logger.warning("技能提示词注入失败: %s", e)

        # 输入长度检查
        ok, error_msg = check_input_length(user_prompt, config.system_prompt)
        if not ok:
            logger.warning("输入长度超限，中止: %s", _truncate(error_msg, 200))
            emit_error(error_msg)
            return

        # 检查 session 存在性（async：同时查本地 + 自定义 SessionStore）
        session_exists, _ = await check_session_exists(config, emit_output)

        # 构建选项
        options = build_options(config, session_exists, emit_output)

        # 注册 can_use_tool 权限桥（白名单外工具调用 → UI 批准；
        # 未注册时 headless SDK 对 "requires approval" 直接自动拒绝）。
        # perm_bridge：本 run 专属桥（多项目并行，_allow_all/回调随实例隔离）
        try:
            from .permission_tool import register_permission_callback
            register_permission_callback(options, config, bridge=perm_bridge)
        except Exception as e:
            logger.warning("注册 can_use_tool 失败: %s", e)

        # ===== 注册 Task 工具 hook（维护任务队列）=====
        # 不再依赖 strict 开关：任务队列始终跟踪，UI 侧展示完整任务列表。
        # 队列是实例自持的（多项目并行互不串台），每轮 run 清空重来
        try:
            from claude_agent_sdk import HookMatcher
            from .task_queue import TASK_TOOLS

            task_queue = self._task_queue
            task_queue.clear()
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
            # 复制可选属性（含 session_store / can_use_tool：重建 options 时不能丢，
            # 否则 resume 无法从 store 物化 / 权限弹窗失效）
            for attr in ["model", "cwd", "add_dirs", "settings", "setting_sources", "max_turns", "resume", "session_id", "fork_session", "disallowed_tools", "session_store", "session_store_flush", "env", "can_use_tool"]:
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
                from .ask_user_tool import (
                    ASK_USER_FULL_NAME,
                    MCP_SERVER_NAME,
                    build_ask_user_mcp_server,
                )
                # 绑定本轮问题推送回调（ask_bridge 为本 run 专属桥），注入进程内 MCP 服务器
                if ask_bridge is not None:
                    ask_bridge.configure(on_ask=config.on_ask_user)
                if ASK_USER_FULL_NAME not in options.allowed_tools:
                    options.allowed_tools.append(ASK_USER_FULL_NAME)
                mcp_servers = dict(options.mcp_servers) if options.mcp_servers else {}
                mcp_servers[MCP_SERVER_NAME] = build_ask_user_mcp_server(ask_bridge)
                options.mcp_servers = mcp_servers
                logger.info("已注册 AskUserQuestion MCP 工具: %s", ASK_USER_FULL_NAME)
            except Exception as e:
                logger.warning("注册 AskUserQuestion 工具失败: %s", e)

        # ===== 注册 Actions MCP 服务器（宿主注册的动作 → agent 可调用工具） =====
        if config.enable_actions:
            try:
                from .actions import (
                    get_action_registry,
                    build_actions_mcp_server,
                    ACTIONS_SERVER_NAME,
                )
                registry = get_action_registry()
                if len(registry):
                    server = build_actions_mcp_server()
                    if server is not None:
                        mcp_servers = dict(options.mcp_servers) if options.mcp_servers else {}
                        mcp_servers[ACTIONS_SERVER_NAME] = server
                        options.mcp_servers = mcp_servers
                        for action in registry.list_actions():
                            full_name = f"mcp__{ACTIONS_SERVER_NAME}__{action['name']}"
                            if full_name not in options.allowed_tools:
                                options.allowed_tools.append(full_name)
                        logger.info(
                            "已挂载 Actions MCP 服务器: %d 个动作", len(registry),
                        )
            except Exception as e:
                logger.warning("注册 Actions MCP 服务器失败: %s", e)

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
            await self._run_query(
                user_prompt, options, emit_output, emit_error, emit_usage,
                on_session_id=on_session_id,
            )
        except asyncio.CancelledError:
            logger.info("查询被取消 (CancelledError)")
            pass
        except Exception as e:
            logger.error("_run_query 抛异常: %s", e, exc_info=True)
            await self._handle_run_error(
                e, user_prompt, config, session_exists,
                emit_output, emit_error, on_session_id,
                perm_bridge=perm_bridge,
            )

    async def _handle_run_error(
        self,
        error: Exception,
        user_prompt: str,
        config: ClaudeConfig,
        session_exists: Optional[bool],
        emit_output: OutputCallback,
        emit_error: ErrorCallback,
        on_session_id: Optional[SessionIdCallback] = None,
        perm_bridge=None,
    ) -> None:
        """处理运行错误，支持 resume 降级"""
        error_str = str(error)
        # CLI 的 "session in use" 错误在 ProcessError.stderr 里（str(error) 只有壳），
        # 这里合并 str + stderr 一起判，避免误走「非 resume 错误，直接报错」。
        error_full = _error_text(error)
        error_text = error_full
        logger.error("进入错误处理: %s", _truncate(error_full, 300))
        # 提示词过长（网关 400 max length）：给出可执行提示，不掩埋在原始 API 报错里。
        if is_prompt_too_long(error_text):
            logger.warning("提示词过长（400 max length）: %s", _truncate(error_full, 200))
            emit_error(prompt_too_long_message())
            return
        # 会话冲突：上一个 CLI 子进程可能未退出（后台任务保持会话的 receive 循环仍在
        # wait_for 里），仍持有该 session 锁 → resume 时 CLI 报 "already in use"。
        session_conflict = _is_session_conflict(error_text)
        if (
            config.resume
            and config.session_id
            and (
                session_conflict
                or (
                    session_exists is None
                    and ("resume" in error_text or "session" in error_text)
                )
            )
        ):
            reason = "被占用（上一次 Claude 子进程可能未退出）" if session_conflict else "不存在"
            logger.warning("resume 失败，降级为创建新会话: %s（%s）", config.session_id, reason)
            emit_error(
                f"[WARN] 会话 {config.session_id} {reason}，创建新会话..."
            )
            # 重建选项，去掉 resume；不 pin 失败的 session_id，
            # 让 SDK 自动生成全新会话（init 会回传新 id 持久化），
            # 避免复用旧 id 导致 store/本地残留同 id 旧转录被下次 resume 误读。
            # 与主路径对齐：项目 env_vars（apply_ai_env）+ 自定义 SessionStore
            # （apply_session_store）一并带上，降级新会话同样镜像转录。
            from .options_builder import (
                build_base_opts, add_optional_opts, apply_auth_env,
                apply_ai_env, apply_session_store,
            )
            opts = build_base_opts(config)
            add_optional_opts(opts, config)
            apply_auth_env(opts, config)
            apply_ai_env(opts, config)
            apply_session_store(opts, config)
            options = ClaudeAgentOptions(**opts)
            # 降级重建同样要带上权限桥（否则降级路径权限弹窗失效）
            try:
                from .permission_tool import register_permission_callback
                register_permission_callback(options, config, bridge=perm_bridge)
            except Exception as e:
                logger.warning("降级重建注册 can_use_tool 失败: %s", e)
            try:
                await self._run_query(
                    user_prompt, options, emit_output, emit_error,
                    on_session_id=on_session_id,
                )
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

        # 多项目并行：每 run 创建专属 AskUser/权限桥并登记模块注册表，
        # UI 侧 resolve_any 按 uuid 路由到持有者；_run_async 的 finally 摘除
        from .ask_user_tool import (
            AskUserBridge,
            register_bridge as _reg_ask,
            unregister_bridge as _unreg_ask,
        )
        from .permission_tool import (
            PermissionBridge,
            register_bridge as _reg_perm,
            unregister_bridge as _unreg_perm,
        )
        self._ask_bridge = AskUserBridge()
        self._perm_bridge = PermissionBridge()
        _reg_ask(self._ask_bridge)
        _reg_perm(self._perm_bridge)
        # 闭包捕获本轮桥：stop 后立刻重跑时 self._* 已被下一轮替换，
        # finally 里必须摘除“本轮”的，不能重读实例字段
        run_ask_bridge = self._ask_bridge
        run_perm_bridge = self._perm_bridge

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
                        on_session_id=on_session_id,
                        ask_bridge=run_ask_bridge,
                        perm_bridge=run_perm_bridge,
                    )
                )
            finally:
                loop.close()
                # run 结束（含异常路径）统一摘除注册，防注册表漂移
                _unreg_ask(run_ask_bridge)
                _unreg_perm(run_perm_bridge)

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
        # 只取消本实例本轮挂起的请求（多项目并行：全局 cancel 会误杀
        # 其它项目正在等待的问答/权限请求）
        if self._ask_bridge is not None:
            try:
                self._ask_bridge.cancel_all()
            except Exception as e:
                logger.warning("取消挂起的 AskUserQuestion 失败: %s", e)
        # 权限请求未答复时按拒绝返回，避免 can_use_tool 永久挂起
        if self._perm_bridge is not None:
            try:
                self._perm_bridge.cancel_all()
            except Exception as e:
                logger.warning("取消挂起的权限请求失败: %s", e)
        interrupted = self._schedule_interrupt()
        if self._thread and self._thread.is_alive():
            # interrupt 正常应能唤醒 receive 循环并关闭 CLI；若 5s 后仍存活
            # （典型：后台任务保持会话的 receive_messages 停在 wait_for 里，interrupt
            # 唤不醒），强断传输以终止 CLI 子进程 —— 否则子进程仍持有该 session 锁，
            # 下次 resume 报 "Session ID is already in use"。
            self._thread.join(timeout=5)
            if self._thread.is_alive():
                self._force_disconnect()
                self._thread.join(timeout=5)
        self._thread = None
        return interrupted

    def _force_disconnect(self) -> None:
        """强制断开 SDK 底层传输，终止 CLI 子进程（释放 session 锁）。

        interrupt() 只是软中断；receive_messages 停在 ``wait_for`` 时不唤醒。
        断开传输会让 receive 流抛关闭异常，``_run_query`` 因 ``self._cancelled``
        静默返回，``async with`` 退出时再走 ``__aexit__`` 清理。仅当 ``stop()``
        后线程仍存活时调用（避免每次 stop 都拆传输造成竞态）。
        """
        with self._lock:
            client = self._client
            loop = self._loop
        if client is None or loop is None or loop.is_closed():
            return
        try:
            asyncio.run_coroutine_threadsafe(client.disconnect(), loop)
            logger.info("已请求强断 SDK 传输以终止子进程")
        except Exception as e:
            logger.warning("强断 SDK 传输失败: %s", e)

    def force_kill(self) -> bool:
        """强制终止"""
        return self.stop()

    def is_running(self) -> bool:
        """检查是否正在运行"""
        if self._thread and self._thread.is_alive():
            return True
        return False


# ------------------------------------------------------------------------------
# 客户端注册表：多项目并行时每项目一个 client（key = workspace key）
# 默认 "_default" 与旧全局单例语义等价，存量调用方零改动
# ------------------------------------------------------------------------------
_DEFAULT_KEY = "_default"
_clients: dict[str, ClaudeAIClient] = {}


def _get_client(client_key: str) -> ClaudeAIClient:
    """按 key 取或建客户端。"""
    client = _clients.get(client_key)
    if client is None:
        client = ClaudeAIClient()
        _clients[client_key] = client
    return client


def remove_client(client_key: str) -> bool:
    """停止并移除指定客户端（关项目 tab 时调用，防注册表泄漏）。"""
    client = _clients.pop(client_key, None)
    if client is None:
        return False
    client.stop()
    return True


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
    client_key: str = _DEFAULT_KEY,
) -> None:
    _get_client(client_key).run(
        user_prompt=user_prompt,
        config=config,
        on_output=on_output,
        on_error=on_error,
        on_finished=on_finished,
        on_session_id=on_session_id,
        on_status=on_status,
        on_usage=on_usage,
    )


def stop_claude(client_key: Optional[str] = None) -> bool:
    """停止指定客户端；client_key=None 时停止全部（任一被中断即 True）。"""
    if client_key is None:
        interrupted = False
        for client in list(_clients.values()):
            if client.stop():
                interrupted = True
        return interrupted
    client = _clients.get(client_key)
    return client.stop() if client is not None else False


def force_kill_claude(client_key: Optional[str] = None) -> bool:
    """强制终止指定客户端；client_key=None 时终止全部。"""
    if client_key is None:
        killed = False
        for client in list(_clients.values()):
            if client.force_kill():
                killed = True
        return killed
    client = _clients.get(client_key)
    return client.force_kill() if client is not None else False


def is_claude_running(client_key: Optional[str] = None) -> bool:
    """指定客户端是否在跑；client_key=None 时任一在跑即 True。"""
    if client_key is not None:
        client = _clients.get(client_key)
        return client is not None and client.is_running()
    return any(client.is_running() for client in _clients.values())
