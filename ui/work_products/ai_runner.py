"""工作产出三页 AI 生成运行器（面板 AI run 唯一出口）。

纪律对齐 ``ui/skill_manager.py`` 的面板 run：

- **默认并行，仅同会话排队（勿回退成全局单飞）**：每 run 独立 client_key
  （``run_client_key``，见 CLAUDE.md #18），跨项目/跨任务并发不会互杀；唯一必须
  串行的是**同项目同会话键**（cwd + scope）——两个 run 同时 resume 同一会话会
  撞 CLI 会话锁（"Session ID already in use"）。真机反馈（2026-11-19）：ijkplayer
  在生成文档时对别的项目点「AI 修改」被全局排队——「都是独立的」。
- **退出码 0 ≠ 成功**（code 0 兼表「跑完」与「用户取消」）——收尾语义由
  页面的 on_finished 自理，本层只负责按钮态翻转；
- **停止 = 全停（粘性 cancelled 标志）**：令牌**不清零**——清了就丢了挂起的
  finished 回调，页面的清单刷新永不执行；真实停止走后台线程
  ``run_cpu(stop_claude(run_client_key(...)))``（每 run 一个 key，UI 线程不阻塞，
  stop 最坏 join 5+5 秒）；``_stop_worker`` 持引用防 GC 丢信号。
"""

from uuid import uuid4
from collections import deque
import os

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS
from utils.async_worker import run_cpu

WORKSPACE_KEY = "_products"
# archify CLI 经 node 执行；显式并入白名单使旧 settings.yaml 无该条目也不影响这些 run
NODE_TOOLS = frozenset({"Bash(node:*)"})


def products_allowed_tools() -> list[str]:
    """工作产出 run 的工具白名单 = 默认白名单 ∪ Bash(node:*)。"""
    return sorted(set(DEFAULT_ALLOWED_TOOLS) | NODE_TOOLS)


def _session_key_of(request: dict):
    """会话键 =（项目目录, 会话归属）。同键并发会抢同一 CLI 会话锁，必须串行。"""
    return (os.path.normcase(os.path.abspath(str(request.get('cwd') or '.'))),
            repr(request.get('assistant_scope') or request.get('run_label')))


class ProductsAIRunner(QObject):
    """三页共用的运行器：独立任务并行执行，同会话任务按序排队。"""

    state_changed = pyqtSignal(bool)  # True=有在跑 False=全部收尾（含失败/取消）
    reviews_changed = pyqtSignal(str)

    def __init__(self, main_window=None, parent=None, *, workspace_key=WORKSPACE_KEY):
        super().__init__(parent)
        self._main_window = main_window
        self._workspace_key = workspace_key
        self._cancelled = False
        # token → dict(run_id='', output_widget=…, session_key=…)。
        # 多 run 并存：跨项目/跨任务互不阻塞；同 session_key 的后来者进 _requests。
        self._active: dict[str, dict] = {}
        self._requests = deque()
        self._sessions = {}
        self._stop_worker = None  # run_cpu 的 signals 对象（防 GC）

    @property
    def is_running(self) -> bool:
        return bool(self._active or self._requests)

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    @property
    def output_widget(self):
        """任一在跑 run 的输出目标（历史兼容；保留判断请用 ``owns_output``）。"""
        for item in self._active.values():
            return item['output_widget']
        return None

    def owns_output(self, output):
        return (any(item['output_widget'] is output for item in self._active.values())
                or any(request.get('output_widget') is output for request in self._requests))

    def run(self, **request) -> bool:
        key = _session_key_of(request)
        if any(item['session_key'] == key for item in self._active.values()):
            self._requests.append(request)
            self.state_changed.emit(True)
            return True
        return self._start(**request)

    def _drain_queue(self):
        """收尾后排空：仍撞会话的继续排队，其余立即起跑。"""
        if not self._requests:
            return
        pending, starts = deque(), []
        while self._requests:
            request = self._requests.popleft()
            key = _session_key_of(request)
            if any(item['session_key'] == key for item in self._active.values()):
                pending.append(request)
            else:
                starts.append(request)
        self._requests = pending
        for request in starts:
            if not self._start(**request):
                self._notify_skipped(request, 'AI 未启动，排队任务未执行')
                self.state_changed.emit(self.is_running)

    @staticmethod
    def _notify_skipped(request, error):
        try:
            if callback := request.get('on_finished'):
                callback(1, error)
        except Exception:
            from core.ai_module.logger import logger
            logger.exception('排队任务收尾失败；继续停止或处理其余请求')

    def _start(self, *, prompt: str, cwd, run_label: str, output_widget,
            on_result=None, on_finished=None, on_usage=None,
            max_turns: int | None = None,
            model: str | None = None, effort: str | None = None,
            thinking: bool = False,
            permission_mode: str = "acceptEdits",
            max_thinking_tokens: int | None = None,
            provider: str = 'claude', env_vars=None, codex_cli_path=None,
            codex_request_timeout: float = 60.0, disallowed_tools=None,
            opencode_options=None,
            provider_options=None, extensions=None,
            spec_review_enabled: bool = True,
            strict: bool = False, enable_session_store: bool = True,
            system_prompt: str = '', readonly_task: bool = False, fresh_session: bool = False,
            specification_context=None, tools_config=None,
            assistant=None, assistant_scope=None, prepare_request=None,
            skills: list | None = None, tools: list | None = None,
            write_scope: tuple | None = None) -> bool:
        """开始一条已选中的请求；宿主不可用返回 False。

        AI 参数（模型/思考深度/权限等）来自「AI协助」弹窗 ``get_run_options``
        + 项目配置的合并结果（doc_page 侧解析，本层只平铺透传给
        ``main_window.run_ai``，默认值与其形参一致）。
        """
        mw = self._main_window
        if not mw or not hasattr(mw, "run_ai"):
            return False

        if prepare_request is not None:
            try:
                prepared = prepare_request()
                prompt, fresh_session = prepared['prompt'], prepared.get('fresh_session', fresh_session)
            except (OSError, ValueError) as error:
                self._notify_skipped(dict(on_finished=on_finished), str(error))
                QTimer.singleShot(0, self._drain_queue)
                return True

        token = uuid4().hex
        session_key = (os.path.normcase(os.path.abspath(str(cwd))), repr(assistant_scope or run_label))
        self._cancelled = False
        self._active[token] = dict(run_id='', output_widget=output_widget, session_key=session_key)
        self.state_changed.emit(True)
        def bound(sid):
            if not fresh_session:
                self._sessions[session_key] = sid

        def result(text):
            if token in self._active and not self._cancelled and on_result is not None:
                on_result(text)

        def finished(code: int, error_text: str = "") -> None:
            item = self._active.pop(token, None)
            if item is None:
                return
            self.state_changed.emit(self.is_running)
            try:
                if on_finished is not None:
                    on_finished(code, error_text)
            finally:
                if self._requests:
                    QTimer.singleShot(0, self._drain_queue)

        try:
            # 项目记忆跟着项目 AI 配置（规格页经 tools_config 显式传入的值优先）；只读 run 由 readonly_config 关掉
            from core.ai_module import ai_config as _ai_config
            tool_options = dict(enable_hypium=False,enable_user_tool=False,enable_code_analysis=False,
                enable_ask_user=False,enable_history=False,enable_actions=False,enable_harmony_docs=True,mcp_servers=[],
                enable_agent_memory=_ai_config.load_config(str(cwd)).enable_agent_memory)
            tool_options.update({key:value for key,value in (tools_config or {}).items() if key in tool_options})
            run_id = mw.run_ai(
                user_prompt=prompt, cwd=str(cwd),
                session_id=None if fresh_session else self._sessions.get(session_key),
                resume=not fresh_session and bool(self._sessions.get(session_key)),
                on_session_id=bound,
                system_prompt=system_prompt,readonly_task=readonly_task,
                specification_context=specification_context,
                write_scope=write_scope,
                skills=[s for s in (skills or []) if s] or None,
                allowed_tools=([t for t in (tools or []) if t] or products_allowed_tools())
                    if provider == 'claude' else None,
                **tool_options,
                on_result=result if on_result is not None else None, on_finished=finished,
                on_usage=on_usage,
                max_turns=max_turns,
                provider=provider,
                spec_review_enabled=spec_review_enabled,
                opencode_options=opencode_options,
                provider_options=provider_options, extensions=extensions,
                env_vars=env_vars,
                codex_cli_path=codex_cli_path,
                codex_request_timeout=codex_request_timeout,
                disallowed_tools=disallowed_tools,
                strict=strict,
                enable_session_store=enable_session_store,
                model=model, effort=effort, thinking=thinking,
                permission_mode=permission_mode,
                max_thinking_tokens=max_thinking_tokens,
                output_widget=output_widget, workspace_key=self._workspace_key,
                assistant=assistant, assistant_scope=assistant_scope,
                run_label=run_label or "工作产出",
            )
        except Exception as exc:  # 启动即失败也要复位按钮态
            finished(1, f"AI 启动失败: {exc}")
            return True
        if token in self._active:
            self._active[token]['run_id'] = run_id or ""
            if not run_id:
                finished(1, "AI 未启动（无可用 workspace 或输入过长）")
        return True

    def stop(self) -> None:
        """非阻塞全停：置取消标志 + 后台线程逐 run stop_claude（收尾交给 finished）。"""
        if not self.is_running:
            return
        self._cancelled = True
        requests, self._requests = self._requests, deque()
        for request in requests:
            self._notify_skipped(request, '用户已停止，排队任务未执行')
        if any(item.get('run_id') for item in self._active.values()):
            from core.ai_module.client import run_client_key, stop_claude
            keys = [run_client_key(self._workspace_key, item['run_id'])
                    for item in self._active.values() if item.get('run_id')]

            def stop_all():
                for key in keys:
                    stop_claude(key)
            self._stop_worker = run_cpu(stop_all, lambda _ok: None, lambda _e: None)
        else:
            self.state_changed.emit(False)
