"""开始工作界面"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QSplitter, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QProcess

from models.data_models import Project, WorkStep, WorkStatus
from core.project_manager import (
    load_project, clone_project_repo,
)
from config.settings import load_settings

from ui.components.work_tree_widget import WorkTreeWidget
from ui.components.schedule_editor import ScheduleEditor
from ui.components.ai_assistant import AIAssistant
from utils.helpers import to_posix_path
from core.task_list import (
    parse_task_sections,
    parse_tasklist_fences,
    render_tasks_for_ai,
    strip_task_sections,
)
from core.session_context import consume_inherited_context
import core.ai_config as ai_config
from core.ai_module import stop_claude
from core.ai_module.constants import (
    MAX_INPUT_TOKENS,
    clip_to_tokens,
    estimate_tokens,
)

# 各可注入大段的 token 预算（背景段优先裁剪，避免把核心步骤内容挤出窗口）。
# 均为保守上限（本地实测中文每字≈1 token），仅对真正巨大的内容才触发。
_STEP_CONTENT_TOKEN_BUDGET = 30_000
_TASKS_SECTION_TOKEN_BUDGET = 10_000
_PROJECT_SPEC_TOKEN_BUDGET = 4_000
_INHERITED_CONTEXT_TOKEN_BUDGET = 5_000


class StartWorkPanel(QWidget):
    """开始工作界面（一个项目一个实例）— 组合 WorkTreeWidget、ScheduleEditor、AIAssistant

    多项目并行（勿回退）：面板构造即绑定项目（不再有项目下拉框，项目切换
    由「开始工作」页的 Tab 完成——每项目一个 Tab，各自独立的 AI client/
    输出/终端/编辑器）。新建项目入口在 ProjectPickerPage（第 0 个固定 Tab）。
    """

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, project_name: str, main_window=None, parent=None):
        super().__init__(parent)
        self._project: Project | None = None
        self._ai_session_started: bool = False
        self._fork_source_session_id: str | None = None  # 分叉源会话（下次 AI 调用从其继承历史）
        self._force_new_session: bool = False  # 摘要续接：下次 AI 调用强制新建会话（仅带继承结论）
        # MainWindow 由构造注入（不再爬父链——面板不再处于固定层级）
        self._main_window = main_window
        # 所属 workspace（MainWindow._create_workspace 后回填，见 set_workspace）
        self._workspace = None
        self._bound_project_name = project_name
        self._setup_ui()
        self._load_initial_project(project_name)

    # ============================================================
    # UI 构建
    # ============================================================

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- 顶部：项目信息 + 项目级操作（主题 QSS 的 #startBanner 提供配色）----
        top_widget = QWidget()
        top_widget.setObjectName("startBanner")
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(10, 6, 10, 6)
        self.project_label = QLabel(f"📁 {self._bound_project_name}")
        self.project_label.setObjectName("startBannerTitle")
        top_layout.addWidget(self.project_label)

        top_layout.addStretch()

        self.update_repo_btn = QPushButton("🔄 扫描项目")
        self.update_repo_btn.setToolTip("执行 /init 扫描项目代码并更新 CLAUDE.md")
        self.update_repo_btn.clicked.connect(self._update_project_repo)
        top_layout.addWidget(self.update_repo_btn)

        # 每项目 AI 配置入口：编辑 <项目>/.workbuddy/settings.yaml
        self.ai_config_btn = QPushButton("⚙️ AI 配置")
        self.ai_config_btn.setToolTip("编辑本项目 AI 配置（模型/工具权限/提示词/环境变量等）")
        self.ai_config_btn.clicked.connect(self._on_ai_config)
        top_layout.addWidget(self.ai_config_btn)

        layout.addWidget(top_widget)

        # ---- 中间：分割器（左侧树 + 右侧编辑区） ----
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：工作树
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("工作流程"))

        self.work_tree = WorkTreeWidget()
        self.work_tree.step_clicked.connect(self._on_step_clicked)
        left_layout.addWidget(self.work_tree)
        splitter.addWidget(left_widget)

        # 右侧：编辑区 + AI 按钮
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        self.editor = ScheduleEditor()
        self.editor.saved.connect(self._on_step_saved)
        self.editor.log_message.connect(self.log_signal.emit)
        self.editor.detail_preview.execute_command.connect(
            self._on_preview_execute_command
        )
        # AI 协助按钮嵌入编辑器按钮栏
        self.ai_assistant = AIAssistant()
        self.ai_assistant.ai_output_signal.connect(self.ai_output_signal.emit)
        self.ai_assistant.ai_run_requested.connect(self._run_ai_with_prompt)
        self.ai_assistant.session_manage_requested.connect(self._on_session_manage_requested)
        self.editor.add_ai_button(self.ai_assistant)

        right_layout.addWidget(self.editor, 1)

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 500])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

    # ============================================================
    # 项目绑定（构造即加载，项目不再随面板切换）
    # ============================================================

    def _load_initial_project(self, name: str) -> None:
        """构造时加载绑定的项目（一 Tab 一项目，此后不再切换）。"""
        if not name:
            return
        settings = load_settings()
        project_dir = os.path.join(settings.workspace_dir, name)

        def on_log(msg: str) -> None:
            self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

        self._project = load_project(project_dir, on_log=on_log)
        self._ai_session_started = bool(
            self._project and self._project.session_id
        )  # 项目已有 session_id 表示已初始化过，后续用 --resume
        if self._project:
            self._bound_project_name = self._project.name
            self.project_label.setText(f"📁 项目: {self._project.name}")
            self.work_tree.build(self._project.name, self._project.root_step)
            self.log_signal.emit(f"已加载项目: {self._project.name}\n")
        # 终端/编辑器目录同步无需在此处理：workspace 惰性创建时按
        # self._project.local_path 对齐（MainWindow._ensure_terminal/_ensure_editor）

    def set_workspace(self, workspace) -> None:
        """回填所属 ProjectWorkspace（MainWindow.open_project 在创建
        workspace 后调用）；AI 调用/终端路由据此限定到本项目。"""
        self._workspace = workspace
        self.ai_assistant.set_client_key(workspace.key if workspace else None)

    # ============================================================
    # 步骤选择 / 保存
    # ============================================================

    def _on_step_clicked(self, step: WorkStep) -> None:
        """树节点点击"""
        schedule_path = (
            self._project.schedule_path if self._project else ""
        )
        # 设置 MarkdownPreview 的项目路径，用于解析相对路径
        if self._project and self._project.local_path:
            self.editor.detail_preview.set_project_path(self._project.local_path)
        self.editor.set_step(step, schedule_path)

    def _on_step_saved(self) -> None:
        """编辑区保存后同步树"""
        from core.schedule_parser import parse_schedule

        if not self._project:
            return
        new_root = parse_schedule(self._project.schedule_path)
        if new_root:
            self._project.root_step = new_root
            self.work_tree.sync(new_root)

    # ============================================================
    # AI 协助
    # ============================================================

    def _run_ai(self) -> None:
        """从悬浮窗口获取输入并执行 AI（供外部调用）"""
        raw = self.ai_assistant.get_input()
        self._run_ai_with_prompt(raw)

    def _run_ai_with_prompt(self, user_input: str, permission_mode: str = "acceptEdits") -> None:
        """执行 AI 协助：构建提示词并调用 main_window.run_ai"""
        print(f"[DEBUG] StartWorkPanel._run_ai_with_prompt: {user_input[:50]}...")

        # 解析命令
        clean_prompt, extra_args = self._parse_ai_command(user_input)

        # 每项目 AI 配置（settings.yaml）作为**默认**；显式运行期值优先。
        # 配置文件不存在 → 保持旧行为（allowed_tools/max_turns 等不注入）。
        project_dir = self._project.local_path if self._project else None
        self._ai_cfg = ai_config.load_config(project_dir) if project_dir else ai_config.default_config()
        cfg_file_exists = bool(project_dir and os.path.exists(ai_config.project_config_path(project_dir)))

        # 定义不需要选择步骤的命令集合
        _NO_STEP_REQUIRED_COMMANDS = {"init", "compact", "model", "clear", "help", "cost", "memory"}
        is_no_step_cmd = bool(extra_args and extra_args.keys() & _NO_STEP_REQUIRED_COMMANDS)

        # 「使用任务」选择框（悬浮窗口）：取消勾选时仅使用输入内容作为提示词
        use_task = self.ai_assistant.use_task()
        # 「包含任务列表」选择框：独立于「使用任务」，控制任务列表章节的注入
        use_task_list = self.ai_assistant.use_task_list()

        # 任务列表位于步骤内容中，任一开关打开时都需要读取步骤内容
        step = self.editor.current_step if (use_task or use_task_list) else None
        if not step and not is_no_step_cmd and use_task:
            self.ai_output_signal.emit("[提示] 请先在左侧工作树中选择一个步骤，再执行 AI\n")
            return
        editor_text = self.editor.editor_text if (use_task or use_task_list) else ""

        # 处理特殊命令
        if extra_args.get("help"):
            self.ai_output_signal.emit(self._get_ai_help_text())
            self.ai_assistant.clear_input()
            return

        if extra_args.get("clear"):
            self.ai_output_signal.emit("\n=== AI 输出已清空 ===\n\n")
            self.ai_assistant.clear_input()
            return

        if extra_args.get("model") and not clean_prompt and not editor_text:
            self.ai_output_signal.emit(f"\n=== 已切换模型: {extra_args['model']} ===\n")
            return

        # 构建提示词
        if not use_task:
            scope_title = "用户请求"
        elif step:
            scope_title = "整个项目" if step.level == 0 else step.title
        else:
            scope_title = "整个项目"
        full_prompt = self._build_ai_prompt(
            clean_prompt,
            editor_text,
            scope_title,
            extra_args,
            use_task=use_task,
            use_task_list=use_task_list,
        )

        # 构建 add_dirs
        add_dirs = self._build_ai_add_dirs()

        self.ai_assistant.clear_input()
        self.ai_output_signal.emit(f"\n{'='*60}\n")
        self.ai_output_signal.emit("【发送给 AI 的完整提示词】\n\n")
        self.ai_output_signal.emit(full_prompt)
        self.ai_output_signal.emit(f"\n{'='*60}\n\n")
        self.ai_output_signal.emit(f"=== AI 开始处理: {scope_title} ===\n")

        # MainWindow 由构造注入（不再爬父链——面板处于 Tab 中，层级不固定）
        main_window = self._main_window
        if main_window is None:
            self.ai_output_signal.emit("[错误] 无法获取 MainWindow 实例\n")
            return

        # 设置 AI 运行状态
        self.ai_assistant.set_running(True)

        def _on_result(result: str) -> None:
            """AI 完成回调"""
            self.ai_assistant.set_running(False)
            self._ai_session_started = True
            # 保存 AI 结果到文件
            self._save_ai_result(result, step.title if step else "AI结果")

        # 摘要续接：一次性消费 inherited_context.md（读取并删除），注入本次 system_prompt
        inherited_context = (
            consume_inherited_context(self._project.local_path)
            if self._project and self._project.local_path
            else ""
        )
        if inherited_context:
            self.ai_output_signal.emit(
                "📄 本次 AI 调用作为新会话，携带旧会话结论（仅供背景参考）\n"
            )

        # 构建 system_prompt（项目信息、资源路径、约束等）
        system_prompt = self._build_system_prompt(
            extra_args,
            use_task=use_task,
            use_task_list=use_task_list,
            inherited_context=inherited_context,
        )

        # 会话续接：用项目的 session_id，首次用 --session-id 指定，后续用 --resume 延续。
        # 若设置了分叉源，则 resume 该源会话并 fork 出新 id（继承其历史，老会话不变）
        project_session_id = self._project.session_id if self._project else ""
        fork_source = self._fork_source_session_id
        if fork_source:
            resume = True
            fork_session = True
            session_id_for_run = fork_source
            self._force_new_session = False  # fork 覆盖摘要续接的一次性强制新会话
            self.ai_output_signal.emit(
                f"🔀 将从会话 {fork_source[:8]}... 分叉（继承其历史，生成新会话）\n"
            )
        else:
            # 摘要续接强制新建会话（不 resume 旧会话，仅靠 system_prompt 携带结论）
            resume = (
                not self._force_new_session
                and self._ai_session_started
                and bool(project_session_id)
            )
            self._force_new_session = False  # 一次性标志，消费后复位
            fork_session = False
            session_id_for_run = project_session_id or None

        def _on_session_id(new_sid: str) -> None:
            """Claude 返回的 session_id，回写到项目并持久化"""
            if new_sid and self._project and self._project.session_id != new_sid:
                self._project.session_id = new_sid
                self._persist_session_id(new_sid)
            # 分叉完成后清空分叉源（本次调用已生成新会话）
            if self._fork_source_session_id:
                self._fork_source_session_id = None

        # 使用悬浮窗口选择的权限模式；配置文件存在时为默认，悬浮窗显式选了
        # 非 acceptEdits 则覆盖（acceptEdits 是悬浮窗的历史默认值，视为未显式选择）
        extra = self._build_extra_args(extra_args)
        cfg = self._ai_cfg
        if cfg_file_exists and permission_mode == "acceptEdits":
            extra["permission_mode"] = cfg.permission_mode
        else:
            extra["permission_mode"] = permission_mode

        # 模型：配置文件为默认，/model 命令显式覆盖
        if not extra.get("model") and cfg_file_exists:
            extra["model"] = cfg.model

        # 配置文件存在时，把 P0+P1 配置字段一并注入 run_ai（显式运行期值仍优先）
        cfg_kwargs: dict = {}
        if cfg_file_exists:
            cfg_kwargs = dict(
                allowed_tools=list(cfg.allowed_tools) if cfg.allowed_tools else None,
                max_turns=cfg.max_turns,
                fallback_model=cfg.fallback_model or None,
                disallowed_tools=list(cfg.disallowed_tools) if cfg.disallowed_tools else None,
                permission_prompt_tool_name=cfg.permission_prompt_tool_name or None,
                system_prompt_preset=cfg.system_prompt_preset,
                system_prompt_append=cfg.system_prompt_append,
                skills=list(cfg.skills) if cfg.skills else None,
                mcp_servers=cfg.mcp_servers or None,
                env_vars=cfg.env_vars or None,
                max_budget_usd=cfg.max_budget_usd,
                continue_conversation=cfg.continue_conversation,
                max_thinking_tokens=cfg.max_thinking_tokens,
                thinking=cfg.thinking,
                effort=cfg.effort or None,
                output_format=cfg.output_format or "stream-json",
                session_store_flush=cfg.session_store_flush or None,
            )
            # 注意：model/permission_mode 由 extra 统一处理（含 /model 与悬浮窗覆盖），
            # cfg_kwargs 不再重复给这两个键，避免 run_ai 收到重复关键字。
            # 勾选了技能 → 把注册表从 settings.skill_path 灌入全局 SkillRegistry，
            # client.py 的 build_prompt 才能取到技能模板（含 # 简述）注入 user_prompt。
            if cfg.skills:
                ai_config.ensure_skills_registered(getattr(load_settings(), "skill_path", ""))

        # 调用 main_window.run_ai（workspace_key = 本项目的 workspace：
        # AI client/输出/任务队列随项目隔离，多 Tab 并行互不干扰）
        # 注意：init 参数需要显式传入，因为 _build_extra_args 不再返回 init 键
        # （init 键会导致 ClaudeAgentOptions 抛出 TypeError）
        main_window.run_ai(
            user_prompt=full_prompt,
            system_prompt=system_prompt,
            cwd=self._project.local_path if self._project else None,
            add_dirs=add_dirs,
            on_result=_on_result,
            session_id=session_id_for_run,
            resume=resume,
            fork_session=fork_session,
            on_session_id=_on_session_id,
            init=extra_args.get("init", False),
            workspace_key=self._workspace.key if self._workspace else None,
            **extra,
            **cfg_kwargs,
        )

    def _persist_session_id(self, session_id: str) -> None:
        """将 session_id 写回项目的 .workbuddy/session_id.txt（跨进程重启续接）"""
        if not self._project or not self._project.local_path or not session_id:
            return
        try:
            session_file = os.path.join(
                self._project.local_path, ".workbuddy", "session_id.txt"
            )
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(session_id)
        except Exception as e:
            print(f"[DEBUG] 持久化 session_id 失败: {e}")

    def _on_ai_config(self) -> None:
        """打开本项目 AI 配置对话框（编辑 <项目>/.workbuddy/settings.yaml）。"""
        if not self._project or not self._project.local_path:
            QMessageBox.warning(self, "提示", "请先选择一个项目")
            return
        from ui.ai_config_dialog import AIConfigDialog

        dialog = AIConfigDialog(self._project.local_path, parent=self)
        # 「重启会话」：停掉当前 AI 并清 session_id，下次调用重新初始化
        dialog.restart_session_requested.connect(self._restart_ai_session)
        dialog.exec()

    def _restart_ai_session(self) -> None:
        """对话框「重启会话」：停掉本项目 AI 会话并清项目 session_id，下次全新开始。"""
        if not self._project:
            return
        # 停掉本项目 AI 会话（join 可能卡 UI，延迟到下一事件循环，对齐 _close_workspace）
        if self._workspace is not None:
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: stop_claude(self._workspace.key))
        # 清项目 session_id，下次调用作为全新会话（不 resume）
        if self._project.session_id:
            self._project.session_id = ""
            self._persist_session_id("")
        self._ai_session_started = False
        self._force_new_session = True
        self.ai_output_signal.emit("🔃 已重启 AI 会话；下次调用将全新开始\n")

    def _on_session_manage_requested(self) -> None:
        """打开会话管理对话框"""
        if not self._project or not self._project.local_path:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "提示", "请先选择一个项目")
            return

        from ui.components.session_manager_dialog import SessionManagerDialog

        dialog = SessionManagerDialog(
            project_path=self._project.local_path,
            current_session_id=self._project.session_id if self._project else "",
            parent=self,
        )

        def on_session_selected(sid: str) -> None:
            """用户选择并保存了新的会话"""
            if self._project:
                self._project.session_id = sid
                self._ai_session_started = True
                self.ai_output_signal.emit(f"\n✅ 已切换会话: {sid[:8]}...\n")

        dialog.session_selected.connect(on_session_selected)
        dialog.fork_requested.connect(self.set_fork_source)
        dialog.inherit_context_ready.connect(self._on_inherit_context_ready)
        dialog.exec()

    def _on_inherit_context_ready(self, source_session_id: str) -> None:
        """摘要续接：已提炼旧会话结论（inherited_context.md 已写入），
        下次 AI 调用强制新建会话并携带该结论。"""
        self._force_new_session = True
        self.ai_output_signal.emit(
            f"📄 已从会话 {source_session_id[:8]}... 提炼结论。\n"
            f"下次 AI 调用将作为**新会话**并携带旧结论（仅供背景参考）\n"
        )

    def set_fork_source(self, session_id: str) -> None:
        """设置分叉源：下次 AI 调用从该会话 fork 出新会话（继承其历史，老会话不变）。"""
        if not session_id:
            return
        self._fork_source_session_id = session_id
        self.ai_output_signal.emit(
            f"🔀 已设置分叉源: {session_id[:8]}...\n"
            f"下次 AI 调用将创建继承其历史的新会话（老会话保持不变）\n"
        )

    def _parse_ai_command(self, text: str) -> tuple[str, dict]:
        """解析 AI / 命令，返回 (clean_prompt, extra_args)"""
        _SLASH_COMMANDS = {
            "/init": "init",
            "/compact": "compact",
            "/clear": "clear",
            "/cost": "cost",
            "/memory": "memory",
            "/help": "help",
            "/model": "model",
        }
        lines = text.splitlines()
        extra_args: dict = {}
        clean_lines: list[str] = []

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
                    clean_lines.append(line)
            else:
                clean_lines.append(line)

        return "\n".join(clean_lines), extra_args

    def _get_ai_help_text(self) -> str:
        """获取 AI 帮助文本"""
        return (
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

    def _build_ai_prompt(
        self,
        clean_prompt: str,
        editor_text: str,
        scope_title: str,
        extra_args: dict,
        use_task: bool = True,
        use_task_list: bool = True,
    ) -> str:
        """构建 AI 用户提示词。

        use_task=True：工作步骤内容为核心任务，用户输入为辅助要求；
        use_task=False：仅使用用户输入内容作为提示词。
        use_task_list=True：注入任务列表章节（未解决=本次目标，已解决=仅背景参考），
        且步骤内容中剥离任务章节避免重复。
        """
        settings = load_settings()

        # 任务列表章节（独立于步骤内容注入；`####` 章节 + ```tasklist``` 围栏都参与）
        tasks_section = ""
        if use_task_list and editor_text:
            tasks = parse_task_sections(editor_text) + parse_tasklist_fences(editor_text)
            if tasks:
                tasks_section = render_tasks_for_ai(tasks)
                # 任务列表只是背景参考，超预算优先裁掉尾部（保留未解决/进行中的条目在前）
                tasks_section = clip_to_tokens(tasks_section, _TASKS_SECTION_TOKEN_BUDGET)

        prompt_parts = []

        if not use_task:
            # 不使用任务：仅以用户输入作为完整请求（任务列表仍可独立注入）
            prompt_parts.append("## 用户请求")
            if clean_prompt:
                prompt_parts.append(clean_prompt)
            else:
                prompt_parts.append("（无输入内容）")
            if tasks_section:
                prompt_parts.append("\n" + tasks_section)
            prompt_parts.append(
                "\n请基于上述请求直接开展工作，不要编造，不知道的或觉得无法实现的，"
                "请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
            )
            return "\n".join(prompt_parts)

        # 1. 当前工作步骤内容作为核心任务（放在最前，明确是要执行的工作）
        prompt_parts.append(f"## 当前任务步骤：{scope_title}")
        if editor_text:
            processed = self._process_step_content(
                editor_text, settings, skip_task_sections=use_task_list
            )
            # 步骤内容是核心任务，预算给最大；仅当它本身巨大到会挤出窗口时才截尾
            processed = clip_to_tokens(processed, _STEP_CONTENT_TOKEN_BUDGET)
            prompt_parts.append("以下是当前步骤的具体工作内容，请按此内容执行：")
            prompt_parts.append("```")
            prompt_parts.append(processed)
            prompt_parts.append("```")
        else:
            prompt_parts.append("（当前步骤无详细工作内容）")

        # 2. 任务列表（未解决=本次重点分析/解决目标，已解决=仅背景参考）
        if tasks_section:
            prompt_parts.append("\n" + tasks_section)

        # 3. 用户输入作为针对该任务的补充要求
        prompt_parts.append(f"\n## 针对上述任务的补充要求")
        if clean_prompt:
            prompt_parts.append(clean_prompt)
        else:
            prompt_parts.append(
                "请分析上述工作内容，提供详细的实现方案、代码或文档。"
                "如果有代码需要修改，请给出完整的修改说明和代码片段。"
            )

        prompt_parts.append(
            "\n请严格基于上方【当前任务步骤】的内容开展工作，结合补充要求执行，"
            "不要编造，不知道的或觉得无法实现的，请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
        )
        return "\n".join(prompt_parts)

    def _build_system_prompt(
        self,
        extra_args: dict,
        use_task: bool = True,
        use_task_list: bool = True,
        inherited_context: str = "",
    ) -> str:
        """构建 AI 系统提示词（项目信息、资源路径、约束等）"""
        settings = load_settings()

        prompt_parts = []
        # 0. 摘要续接：继承自上一会话的结论（仅供背景参考）
        if inherited_context:
            inherited_context = clip_to_tokens(inherited_context, _INHERITED_CONTEXT_TOKEN_BUDGET)
            prompt_parts.append(
                "\n--- 继承自上一会话的结论（仅供背景参考） ---\n"
                "以下结论来自历史会话，**仅供背景参考，不要重复解决已解决的问题**；"
                "本次任务仍以用户提示词为准。\n"
                + inherited_context
            )

        # 1. 项目信息
        if self._project:
            prompt_parts.append("--- 项目信息 ---")
            prompt_parts.append(f"项目名称: {self._project.name}")
            prompt_parts.append(f"项目路径: {self._project.local_path}")
            if self._project.url:
                prompt_parts.append(f"Git URL: {self._project.url}")

        # 2. 知识库（鸿蒙文档等）：明确告诉 AI 遇到不懂的去这里查
        prompt_parts.append("\n--- 知识库（优先查询） ---")
        kp = getattr(settings, "knowledge_path", "")
        if kp and os.path.isdir(kp):
            prompt_parts.append(f"知识库路径: {to_posix_path(kp)}")
            prompt_parts.append(
                "当遇到鸿蒙接口、API、组件用法等不确定的内容时，"
                "请优先用 Grep/Glob 在上述知识库路径下检索查询，再作答。"
            )
            prompt_parts.append(
                "技能库路径: " + (to_posix_path(getattr(settings, "skill_path", "")) or "（未配置）")
                + "  经验库路径: " + (to_posix_path(getattr(settings, "lesson_path", "")) or "（未配置）")
            )
        else:
            prompt_parts.append("（未配置知识库）")

        # 2.5 项目规格（规格要求与约束）：来自每项目 AI 配置「项目规格」，用于规范本项目。
        spec = (getattr(self._ai_cfg, "project_spec", "") or "").strip()
        if spec:
            spec = clip_to_tokens(spec, _PROJECT_SPEC_TOKEN_BUDGET)
            prompt_parts.append("\n---------- 项目规格（必须遵循的规格要求与约束） ----------")
            prompt_parts.append(spec)

        # 3. 约束：禁止漫游项目代码，但知识库/技能库/经验库可查
        if not extra_args.get("init"):
            prompt_parts.append("\n--- 行为约束 ---")
            if use_task:
                prompt_parts.append("⚠️ 当前工作步骤内容已在用户提示词中提供，直接基于该内容分析。")
            prompt_parts.append("⚠️ 禁止读取 .workbuddy/schedule.md 文件。")
            prompt_parts.append("⚠️ 不要漫游、扫描、遍历【项目源码目录】（不要 ls/find 项目代码、不要 glob 项目文件结构）。")
            prompt_parts.append("⚠️ 仅当用户明确要求修改某文件、或步骤内容指明具体文件路径时，才读取该源码文件。")
            prompt_parts.append("✅ 上述知识库/技能库/经验库目录可以用 Grep/Glob 检索查询（这是允许的）。")
            if use_task:
                prompt_parts.append("⚠️ 不要分析整个项目计划，只关注当前工作步骤的内容。")
            if use_task_list:
                prompt_parts.append(
                    "⚠️ 任务列表中的**已解决任务仅作背景参考，不要重复解决**；"
                    "**未解决任务**是本次需要重点分析/解决的目标。"
                )
            prompt_parts.append(
                "\n--- 用户交互 ---\n"
                "当遇到需要用户确认、在多个方案间做选择、或缺少关键信息时，"
                "调用 `mcp__workbuddy__AskUserQuestion` 工具向用户提问（提供 2-4 个互斥选项）。"
                "调用后会暂停等待，用户在界面作答后结果会返回给你，再继续执行。"
                "不要因为信息不足就停止，优先通过提问消除歧义。"
            )

        return "\n".join(prompt_parts)

    def _build_ai_add_dirs(self) -> list[str]:
        """构建 AI add_dirs（知识库、技能库、经验库）"""
        settings = load_settings()
        add_dirs: list[str] = []
        for path_attr in ("knowledge_path", "skill_path", "lesson_path"):
            p = getattr(settings, path_attr, "")
            if p and os.path.isdir(p):
                add_dirs.append(p)
        return add_dirs

    def _build_extra_args(self, extra_args: dict) -> dict:
        """构建额外参数（支持 init, compact, model, strict 等）"""
        result: dict = {}
        if extra_args.get("model"):
            result["model"] = extra_args["model"]
        if extra_args.get("init"):
            # init 模式：允许探索类工具（扫描项目生成 CLAUDE.md）
            result["strict"] = False
        else:
            # 非 init：任务内容已在 prompt 提供，禁用探索类工具，避免到处乱翻
            result["strict"] = True
        if extra_args.get("compact"):
            result["compact"] = True
        return result

    def _save_ai_result(self, result: str, step_title: str) -> None:
        """保存 AI 执行结果到 .workbuddy/results/ 目录"""
        import datetime
        import random

        if not self._project or not self._project.local_path:
            return

        # 创建 results 目录
        results_dir = os.path.join(self._project.local_path, ".workbuddy", "results")
        os.makedirs(results_dir, exist_ok=True)

        # 生成文件名：时间_随机数.md
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        random_num = random.randint(1000, 9999)
        filename = f"{timestamp}_{random_num}.md"
        filepath = os.path.join(results_dir, filename)

        # 写入结果
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# AI 执行结果\n\n")
                f.write(f"**步骤**: {step_title}\n\n")
                f.write(f"**时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                f.write(result)

            # 在当前步骤下添加 @OUTPUT（使用相对路径）
            # rel_path = os.path.relpath(filepath, self._project.local_path)
            # self._add_output_to_step(rel_path)

            self.ai_output_signal.emit(f"\n[结果已保存] {filepath}\n")
        except Exception as e:
            self.ai_output_signal.emit(f"\n[错误] 保存结果失败: {e}\n")

    def _add_output_to_step(self, filepath: str) -> None:
        """在当前步骤的编辑器中添加 @OUTPUT 标记"""
        if not self.editor.current_step or self.editor.current_step.level == 0:
            return

        # 获取当前编辑器内容
        current_text = self.editor.editor_text
        if not current_text:
            return

        # 检查是否已经存在该 @OUTPUT
        if f"@OUTPUT {filepath}" in current_text:
            return

        # 在文件末尾添加 @OUTPUT（放在元数据区域，工作内容之后）
        new_text = current_text.rstrip() + f"\n@OUTPUT {filepath}\n"
        self.editor.detail_edit.setPlainText(new_text)
        # 自动保存
        self.editor.save()

    def _process_step_content(
        self, text: str, settings, skip_task_sections: bool = False
    ) -> str:
        """处理 @SKILLS / @OUTPUT 等标记，为 AI 构建上下文

        skip_task_sections=True：先剥离 `#### 📋 任务列表` 章节
        （任务列表由 _build_ai_prompt 单独结构化注入，避免重复）。
        """
        if skip_task_sections:
            text = strip_task_sections(text)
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
                            entries.append(f"{s}: {to_posix_path(os.path.join(skill_path, s, 'SKILL.md'))}")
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

        # if output_files and self._project and self._project.local_path:
        #     result.append("\n请将输出结果保存到以下文件：")
        #     for name in output_files:
        #         result.append(f"  {os.path.join(self._project.local_path, '.workbuddy', f'results/{name}')}")

        return "\n".join(result)

    # ============================================================
    # 项目更新 / 终端同步
    # ============================================================

    def _update_project_repo(self) -> None:
        if not self._project:
            QMessageBox.information(self, "提示", "请先选择一个项目")
            return
        if not self._project.url:
            QMessageBox.information(self, "提示", "该项目没有配置 Git URL，无法更新")
            return

        self.log_signal.emit(f"开始扫描项目 '{self._project.name}' ...\n")
        ok = clone_project_repo(
            self._project.local_path, self._project.url
        )
        if ok:
            self.log_signal.emit(f"项目 '{self._project.name}' 扫描完成\n")

            def on_log(msg: str) -> None:
                self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

            self._project = load_project(
                self._project.local_path, on_log=on_log
            )
            if self._project:
                self._ai_session_started = bool(self._project.session_id)
                self.work_tree.build(
                    self._project.name, self._project.root_step
                )
        else:
            self.log_signal.emit(
                f"项目 '{self._project.name}' 扫描失败，请查看日志\n"
            )
            QMessageBox.warning(
                self, "提示",
                "项目更新失败，请检查 Git URL 和网络连接",
            )

    def _on_preview_execute_command(
        self, command: str, terminal_type: str
    ) -> None:
        """处理 Markdown 预览中代码块的执行请求（路由到本项目 workspace 的终端）。"""
        mw = self._main_window
        if mw is None:
            self.log_signal.emit("[错误] 无法找到主窗口\n")
            return

        project_path = self._project.local_path if self._project else ""
        step_title = self.editor.current_step.title if self.editor.current_step else ""

        # ctx 显式传本 workspace：面板在后台 Tab 时命令仍进本项目终端
        if not mw.route_command_to_terminal(
            command, terminal_type, project_path, step_title,
            ctx=self._workspace,
        ):
            self.log_signal.emit(f"[警告] 未知的终端类型: {terminal_type}\n")

    def _on_command_finished(self, command: str, filepath: str) -> None:
        """处理命令执行完成事件。

        保存路径已在执行命令的终端窗口显示（由 TerminalWidget 负责），
        这里无需再重复输出。
        """
        if not filepath:
            return
