"""AI 协助组件 — 纯 UI 控件，不包含业务逻辑

通过信号槽机制与外部通信：
- ai_run_requested: 请求执行 AI（携带用户输入文本）
- ai_output_signal: 流式输出（给主窗口显示）
- tool_placeholder_signal: 工具调用占位符
- tool_result_signal: 工具结果
"""

from ui.i18n import bind, tr
import threading

from ui.widgets.qt import QWidget, QHBoxLayout, QPushButton
from PyQt6.QtCore import pyqtSignal, QRectF, QSize, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap

try:
    from ui.floating_ai_window import FloatingAIWindow
except ImportError:
    FloatingAIWindow = None


class AIAssistant(QWidget):
    """AI 协助面板：悬浮窗口开关 + 信号发射

    纯 UI 控件，不包含业务逻辑。
    业务逻辑（提示词构建、AI 调用等）由使用方（如 start_work.py）处理。
    """

    ai_output_signal = pyqtSignal(str)  # 流式输出（给主窗口显示）
    ai_run_requested = pyqtSignal(str, str)  # 请求执行 AI（用户输入文本, 权限模式）
    tool_placeholder_signal = pyqtSignal(str, str)  # 工具调用占位符 (tool_id, summary)
    tool_result_signal = pyqtSignal(str, str, str, bool, bool)  # 工具结果 (tool_id, content, summary, is_error, expanded)
    session_manage_requested = pyqtSignal()  # 请求打开会话管理窗口
    session_usage_requested = pyqtSignal()
    session_compress_requested = pyqtSignal()
    # 用户点了停止（唯一可靠的停止通知：SDK 侧取消也以退出码 0 结束，
    # 无法从完成回调区分「跑完」与「被停」）。宿主侧串行执行器据此立即中止。
    run_stopped = pyqtSignal()
    run_stop_requested = pyqtSignal()
    # 后台停止线程的结果回报（ok）——跨线程 emit 自动排队回 UI 线程。
    # 💀 强制停止按钮已按用户要求删除：温和 ``stop_claude`` 内部在 join 超时后
    # 本就升级为 ``_force_disconnect`` 强断（core/ai_module/client.py），无需单独入口。
    _stop_done = pyqtSignal(bool)
    # 主按钮（ai_float_btn）文案/样式/tooltip 变了——「💻 代码」视图动作条的镜像
    # 按钮（MainWindow._sync_code_dev_actions）监听它保持与面板内按钮同一状态。
    button_state_changed = pyqtSignal()
    button_icon_changed = pyqtSignal()  # 动画帧只刷新镜像图标，避免重排整条动作栏。
    # 悬浮窗创建/重新显示（宿主借机推运行配置候选与勾选态）
    window_opened = pyqtSignal()
    # 悬浮窗「运行配置」卡（技能/工具临时选择）转发：list = 勾选清单、None = 恢复默认
    skills_applied = pyqtSignal(object)
    tools_applied = pyqtSignal(object)
    # 悬浮窗粘贴超长文本被吞掉 → 宿主落盘为文件并回填路径行
    attachment_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ai_window = None  # FloatingAIWindow
        from ui.components.ai_model_catalog import AIModelCatalog
        self._model_catalog = AIModelCatalog(self)
        self._execution_callback = None
        self._execution_scope = None
        self._assist_draft = None
        self._usage_timer = QTimer(self)
        self._usage_timer.setInterval(5000)
        self._usage_timer.timeout.connect(self._request_session_usage)
        self._usage_timer.start()
        # 在飞的 AI run id 集合（**计数制**：同项目可并发多条 run，谁结束只注销谁，
        # 不能像旧布尔那样把别人的「运行中」一起清掉）
        self._active_runs: set[str] = set()
        self._run_scopes = {}
        self._run_stops = {}
        self._prompt_runs = {}
        self._current_scope = None
        # 本面板对应的 AI client key（多项目并行：停止只停本项目）。
        # None = 未绑定，停止时停全部（兜底，兼容旧调用方）
        self._client_key = None
        # 已有一次停止在途（防抖：停止在后台线程执行期间，连点不再叠加线程）。
        # add_run 会复位它——停止期间用户又起了新 run，那个 run 必须还能停。
        self._stopping = False
        self._stop_done.connect(self._on_stop_done)
        self._status_timer = QTimer(self)  # 状态检查定时器
        self._status_timer.setInterval(2000)  # 每 2 秒检查一次
        self._status_timer.timeout.connect(self._check_running_status)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 会话管理按钮
        self.session_manage_btn = bind(QPushButton(), "📋 会话管理")
        bind(self.session_manage_btn, "管理 Claude 会话：查看、切换历史会话", 'toolTip')
        self.session_manage_btn.setStyleSheet(
            "background-color: #6c5ce7; color: white; font-weight: bold; "
            "padding: 6px 12px;"
        )
        self.session_manage_btn.clicked.connect(self._on_session_manage_clicked)
        layout.addWidget(self.session_manage_btn)

        self.ai_float_btn = bind(QPushButton(), "🤖 AI 协助")
        bind(self.ai_float_btn, "打开 AI 协助悬浮窗口", 'toolTip')
        self.ai_float_btn.setStyleSheet(
            "background-color: #10a37f; color: white; font-weight: bold; "
            "padding: 6px 16px;"
        )
        self.ai_float_btn.clicked.connect(self._on_ai_button_clicked)
        layout.addWidget(self.ai_float_btn)
        self.ai_float_btn.setIconSize(QSize(16, 16))
        self._button_animation = QVariantAnimation(self)
        self._button_animation.setStartValue(0)
        self._button_animation.setEndValue(12)
        self._button_animation.setDuration(960)
        self._button_animation.setLoopCount(-1)
        self._button_animation.valueChanged.connect(self._animate_button_icon)
        self.stop_btn = bind(QPushButton(), '⏹ 停止')
        self.stop_btn.setStyleSheet('background-color: #dc3545; color: white; padding: 6px 12px;')
        self.stop_btn.clicked.connect(self._stop_ai)
        self.stop_btn.hide()
        layout.addWidget(self.stop_btn)

    def insert_leading_widget(self, widget: QWidget) -> None:
        """把外部控件插到本面板最前（「📋 会话管理」左侧）。

        供宿主放与 AI 无关但同住一行的控件（如开始工作页的「源码/渲染切换」
        按钮）；AIAssistant 自身保持纯 UI、不认识编辑器。
        """
        self.layout().insertWidget(0, widget)

    # ---- 公共接口 ----

    def _request_session_usage(self):
        if self._ai_window and self._ai_window.isVisible():
            if self._execution_callback is not None:
                self._ai_window.session_tokens_label.setText(tr("围栏使用独立会话；发送后按该围栏的运行记录新建或续接。"))
                self._ai_window.compress_session_btn.setEnabled(False)
                return
            self.session_usage_requested.emit()

    def set_session_usage(self, text, tooltip='', can_compress=False):
        if self._ai_window and self._execution_callback is None:
            self._ai_window.session_tokens_label.setText(text)
            self._ai_window.session_tokens_label.setToolTip(tooltip)
            self._ai_window.compress_session_btn.setEnabled(can_compress and not self.is_running())

    def get_input(self) -> str:
        """获取悬浮窗口中的文本"""
        if self._ai_window and self._ai_window.isVisible():
            return self._ai_window.get_text().strip()
        return ""

    def use_task(self) -> bool:
        """是否将当前任务步骤内容作为用户提示词核心（悬浮窗口「使用任务」选择框）"""
        if self._ai_window and hasattr(self._ai_window, "is_use_task"):
            return self._ai_window.is_use_task()
        return True

    def use_task_list(self) -> bool:
        """是否把任务列表注入提示词（悬浮窗口「包含任务列表」选择框，无窗口时默认 True）"""
        if self._ai_window and hasattr(self._ai_window, "is_use_task_list"):
            return self._ai_window.is_use_task_list()
        return True

    def set_run_choices(self, skills, skills_picked, tools, tools_picked) -> None:
        """转发运行配置候选/勾选态到悬浮窗（窗口未创建时 no-op，window_opened 时宿主重推）。"""
        if self._ai_window and hasattr(self._ai_window, "set_run_choices"):
            self._ai_window.set_run_choices(skills, skills_picked, tools, tools_picked)

    def insert_at_cursor(self, text: str) -> None:
        """在悬浮窗输入框光标处插入文本（长粘贴落盘后的路径行回填）。"""
        if self._ai_window and hasattr(self._ai_window, "insert_at_cursor"):
            self._ai_window.insert_at_cursor(text)

    def set_model_choices(self, model: str, models, effort: str) -> None:
        if self._ai_window:
            self._ai_window.set_model_choices(model, models, effort)

    def set_model_context(self, project_dir, config):
        self._model_catalog.set_context(project_dir, config)

    def set_preset_choices(self, choices) -> None:
        """转发预设清单 [(key, label, 说明)] 到悬浮窗（窗口未创建时 no-op，window_opened 时宿主重推）。"""
        if self._ai_window and hasattr(self._ai_window, "set_preset_choices"):
            self._ai_window.set_preset_choices(choices)

    def get_run_options(self) -> dict:
        options = self._ai_window.get_run_options() if self._ai_window else {}
        scope = self._submission_scope()
        return {**options, **({'_assistant_scope': scope} if scope is not None else {})}

    def _submission_scope(self):
        if self._execution_callback is not None:
            if self._execution_scope is not None:
                return ('request', self._execution_scope)
            return ('request', self._current_scope, self._execution_title)
        return self._current_scope

    def set_codegraph_default(self, enabled: bool, scope: str = "") -> None:
        if self._ai_window:
            self._ai_window.set_codegraph_default(enabled, scope)

    def request_execution(self, title: str, on_confirm, *, scope=None) -> None:
        """始终显示协助窗；只有发送才把文本、权限和配置交给调用方。"""
        if not self._ensure_ai_window():
            return
        if self._execution_callback is None:
            self._assist_draft = self._ai_window.get_text()
        self._execution_callback = on_confirm
        self._execution_scope = scope
        self._execution_title = title
        self._ai_window.set_text("")
        self._ai_window.set_execution_target(title)
        self._show_ai_window()

    def clear_input(self) -> None:
        """清空悬浮窗口输入"""
        if self._ai_window:
            self._ai_window.set_text("")

    def set_client_key(self, key: str | None) -> None:
        """绑定本面板的 AI client key（多项目并行，随 workspace 设置）。

        停止按钮只停本项目的 client；None 表示未绑定（停止时停全部，兜底）。
        """
        self._client_key = key

    def set_scope(self, scope) -> None:
        """Select the task whose run state is displayed."""
        if scope != self._current_scope and self._execution_callback is not None:
            self._clear_execution_target()
        self._current_scope = scope
        self._refresh_running_state()

    def _visible_runs(self):
        return {rid for rid in self._active_runs
                if self._run_scopes.get(rid) == self._submission_scope()}

    def bind_prompt_run(self, run_id, *, scope, append, stop, label=''):
        self._prompt_runs[run_id] = (append, label or '当前任务')
        self.add_run(run_id, scope=scope, stop=stop)

    def add_run(self, run_id: str, scope=None, stop=None, *, stop_on_ui=False) -> None:
        """登记一条在飞的 AI run（普通 run 与流水线节点共用，由业务层调用）。

        **计数制而非布尔**：同项目允许并发 run，A 跑完不能把 B 还在跑时的按钮
        切回「🤖 AI 协助」——那会让用户失去停止入口（旧 ``set_running(False)``
        的病灶）。
        """
        if run_id:
            self._active_runs.add(run_id)
            self._run_scopes[run_id] = scope
            if stop is not None:
                # Orchestrators update Qt state synchronously and cancel their workers separately.
                self._run_stops[run_id] = (stop, stop_on_ui)
        # 新 run 登记 → 上一轮「停止中」状态已过期，允许再次停止
        self._stopping = False
        self._refresh_running_state()

    def remove_run(self, run_id: str) -> None:
        """注销一条已结束的 AI run（幂等）。"""
        self._active_runs.discard(run_id)
        self._run_scopes.pop(run_id, None)
        self._run_stops.pop(run_id, None)
        self._prompt_runs.pop(run_id, None)
        self._refresh_running_state()

    def clear_runs(self) -> None:
        """清空在飞登记（用户点了停止/强杀：该项目的 run 全被停掉）。"""
        self._active_runs.clear()
        self._run_scopes.clear()
        self._run_stops.clear()
        self._prompt_runs.clear()
        self._refresh_running_state()

    def is_running(self) -> bool:
        """是否还有在飞的 AI run（公开只读，供业务层做前置校验）"""
        return bool(self._active_runs)

    def trigger(self) -> None:
        """Open or hide the same composer while current work continues."""
        self._on_ai_button_clicked()

    # ---- 内部 ----

    def _ensure_ai_window(self) -> bool:
        if FloatingAIWindow is None:
            self.ai_output_signal.emit("[错误] FloatingAIWindow 模块未找到\n")
            return False

        if self._ai_window is None:
            self._ai_window = FloatingAIWindow(self)
            self._ai_window.compress_requested.connect(self.session_compress_requested.emit)
            self._ai_window.execute_requested.connect(
                self._on_execute_requested
            )
            self._ai_window.closed.connect(self._on_window_closed)
            self._ai_window.stop_requested.connect(self._stop_ai)
            # 运行配置卡（技能/工具临时选择）与长粘贴落盘的转发（创建时连接 → 链路恒在）
            self._ai_window.skills_applied.connect(self.skills_applied.emit)
            self._ai_window.tools_applied.connect(self.tools_applied.emit)
            self._ai_window.long_paste.connect(self.attachment_requested.emit)
            self._ai_window.provider_changed.connect(lambda _provider: self._request_session_usage())
            self._ai_window.provider_changed.connect(lambda _provider: self._model_catalog.refresh())
            self._ai_window.model_refresh_requested.connect(lambda: self._model_catalog.refresh(force=True))
        return True

    def _show_ai_window(self) -> None:
        self._ai_window.show()
        self._center_ai_window()
        self._ai_window.raise_()
        self._ai_window.activateWindow()
        self._set_active(True)
        self._refresh_running_state()
        self.window_opened.emit()
        self._request_session_usage()

    def _clear_execution_target(self) -> None:
        """恢复任务输入，不中断已启动的执行。"""
        self._execution_callback = None
        self._execution_scope = None
        self._execution_title = ''
        if self._ai_window:
            self._ai_window.set_execution_target()
            if self._assist_draft is not None:
                self._ai_window.set_text(self._assist_draft)
                self._assist_draft = None

    def _on_window_closed(self) -> None:
        # 围栏请求只属于这次弹窗。文件等独立窗口仍可重开后追加到在跑的任务。
        if self._execution_scope is not None or (self._execution_callback is not None and not self._visible_runs()):
            self._clear_execution_target()
            self._refresh_running_state()
        else:
            self._set_active(False)

    def _toggle_ai_window(self) -> None:
        if not self._ensure_ai_window():
            return
        if self._ai_window.isVisible():
            self._ai_window._on_close()
        else:
            self._show_ai_window()

    def _center_ai_window(self) -> None:
        """在主窗口中央显示，并限制在当前屏幕的可用区域内。"""
        parent = self.window()
        available = parent.screen().availableGeometry()
        self._ai_window.resize(min(self._ai_window.width(), available.width()),
                               min(self._ai_window.height(), available.height()))
        frame = self._ai_window.frameGeometry()
        frame.moveCenter(parent.frameGeometry().center())
        x = max(available.left(), min(frame.left(), available.right() - frame.width() + 1))
        y = max(available.top(), min(frame.top(), available.bottom() - frame.height() + 1))
        self._ai_window.move(x, y)

    def _on_execute_requested(self, text: str) -> None:
        """处理执行请求，发射 ai_run_requested 信号（携带选择的权限模式）"""
        permission_mode = "acceptEdits"
        if self._ai_window and hasattr(self._ai_window, "get_selected_permission_mode"):
            permission_mode = self._ai_window.get_selected_permission_mode()
        target = self._ai_window.append_target.currentData() if self._ai_window else None
        if text.strip() and not text.lstrip().startswith('/') and target in self._prompt_runs:
            append, _label = self._prompt_runs[target]
            if append(text):
                return
            self.remove_run(target)  # Completion raced with Send; start a normal follow-up below.
        callback = self._execution_callback
        if callback is not None:
            callback(text, permission_mode, self.get_run_options())
        else:
            self.ai_run_requested.emit(text, permission_mode)

    def _set_active(self, active: bool) -> None:
        """设置悬浮窗口激活状态（按钮样式切换）。
        AI 运行时优先保留动画图标，停止使用独立按钮。"""
        if self._visible_runs():
            return
        if active:
            bind(self.ai_float_btn, "🤖 AI 协助 ✓")
            self.ai_float_btn.setStyleSheet(
                "background-color: #2d2d44; color: #10a37f; "
                "font-weight: bold; padding: 6px 16px;"
            )
        else:
            bind(self.ai_float_btn, "🤖 AI 协助")
            self.ai_float_btn.setStyleSheet(
                "background-color: #10a37f; color: white; "
                "font-weight: bold; padding: 6px 16px;"
            )
        self.button_state_changed.emit()

    def _on_ai_button_clicked(self) -> None:
        """The AI button always opens input; stopping has its own button."""
        if self._execution_scope is not None:
            # 围栏确认窗尚未关闭时，直接切回普通任务，不能沿用围栏的发送目标。
            self._clear_execution_target()
            self._show_ai_window()
            return
        self._toggle_ai_window()

    def _on_session_manage_clicked(self) -> None:
        """会话管理按钮点击处理：发射信号让业务层打开会话管理窗口"""
        self.session_manage_requested.emit()

    def _stop_ai(self) -> None:
        """停止（**非阻塞，勿回退成 UI 线程同步调用**）。

        ``ClaudeAIClient.stop()`` 是 interrupt → join(5) → 强断 → join(5)，最坏
        ~10 秒（join 超时后它自己会升级为 ``_force_disconnect`` 强断，杀掉 CLI
        子进程——无需单独的强杀入口）；在 UI 线程同步调（旧实现）会把整个窗口
        冻住——用户看到的就是「无法停止」。故分两步：
        ① **同步**清登记 + ``run_stopped``——业务层（串行执行器）当下就中止，
           按钮立即恢复常态；
        ② client 的实际停止放后台 daemon 线程，结果经 ``_stop_done`` 信号
           （跨线程自动排队）回报到 UI 线程。
        """
        if self._stopping:
            return  # 已有一次停止在途，防抖
        self._stopping = True
        if self._execution_scope is None:
            self.run_stop_requested.emit()
        selected = self._visible_runs()
        stops = [self._run_stops[rid] for rid in selected if rid in self._run_stops]
        scoped = self._submission_scope() is not None or bool(self._prompt_runs)
        for rid in selected:
            self.remove_run(rid)
        # Orchestrator stop changes the state before a cancelled node can deliver a success callback.
        if not scoped:
            self.run_stopped.emit()
        ui_stopped = False
        worker_stops = []
        if scoped:
            for stop, on_ui in stops:
                if not on_ui:
                    worker_stops.append(stop)
                    continue
                try:
                    ui_stopped = stop() is not False or ui_stopped
                except Exception:
                    pass
        if scoped and not worker_stops:
            self._on_stop_done(ui_stopped)
            return
        self.ai_output_signal.emit("\n⏹️ 正在停止 AI...\n")
        key = self._client_key

        def _do_stop() -> None:
            try:
                from core.ai_module import stop_claude
                if scoped:
                    ok = any([stop() is not False for stop in worker_stops]) or ui_stopped
                else:
                    ok = stop_claude(key)
            except Exception:  # noqa: BLE001  停止失败也要回报并解除防抖
                ok = ui_stopped
            try:
                self._stop_done.emit(bool(ok))
            except RuntimeError:
                pass  # The panel has already been closed.

        threading.Thread(target=_do_stop, daemon=True).start()

    def _on_stop_done(self, ok: bool) -> None:
        """后台停止线程的结果回报（UI 线程）：解除防抖 + 输出一行结果。"""
        self._stopping = False
        self.ai_output_signal.emit(
            f"⏹️ 停止{'成功' if ok else '失败（可能已结束，或稍后自动强断）'}\n")

    def _check_running_status(self) -> None:
        """定时检查 AI 实际运行状态，同步按钮显示"""
        if not self._active_runs:
            return
        # 如果标记为运行中，但实际进程已结束，恢复状态
        # 注意：这里不再直接调用 is_claude_running()，由业务层控制
        # 如果业务层没有重置状态，这里自动重置
        # （可选：发射信号让业务层检查）

    def _refresh_running_state(self) -> None:
        """按在飞 run 数刷新按钮态（唯一入口，勿绕过它直接 _set_running）。"""
        self._set_running(bool(self._visible_runs()))
        if self._ai_window:
            self._ai_window.set_append_targets([(rid, label) for rid, (_append, label) in self._prompt_runs.items()
                                               if rid in self._visible_runs()])
        if self._ai_window and self._active_runs:
            self._ai_window.compress_session_btn.setEnabled(False)
        self._request_session_usage()

    def _set_running(self, running: bool) -> None:
        """按给定状态切换按钮显示（调用方须保证状态是从 ``_active_runs`` 派生的）。"""
        if running:
            bind(self.ai_float_btn, "AI 协助")
            bind(self.ai_float_btn, "打开输入框追加任务，当前任务继续执行", 'toolTip')
            self.ai_float_btn.setStyleSheet(
                "background-color: #1f6feb; color: white; font-weight: bold; "
                "padding: 6px 16px;"
            )
            self._status_timer.start()
            if self._button_animation.state() != QVariantAnimation.State.Running:
                self._animate_button_icon(0)
                self._button_animation.start()
        else:
            self._button_animation.stop()
            self.ai_float_btn.setIcon(QIcon())
            bind(self.ai_float_btn, "🤖 AI 协助")
            bind(self.ai_float_btn, "打开 AI 协助悬浮窗口", 'toolTip')
            self.ai_float_btn.setStyleSheet(
                "background-color: #10a37f; color: white; font-weight: bold; "
                "padding: 6px 16px;"
            )
            self._status_timer.stop()
        self.stop_btn.setVisible(running)
        if self._ai_window:
            self._ai_window.set_running(running)
        self.button_state_changed.emit()

    def _animate_button_icon(self, frame: int) -> None:
        """用 Qt 原生动画时钟转动小圆环，不改变按钮文字和宽度。"""
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ring = QRectF(4, 4, 24, 24)
        painter.setPen(QPen(QColor(255, 255, 255, 65), 3))
        painter.drawEllipse(ring)
        painter.setPen(QPen(Qt.GlobalColor.white, 3, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap))
        painter.drawArc(ring, -int(frame) * 30 * 16, 100 * 16)
        painter.end()
        self.ai_float_btn.setIcon(QIcon(pixmap))
        self.button_icon_changed.emit()
