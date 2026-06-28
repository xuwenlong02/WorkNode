"""AI 协助组件 — 命令解析、提示词构建、Claude 调用协调"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QDialog,
    QLabel, QListWidget, QListWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer

from models.data_models import WorkStep, Project
from core.ai_module import run_claude, stop_claude, is_claude_running
from config.settings import load_settings

try:
    from ui.floating_ai_window import FloatingAIWindow
except ImportError:
    FloatingAIWindow = None


_SLASH_COMMANDS = {
    "/init": "init",
    "/compact": "compact",
    "/clear": "clear",
    "/cost": "cost",
    "/memory": "memory",
    "/help": "help",
    "/model": "model",
}


class AIAssistant(QWidget):
    """AI 协助面板：悬浮窗口开关 + 提示词构建 + Claude 调用"""

    ai_output_signal = pyqtSignal(str)  # 流式输出（给主窗口显示）
    ai_run_requested = pyqtSignal(str)  # 请求执行 AI（携带用户输入文本）
    tool_placeholder_signal = pyqtSignal(str, str)  # 工具调用占位符 (tool_id, summary)
    tool_result_signal = pyqtSignal(str, str, str, bool, bool)  # 工具结果 (tool_id, content, summary, is_error, expanded)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ai_window = None  # FloatingAIWindow
        self._is_running = False  # AI 是否正在运行
        self._status_timer = QTimer(self)  # 状态检查定时器
        self._status_timer.setInterval(2000)  # 每 2 秒检查一次
        self._status_timer.timeout.connect(self._check_running_status)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.ai_float_btn = QPushButton("🤖 AI 协助")
        self.ai_float_btn.setToolTip("打开 AI 协助悬浮窗口")
        self.ai_float_btn.setStyleSheet(
            "background-color: #10a37f; color: white; font-weight: bold; "
            "padding: 6px 16px;"
        )
        self.ai_float_btn.clicked.connect(self._on_ai_button_clicked)
        layout.addWidget(self.ai_float_btn)

    # ---- 公共接口 ----

    def get_input(self) -> str:
        """获取悬浮窗口中的文本"""
        if self._ai_window and self._ai_window.isVisible():
            return self._ai_window.get_text().strip()
        return ""

    def clear_input(self) -> None:
        if self._ai_window:
            self._ai_window.set_text("")

    def run(
        self,
        user_input: str,
        current_step: WorkStep | None,
        editor_text: str,
        project: Project | None,
        session_id: str | None,
        session_started: bool,
        ai_output_handler,
    ) -> tuple[bool, bool]:
        """运行 AI 协助。

        Returns:
            (started, used_resume): started 表示已启动进程；used_resume 表示
            本次调用使用了 --resume（调用方据此更新 session_started 状态）。
        """
        if not current_step:
            return False, False

        settings = load_settings()
        clean_prompt, extra_args = self._parse_command(user_input)

        # 特殊命令
        if extra_args.get("help"):
            help_text = (
                "\n=== AI 命令帮助 ===\n"
                "/init       - 重新扫描项目，生成 CLAUDE.md\n"
                "/model <名>  - 切换模型 (sonnet/opus/haiku)\n"
                "/compact    - 压缩对话历史以节省上下文\n"
                "/clear      - 清空当前 AI 输出\n"
                "/cost       - 查看当前会话 token 用量\n"
                "/memory     - 编辑项目 CLAUDE.md\n"
                "/help       - 显示此帮助\n"
                "Shift+Enter 换行，Enter 执行\n"
                "========================\n\n"
            )
            ai_output_handler(help_text)
            self.clear_input()
            return False, False

        if extra_args.get("clear"):
            ai_output_handler("\n=== AI 输出已清空 ===\n\n")
            self.clear_input()
            return False, False

        if extra_args.get("model") and not clean_prompt and not editor_text:
            ai_output_handler(
                f"\n=== 已切换模型: {extra_args['model']} ===\n"
            )
            return False, False

        # 构建提示词
        scope_title = "整个项目" if current_step.level == 0 else current_step.title

        prompt_parts = []
        # 1. 用户输入
        if clean_prompt:
            prompt_parts.append(clean_prompt)
        else:
            prompt_parts.append(
                "请分析上述工作内容，提供详细的实现方案、代码或文档。"
                "如果有代码需要修改，请给出完整的修改说明和代码片段。"
            )

        # 2. 当前工作步骤上下文
        prompt_parts.append(f"\n--- 当前工作步骤: {scope_title} ---")
        if editor_text:
            prompt_parts.append(self._process_step_content(editor_text, settings, project))
        else:
            prompt_parts.append("（无详细工作内容）")

        # 3. 项目信息
        if project:
            prompt_parts.append(f"\n--- 项目信息 ---")
            prompt_parts.append(f"项目名称: {project.name}")
            prompt_parts.append(f"项目路径: {project.local_path}")
            if project.url:
                prompt_parts.append(f"Git URL: {project.url}")

        # 4. 可用资源路径
        prompt_parts.append("\n--- 可用资源路径 ---")
        resource_paths = []
        for path_attr in ("skill_path", "knowledge_path", "lesson_path"):
            p = getattr(settings, path_attr, "")
            if p and os.path.isdir(p):
                resource_paths.append(f"  {path_attr}: {p}")
        if resource_paths:
            prompt_parts.extend(resource_paths)
        else:
            prompt_parts.append("  （未配置）")

        # 5. 约束：禁止 AI 读取 schedule.md（仅非 init 命令时）
        if not extra_args.get("init"):
            prompt_parts.append("\n--- 重要约束 ---")
            prompt_parts.append("⚠️ 禁止读取 schedule.md 文件。")
            prompt_parts.append("⚠️ 当前工作步骤的内容已在上方提供，请勿尝试读取该文件。")
            prompt_parts.append("⚠️ 如有需要，请基于已提供的工作步骤内容进行分析。")

        full_prompt = "\n".join(prompt_parts)

        # 构建 add_dirs（知识库、技能库、经验库）
        add_dirs: list[str] = []
        for path_attr in ("knowledge_path", "skill_path", "lesson_path"):
            p = getattr(settings, path_attr, "")
            if p and os.path.isdir(p):
                add_dirs.append(p)

        self.clear_input()

        ai_output_handler(f"\n{'='*60}\n")
        ai_output_handler("【发送给 AI 的完整提示词】\n\n")
        ai_output_handler(full_prompt)
        ai_output_handler(f"\n{'='*60}\n\n")
        ai_output_handler(f"=== AI 开始处理: {scope_title} ===\n")

        resume = session_started and bool(session_id)
        extra_run_args: dict = {}
        if extra_args.get("model"):
            extra_run_args["model"] = extra_args["model"]
        if extra_args.get("compact"):
            extra_run_args["compact"] = True
        if extra_args.get("init"):
            extra_run_args["init"] = True

        # 状态去重追踪器
        status_tracker = {"last_status": None, "has_output": False}

        # 工具调用跟踪：{tool_id: summary}
        _tool_summaries: dict[str, str] = {}

        def _on_output(text: str) -> None:
            status_tracker["has_output"] = True
            # 处理工具调用标记 [TOOL_USE:...]
            import re
            tool_use_match = re.search(r'\[TOOL_USE:([^\]]+)\](.+)', text)
            if tool_use_match:
                tool_id = tool_use_match.group(1)
                summary = tool_use_match.group(2).strip()
                _tool_summaries[tool_id] = summary
                # 发射信号，由上层调用 append_tool_placeholder
                self.tool_placeholder_signal.emit(tool_id, summary)
                return
            # 处理工具结果标记 [TOOL_RESULT:...]
            tool_result_match = re.search(r'\[TOOL_RESULT:([^\]]+)\](.+)', text, re.DOTALL)
            if tool_result_match:
                tool_id = tool_result_match.group(1)
                result_lines = tool_result_match.group(2).split('\n', 1)
                status_icon = result_lines[0] if result_lines else "✅"
                result_content = result_lines[1] if len(result_lines) > 1 else ""
                summary = _tool_summaries.get(tool_id, tool_id)
                is_error = status_icon == "❌"
                # 从跟踪字典中移除
                if tool_id in _tool_summaries:
                    del _tool_summaries[tool_id]
                # 发射信号，由上层调用 append_tool_result
                self.tool_result_signal.emit(tool_id, result_content, summary, is_error, True)
                return
            ai_output_handler(text)

        def _on_status(status: str) -> None:
            # 状态去重：如果连续状态一样，且中间没有输出，则跳过
            if status == status_tracker["last_status"] and not status_tracker["has_output"]:
                return
            status_tracker["last_status"] = status
            status_tracker["has_output"] = False
            # 使用图标+文字显示状态
            status_icons = {
                "requesting": "⏳ 请求中...",
                "thinking": "💭 思考中...",
                "streaming": "📝 输出中...",
                "tool_call": "🔧 调用工具...",
                "tool_result": "✅ 工具返回...",
                "completed": "✅ 完成",
                "error": "❌ 错误",
            }
            display = status_icons.get(status, f"🔄 {status}")
            ai_output_handler(f"[{display}]\n")

        def _on_usage(usage: dict) -> None:
            # 美化 usage 输出
            if not isinstance(usage, dict):
                return
            parts = []
            if "input_tokens" in usage:
                parts.append(f"输入: {usage['input_tokens']:,} tokens")
            if "output_tokens" in usage:
                parts.append(f"输出: {usage['output_tokens']:,} tokens")
            if "cache_read_input_tokens" in usage:
                parts.append(f"缓存读取: {usage['cache_read_input_tokens']:,} tokens")
            if "cache_creation_input_tokens" in usage:
                parts.append(f"缓存创建: {usage['cache_creation_input_tokens']:,} tokens")
            if parts:
                ai_output_handler(f"\n📊 用量统计 — {' | '.join(parts)}\n")

        # 标记 AI 开始运行
        self._set_running(True)

        def _on_finished(code: int) -> None:
            ai_output_handler(f"\n=== AI 完成 (退出码: {code}) ===\n")
            self._set_running(False)

        # 工作步骤内容已通过 editor_text 传入 full_prompt
        # 非 init 模式下，提示词中已明确禁止 AI 读取 schedule.md
        run_claude(
            full_prompt,
            session_id=session_id,
            resume=resume,
            on_output=_on_output,
            on_error=lambda e: ai_output_handler(f"[错误] {e}"),
            on_finished=_on_finished,
            on_session_id=lambda sid: ai_output_handler(f"[session_id] {sid}\n"),
            on_status=_on_status,
            on_usage=_on_usage,
            cwd=project.local_path if project else None,
            add_dirs=add_dirs,
            **extra_run_args,
        )
        return True, resume

    # ---- 内部 ----

    def _parse_command(self, text: str) -> tuple[str, dict]:
        """解析 / 命令，返回 (clean_prompt, extra_args)"""
        lines = text.splitlines()
        extra_args: dict = {}
        clean_lines: list[str] = []
        unknown_commands: list[str] = []

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("/"):
                parts = stripped.split(None, 1)
                cmd = parts[0].lower()
                arg = parts[1] if len(parts) > 1 else ""

                if cmd == "/model":
                    extra_args["model"] = arg or "sonnet"
                elif cmd in _SLASH_COMMANDS:
                    extra_args[_SLASH_COMMANDS[cmd]] = True
                else:
                    # 未知命令：保留为普通文本（用户可能想发送给 AI）
                    clean_lines.append(line)
            else:
                clean_lines.append(line)

        return "\n".join(clean_lines), extra_args

    def _process_step_content(self, text: str, settings, project) -> str:
        """处理 @SKILLS / @OUTPUT 等标记，为 AI 构建上下文"""
        lines = text.splitlines()
        result: list[str] = []
        output_files: list[str] = []

        for line in lines:
            stripped = line.strip()

            if stripped.upper().startswith("@SKILLS"):
                skills_str = stripped[7:].strip()
                skill_path = getattr(settings, "skill_path", "")
                if skills_str and skill_path:
                    entries = []
                    for s in skills_str.split(","):
                        s = s.strip()
                        if s:
                            entries.append(
                                f"{s}: {os.path.join(skill_path, f'{s}.md')}"
                            )
                    if entries:
                        result.append("相关技能：")
                        result.extend(f"  {e}" for e in entries)
                continue

            if stripped.upper().startswith("@OUTPUT"):
                name = stripped[7:].strip()
                if name:
                    output_files.append(name)
                continue

            if stripped.startswith("@"):
                continue

            result.append(line)

        if output_files and project and project.local_path:
            result.append("\n请将输出结果保存到以下文件：")
            for name in output_files:
                result.append(
                    f"  {os.path.join(project.local_path, '.workbuddy', f'{name}.md')}"
                )

        return "\n".join(result)

    def _toggle_ai_window(self) -> None:
        if FloatingAIWindow is None:
            self.ai_output_signal.emit("[错误] FloatingAIWindow 模块未找到\n")
            return

        if self._ai_window is None:
            self._ai_window = FloatingAIWindow(self)
            self._ai_window.execute_requested.connect(
                self.ai_run_requested.emit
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
        """AI 按钮点击处理：运行中则停止，否则切换悬浮窗口"""
        if self._is_running:
            # 正在运行，点击则停止
            stopped = stop_claude()
            if stopped:
                self.ai_output_signal.emit("\n⏹️ AI 已强制停止\n")
            self._set_running(False)
        else:
            # 未运行，切换悬浮窗口
            self._toggle_ai_window()

    def _check_running_status(self) -> None:
        """定时检查 AI 实际运行状态，同步按钮显示"""
        if not self._is_running:
            return
        # 如果标记为运行中，但实际进程已结束，恢复状态
        if not is_claude_running():
            self._set_running(False)

    def _set_running(self, running: bool) -> None:
        """设置 AI 运行状态，更新按钮显示"""
        self._is_running = running
        if running:
            self.ai_float_btn.setText("⏹️ 停止 AI")
            self.ai_float_btn.setToolTip("点击强制停止 AI")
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

    def _show_model_selector(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("选择 AI 模型")
        dialog.resize(350, 250)
        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.addWidget(QLabel("请选择要切换的模型:"))

        lw = QListWidget()
        models = [
            ("sonnet", "Claude Sonnet (默认，平衡速度和质量)"),
            ("opus", "Claude Opus (最强能力，适合复杂任务)"),
            ("haiku", "Claude Haiku (最快，适合简单任务)"),
        ]
        for mid, desc in models:
            item = QListWidgetItem(f"{mid}\n  {desc}")
            item.setData(Qt.ItemDataRole.UserRole, mid)
            lw.addItem(item)
        lw.setCurrentRow(0)
        dlg_layout.addWidget(lw)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok = QPushButton("确定")
        cancel = QPushButton("取消")
        btn_row.addWidget(ok)
        btn_row.addWidget(cancel)
        dlg_layout.addLayout(btn_row)

        ok.clicked.connect(dialog.accept)
        cancel.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            sel = lw.currentItem()
            if sel:
                model = sel.data(Qt.ItemDataRole.UserRole)
                self.ai_output_signal.emit(
                    f"\n=== 已切换模型: {model} ===\n"
                )
                if self._ai_window:
                    self._ai_window.set_text(f"/model {model}")
