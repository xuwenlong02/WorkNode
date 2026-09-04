"""AI 协助组件 — 纯 UI 控件，不包含业务逻辑

通过信号槽机制与外部通信：
- ai_run_requested: 请求执行 AI（携带用户输入文本）
- ai_output_signal: 流式输出（给主窗口显示）
- tool_placeholder_signal: 工具调用占位符
- tool_result_signal: 工具结果
"""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from PyQt6.QtCore import pyqtSignal, QTimer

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

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ai_window = None  # FloatingAIWindow
        self._is_running = False  # AI 是否正在运行
        # 本面板对应的 AI client key（多项目并行：停止只停本项目）。
        # None = 未绑定，停止时停全部（兜底，兼容旧调用方）
        self._client_key = None
        self._status_timer = QTimer(self)  # 状态检查定时器
        self._status_timer.setInterval(2000)  # 每 2 秒检查一次
        self._status_timer.timeout.connect(self._check_running_status)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # 会话管理按钮
        self.session_manage_btn = QPushButton("📋 会话管理")
        self.session_manage_btn.setToolTip("管理 Claude 会话：查看、切换历史会话")
        self.session_manage_btn.setStyleSheet(
            "background-color: #6c5ce7; color: white; font-weight: bold; "
            "padding: 6px 12px;"
        )
        self.session_manage_btn.clicked.connect(self._on_session_manage_clicked)
        layout.addWidget(self.session_manage_btn)

        self.ai_float_btn = QPushButton("🤖 AI 协助")
        self.ai_float_btn.setToolTip("打开 AI 协助悬浮窗口")
        self.ai_float_btn.setStyleSheet(
            "background-color: #10a37f; color: white; font-weight: bold; "
            "padding: 6px 16px;"
        )
        self.ai_float_btn.clicked.connect(self._on_ai_button_clicked)
        layout.addWidget(self.ai_float_btn)

        # 强制停止按钮：运行时显示，温和停止无效时手动强杀进程树
        self.force_stop_btn = QPushButton("💀 强制停止")
        self.force_stop_btn.setToolTip("温和停止无效时使用，强制杀掉 Claude 及其子进程")
        self.force_stop_btn.setStyleSheet(
            "background-color: #c0392b; color: white; font-weight: bold; "
            "padding: 6px 10px;"
        )
        self.force_stop_btn.clicked.connect(self._on_force_stop_clicked)
        self.force_stop_btn.setVisible(True)  # 始终可见，随时可强制停止
        layout.addWidget(self.force_stop_btn)

    # ---- 公共接口 ----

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

    def clear_input(self) -> None:
        """清空悬浮窗口输入"""
        if self._ai_window:
            self._ai_window.set_text("")

    def set_client_key(self, key: str | None) -> None:
        """绑定本面板的 AI client key（多项目并行，随 workspace 设置）。

        停止按钮只停本项目的 client；None 表示未绑定（停止时停全部，兜底）。
        """
        self._client_key = key

    def set_running(self, running: bool) -> None:
        """设置 AI 运行状态（由业务层调用）"""
        self._set_running(running)

    # ---- 内部 ----

    def _toggle_ai_window(self) -> None:
        if FloatingAIWindow is None:
            self.ai_output_signal.emit("[错误] FloatingAIWindow 模块未找到\n")
            return

        if self._ai_window is None:
            self._ai_window = FloatingAIWindow(self)
            self._ai_window.execute_requested.connect(
                self._on_execute_requested
            )
            self._ai_window.closed.connect(lambda: self._set_active(False))
            parent = self.window()
            if parent:
                pos = parent.pos()
                self._ai_window.move(
                    pos.x() + parent.width() - 420,
                    pos.y() + parent.height() - 400,
                )
            self._ai_window.show()
            self._set_active(True)
        elif self._ai_window.isVisible():
            self._ai_window.hide()
            self._set_active(False)
        else:
            self._ai_window.show()
            self._ai_window.raise_()
            self._set_active(True)

    def _on_execute_requested(self, text: str) -> None:
        """处理执行请求，发射 ai_run_requested 信号（携带选择的权限模式）"""
        print(f"[DEBUG] AIAssistant._on_execute_requested: {text[:50]}...")
        permission_mode = "acceptEdits"
        if self._ai_window and hasattr(self._ai_window, "get_selected_permission_mode"):
            permission_mode = self._ai_window.get_selected_permission_mode()
        self.ai_run_requested.emit(text, permission_mode)

    def _set_active(self, active: bool) -> None:
        """设置悬浮窗口激活状态（按钮样式切换）。
        注意：AI 运行时会覆盖此状态，显示停止按钮。"""
        if self._is_running:
            # AI 运行时，保持停止按钮状态
            return
        if active:
            self.ai_float_btn.setText("🤖 AI 协助 ✓")
            self.ai_float_btn.setStyleSheet(
                "background-color: #2d2d44; color: #10a37f; "
                "font-weight: bold; padding: 6px 16px;"
            )
        else:
            self.ai_float_btn.setText("🤖 AI 协助")
            self.ai_float_btn.setStyleSheet(
                "background-color: #10a37f; color: white; "
                "font-weight: bold; padding: 6px 16px;"
            )

    def _on_ai_button_clicked(self) -> None:
        """AI 按钮点击处理：运行中则温和停止，否则切换悬浮窗口"""
        if self._is_running:
            # 正在运行，温和停止（先 terminate，超时才 kill 单进程）。
            # 只停本项目的 client（多项目并行，其它项目不受影响）
            from core.ai_module import stop_claude
            self.ai_output_signal.emit("\n⏹️ 正在停止 AI...\n")
            stopped = stop_claude(self._client_key)
            self.ai_output_signal.emit(
                f"⏹️ 停止{'成功' if stopped else '失败（可能已结束，可点 💀强制停止）'}\n"
            )
            self._set_running(False)
        else:
            # 未运行，切换悬浮窗口
            self._toggle_ai_window()

    def _on_session_manage_clicked(self) -> None:
        """会话管理按钮点击处理：发射信号让业务层打开会话管理窗口"""
        self.session_manage_requested.emit()

    def _on_force_stop_clicked(self) -> None:
        """强制停止按钮：杀掉整个进程树（含 Node 子进程）"""
        from core.ai_module import force_kill_claude
        self.ai_output_signal.emit("\n💀 强制停止：杀掉 Claude 及所有子进程...\n")
        killed = force_kill_claude(self._client_key)
        self.ai_output_signal.emit(f"💀 强制停止{'完成' if killed else '失败（无进程可停）'}\n")
        self._set_running(False)

    def _check_running_status(self) -> None:
        """定时检查 AI 实际运行状态，同步按钮显示"""
        if not self._is_running:
            return
        # 如果标记为运行中，但实际进程已结束，恢复状态
        # 注意：这里不再直接调用 is_claude_running()，由业务层控制
        # 如果业务层没有重置状态，这里自动重置
        # （可选：发射信号让业务层检查）

    def _set_running(self, running: bool) -> None:
        """设置 AI 运行状态，更新按钮显示。

        强制停止按钮始终可见（无法可靠判断进程是否真停，保留兜底入口）。
        """
        self._is_running = running
        # 强制停止按钮始终可见，用户随时可点
        self.force_stop_btn.setVisible(True)
        if running:
            self.ai_float_btn.setText("⏹️ 停止 AI")
            self.ai_float_btn.setToolTip("点击温和停止 AI（失败再用 💀强制停止）")
            self.ai_float_btn.setStyleSheet(
                "background-color: #dc3545; color: white; font-weight: bold; "
                "padding: 6px 16px;"
            )
            self._status_timer.start()
        else:
            self.ai_float_btn.setText("🤖 AI 协助")
            self.ai_float_btn.setToolTip("打开 AI 协助悬浮窗口")
            self.ai_float_btn.setStyleSheet(
                "background-color: #10a37f; color: white; font-weight: bold; "
                "padding: 6px 16px;"
            )
            self._status_timer.stop()
