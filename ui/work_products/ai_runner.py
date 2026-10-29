"""工作产出三页 AI 生成运行器（面板 AI run 唯一出口）。

纪律对齐 ``ui/skill_manager.py`` 的面板 run：

- **单飞令牌**（uuid4().hex）：``_products`` 单 key 不并发双 run（同一
  client_key 并发起 run 会 kill 掉前一个，见 CLAUDE.md #16/#18）；
- **退出码 0 ≠ 成功**（code 0 兼表「跑完」与「用户取消」）——收尾语义由
  页面的 on_finished 自理，本层只负责按钮态翻转；
- **停止 = 先置 cancelled 标志**（令牌**不清零**——清了就丢了挂起的
  finished 回调，页面的清单刷新永不执行）；真实停止走后台线程
  ``run_cpu(stop_claude(run_client_key(...)))``，UI 线程不阻塞（stop 最坏
  join 5+5 秒）；``_stop_worker`` 持引用防 GC 丢信号。
"""

from uuid import uuid4

from PyQt6.QtCore import QObject, pyqtSignal

from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS
from utils.async_worker import run_cpu

WORKSPACE_KEY = "_products"
DEFAULT_MAX_TURNS = 25
# archify CLI 经 node 执行；显式并入白名单使旧 settings.yaml 无该条目也不影响这些 run
NODE_TOOLS = frozenset({"Bash(node:*)"})


def products_allowed_tools() -> list[str]:
    """工作产出 run 的工具白名单 = 默认白名单 ∪ Bash(node:*)。"""
    return sorted(set(DEFAULT_ALLOWED_TOOLS) | NODE_TOOLS)


class ProductsAIRunner(QObject):
    """三页共用的 AI 生成运行器（panel 持有一份，三页共享单飞互斥）"""

    state_changed = pyqtSignal(bool)  # True=起跑 False=收尾（含失败/取消）

    def __init__(self, main_window=None, parent=None, *, workspace_key=WORKSPACE_KEY):
        super().__init__(parent)
        self._main_window = main_window
        self._workspace_key = workspace_key
        self._token = ""
        self._cancelled = False
        self._run_id = ""
        self._stop_worker = None  # run_cpu 的 signals 对象（防 GC）

    @property
    def is_running(self) -> bool:
        return bool(self._token)

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def run(self, *, prompt: str, cwd, run_label: str, output_widget,
            on_result=None, on_finished=None,
            max_turns: int | None = DEFAULT_MAX_TURNS,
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
            system_prompt: str = '', readonly_task: bool = False,
            specification_context=None, tools_config=None) -> bool:
        """发起一次生成 run；已在跑/宿主不可用返回 False。

        AI 参数（模型/思考深度/权限等）来自「AI协助」弹窗 ``get_run_options``
        + 项目配置的合并结果（doc_page 侧解析，本层只平铺透传给
        ``main_window.run_ai``，默认值与其形参一致）。
        """
        if self.is_running:
            return False
        mw = self._main_window
        if not mw or not hasattr(mw, "run_ai"):
            return False

        token = uuid4().hex
        self._token, self._cancelled, self._run_id = token, False, ""
        self.state_changed.emit(True)

        def result(text):
            if self._token==token and not self._cancelled and on_result is not None:
                on_result(text)

        def finished(code: int, error_text: str = "") -> None:
            nonlocal token
            if self._token != token:
                return
            self._token = ""
            self._run_id = ""
            self.state_changed.emit(False)
            if on_finished is not None:
                on_finished(code, error_text)

        try:
            tool_options = dict(enable_hypium=False,enable_user_tool=False,enable_code_analysis=False,
                enable_ask_user=False,enable_history=False,enable_actions=False,enable_harmony_docs=True,mcp_servers=[])
            tool_options.update({key:value for key,value in (tools_config or {}).items() if key in tool_options})
            run_id = mw.run_ai(
                user_prompt=prompt, cwd=str(cwd),
                system_prompt=system_prompt,readonly_task=readonly_task,
                specification_context=specification_context,
                allowed_tools=products_allowed_tools() if provider == 'claude' else None,
                **tool_options,
                on_result=result if on_result is not None else None, on_finished=finished,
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
                run_label=run_label or "工作产出",
            )
        except Exception as exc:  # 启动即失败也要复位按钮态
            finished(1, f"AI 启动失败: {exc}")
            return True
        if self._token == token:
            self._run_id = run_id or ""
            if not run_id:
                finished(1, "AI 未启动（无可用 workspace 或输入过长）")
        return True

    def stop(self) -> None:
        """非阻塞停止：置取消标志 + 后台线程 stop_claude（真实收尾交给 finished）。"""
        if not self.is_running:
            return
        self._cancelled = True
        run_id = self._run_id
        if not run_id:
            return
        from core.ai_module.client import run_client_key, stop_claude
        key = run_client_key(self._workspace_key, run_id)
        self._stop_worker = run_cpu(lambda: stop_claude(key),
                                    lambda _ok: None, lambda _e: None)
