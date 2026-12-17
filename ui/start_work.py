"""开始工作界面"""

from ui.i18n import bind, tr
import functools
import json
import os
from core.analysis_owner import owner_key
from dataclasses import dataclass, field
from copy import deepcopy
from pathlib import Path

from ui.widgets.combo_box import choose_item
from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QSplitter, QMessageBox, QFileDialog, QDialog, QInputDialog,
)
from PyQt6.QtCore import Qt, pyqtSignal, QProcess, QTimer
from ui.widgets.elided_label import ElidedLabel

from models.data_models import Project, WorkStep, WorkStatus
from core.project.project_manager import load_project
from core.project.predefined_tasks import project_definition_document
from config.settings import load_settings

from ui.components.work_tree_widget import WorkTreeWidget
from ui.components.schedule_editor import ScheduleEditor
from ui.components.ai_assistant import AIAssistant
from ui.plugin_ai_request import request_plugin_ai, flow_request_identity
from ui.pipeline_rules import pipeline_rules_revision, pipeline_skill_names
from utils.helpers import to_posix_path
from core.md_plugins.task_list import (
    STATUS_AI_DONE, STATUS_DONE, STATUS_IN_PROGRESS, find_task_for_flow,
    parse_task_sections, parse_tasklist_fences, status_label, strip_flow_ref,
    strip_task_sections,
)
from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.md_plugins.prompt_context import filter_plugin_content, task_prose
from core.md_plugins.flowchart_ai import (
    FlowChart, apply_flow_state, chart_label, count_flowchart_name,
    find_flow_ref_site, find_flow_state, find_flowchart_by_name,
    flow_fence_fingerprint, render_pipeline_for_node, resolve_pipeline_goal,
    resolve_pipeline_session_title, strip_flow_state_fences,
    strip_flowchart_fences, strip_flowref_fences,
    reset_flow_progress,
)
from core.md_plugins.exec_fences import extract_exec_fences
import core.ai_module.flow_run_store as flow_run_store
from core.ai_module.session_context import build_branch_context, consume_inherited_context, read_inherited_context
import core.ai_module.ai_config as ai_config
from core.ai_module import is_claude_running, stop_claude
from core.ai_module.constants import (
    MAX_INPUT_TOKENS,
    clip_to_tokens,
    estimate_tokens,
    is_prompt_too_long,
)
from core.context_mirror import (
    build_inventory,
    analyze_blast_radius,
    build_import_graph,
    build_context_snapshot,
    render_manifest,
    build_dir_tree,
    preparse_ast_cache,
    AIContextSnapshot,
)
from core.context_mirror.curated import CuratedContext
from core.ai_module.skills import get_skill_registry
from core.ai_module.options_builder import check_input_length
from ui.pipeline_runner import PipelineRunner, build_node_plan
from utils.async_worker import run_cpu
from core.ai_module.mcp.code_analysis import effective_servers

# 各可注入大段的 token 预算（背景段优先裁剪，避免把核心步骤内容挤出窗口）。
# 均为保守上限（本地实测中文每字≈1 token），仅对真正巨大的内容才触发。
_STEP_CONTENT_TOKEN_BUDGET = 30_000
_TASKS_SECTION_TOKEN_BUDGET = 10_000
_PROJECT_SPEC_TOKEN_BUDGET = 4_000
_INHERITED_CONTEXT_TOKEN_BUDGET = 5_000
# 「项目目录结构」段（只列目录/文件名，不读内容、不解析）：导航用，别挤占核心任务内容
_DIR_TREE_TOKEN_BUDGET = 3_000
# 待确认卡片答复段：用户对非阻塞提问的确认结果，是本次要处理的输入，别裁太狠
_PENDING_ANSWERS_TOKEN_BUDGET = 8_000
# 「🔄 复现」提示词里「原始确认事项」的截断预算：只是给 AI 的上下文提示，
# 超长（AI 违规写长文时）截尾即可，不挤占复现指令本身。
_REPRO_STATEMENT_TOKEN_BUDGET = 2_000
# 「▶ 立即处理」的处理提示词：提问距现在可能已久（用户回头才处理），环境可能
# 已变——被测应用可能已被卸载。要求 AI 复现场景时**从安装程序开始**重新搭建，
# 不要假设环境还保持提问时的原样（用户拍板）。
_PENDING_PROCESS_PROMPT = (
    "请处理我已确认的待确认卡片。\n\n"
    "注意：这些提问距现在可能已有较长时间，当时的运行环境可能已变化"
    "（被测应用可能已被卸载、设备状态已改变）。需要复现提问时的场景时，"
    "请从安装程序开始重新搭建环境（重新安装并启动被测应用），"
    "不要假设环境还保持提问时的原样。"
)
# 任务回填失败的红色标记（AI 输出预览渲染原生 HTML；用户拍板 2026-11-20：
# 回填成功不打扰（任务清单状态可见），只报失败且标红）
_TASK_FAIL_RED = '<span style="color:#e53935">{}</span>'
# 待确认卡片恢复会话的历史压缩阈值（store 转录字节量，见
# core.ai_module.session_store.session_history_bytes）：超过则以本地摘要续接**新会话**
# （compact），不再 resume——重放超长历史会触发 400 max-length。
_PENDING_COMPACT_THRESHOLD_BYTES = 400_000
# 队列排空重试间隔：在飞的可能是用户手点的普通 run/流水线（它们的完成没有
# 我们的回调），只能定期回头查；卡片 run 自己的 on_finished 会立即触发排空。
_PENDING_DRAIN_RETRY_MS = 2_000

# 普通 run 的分组表头截断长度（用户输入首行；太长会把分组头撑爆）
_RUN_LABEL_MAX = 20


def _save_paste_attachment(project_dir: str, text: str) -> str | None:
    """把超长粘贴内容落盘为 `<项目>/.worknode/files/paste_<时间戳>.{md,txt}`。

    纯文件操作（供悬浮窗长粘贴回填路径行）：含代码围栏或 ``#`` 标题行判 md、
    其余 txt；同名冲突加 ``_NN`` 序号；任何 OSError 返回 None（调用方降级回填
    原文，绝不丢内容），绝不向上抛。
    """
    import datetime

    try:
        files_dir = os.path.join(project_dir, ".worknode", "files")
        os.makedirs(files_dir, exist_ok=True)
        ext = ".md" if ("```" in text or any(
            line.lstrip().startswith("#") for line in text.splitlines())) else ".txt"
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(files_dir, f"paste_{stamp}{ext}")
        seq = 1
        while os.path.exists(path):
            path = os.path.join(files_dir, f"paste_{stamp}_{seq:02d}{ext}")
            seq += 1
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path
    except OSError:
        return None


@dataclass
class PipelineRun:
    """一条在跑的流水线实例。

    **同项目允许多条并发**（用户点两个任务卡片的 ▶ 就是两条流水线各跑各的），
    故 chart / 任务标题 / 前序结论 / 共用的 system_prompt 必须**按实例**持有——
    以前这些是面板上的单值字段，两条流水线时第一条的节点状态会被写进第二条的
    ```flow_status``` 清单，且指纹/步骤守卫都拦不住（各自名字下结构没变），
    静默改坏 schedule.md。

    ``runner`` 的每个回调经 ``functools.partial`` 前置本实例（见
    ``_on_flow_run_requested``），故 ``ui/pipeline_runner.py`` 无需感知多实例。
    """

    pid: str                        # 实例 id（= AI 输出分组的 group_id）
    chart: FlowChart                # apply_flow_state 覆盖后的 chart（写回/组提示词都用它）
    chart_name: str                 # 流水线名（= 定义围栏的 info string）
    task_title: str                 # 任务状态回传的目标（没绑任务时为空串）
    # 调用处身份三元组 (流水线名, ▶ 带来的原始任务标题, 站点)。第三维与 store_site
    # 同值（散文 ""-键运行 = 引用所在步骤标题，带任务标题的运行 = ""）——写回已
    # 升级**文档级**，两个步骤各自的散文引用（""-键）是两个互不相干的调用处，
    # **可以同时跑**；同键重复起跑才是真冲突（两条执行器争抢同一份清单行）。
    site: tuple[str, str, str]
    # flow_run_store 的站点维度（第三键）：散文 flowref 省略 task 时 (名, "") 键全文档
    # 共享——#7/#8 两个步骤的引用会共用一个文件夹、后跑的 resume 先跑的会话。故
    # ""-键运行在此带上**引用所在步骤标题**（带任务标题的运行键本就唯一，保持 ""，
    # 存量文件夹不动）。起跑定一次、链上 save/reset/conclusion 全用它，勿中途重判。
    store_site: str = ""
    analysis_owner: str = ""
    # 起跑时所在步骤标题（**全部运行都记**，与 store_site 语义不同）：写回已文档级、
    # 步骤守卫已删，用户可以在流水线跑动时切看别的步骤——目标解析/flowref 私有
    # 提示词必须仍取**起跑步骤**的文本（_pipeline_goal_text 按它切片，切不出回落
    # 整份文档），否则两条散文流水线并发时全文 goal 会命中对方步骤的站点
    origin_step: str = ""
    prev_result: str = ""           # 上一个节点的结论（注入下一个节点；重启续跑时从
                                    # .worknode/flow_runs/<hash>/nodes/ 的结论文件 seed）
    final_result: str = ""          # 本次运行最后一个成功节点的结论（任务完成时回填；
                                    # 与 prev_result 分开，避免续跑 seed 被误当成本次结论）
    system_prompt: str = ""         # 本流水线共用的 system_prompt（**只算一次**、N 节点复用）
    user_input: str = ""           # 弹窗确认时固定，后续节点不再读取协助窗
    permission_mode: str = "acceptEdits"
    run_options: dict = field(default_factory=dict)
    # 独立会话：流水线**不参与项目主线**（不 resume/fork project.session_id、不写回
    # 指针）。会话 id 由 .worknode/flow_runs/<hash>/session.txt 持有（core/flow_run_store），
    # 整条链沿用此字段（勿逐节点重判——中途变卦会让链式续接断裂）；init 回传新 id
    # （新建/自愈降级）时经 _pipeline_session_started 更新并落盘
    session_id: str = ""
    # 会话标题（AI 输出会话标签的显示名 = 任务标题/最近的标题，见
    # ``core.md_plugins.flowchart_ai.resolve_pipeline_session_title``）。**纯展示**：
    # 不参与任何写回键/哈希，改名不会像 task_title/site 那样换 flow_runs
    # 文件夹。随 ensure_run_state 进 meta.json，重开项目不丢。
    session_title: str = ""
    runner: "PipelineRunner | None" = None
    node_run_id: str = ""
    local_job: object | None = None
    working_dir: str = ''


def _displayed_step_title(editor):
    step = editor.current_step
    return (step.title or '').strip() if step is not None and step.level > 0 else ''


@dataclass
class LocalTaskRun:
    """一条本地执行任务（``- ()``）的串行执行链。

    同一时间只允许一条链：任务的命令彼此依赖（前一条失败后一条不该跑），
    且并发两条链会交叉写 ``set_task_status``/pending 把状态改坏。一次发一条
    命令，收到完成回执（预览内部执行的真实退出码，见 ``_on_local_command_done``）
    再发下一条。``fences`` 在起跑时**冻结**——执行中途用户切步骤/改文档不影响
    已定的命令序列。``gen`` 是链代号：同标题再点 ▶ 重启链后，旧链仍在飞的
    迟到回执凭它丢弃，不会虚假推进新链。
    """

    title: str                  # 任务标题（set_task_status 的定位键）
    fences: list[tuple[str, str]]   # (终端类型, 命令全文)，起跑时从任务正文提取
    pending: list[str]          # 尚未发出的命令（与 fences 的命令按序对应）
    total: int                  # 命令总数（进度日志用）
    gen: int = 0                # 链代号（重启链后旧回执按它丢弃）
    exec_context: tuple | None = None  # 输出固定归属启动时的文档/步骤


def release_hypium_for_mirror(parent, manager=None) -> bool:
    """投屏前让本进程的 hypium 会话让出设备；返回 False 拦截本次投屏。

    - 没有连接：直接放行。
    - AI 运行正在使用（run 活跃）：不打断运行，提示先停止或等待。
    - run 已结束、驱动还连着（run 之间保活）：直接断开——它留在设备上的 uitest
      守护进程不结束，投屏根本起不来，而连接随时可以重建，没有需要用户取舍的内容。
      （按「租约是否在手」判断会漏掉这种情况：租约在最后一个 run 结束时就让出了，
      门禁于是静默放行，投屏启动后才被占用检查拦下——真机 2026-12-02 反复出现。）
    """
    from core.ai_module.mcp.hypium_tool import get_driver_manager
    manager = manager or get_driver_manager()
    try:
        released = manager.release()
    except Exception:  # noqa: BLE001 - 门禁失败不拦投屏；投屏启动时还有占用检查兜底
        return True
    if released:
        return True
    QMessageBox.information(
        parent, tr('设备投屏'),
        tr('AI 运行正在通过 hypium 使用该设备。\n\n请先停止 AI 运行或等它结束后再投屏。'))
    return False


class StartWorkPanel(QWidget):
    """开始工作界面（一个项目一个实例）— 组合 WorkTreeWidget、ScheduleEditor、AIAssistant

    多项目并行（勿回退）：面板构造即绑定项目（不再有项目下拉框，项目切换
    由「开始工作」页的 Tab 完成——每项目一个 Tab，各自独立的 AI client/
    输出/终端/编辑器）。新建项目入口在 ProjectPickerPage（第 0 个固定 Tab）。
    """

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, project_name: str, main_window=None, parent=None, project_dir: str | None = None,
                 *, initialize_ai: bool = True):
        super().__init__(parent)
        self._project: Project | None = None
        self._ai_session_started: bool = False
        self._fork_source_session_id: str | None = None  # 分叉源会话（下次 AI 调用从其继承历史）
        self._force_new_session: bool = False  # 摘要续接：下次 AI 调用强制新建会话（仅带继承结论）
        self._curated: CuratedContext | None = None  # 上下文清单会话内版本（null=未编辑，回退自动推导）
        self._last_snapshot: AIContextSnapshot | None = None  # 上次实际发送给 AI 的完整载荷快照
        self._mirror_dialog = None  # 当前打开的多标签镜子对话框（可原位刷新）
        # 「查看任务」里临时去掉的技能（None=用配置/清单的值）。**只存内存**：
        # 不写 context.json、不写 settings.yaml，重启即恢复（用户确认过的语义）。
        self._temp_skills: list[str] | None = None
        # 悬浮窗「运行配置」卡临时选的工具（None=用项目配置的 allowed_tools）。
        # 同款会话级临时语义：不落盘、重启即恢复；全不选 = 回退默认白名单。
        self._temp_tools: list[str] | None = None
        # 在跑的流水线实例（pid -> PipelineRun）。**同项目允许多条并发**（不同任务
        # 卡片的 ▶ 各跑各的），故按实例索引而非单值字段；每个实例必须挂在面板上，
        # 否则跑一半被 GC。实例 id 同时是 AI 输出分组 id 与停止/登记键。
        self._pipelines: dict[str, PipelineRun] = {}
        self._pipeline_seq: int = 0
        # 本地执行任务（`- ()`）的串行命令链。**同时只允许一条**——命令彼此
        # 依赖必须严格串行，且并发两条链会交叉写 set_task_status/pending。
        # 链代号 _local_task_seq：同标题再点 ▶ 重启链时旧链作业可能还在跑，
        # 旧回执凭 gen 不符丢弃（见 _on_local_command_done）。
        self._local_task_run: LocalTaskRun | None = None
        self._local_task_seq: int = 0
        # 在飞 AI run 的登记序号（AIAssistant 计数制的键，逐次唯一——普通 run 现在
        # 也能并发，用固定串会让后结束的那条把还在跑的那条一起注销）
        self._ai_run_seq: int = 0
        # 「▶ 立即处理」的任务队列（qid FIFO）。本项目在跑时新点的卡片**入队等跑**
        # （用户拍板：先放任务队列，前一个执行完接着执行下一个，连续执行——不再
        # 弹「请等它跑完」让人工重试）。同一会话的卡片链式恢复**同一个会话**、
        # 不另开独立会话；历史过长自动压缩续接（见 _launch_pending_card）。
        self._pending_card_queue: list[str] = []
        self._pending_card_timer: QTimer | None = None  # 排空重试计时器（忙时兜底）
        # 任务树右键菜单拉起的可复用非模态对话框（None = 尚未打开）
        self._step_view_dialog = None
        self._usage_dialog = None
        # MainWindow 由构造注入（不再爬父链——面板不再处于固定层级）
        self._main_window = main_window
        # 所属 workspace（MainWindow._create_workspace 后回填，见 set_workspace）
        self._workspace = None
        self._bound_project_name = project_name
        self._setup_ui()
        self._load_initial_project(project_name, project_dir, initialize_ai=initialize_ai)
        self.project_plugins.set_workspace(self._project.local_path if self._project else '')
        self._arm_pending_card_drain()

    # ============================================================
    # UI 构建
    # ============================================================

    def _build_project_header(self) -> QWidget:
        """项目名占用剩余宽度，窗口变窄或插件变多时优先为右侧操作让位。"""
        top_widget = QWidget()
        top_widget.setObjectName("startBanner")
        top_layout = QHBoxLayout(top_widget)
        top_layout.setContentsMargins(10, 6, 10, 6)
        self.project_label = ElidedLabel()
        self.project_label.setObjectName("startBannerTitle")
        self.project_label.set_full_text(f"📁 {self._bound_project_name}")
        top_layout.addWidget(self.project_label, 1)

        self.update_repo_btn = bind(QPushButton(), "🔄 扫描项目")
        bind(self.update_repo_btn, "使用 Spec Kit 扫描当前项目，生成默认项目配置；保留用户修改", 'toolTip')
        self.update_repo_btn.clicked.connect(self.scan_project)
        top_layout.addWidget(self.update_repo_btn)

        # 每项目 AI 配置入口：编辑 <项目>/.worknode/settings.yaml
        self.ai_config_btn = bind(QPushButton(), "⚙️ AI 配置")
        bind(self.ai_config_btn, "编辑本项目 AI 配置（模型/工具权限/提示词/环境变量等）", 'toolTip')
        self.ai_config_btn.clicked.connect(self._on_ai_config)
        top_layout.addWidget(self.ai_config_btn)

        from ui.workbench_plugins import ProjectPluginBar
        self.project_plugins = ProjectPluginBar(self)
        top_layout.addWidget(self.project_plugins)
        return top_widget

    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        self.project_header = self._build_project_header()
        layout.addWidget(self.project_header)

        # ---- 中间：分割器（左侧树 + 右侧编辑区） ----
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：工作树
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(bind(QLabel(), "笔记与任务"))

        self.work_tree = WorkTreeWidget()
        self.work_tree.step_clicked.connect(self._on_step_clicked)
        # 右键任务树：六项菜单（添加插件/查看任务/技能列表/添加技能/添加附加目录/token消费）
        self.work_tree.step_context_requested.connect(self._on_tree_context_menu)
        left_layout.addWidget(self.work_tree)
        splitter.addWidget(left_widget)

        # 右侧：编辑区 + AI 按钮
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        self.editor = ScheduleEditor()
        self.editor.saved.connect(self._on_step_saved)
        self.editor.log_message.connect(self.log_signal.emit)
        self.editor.context_editor_requested.connect(self._on_context_mirror_focus)
        self.editor.skills_picker_requested.connect(self.pick_temp_skills)
        # 流水线「▶ 执行流程」：预览里的按钮（块头部 / 任务卡片）→ 宿主串行执行器
        self.editor.flow_run_requested.connect(self._on_flow_run_requested)
        self.editor.flow_inspect_requested.connect(self._on_flow_inspect_requested)
        self.editor.detail_preview.page_ready.connect(self._restore_visible_flow_runs)
        self.editor.flow_restart_requested.connect(
            lambda name, task: self._on_flow_run_requested(name, task, restart=True))
        from ui.loop_controller import LoopController
        self._loops = LoopController(self)
        # Leave the WebChannel callback before opening native windows or
        # calling back into Chromium with runJavaScript.
        self.editor.loop_action_requested.connect(self._loops.action, Qt.ConnectionType.QueuedConnection)
        # 本地执行任务（`- ()`）的「▶ 本地执行」：宿主直接串行跑正文里的
        # exec 围栏（gitbash/powershell/wsl），整条任务不经 AI
        self.editor.task_run_requested.connect(self._on_task_run_requested)
        self.editor.task_followup_save_requested.connect(self._on_task_followup_saved)
        # AI 协助按钮嵌入编辑器按钮栏
        self.ai_assistant = AIAssistant()
        self.ai_assistant.set_scope(self._ai_step_scope())
        self.ai_assistant.ai_output_signal.connect(self.ai_output_signal.emit)
        self.ai_assistant.ai_run_requested.connect(self._run_ai_with_prompt)
        self.ai_assistant.session_manage_requested.connect(self._on_session_manage_requested)
        self.ai_assistant.session_usage_requested.connect(self._refresh_assistant_session_usage)
        self.ai_assistant.session_compress_requested.connect(self._compress_assistant_session)
        # 用户按「停止」→ 立即中止在跑的流水线（不等那个可能永远不来的 finished）
        self.ai_assistant.run_stopped.connect(self._on_ai_stopped)
        # 悬浮窗「运行配置」卡（技能/工具临时选择）+ 长粘贴落盘（#7 UI-逻辑分离：
        # 窗口/AIAssistant 只发信号，业务全在面板这里）
        self.ai_assistant.window_opened.connect(self._sync_ai_window_choices)
        self.ai_assistant.skills_applied.connect(self._on_window_skills_applied)
        self.ai_assistant.tools_applied.connect(self._on_window_tools_applied)
        self.ai_assistant.attachment_requested.connect(self._on_ai_attachment)
        self.editor.add_ai_button(self.ai_assistant)
        # 源码/渲染切换按钮：编辑器合并为单页（默认渲染），切换入口放在
        # 「📋 会话管理」左侧（用户指定的位置）。按钮显示**目标**视图
        # （渲染态显示「📝 源码」），编辑器内部切页经 view_mode_changed 同步。
        self.view_toggle_btn = bind(QPushButton(), "📝 源码")
        bind(self.view_toggle_btn, "切换到源码视图（当前：渲染）", 'toolTip')
        self.view_toggle_btn.setStyleSheet("padding: 6px 12px;")
        self.view_toggle_btn.clicked.connect(self._on_view_toggle_clicked)
        self.ai_assistant.insert_leading_widget(self.view_toggle_btn)
        self.editor.view_mode_changed.connect(self._sync_view_toggle_btn)

        right_layout.addWidget(self.editor, 1)

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 500])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    # ============================================================
    # 项目绑定（构造即加载，项目不再随面板切换）
    # ============================================================

    def _load_initial_project(self, name: str, project_dir: str | None = None,
                              *, initialize_ai: bool = True) -> None:
        """构造时加载绑定的项目（一 Tab 一项目，此后不再切换）。

        project_dir 不为 None 时用它作为项目目录（供「设置基目录→独立项目空间」用）；
        否则按项目名在 workspace_dir 下取目录（普通项目）。
        """
        if not name:
            return
        settings = load_settings()
        if not project_dir:
            project_dir = os.path.join(settings.workspace_dir, name)

        def on_log(msg: str) -> None:
            self.ai_output_signal.emit(f"[Claude 初始化] {msg}\n")

        self._project = load_project(project_dir, on_log=on_log, initialize_ai=initialize_ai)
        self._ai_session_started = bool(
            self._project and self._project.session_id
        )  # 项目已有 session_id 表示已初始化过，后续用 --resume
        if self._project:
            self._bound_project_name = self._project.name
            self.project_label.set_full_text(f"📁 {self._project.name}")
            self.work_tree.build(self._project.name, self._project.root_step)
            # 新项目尚未点击树节点时，LESSON/插件按钮也必须有真实保存目标。
            # 根节点就是完整任务计划，避免在未绑定的空编辑区产生可执行草稿。
            if self._project.root_step is not None:
                self._on_step_clicked(self._project.root_step)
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
        if hasattr(self, 'ai_assistant'):
            self.ai_assistant.set_scope(self._ai_step_scope(step))

    def _ai_step_scope(self, step=None):
        step = step if step is not None else self.editor.current_step
        if step is None:
            return ('step', ())
        path = getattr(step, 'source_path', None)
        return ('step', tuple(path) if path is not None else (step.level, step.title))

    def _on_step_saved(self) -> None:
        """编辑区保存后同步树"""
        from core.project.schedule_parser import parse_schedule

        if not self._project:
            return
        new_root = parse_schedule(self._project.schedule_path)
        if new_root:
            self._project.root_step = new_root
            self.work_tree.sync(new_root)

    # ============================================================
    # 源码/渲染视图切换（编辑器单页化后唯一的切换入口）
    # ============================================================

    def _on_view_toggle_clicked(self) -> None:
        """「源码/渲染切换」按钮：互换编辑器视图（文案经 view_mode_changed 同步）。"""
        self.editor.toggle_view()

    def _sync_view_toggle_btn(self, source: bool) -> None:
        """按编辑器当前视图刷新切换按钮（按钮显示**目标**视图）。"""
        if source:
            bind(self.view_toggle_btn, "👁 渲染")
            bind(self.view_toggle_btn, "切换回渲染视图（当前：源码）", 'toolTip')
        else:
            bind(self.view_toggle_btn, "📝 源码")
            bind(self.view_toggle_btn, "切换到源码视图（当前：渲染）", 'toolTip')

    # ============================================================
    # 任务树右键菜单（添加插件 / 查看任务 / 技能列表 / 添加技能 /
    # 添加附加目录 / token消费 —— 见 docs/右键菜单需求.md）
    # ============================================================

    def _on_tree_context_menu(self, step: WorkStep, global_pos) -> None:
        """右键任务树某一行：必要时先切到该步骤，再弹出菜单。

        坐标用 ``work_tree.viewport().mapToGlobal``（右键事件坐标是 viewport 系）；
        ``_on_step_clicked`` 只在当前编辑的不是该步骤时调用，避免无谓重载（会丢掉未保存改动）。

        「添加插件」走**子菜单**（名称下显示功能说明）；「技能列表」是多选对话框（handler）。
        """
        from ui.components.work_tree_menu import build_menu, build_plugin_submenu, add_subproject_menu

        if step is not None and self.editor.current_step is not step:
            self._on_step_clicked(step)

        handlers = {
            "add_task": lambda: self._on_tree_edit_task(step, "add"),
            "insert_task": lambda: self._on_tree_edit_task(step, "insert"),
            "delete_task": lambda: self._on_tree_edit_task(step, "delete"),
            "create_subproject": lambda: self._on_tree_create_subproject(step),
            "view_task": lambda: self._on_tree_view_task(step),
            "add_dir": lambda: self._on_tree_add_dir(),
            "usage": lambda: self._on_tree_usage(),
            "skill_list": lambda: self.pick_temp_skills(),
        }
        submenus = {
            "predefined_tasks": lambda sub: self._fill_predefined_menu(sub),
            "add_plugin": lambda sub: build_plugin_submenu(
                sub, self._on_tree_insert_plugin, self._on_tree_plugin_help
            ),
        }
        menu = build_menu(self.work_tree, handlers, submenus)
        projects = self._task_subprojects(step)
        add_subproject_menu(menu, projects, self._open_task_subproject,
                            lambda: self._link_existing_subproject(step))
        for action in menu.actions():
            if action.data() == "add_task":
                action.setEnabled(step.level < 3)
            elif action.data() in ("insert_task", "delete_task"):
                action.setEnabled(step.level > 0)
        menu.exec(global_pos)

    def _task_subprojects(self, step):
        if not self._project or step is None or step.source_path is None:
            return []
        from core.project.subproject_links import discover_subprojects, linked_subprojects
        document = self.editor.document_text()
        candidates = list(getattr(self._main_window, '_workspaces', {})) if self._main_window else []
        try:
            discover_subprojects(self._project.local_path, document, candidates)
            return linked_subprojects(self._project.local_path, document, step.source_path)
        except (OSError, ValueError) as error:
            self.log_signal.emit(f'读取子项目关联失败：{error}\n')
            return []

    def _open_task_subproject(self, directory):
        if not self._main_window:
            return
        if not os.path.isfile(os.path.join(directory, '.worknode', 'schedule.md')):
            QMessageBox.warning(self, tr('打开子项目'), '子项目目录或任务计划不存在：' + directory)
            return
        self._main_window.open_project_dir(directory)

    def _link_existing_subproject(self, step):
        if not self._project or step is None or step.source_path is None:
            return
        from core.project.subproject_links import register_subproject
        from core.project.config_inheritance import find_parent_project
        from pathlib import Path
        directory = QFileDialog.getExistingDirectory(self, tr('关联已有子项目'), self._project.local_path)
        if not directory:
            return
        try:
            parent = find_parent_project(directory)
            if parent is None or parent.resolve() != Path(self._project.local_path).resolve():
                raise ValueError('所选目录不是当前项目的子项目')
            if not Path(directory, '.worknode/schedule.md').is_file():
                raise ValueError('所选目录没有子项目任务计划')
            register_subproject(self._project.local_path, directory, self.editor.document_text(), step.source_path)
            self._open_task_subproject(directory)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('关联子项目失败'), str(error))

    def _on_tree_create_subproject(self, step: WorkStep) -> None:
        if not self._project or not self._main_window or not self.editor.save_if_modified():
            return
        if getattr(self, '_subproject_creation_pending', False):
            self.log_signal.emit('正在复制子项目任务和会话，请等待完成。\n')
            return
        from ui.components.create_subproject_dialog import CreateSubprojectDialog
        from core.project.subproject import create_subproject, task_snapshot
        current = self.editor.current_step
        if current is None or current.source_path != step.source_path:
            QMessageBox.warning(self, tr('创建子项目'), tr('当前任务已变化，请重新选择任务。'))
            return
        document = self.editor.document_text()
        try:
            task_snapshot(document, current.source_path)
        except ValueError as error:
            QMessageBox.warning(self, tr('创建子项目'), str(error))
            return
        dialog = CreateSubprojectDialog(self._project.local_path,
                                       self._project.name if current.level == 0 else current.title,
                                       whole_project=current.level == 0, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            target = dialog.directory()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, tr('创建子项目失败'), str(error))
            return
        source, task_path = self._project.local_path, current.source_path
        window = self._main_window
        self._subproject_creation_pending = True
        self.log_signal.emit('正在复制当前任务、工作流记录及关联 AI 会话…\n')
        def finished(child):
            from PyQt6 import sip
            if isinstance(self, QWidget) and sip.isdeleted(self):
                return
            self._subproject_creation_pending = False
            self._subproject_creation_worker = None
            window.open_project_dir(child.local_path)
            self.log_signal.emit(f'已创建子项目：{child.local_path}，任务及关联 AI 会话已独立复制。\n')
        def failed(error):
            from PyQt6 import sip
            if isinstance(self, QWidget) and sip.isdeleted(self):
                return
            self._subproject_creation_pending = False
            self._subproject_creation_worker = None
            QMessageBox.warning(self, tr('创建子项目失败'), str(error))
        self._subproject_creation_worker = run_cpu(
            lambda: create_subproject(source, target, document, task_path, on_log=self.log_signal.emit), finished, failed)

    def _fill_predefined_menu(self, menu) -> None:
        from core.project.predefined_tasks import project_definitions
        if not self._project:
            return
        try:
            catalog = project_definitions(self._project.local_path)
        except ValueError as exc:
            menu.addAction(str(exc)).setEnabled(False)
            catalog = {}
        for kind, name in catalog:
            action = menu.addAction(name.replace('&', '&&'))
            action.setProperty('menuIconKind', 'loop' if kind == 'loop' else 'workflow')
            action.setProperty('menuLiteralLabel', True)
            action.setToolTip(tr('插入 loopref 引用，可独立设置处理列表与并发数') if kind == 'loop' else tr('引用共享工作流'))
            action.triggered.connect(
                lambda _checked=False, name=name, kind=kind: self._insert_predefined_workflow(name, kind))
        if not catalog:
            bind(menu.addAction(''), '暂无预定义工作流').setEnabled(False)
        menu.addSeparator()
        bind(menu.addAction('', lambda: self._open_ai_config('预定义工作流')), '管理预定义工作流…')

    def _insert_predefined_workflow(self, name: str, kind: str = 'flowchart') -> None:
        from core.project.predefined_tasks import project_definitions
        from core.project.workflow_source import invocation
        try:
            definition = project_definitions(self._project.local_path)[kind, name]
            raw = invocation(definition, self.editor.document_text())
            self.editor.insert_plugin_template(raw)
        except (KeyError, ValueError) as exc:
            self.ai_output_signal.emit(f'无法引用预定义工作流：{exc}\n')

    def _on_tree_edit_task(self, step: WorkStep, action: str) -> None:
        """Edit the selected heading subtree and reload both tree and editor."""
        if not self._project or not self.editor.save_if_modified():
            return
        from core.project.schedule_edit import edit_schedule
        from core.project.schedule_parser import parse_schedule

        path = step.source_path
        if path is None:
            self.ai_output_signal.emit("任务位置已变化，请刷新后重试。\n")
            return
        schedule_path = self._project.schedule_path
        try:
            with open(schedule_path, encoding="utf-8", newline="") as stream:
                original = stream.read()
            # 校验路径仍指向原任务，避免外部编辑后误删相邻任务。
            root = parse_schedule(schedule_path)
            target = root
            for index in path:
                target = target.children[index]
            if target.title != step.title or target.level != step.level:
                raise ValueError("任务已变化，请重新打开菜单")
            title = ""
            if action != "delete":
                title, accepted = QInputDialog.getText(
                    self, tr("添加任务") if action == "add" else tr("插入任务"), tr("任务标题："))
                if not accepted:
                    return
            updated, selected = edit_schedule(original, path, action, title)
            with open(schedule_path, encoding="utf-8", newline="") as stream:
                if stream.read() != original:
                    raise ValueError("任务文档已变化，请重新打开菜单")
            with open(schedule_path, "w", encoding="utf-8", newline="") as stream:
                stream.write(updated)
            self._on_step_saved()
            target = self._project.root_step
            model = self.work_tree.model()
            tree_index = model.index(0, 0)
            for index in selected:
                target = target.children[index]
                tree_index = model.index(index, 0, tree_index)
            self.work_tree.setCurrentIndex(tree_index)
            self._on_step_clicked(target)
        except (OSError, ValueError, IndexError, AttributeError) as exc:
            self.ai_output_signal.emit(f"任务修改失败：{exc}\n")

    def _on_tree_insert_plugin(self, name: str) -> None:
        """「添加插件 ▸ <名称>」：弹引导式填写对话框，确认后插入编辑器。

        对话框按插件类型给表单（命令/任务清单/节点连线/路径…），底部实时
        预览将插入的围栏原文（用户原话：不能只是插模板，要引导填内容）。
        右键子菜单显示名称与一行功能说明，复杂输入进入对话框。
        """
        if not self._require_project():
            return
        from core.md_plugins.templates import template_for
        from ui.components.plugin_dialogs import create_plugin_insert_dialog as PluginInsertDialog

        tpl = template_for(name)
        if tpl is None:
            self.ai_output_signal.emit(f"🧩 找不到插件模板 `{name}`，未插入\n")
            return
        dlg = PluginInsertDialog(self, plugin_name=tpl.name, definition_provider=self.editor.definition_document,
                                 **({'with_reference': True} if tpl.name == 'flowchart' else {}))
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        fence, anchor = dlg.result_fence()
        if not fence:
            self.ai_output_signal.emit(f"🧩 插件 `{tpl.name}` 内容不完整，未插入\n")
            return
        # 插入不自动保存（与 🛠️ SKILL / 📚 LESSON 一致），由用户按 💾 决定
        self.editor.insert_plugin_template(fence, anchor)
        self.ai_output_signal.emit(
            f"🧩 已插入插件 `{tpl.name}`（未保存，确认后按 💾 保存）\n"
        )

    def _on_tree_plugin_help(self) -> None:
        """「❓ 插件使用帮助」：打开围栏插件用法说明（与「帮助」菜单同一份）。

        帮助内容是静态的全局数据（TEMPLATES），实例由主窗懒持有、两处入口
        共用；面板脱离主窗独立使用时（测试等）兜底开一次性模态。
        """
        mw = self._main_window
        if mw is not None:
            mw.show_plugin_help()
            return
        from ui.components.plugin_help_dialog import PluginHelpDialog

        PluginHelpDialog(self).exec()

    def _on_tree_view_task(self, step: WorkStep | None) -> None:
        """「查看任务」：只看**当前这一步骤**发给 AI 的内容（三段 + token）。

        与真实 run 逐字同源：用 ``_process_step_content`` / ``parse_*`` / ``render_*``
        同一套函数现算，只是把范围收到这一个步骤（不再展示整份载荷）。
        """
        if not self._require_project():
            return
        from ui.components.step_ai_view_dialog import StepAIViewDialog

        parts = self._build_step_ai_parts(step)
        if self._step_view_dialog is None:
            self._step_view_dialog = StepAIViewDialog(parent=self)
        dlg = self._step_view_dialog
        title = step.title if step is not None else "（未选择步骤）"
        level = step.level if step is not None else 1
        dlg.set_step(title, level, parts)
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _build_step_ai_parts(self, step: WorkStep | None) -> list[dict]:
        """组装一个步骤贡献给提示词的三段（顺序与 ``_build_ai_prompt`` 一致）。

        正文取 ``self.editor.editor_text``（右键前已把该步骤载入编辑器，含未保存改动
        ——「所见即所发」）；编辑器当前不是该步骤时回退步骤对象里的内容。
        """
        from config.settings import load_settings

        if step is None:
            editor_text = ""
        elif self.editor.current_step is step:
            editor_text = self.editor.editor_text
        else:
            editor_text = "\n".join(step.content)

        settings = load_settings()

        body = ""
        if editor_text:
            body = self._process_step_content(
                editor_text, settings, skip_task_sections=True
            )
            body = clip_to_tokens(body, _STEP_CONTENT_TOKEN_BUDGET)

        tasks_section = ""
        if editor_text:
            # tasks_for_ai：本地执行任务（`- ()`）整条剔除，@FLOW 行与
            # flowchart_ai / flow_status 围栏整段剥净（三者都不进提示词）
            tasks = tasks_for_ai(editor_text)
            if tasks:
                tasks_section = clip_to_tokens(
                    render_tasks_for_ai(tasks), _TASKS_SECTION_TOKEN_BUDGET
                )

        # 流水线（flowchart_ai / flow_status）**不进提示词**：它们由宿主的执行器
        # 本地逐节点执行，定义与状态清单都不是给 AI 的内容（用户明确要求，
        # 见 CLAUDE.md #16）。步骤正文里若嵌了围栏，_process_step_content 已剥掉。

        # 待确认答复段也**不进普通 run 提示词**（用户拍板：非阻塞卡片的答复
        # 只能由「▶ 立即处理」主动触发注入，见 handle_pending_answers）——
        # 曾经这里的 ③ 段随「默认攒着」自动注入路径存在，已删（勿回退）。

        return [
            {
                "label": "① 步骤正文（核心任务）",
                "text": body,
                "tokens": estimate_tokens(body),
                "hint": "该步骤没有正文内容（只有标题）。",
            },
            {
                "label": "② 任务列表（AI 版）",
                "text": tasks_section,
                "tokens": estimate_tokens(tasks_section),
                "hint": "该步骤没有待处理的 AI 任务（未开始、进行中、阻塞的中括号任务）。",
            },
        ]

    def pick_temp_skills(self) -> None:
        """「技能列表」（右键菜单）与项目 Tab「💻 代码」视图动作条「📚 可用技能」按钮共用入口：
        弹多选对话框，一次勾选/取消多个技能（子菜单时代一次只能动一个）。

        候选 = 配置层（``_configured_skills``），初始勾选 = 当前生效（``_skills_for_run``，
        含临时覆盖），确认结果交给 ``_on_skills_picker_applied`` 落成 ``_temp_skills``。
        """
        if not self._require_project():
            return
        from ui.components.skills_picker_dialog import SkillsPickerDialog

        cfg = (ai_config.load_config(self._project.local_path) if self._project else
               (getattr(self, '_ai_cfg', None) or ai_config.default_config()))
        descriptions = {s["name"]: s.get("description", "") for s in
                        ai_config.get_skill_catalog(getattr(load_settings(), "skill_path", ""))}
        descriptions.update(cfg.skill_descriptions or {})
        dlg = SkillsPickerDialog(
            self,
            self._configured_skills(),
            self._skills_for_run(),
            on_edit=lambda: self._open_ai_config("技能"),
            descriptions=descriptions,
        )
        dlg.applied.connect(self._on_skills_picker_applied)
        dlg.exec()

    def _on_skills_picker_applied(self, skills) -> None:
        """多选对话框确认：批量落临时覆盖（``None`` = 恢复默认），复用既有消息规则。"""
        if skills is None:
            self._on_temp_skills_changed(None)
            return
        self._on_temp_skills_changed([s for s in skills if s])

    def _on_temp_skills_changed(self, skills, silent: bool = False) -> None:
        """「技能列表 ▸」改技能：只写内存（不落盘、重启即恢复），只影响之后的 run。

        silent=True 供悬浮窗运行配置卡路径（勾选即时生效，窗口自身已显示状态，
        不再刷横幅）；右键/代码视图按钮的 picker 路径保持横幅反馈（默认 False）。
        """
        base = self._configured_skills()
        if skills is None:
            self._temp_skills = None
            if not silent:
                self.ai_output_signal.emit(
                    "♻ 技能已恢复为项目配置/上下文清单里的列表（临时改动不落盘）\n"
                )
            self._sync_ai_window_choices()
            return
        picked = [s for s in skills if s]
        self._temp_skills = picked
        if not silent:
            dropped = [s for s in base if s not in set(picked)]
            msg = f"✅ 本次会话临时技能：{len(picked)} 个"
            if dropped:
                msg += f"（已去掉 {len(dropped)} 个：{'、'.join(dropped)}）"
            self.ai_output_signal.emit(msg + "｜仅本次运行生效，不写配置，重启即恢复\n")
        self._sync_ai_window_choices()

    # ===== 悬浮窗运行配置卡（技能/工具临时选择）+ 长粘贴落盘 =====

    def _on_window_skills_applied(self, skills) -> None:
        """悬浮窗勾选/恢复技能：走同一条 _temp_skills 真相源，静默（窗口已显勾选态）。"""
        if skills is None:
            self._on_temp_skills_changed(None, silent=True)
            return
        self._on_temp_skills_changed([s for s in skills if s], silent=True)

    def _on_window_tools_applied(self, tools) -> None:
        """悬浮窗勾选/恢复工具：写 _temp_tools（空清单 = 回退默认白名单，对齐配置层语义）。"""
        picked = [t for t in (tools or []) if t]
        self._temp_tools = list(picked) or None

    def _sync_ai_window_choices(self) -> None:
        """把候选+当前生效勾选态推给悬浮窗运行配置卡（窗口没开时 no-op）。

        调用时机：window_opened（每次显示重推）、_on_temp_skills_changed、
        _open_ai_config 关闭后——保证三个入口（右键 picker/代码视图按钮/悬浮窗）
        看到的是同一份 _temp_skills/_temp_tools。
        """
        # __dict__ 直查（勿 getattr）：__new__ 验证壳上缺构造期属性时 getattr 会落
        # PyQt 元对象回退直接 RuntimeError（CLAUDE.md #8 既定教训）
        ai = self.__dict__.get("ai_assistant")
        if ai is None:  # __new__ 验证壳/异常路径：安全返回
            return
        cfg = getattr(self, "_ai_cfg", None) or ai_config.load_config(self._project.local_path)
        from ui.ai_config_dialog import _tool_catalog
        ai.set_model_choices(cfg.model, list((cfg.tier_models or {}).values()), cfg.effort)
        if hasattr(ai, 'set_model_context'):
            ai.set_model_context(self._project.local_path if self._project else '', cfg)
        # 预设清单（内置带说明 + 用户预设）：悬浮窗下拉临时套用，见 _dispatch_ai_run
        ai.set_preset_choices(ai_config.preset_choices())
        ai.set_codegraph_default(getattr(cfg, 'enable_code_analysis', False), self._project.local_path if self._project else "")
        ai.set_run_choices(
            self._configured_skills(cfg),
            self._skills_for_run(cfg),
            _tool_catalog(cfg),
            self._tools_for_run(cfg),
        )

    def _on_ai_attachment(self, text: str) -> None:
        """悬浮窗粘贴超长内容 → 落盘 .worknode/files/ 并回填路径行（降级绝不丢内容）。"""
        # __dict__ 直查：__new__ 验证壳安全（getattr 会落 RuntimeError，见 _sync_ai_window_choices）
        project = self.__dict__.get("_project")
        project_dir = getattr(project, "local_path", "") if project is not None else ""
        path = _save_paste_attachment(project_dir, text) if project_dir else None
        if path:
            self.ai_assistant.insert_at_cursor(f"📎 已存为文件：{path}")
        else:
            # 无项目/写失败：把原文放回输入框，内容不丢
            self.ai_assistant.insert_at_cursor(text)

    def _on_tree_add_dir(self) -> None:
        """「添加附加目录」：选目录 → 并入本项目附加目录并立即保存。"""
        if not self._require_project():
            return
        project_dir = self._project.local_path
        start_dir = self._project.local_path if os.path.isdir(project_dir) else os.path.expanduser("~")
        chosen = QFileDialog.getExistingDirectory(self, tr("选择要加入本项目的附加目录"), start_dir)
        if not chosen:
            return
        chosen = os.path.normpath(chosen)

        first_write = not os.path.exists(ai_config.project_config_path(project_dir))
        cfg = ai_config.load_config(project_dir)
        if chosen in (cfg.add_dirs or []):
            self.ai_output_signal.emit(f"📁 该目录已在附加目录里：`{chosen}`\n")
            return
        cfg.add_dirs = list(cfg.add_dirs or []) + [chosen]
        ai_config.save_config(project_dir, cfg)
        self._ai_cfg = cfg
        self.ai_output_signal.emit(
            f"📁 已加入附加目录：`{chosen}`\n"
            f"本次携带的附加目录 {len(self._effective_add_dirs(cfg))} 个"
            "（取消勾选在「⚙️ AI 配置 → 附加目录」页）\n"
            + (f"（`{ai_config.project_config_path(project_dir)}` 首次生成，本项目开始采用其中的默认配置）\n"
               if first_write else "")
        )

    def _on_tree_usage(self) -> None:
        """「token消费」/ `/cost`：查看本项目累计用量 + 逐次明细（纯本地，零 token）。"""
        if not self._require_project():
            return
        from ui.components.usage_dialog import UsageDialog

        if self._usage_dialog is None:
            self._usage_dialog = UsageDialog(self._project.local_path, parent=self)
        else:
            self._usage_dialog.refresh()
        self._usage_dialog.show()
        self._usage_dialog.raise_()
        self._usage_dialog.activateWindow()

    def _record_usage(self, usage: dict, scope_title: str = "") -> None:
        """一次 run 结束后把用量追加到 `<项目>/.worknode/usage.jsonl`。

        费用与「用量统计」一行同口径：配置了单价 → 按真实单价自算（ctx 传回来的
        ``cost_usd`` 是**网关注**，对它只做兜底）；写盘失败绝不影响运行本身。
        """
        project_dir = self._project.local_path if self._project else None
        if not project_dir or not usage:
            return
        cfg = getattr(self, "_ai_cfg", None)
        fallback = usage.get("cost_usd")
        cost_usd = None
        basis = ""
        try:
            from core.ai_module.pricing import usage_cost
            cost_usd, basis = usage_cost(usage, cfg)
        except Exception:  # noqa: BLE001
            cost_usd, basis = fallback, usage.get('cost_basis', '')
        from core.ai_module import ai_usage

        ai_usage.append_usage(
            project_dir,
            ai_usage.make_record(usage, step=scope_title, cost_usd=cost_usd, cost_basis=basis),
        )

    def _require_project(self) -> bool:
        """需要绑定项目的菜单项统一前置检查（无项目时提示并返回 False）。"""
        if self._project and self._project.local_path:
            return True
        QMessageBox.warning(self, tr("提示"), tr("请先选择一个项目"))
        return False

    # ============================================================
    # AI 协助
    # ============================================================

    def handle_pending_answers(self, question_ids: list[str], session_id: str = "") -> None:
        """「▶ 立即处理」入口：让本项目把已确认的待确认答复交给 AI 处理。

        **这是答复段进入 AI 上下文的唯一路径**（用户拍板：非阻塞卡片的答复
        只能由用户主动触发，普通 AI 提问不得擅自携带——故这里显式传
        ``answers_session_filter``，其余调用方一律 None = 不注入）。本方法
        **不新增任何发 run 路径**——就是一次普通运行。

        本项目在跑时**不再拒绝**：卡片入队（FIFO）等跑（用户拍板「先放到任务
        队列，等前一个执行完了，接着执行下一个，连续执行」）。守卫仍必须用
        ``_any_run_alive()`` 而非 ``is_claude_running``：流水线的**节点间隙**
        里 client 已摘但流水线还在跑，这时恢复会话会与下一个节点撞 CLI 会话锁。

        ``session_id``：卡片记录的提问时会话 id——非空时恢复**那个会话**继续
        执行（流水线卡片不再串进主线）、注入该会话的答复；空串 = 存量旧卡片
        → 主线行为、注入 ``session_id == ""`` 的旧记录。
        """
        if not self._require_project():
            return
        qids = [q for q in (question_ids or []) if q]
        if not qids:
            return
        self._enqueue_pending_cards(qids)

    def _enqueue_pending_cards(self, qids: list[str]) -> None:
        """把新点的待确认卡片放进 FIFO 队列（去重），等当前 run 结束自动接着跑。

        同一会话的多张卡片天然按入队顺序链式恢复**同一个会话**（队列存 qid，
        发起时从盘上现读卡片记录的 session_id——前一张若降级/压缩换了会话，
        兄弟卡片已被 ``_pending_card_session_started`` 改指新会话，链不悬空）。
        """
        added = [q for q in qids if q not in self._pending_card_queue]
        self._pending_card_queue.extend(added)
        if added:
            self.ai_output_signal.emit(
                f"⏳ 已把 {len(added)} 张已确认卡片加入处理队列"
                f"（队列共 {len(self._pending_card_queue)} 张）："
                "等所属会话空闲后自动继续，可在历史卡片中暂不执行\n"
            )
        self._arm_pending_card_drain()

    def _arm_pending_card_drain(self) -> None:
        """忙时定期回头查队列（卡片 run 的 on_finished 之外的兜底——在飞的
        可能是用户手点的普通 run/流水线，它们的完成没有我们的回调）。"""
        if self._pending_card_timer is not None:
            return  # 已在计时
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(self._drain_pending_cards)
        self._pending_card_timer = timer
        timer.start(_PENDING_DRAIN_RETRY_MS)

    def _on_pending_card_run_finished(self, code: int, error_text: str = "") -> None:
        """卡片处理 run 的完成回调（code 兼表跑完与用户取消，见 client 的
        ``_emit_error``）：不管成败都接着处理队列里的下一张（连续执行；
        出错的卡片状态不变，用户可删卡或重新确认后再处理）。

        排空**经 ``QTimer.singleShot(0)`` 推迟、绝不内联**（对齐流水线执行器
        ``_on_node_finished`` 的既有约定）：本回调在 ``_handle_ai_finished``
        的收尾栈里到达，当场发下一条 run 会内联穿过 run 收尾/注册表清理，
        卡 UI 线程（``run()`` 对同 client 会 join 上一轮线程）。"""
        if self._pending_card_timer is not None:
            self._pending_card_timer.stop()
            self._pending_card_timer.deleteLater()
        self._pending_card_timer = None
        QTimer.singleShot(0, self._drain_pending_cards)

    def _drain_pending_cards(self) -> None:
        """队列排空：空闲时取下一张已确认卡片发起处理；仍忙则稍后重试。

        卡片从盘上现读（``find_pending``）：已删除/已消费的卡片跳过并继续；
        发起一张后即返回——下一张等这次 run 的 ``on_finished``（连续、不并发，
        同一会话的多张卡片严格一张接一张）。
        """
        if self._pending_card_timer is not None:
            self._pending_card_timer.stop()
            self._pending_card_timer.deleteLater()
        self._pending_card_timer = None
        from core.ai_module import pending_questions as pq
        project_dir = self._project.local_path if self._project else ""
        if project_dir:
            for record in pq.unconsumed_answers(project_dir):
                if record['id'] not in self._pending_card_queue:
                    self._pending_card_queue.append(record['id'])
        self._arm_pending_card_drain()  # Recover persisted queues even after reopening a project.
        if self._workspace is None:
            return
        for _ in range(len(self._pending_card_queue)):
            qid = self._pending_card_queue.pop(0)
            try:
                record = pq.find_pending(project_dir, qid) if project_dir else None
            except Exception:  # noqa: BLE001  读盘失败按失效处理，绝不抛
                record = None
            if record is not None and pq.answer_ready(record):
                if self._pending_session_busy(str(record.get('session_id') or '')):
                    self._pending_card_queue.append(qid)
                    continue
                self._launch_pending_card(
                    [qid], str(record.get("session_id") or ""))
                return  # 发出去了；下一张等这次 run 的 on_finished
            self.ai_output_signal.emit(
                "⏭ 队列里的待确认卡片已失效（被删除或已处理），跳过\n")

    def _pending_session_busy(self, session_id: str) -> bool:
        from core.ai_module.pending_questions import read_pending
        project = getattr(self, '_project', None)
        if project and any(r.get('status') == 'processing' and
                           str(r.get('session_id') or '') == session_id
                           for r in read_pending(project.local_path)):
            return True
        if not session_id:
            return self._any_run_alive()
        for run in getattr(self._workspace, 'runs', {}).values():
            if not run.session_id or run.session_id == session_id:
                return True
        for pr in self._pipelines.values():
            if pr.session_id == session_id and pr.runner and pr.runner.is_active:
                return True
        if getattr(self, '_loops', None):
            for entry in self._loops.runs.values():
                if entry['runner'].active and any(r.get('session_id') == session_id and r['status'] == 'running' for r in entry['runner'].rows):
                    return True
        return False

    def _pending_card_needs_compact(self, session_id: str) -> bool:
        """卡片会话历史是否过长（store 转录字节量超阈值）→ 需要压缩续接。"""
        if not session_id or not self._project or not self._project.local_path:
            return False
        try:
            from core.ai_module.session_store import session_history_bytes
            return session_history_bytes(
                self._project.local_path, session_id
            ) > _PENDING_COMPACT_THRESHOLD_BYTES
        except Exception:  # noqa: BLE001  判定失败按不压缩处理（普通恢复）
            return False

    def _launch_pending_card(self, qids: list[str], session_id: str) -> None:
        """逐卡执行；原会话仅作归属和排队依据，不继承其任务指令。"""
        from core.ai_module import pending_questions as pq
        from core.ai_module.pending_execution import CardRun, CARD_SYSTEM, card_prompt
        project_dir = self._project.local_path if self._project else ''
        eligible = pq.records_for_session(pq.unconsumed_answers(project_dir), session_id) if project_dir else []
        record = next((r for r in eligible if r['id'] in qids), None)
        if not record:
            return
        prompt = card_prompt(record)
        run = CardRun(project_dir, record)
        if not run.start():
            return

        def finished(code, error=''):
            run.finish(code, error)
            self._on_pending_card_run_finished(code, error)

        try:
            run_id = self._dispatch_ai_run(
                prompt, CARD_SYSTEM, '卡片处理', {},
                session_sink=run.session, session_resume_id='',
                skills_override=[], card_scope=True,
                report_parent_session_id=session_id,
                run_label='卡片处理 · ' + record['id'][:8],
                analysis_owner=owner_key('card', record['id']),
                session_title='卡片处理 · ' + record['id'][:8],
                on_output=run.output, on_result=run.result_received, on_finished=finished,
            )
            if run_id:
                pq.update_pending(project_dir, record['id'], processing_run_id=run_id)
            else:
                finished(1, '未能启动卡片处理')
        except Exception as exc:
            finished(1, str(exc))

    def handle_pending_repro(self, question_id: str, session_id: str = "", repro: str = "") -> None:
        """「🔄 复现」入口：resume 该卡片所在会话，让 AI 重现登记卡片的场景。

        用户点卡片上的「🔄 复现」→ ``MainWindow._on_pending_repro`` 查出卡片
        记录的会话与 AI 留下的复现指令后调到这里。与「▶ 立即处理」的区别：

        - **不注入、不消费答复**（不传 ``answers_session_filter``，默认 None）——
          复现是「把场景重新摆出来给用户当场看」，不是处理确认结果；
        - 不进忙时队列（复现是用户正在看着的即时动作，排队没有意义）——忙时
          直接提示稍后再点；
        - sink 模式由 ``_run_ai_with_prompt`` 按 ``session_resume_id`` 自动挂接
          （降级/压缩换会话时兄弟卡片改指新 id，与 ▶ 共用同一机制）。

        ``question_id`` 只用于从盘上取「原始确认事项」做上下文提示；记录已被
        删除时也能复现（repro 已由宿主查好传入）。
        """
        if not self._require_project():
            return
        if not str(repro or "").strip():
            return
        source_owner = owner_key('card', question_id)
        emit = functools.partial(self._analysis_log, source_owner)
        if self._any_run_alive():
            emit(
                "⏳ 本项目 AI 或流水线正在运行，请等它跑完后再点「复现」\n"
            )
            return
        statement = ""
        is_test_replay = False
        test_case = None
        try:
            from core.ai_module import pending_questions as pq
            record = pq.find_pending(self._project.local_path, question_id)
            for q in (record or {}).get("questions") or []:
                if isinstance(q, dict) and str(q.get("question") or "").strip():
                    statement = str(q.get("question") or "")
                    is_test_replay = isinstance(q.get("test_case"), dict)
                    test_case = q.get("test_case") if is_test_replay else None
                    break
        except Exception:  # noqa: BLE001  取不到原始事项不拦复现
            statement = ""
        # 首行短标题：它决定 run 分组标签（_plain_run_label 取首行）
        prompt = "🔄 复现待确认卡片场景\n"
        prompt += (
            "只做复现与呈现：按下面的复现指令把场景重新呈现出来"
            "（重新打开页面/重新截图/把设备操作到该状态），完成后停下，"
            "等用户在待确认卡片上作答。不要执行其他任务、不要修改文件。\n\n"
        )
        prompt += f"【复现指令】\n{str(repro).strip()}\n\n"
        if statement:
            prompt += (
                "【原始确认事项】\n"
                f"{clip_to_tokens(statement, _REPRO_STATEMENT_TOKEN_BUDGET)}\n"
            )
        prefix = f"[会话 {session_id[:8]}] " if session_id else ""
        emit(f"🔄 {prefix}正在复现待确认卡片场景…\n")
        if is_test_replay:
            # Replay carries its own complete plan: do not replay old screenshots,
            # inject the current work step, or overwrite the main session pointer.
            self._discover_replay_device(test_case, source_owner)
            return
        # 复现 run 绝不注入/消费答复（答复只随「▶ 立即处理」走）
        self._run_ai_with_prompt(
            prompt,
            "acceptEdits",
            no_step_required=True,
            session_resume_id=session_id,
            analysis_owner=owner_key('card', question_id),
        )

    def _discover_replay_device(self, test_case: dict, analysis_owner='') -> None:
        """Enumerate off the UI thread, then select a target before starting AI."""
        if getattr(self, "_replay_device_lookup", None) is not None:
            return
        from core.ai_module.mcp.hypium_tool.devices import list_devices
        from utils.async_worker import run_cpu

        project = self._project
        emit = functools.partial(self._analysis_log, analysis_owner) if analysis_owner else self.ai_output_signal.emit
        emit("正在自动获取已连接设备…\n")

        def failed(message):
            self._replay_device_lookup = None
            emit(f"获取复测设备失败：{message}\n")

        def found(result):
            try:
                if self._project is project:
                    self._start_replay_on_device(test_case, result["devices"], analysis_owner)
            finally:
                self._replay_device_lookup = None

        self._replay_device_lookup = run_cpu(list_devices, found, failed)

    def _start_replay_on_device(self, test_case: dict, devices: list[str], analysis_owner='') -> None:
        emit = functools.partial(self._analysis_log, analysis_owner) if analysis_owner else self.ai_output_signal.emit
        if not devices:
            emit("未发现已连接设备，请连接设备并完成调试授权后重试。\n")
            return
        project = self._project
        device_sn = devices[0]
        if len(devices) > 1:
            device_sn, accepted = choose_item(
                self, tr("选择复测设备"), tr("检测到多台设备，请选择本次复测的目标设备："),
                devices,
            )
            if not accepted:
                return
        if self._project is not project or self._any_run_alive():
            emit("项目已切换或正在运行，请稍后重新发起复测。\n")
            return
        from core.testing.test_evidence import replay_prompt
        emit(f"本次复测设备：{device_sn}\n")
        self._dispatch_ai_run(
            replay_prompt(test_case, device_sn),
            "只在本次已确定的目标设备上执行测试复现，不得再次询问 SN。"
            "只对用例验证步骤截图；准备动作使用 screenshot=none，除非本身是验证点。截图全部人工验收；禁止看图判定。"
            "使用 hypium_run_batch；完成后返回，不能等待人工回答。",
            "真机测试复现", {}, session_sink=lambda _sid: None,
            holds_session=False, skills_override=[], analysis_owner=analysis_owner, run_label="真机测试复现",
        )

    def _run_ai(self) -> None:
        """从悬浮窗口获取输入并执行 AI（供外部调用）"""
        raw = self.ai_assistant.get_input()
        self._run_ai_with_prompt(raw)

    def _run_ai_with_prompt(
        self,
        user_input: str,
        permission_mode: str = "acceptEdits",
        no_step_required: bool = False,
        session_resume_id: str = "",
        answers_session_filter: str | None = None,
        inherited_context_override: str | None = None,
        session_sink=None,
        on_finished=None,
        analysis_owner: str = '',
    ) -> None:
        """执行 AI 协助：构建提示词并调用 main_window.run_ai

        ``no_step_required``：本次运行不以「当前选中的步骤」为前提（「▶ 立即处理」
        待确认答复用——用户可能在任意步骤上、甚至还没选）。答复段不依赖
        ``editor_text``，注入与否只看 ``answers_session_filter``。

        ``session_resume_id``：非空 = 「▶ 立即处理」恢复**卡片记录的那个会话**
        （走 sink 模式：resume 指定 id、永不 fork、不写回主线指针）。压缩续接
        （compact）时由调用方传**空串**开新会话、同时用
        ``inherited_context_override`` 带上摘要。

        ``answers_session_filter``：待确认答复段的注入/消费开关 + 会话过滤。
        **默认 None = 本次 run 不注入、不消费**——非阻塞卡片的答复只能由用户
        主动触发（「▶ 立即处理」→ ``handle_pending_answers`` 显式传卡片会话 id），
        普通 AI 提问不得擅自携带（用户报 bug 拍板）。非 None 时按
        ``core.ai_module.pending_questions.records_for_session`` 过滤：传卡片会话 id 只带
        该会话的记录、传 ``""``（存量旧卡片主动处理）只带 ``session_id == ""``
        的旧记录。注入（``_build_ai_prompt``）与消费（``_dispatch_ai_run`` 末尾）
        用同一个参数值，同源。

        ``inherited_context_override``：继承上下文的**显式覆盖**（None = 走既有
        四档判定；非 None 直接用它当 inherited_context，跳过一次性文件消费——
        卡片链压缩续接传 ``build_compact_context`` 摘要）。

        ``session_sink`` / ``on_finished``：透传 ``_dispatch_ai_run``（卡片链
        默认按 session_resume_id 自动挂 sink；显式传入者覆盖——压缩续接时
        resume id 为空但仍要把兄弟卡片改指新会话）。
        """
        # 解析命令
        clean_prompt, extra_args = self._parse_ai_command(user_input)

        # 每项目 AI 配置（settings.yaml）作为**默认**；显式运行期值优先。
        # 配置的实际注入在 _dispatch_ai_run（它自己按需取/建 _ai_cfg）。
        project_dir = self._project.local_path if self._project else None
        self._ai_cfg = ai_config.load_config(project_dir) if project_dir else ai_config.default_config()
        run_options = deepcopy(self.ai_assistant.get_run_options()) if hasattr(self.ai_assistant, 'get_run_options') else {}

        # 定义不需要选择步骤的命令集合
        _NO_STEP_REQUIRED_COMMANDS = {"init", "compact", "model", "clear", "help", "cost", "memory", "context-mirror"}
        is_no_step_cmd = bool(extra_args and extra_args.keys() & _NO_STEP_REQUIRED_COMMANDS)

        # 「使用任务」选择框（悬浮窗口）：取消勾选时仅使用输入内容作为提示词。
        # 没选工作树步骤时也自动降级为项目级用户请求——「💻 代码」视图本来就不依赖
        # 工作步骤，不能因为该复选框默认勾选而拦截 AI。
        requested_use_task = self.ai_assistant.use_task()
        # 「包含任务列表」选择框：独立于「使用任务」，控制任务列表章节的注入
        use_task_list = self.ai_assistant.use_task_list()

        # 任务列表位于步骤内容中，任一开关打开时都需要读取步骤内容
        step = self.editor.current_step if (requested_use_task or use_task_list) else None
        use_task = bool(requested_use_task and step is not None)
        editor_text = (
            self.editor.editor_text
            if step is not None and (use_task or use_task_list) else ""
        )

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

        # /context-mirror：打开完整上下文镜子；带文件时进入知识图谱搜索。
        if extra_args.get("context-mirror"):
            self._on_context_mirror_focus(extra_args["context-mirror"])
            self.ai_assistant.clear_input()
            return

        # /cost：查看本项目累计 token 消费（纯本地读 usage.jsonl，零 token 成本）。
        # 必须放在下面第一次 _build_ai_prompt( 之前——否则它会真跑一次 AI 才返回。
        if extra_args.get("cost"):
            self._on_tree_usage()
            self.ai_assistant.clear_input()
            return

        # 新插入的插件也必须落盘；否则 AI 收到编辑框正文，重新选步骤却读回旧文件。
        if (use_task or use_task_list) and not self.editor.save_if_modified():
            self.ai_output_signal.emit("[提示] 步骤保存失败，未启动 AI；编辑内容已保留。\n")
            return

        # 会话归属：持有主线会话的 run 照旧 resume；并发的分支 run 开全新会话
        # （会话锁按 session_id 独占，两条 run 都 resume 同一条会撞「already in use」）。
        # 求值点必须在 UI 线程、发 run 之前且中间无事件循环重入——放这里（组提示词
        # 之前）是安全的：此处与 _dispatch_ai_run 之间没有任何会起停 run 的调用。
        holds_session = self._holds_session()

        # 待确认答复段（非阻塞卡片）**只能由用户主动触发**进入 AI 上下文：
        # 唯一入口是 handle_pending_answers（「▶ 立即处理」）显式传卡片会话 id
        # （空串 = 存量旧卡片，只带旧记录）；普通 AI 提问/分支 run 一律
        # answers_session_filter=None = 不注入、不消费（用户报 bug 拍板：
        # 「非阻塞卡片的问题只能由用户主动触发，不能擅自加到别的 AI 上下文中」）。
        # 注入（_build_ai_prompt）与消费（_dispatch_ai_run 末尾）用同一个参数值。
        # 曾经这里按「主线/分支/卡片恢复」三档现算过滤值（主线自动注入
        # project.session_id 的答复）——正是被用户否决的「擅自加到别的 AI
        # 上下文」通道，已删（勿回退）。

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
            answers_session_filter=answers_session_filter,
        )

        from core.ai_module.task_completion import completion_request, parse_completion_result
        receipts, completion_prompt = completion_request(
            editor_text if use_task_list and not is_no_step_cmd else "", full_prompt
        )
        full_prompt += completion_prompt
        origin_project = self._project
        origin_step = step.title if step else ""
        origin_path = getattr(self.editor, '_schedule_path', '')
        completion_generation = getattr(self, '_task_completion_generation', 0)
        # Completion receipts only control task backfill. They never turn a
        # normal mainline request into a source-owned independent conversation.
        source_owner = analysis_owner
        if source_owner:
            from ui.source_analysis import manager_for
            manager_for(origin_project.local_path).target(source_owner, scope_title)
            holds_session = False
            if session_sink is None:
                session_sink = lambda sid: None
        emit = functools.partial(self._analysis_log, source_owner) if source_owner else self.ai_output_signal.emit
        completion_report = parse_completion_result('', receipts)

        def task_result(result):
            nonlocal completion_report
            completion_report = parse_completion_result(result, receipts)
            if not source_owner:
                self._finish_ai_run(result, origin_step or "AI结果")

        def task_finished(code, error_text=""):
            try:
                if not receipts:
                    return
                reason = ''
                if getattr(self, '_task_completion_generation', 0) != completion_generation:
                    reason = '本次运行已停止'
                elif code != 0 or error_text:
                    reason = '本次运行失败'
                elif (self._project is not origin_project
                      or getattr(self.editor, '_schedule_path', '') != origin_path):
                    reason = '项目或任务文件已切换'
                if reason:
                    emit(_TASK_FAIL_RED.format(f'[任务回填] {reason}，未回填任务状态。') + '\n')
                    return
                for notice in completion_report.notices:
                    emit(_TASK_FAIL_RED.format(f'⛔ [任务回填] {notice}') + '\n')
                backfilled = 0
                failures = []
                for task, conclusion in completion_report.completed:
                    rejected = []
                    try:
                        changed = self.editor.set_task_ai_result(
                            task.title, conclusion, step_title=origin_step,
                            expected_task=task, on_rejected=rejected.append,
                        )
                    except Exception as exc:
                        changed = False
                        rejected.append(f'写入失败：{exc}')
                    if changed:
                        backfilled += 1
                    else:
                        detail = rejected[-1] if rejected else '任务未能写入，请检查目标任务列表'
                        failures.append(f'⛔ [任务回填] 任务「{task.title}」未回填：{detail}。')
                for line in failures:
                    emit(_TASK_FAIL_RED.format(line) + '\n')
                if backfilled:
                    # 成功回填只报一行汇总（状态在任务清单可见），失败才逐条红字
                    emit(f'✅ 已回填 {backfilled} 个任务（AI完成）\n')
            finally:
                if on_finished is not None:
                    on_finished(code, error_text)

        self.ai_assistant.clear_input()
        emit(f"\n{'='*60}\n")
        emit("【发送给 AI 的完整提示词】\n\n")
        emit(full_prompt)
        emit(f"\n{'='*60}\n\n")
        emit(f"=== AI 开始处理: {scope_title} ===\n")

        # 上下文清单（人工审阅/编辑版）：会话优先，否则懒加载磁盘版。
        curated = self._active_curated()

        # 摘要续接：先读取 inherited_context.md，收到新会话 init 后才消费，失败可重试。
        # 若上下文清单已指定继承结论（非 None，含空串=明确不带），则用它而不再消费该文件。
        # 分支 run 走另一条路：**不碰那个文件**（它留给下一次主线 run），
        # 改用实时提炼的最近结论 + 并发说明。
        # 卡片恢复同样不碰：被恢复会话的历史本身就是上下文（对齐流水线节点语义）；
        # 压缩续接（compact）经 inherited_context_override 显式带摘要（优先级最高）。
        if inherited_context_override is not None:
            inherited_context = inherited_context_override
        elif session_resume_id:
            inherited_context = ""
        elif not holds_session:
            inherited_context = self._branch_inherited_context()
        elif self._force_new_session:
            inherited_context = read_inherited_context(self._project.local_path)
        elif curated and curated.inherited_context is not None:
            inherited_context = curated.inherited_context
            if inherited_context:
                emit(
                    "📄 本次 AI 调用作为新会话，携带上下文清单指定的旧会话结论（仅供背景参考）\n"
                )
        else:
            inherited_context = (
                read_inherited_context(self._project.local_path)
                if self._project and self._project.local_path
                else ""
            )
            if inherited_context:
                emit(
                    "📄 本次 AI 调用作为新会话，携带旧会话结论（仅供背景参考）\n"
                )

        # 构建 system_prompt（项目信息、资源路径、约束等）
        system_prompt = self._build_system_prompt(
            extra_args,
            use_task=use_task,
            use_task_list=use_task_list,
            inherited_context=inherited_context,
            curated=curated,
            run_options=run_options,
        )

        self._dispatch_ai_run(
            full_prompt,
            system_prompt,
            scope_title,
            extra_args,
            permission_mode=permission_mode,
            inherited_context=inherited_context,
            holds_session=holds_session,
            session_resume_id=session_resume_id,
            # 卡片恢复：init 回传新会话 id 时把仍指旧 id 的兄弟卡片改指新 id
            # （降级换轨后卡片不悬空在死会话上）；主线/分支 run 不挂 sink。
            # 显式传入的 session_sink 优先（压缩续接时 resume id 为空仍要改指）
            session_sink=(
                session_sink
                if session_sink is not None
                else (
                    functools.partial(self._pending_card_session_started, session_resume_id)
                    if session_resume_id
                    else None
                )
            ),
            answers_session_filter=answers_session_filter,
            on_result=task_result,
            on_finished=task_finished,
            # 分组表头：用户输入首行（并发 run 时一眼看出这组是谁的输出）
            run_label=self._plain_run_label(clean_prompt),
            analysis_owner=source_owner,
            run_options_override=run_options,
        )

    def start_companion_task(self, prompt: str, on_finished, *, on_output=None, on_result=None,
                             run_options=None) -> str | None:
        """An approved phone request is literal input in a fresh project session."""
        if not self._project or self._any_run_alive():
            return None
        self._ai_cfg = ai_config.load_config(self._project.local_path)
        prompt = '来自手机、经电脑确认的任务：\n\n' + prompt
        from core.companion.ai_settings import validate_for_project
        options = validate_for_project(Path(self._project.local_path), run_options or {})
        options.setdefault('provider', 'claude')
        system = self._build_system_prompt({}, use_task=False, use_task_list=False, run_options=options)
        ok, message = check_input_length(prompt, system)
        if not ok:
            self.ai_output_signal.emit(f'{message}\n')
            return None
        return self._dispatch_ai_run(prompt, system, '手机任务', {}, permission_mode='default',
                                     session_sink=lambda _sid: None, on_finished=on_finished,
                                     on_output=on_output, on_result=on_result,
                                     run_label='手机任务', run_options_override=options)

    def _analysis_log(self, owner, text):
        from ui.source_analysis import manager_for
        if self._project and self._project.local_path:
            manager = manager_for(self._project.local_path)
            manager.append(owner, text)
            if text.lstrip().startswith(('⛔', '[错误]')):
                manager.show(owner)

    def _finish_ai_run(self, result: str, scope_title: str) -> None:
        """AI run 结束后的公共收尾：标记会话已开（结论由 MainWindow 统一保存）。

        **普通 run 与流水线执行器共用**。运行态按钮的注销不在这里——它由
        ``_dispatch_ai_run`` 按**逐次唯一的登记号**挂在两条出口上（见那里），
        否则并发 run 里后结束的那条会把还在跑的那条一起注销掉。
        """
        self._ai_session_started = True

    def _next_ai_token(self) -> str:
        """在飞 run 的登记号（AIAssistant 计数制的键）。

        **必须逐次唯一**：同项目可并发跑多条 run，用固定串会让后结束的那条把
        还在跑的那条一起注销，用户就此失去停止入口。
        """
        self._ai_run_seq += 1
        return f"sw{self._ai_run_seq:04d}"

    def _new_pipeline_id(self) -> str:
        """流水线实例 id（= AI 输出分组 id，同时是停止/登记键）。"""
        self._pipeline_seq += 1
        return f"p{self._pipeline_seq:04d}"

    @staticmethod
    def _plain_run_label(user_text: str) -> str:
        """普通 run 的分组表头：用户输入首行截断（空输入 → 「手动运行」）。

        与流水线节点（"流水线名 · 节点名"）区分开，并发时一眼看出这组是谁的输出。
        """
        lines = (user_text or "").strip().splitlines()
        first = lines[0].strip() if lines else ""
        return first[:_RUN_LABEL_MAX] if first else "手动运行"

    def _dispatch_ai_run(
        self,
        user_prompt: str,
        system_prompt: str,
        scope_title: str,
        extra_args: dict,
        permission_mode: str = "acceptEdits",
        inherited_context: str = "",
        on_result=None,
        on_finished=None,
        manage_running: bool = True,
        run_label: str = "",
        holds_session: bool | None = None,
        session_resume_id: str = "",
        session_sink=None,
        answers_session_filter: str | None = None,
        session_title: str = "",
        skills_override: list[str] | None = None,
        cwd_override: str | None = None,
        card_scope: bool = False,
        on_output=None,
        report_parent_session_id: str | None = None,
        analysis_owner: str = '',
        analysis_aliases=(),
        run_options_override: dict | None = None,
    ) -> str | None:
        """把「组好的提示词」发出去跑一次（**普通 run 与流水线执行器共用**）。

        与 ``_run_ai_with_prompt`` 分工：那边负责解析命令 / 组 user_prompt /
        组 system_prompt / **slash 命令早退**，这边负责 add_dirs、会话续接
        （resume|fork）、权限模式、每项目 AI 配置字段、快照捕获、调用 run_ai。

        **不做任何 slash 命令解析**：执行器根本不走 ``_run_ai_with_prompt``，
        故 ``/cost`` 的「必须早退」次序约束对流水线**结构性不存在**。

        Args:
            inherited_context: 已消费的继承结论（仅供快照留痕，不再消费文件——
                该文件是一次性的，读完即删，流水线只在起跑前消费一次）
            on_finished: 完成回调（退出码 + 错误文本，空串 = 无错误）。⚠️ 退出码 0
                兼表「跑完」与「用户取消」，不可用判定成功（见 core/ai_module/client.py
                的 _emit_error）；错误文本由 MainWindow 随完成回调带出（流水线执行器
                据此识别 400 会话过长并自动重置续跑）
            manage_running: 是否由本方法登记/注销「AI 运行中」按钮态。
                **流水线节点传 False**：整条流水线只在起跑/结束时切一次，不在节点间
                来回切（否则停止按钮闪烁，且用户的「停止」容易落在节点间隙里）
            run_label: 本次 run 在 AI 输出里的分组表头（空则只显示颜色前缀）
            holds_session: 本次 run 是否持有项目会话（主线）。False = 同项目并发的
                **分支 run**：不 resume/不 fork（会话锁被主线持有，都 resume 同一条会撞
                「Session ID ... is already in use」→ 被降级成空白会话再回写污染项目指针），
                也不回写 `project.session_id`。正常调用方**显式传入**（与它组
                inherited_context 用的是同一次判定）；None = 这里现算一次兜底，
                免得将来新增调用方忘了传就静默 resume 撞锁。
            session_resume_id / session_sink: **sink 会话模式**：流水线独立会话
                （@FLOW 哈希文件夹，见 core/flow_run_store）与「▶ 立即处理」卡片
                恢复共用。``session_sink`` 非 None 即启用：resume ``session_resume_id``
                （空 = 新建）、绝不 fork、绝不碰 project.session_id / 一次性主线
                标志；init 回传的会话 id 交给 sink（流水线侧更新 PipelineRun 并
                落盘文件夹；卡片恢复侧把仍指旧 id 的兄弟卡片改指新 id）。该模式
                下 holds_session 不参与判定。
            answers_session_filter: 待确认答复的注入/消费过滤（与 ``_run_ai_with_prompt``
                组提示词时用的是同一个值，两处必须同源，规则见
                core.ai_module.pending_questions.records_for_session）。**None = 本次 run
                未注入答复段**（普通 AI 提问不携带，用户拍板：非阻塞卡片只能由
                「▶ 立即处理」主动触发），消费侧以段标题为准天然早退。
            session_title: 会话标签的显示名（流水线运行：任务标题作为会话标题，
                纯展示、不进任何键）。空 = 标签照旧用 id 前 8 位。
        """
        # MainWindow 由构造注入（不再爬父链——面板处于 Tab 中，层级不固定）
        main_window = self._main_window
        if main_window is None:
            self.ai_output_signal.emit("[错误] 无法获取 MainWindow 实例\n")
            return

        project_dir = self._project.local_path if self._project else None
        from core.ai_path_context import with_path_context
        system_prompt = with_path_context(system_prompt, project_dir, cwd_override or project_dir)
        from core.ai_module.execution_policy import with_execution_policy
        system_prompt = with_execution_policy(system_prompt)
        cfg_file_exists = bool(
            project_dir and os.path.exists(ai_config.project_config_path(project_dir))
        )
        cfg = ai_config.load_config(project_dir) if project_dir else ai_config.default_config()
        self._ai_cfg = cfg  # 流水线路径不经 _run_ai_with_prompt，这里补上赋值保持一致
        # 使用调用方给的权限模式；配置文件存在时为默认，显式选了非 acceptEdits 则覆盖
        # （acceptEdits 是悬浮窗的历史默认值，视为未显式选择）。**不引入 bypassPermissions**。
        extra = self._build_extra_args(extra_args)
        if not card_scope and session_sink is None and not extra_args.get('init'):
            from core.specifications.store import SpecificationStore,step_key
            step = getattr(getattr(self,'editor',None),'current_step',None)
            if project_dir and step is not None:
                try:
                    specifications = SpecificationStore(project_dir)
                    feature = specifications.bound(step_key(step))
                    if feature:
                        extra['specification_context'] = specifications.execution_context(feature)
                except (OSError,ValueError) as exc:
                    self.ai_output_signal.emit('[规格开发] '+str(exc)+'\n')
                    return None
        assistant = self.__dict__.get("ai_assistant")
        run_options = deepcopy(run_options_override if run_options_override is not None else
                               (assistant.get_run_options() if assistant and hasattr(assistant, "get_run_options") else {}))
        from core.ai_module.providers import normalize_provider
        from core.ai_module.runtime_choices import project_config_for_run
        provider = normalize_provider(run_options.get('provider'))
        cfg = project_config_for_run(cfg, run_options)
        extra['provider'] = provider
        extra['spec_review_enabled'] = bool(run_options.get('spec_review_enabled', True))
        extra.setdefault('strict', cfg.strict)
        if provider == 'chatgpt':
            extra.setdefault('codex_cli_path', cfg.codex_cli_path or None)
            extra.setdefault('codex_request_timeout', cfg.codex_request_timeout)
        elif provider != 'claude':
            extra.setdefault('provider_options', cfg.provider_options)
            extra.setdefault('opencode_options', cfg.opencode_options)
        extra.setdefault('extensions', cfg.extensions)
        if run_options.get("model"):
            extra.setdefault("model", run_options["model"])
        # 悬浮窗预设/扩展思考（临时生效，优先级：显式模型/深度选择 > 预设 > 项目配置）：
        # 预设套在内存 cfg 上（apply_preset 只改对象、不落盘），之后的 permission/model/
        # effort 分支自然读到预设值；显式选择仍经 extra / cfg_kwargs 覆盖盖在上面。
        preset_name = str(run_options.get("preset") or "") if provider == 'claude' else ''
        graph_choice = run_options.get("enable_code_analysis")
        if graph_choice is not None:
            cfg.enable_code_analysis = bool(graph_choice)
        thinking_choice = run_options.get("thinking")
        if preset_name or thinking_choice is not None or provider != 'claude':
            # 用户在悬浮窗显式选了预设/思考开关 → 即使项目没有配置文件也按「有配置」
            # 组装 cfg_kwargs，预设与开关的字段才会进入本次 run（未选时行为不变）
            cfg_file_exists = True
        if cfg_file_exists and permission_mode == "acceptEdits" and not run_options.get('permission_explicit'):
            extra["permission_mode"] = cfg.permission_mode
        else:
            extra["permission_mode"] = permission_mode

        # 模型：配置文件为默认，/model 命令显式覆盖
        if not extra.get("model") and cfg_file_exists:
            extra["model"] = cfg.model

        if manage_running:
            # 逐次唯一的登记号：同项目可并发跑多条 run，谁结束只注销谁。
            # 注销挂在**两条出口**上（结果回调 + 完成回调），remove_run 幂等——
            # 只挂结果回调会在 run 出错（没有 success 文本）时漏注销 → 按钮永远
            # 停在「⏹️ 停止 AI」，用户失去入口。
            token = self._next_ai_token()
            run_scope = ('source', analysis_owner) if analysis_owner else self._ai_step_scope()
            stop_key = [None]
            def stop_run():
                if stop_key[0]:
                    from core.ai_module import stop_claude
                    return stop_claude(stop_key[0])
                return False
            self.ai_assistant.add_run(token, scope=run_scope, stop=stop_run)
            inner_result, inner_finished = on_result, on_finished

            def _result_then_release(result, _t=token, _cb=inner_result):
                self.ai_assistant.remove_run(_t)
                if _cb is not None:
                    _cb(result)

            def _finished_then_release(code, error_text="", _t=token, _cb=inner_finished):
                self.ai_assistant.remove_run(_t)
                if _cb is not None:
                    _cb(code, error_text)

            on_result = _result_then_release
            on_finished = _finished_then_release

        # 构建 add_dirs（自动知识库/技能库 + 每项目配置的附加目录）
        add_dirs = self._effective_add_dirs(cfg)

        # 上下文清单（人工审阅/编辑版）：会话优先，否则懒加载磁盘版。
        curated = self._active_curated()

        # 会话续接：用项目的 session_id，首次用 --session-id 指定，后续用 --resume 延续。
        # 若设置了分叉源，则 resume 该源会话并 fork 出新 id（继承其历史，老会话不变）
        from core.ai_module.main_sessions import main_session, remember_main_session
        current_session_id = self._project.session_id if self._project else ''
        project_session_id = main_session(project_dir, current_session_id, provider)
        if session_sink is not None:
            # —— 流水线独立会话（@FLOW 哈希文件夹，core/flow_run_store）——
            # resume 自己文件夹里的会话 id（没有 = 新建），**永不碰项目主线**：
            # 不 resume/fork project.session_id、不写回指针、不消费
            # _force_new_session/_fork_source_session_id（一次性标志归主线）。
            # 会话说明行由 _on_flow_run_requested 起跑时一次性给出，逐节点不再刷。
            resume = bool(session_resume_id)
            fork_session = False
            session_id_for_run = session_resume_id or None

            def _on_session_id(new_sid: str) -> None:
                """init 回传的会话 id → 交给 sink（更新 PipelineRun + 落盘文件夹）。"""
                if new_sid:
                    session_sink(new_sid)
        else:
            if holds_session is None:  # 兜底（见 docstring）；正常调用方显式传
                holds_session = self._holds_session()
            if holds_session:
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
                    fork_session = False
                    session_id_for_run = None if self._force_new_session else (project_session_id or None)

                def _on_session_id(new_sid: str) -> None:
                    """Claude 返回的 session_id，回写到项目并持久化"""
                    if not new_sid:
                        return
                    try:
                        if self._project and self._project.session_id:
                            remember_main_session(project_dir, self._project.session_id)
                        remember_main_session(project_dir, new_sid, provider)
                    except (OSError, ValueError, TimeoutError) as exc:
                        self.ai_output_signal.emit(f'[主会话索引未保存] {exc}\n')
                    self._force_new_session = False
                    self._ai_session_started = True
                    if inherited_context and self._project:
                        if read_inherited_context(self._project.local_path) == inherited_context:
                            consume_inherited_context(self._project.local_path)
                    if new_sid and self._project and self._project.session_id != new_sid:
                        self._project.session_id = new_sid
                        self._persist_session_id(new_sid)
                    # 分叉完成后清空分叉源（本次调用已生成新会话）
                    if self._fork_source_session_id:
                        self._fork_source_session_id = None
            else:
                # 并发分支 run（session 走主线）：开全新会话，**项目指针归主线**。
                # 不复位 _force_new_session / _fork_source_session_id —— 那两个一次性标志
                # 属于主线（分支若消费掉，主线下次调用就静默丢了用户要的会话语义）。
                self.ai_output_signal.emit(
                    "🧵 本次为并发分支运行（本项目另有 run 在跑主线会话）："
                    "开全新会话，不续接主线历史\n"
                )
                resume = False
                fork_session = False
                session_id_for_run = None

                def _on_session_id(new_sid: str) -> None:
                    """分支会话是一次性的：只留痕，**不回写** project.session_id。

                    回写会让分支的空白会话顶掉项目真正的主线会话——项目就此「忘记」
                    用户那条对话（这正是并发下最隐蔽的一处损坏）。
                    """
                    if new_sid:
                        self.ai_output_signal.emit(
                            f"🧵 分支会话 {new_sid[:8]}...（一次性，不写回项目会话指针）\n"
                        )

        # 配置文件存在时，把 P0+P1 配置字段一并注入 run_ai（显式运行期值仍优先）
        # 技能优先级：本次临时覆盖(_temp_skills，来自「查看任务」/悬浮窗运行配置卡) > 上下文清单 > 项目配置。
        skills_for_run = (list(skills_override) if skills_override is not None
                          else list(run_options['skills']) if 'skills' in run_options
                          else self._skills_for_run(cfg, curated)) or None
        # 工具同款临时优先级（悬浮窗运行配置卡）：_temp_tools > cfg.allowed_tools
        tools_for_run = (list(run_options['tools']) if 'tools' in run_options else self._tools_for_run(cfg)) if provider == 'claude' else None
        cfg_kwargs: dict = {}
        if cfg_file_exists:
            cfg_kwargs = dict(
                allowed_tools=list(tools_for_run) if tools_for_run else None,
                max_turns=cfg.max_turns,
                enable_session_store=cfg.enable_session_store,
                tier_models=cfg.tier_models or None,
                fallback_model=cfg.fallback_model or None,
                disallowed_tools=list(cfg.disallowed_tools) if cfg.disallowed_tools else None,
                permission_prompt_tool_name=cfg.permission_prompt_tool_name or None,
                system_prompt_preset=cfg.system_prompt_preset,
                system_prompt_append=cfg.system_prompt_append,
                skills=skills_for_run,
                skill_context_mode=cfg.skill_context_mode,
                tool_output_limit=cfg.tool_output_limit,
                auto_handoff_tokens=cfg.auto_handoff_tokens,
                skill_descriptions=cfg.skill_descriptions or None,
                mcp_servers=effective_servers(self._project.local_path, cfg.mcp_servers, enabled=cfg.enable_code_analysis),
                enable_hypium=cfg.enable_hypium,
                enable_user_tool=cfg.enable_user_tool,
                enable_code_analysis=cfg.enable_code_analysis,
                enable_ask_user=cfg.enable_ask_user,
                enable_history=cfg.enable_history,
                enable_actions=cfg.enable_actions,
                enable_harmony_docs=cfg.enable_harmony_docs,
                # 项目记忆（agentmemory）：所有项目默认启用，项目 AI 配置「MCP」页可关
                enable_agent_memory=cfg.enable_agent_memory,
                agent_memory_handoff=cfg.agent_memory_handoff,
                # MCP 工具提示词（已解析生效文本）：user → confirm 工具描述（client.py），
                # 其余 → 系统提示词「内建 MCP 使用注意事项」段（见 _mcp_prompt_notes）。
                mcp_prompts=ai_config.resolved_mcp_prompts(cfg) or None,
                env_vars=cfg.env_vars or None,
                add_dirs_note=cfg.add_dirs_note or None,
                max_budget_usd=cfg.max_budget_usd,
                continue_conversation=cfg.continue_conversation and session_sink is None,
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
            if skills_for_run:
                ai_config.ensure_skills_registered(getattr(load_settings(), "skill_path", ""))
        elif self._temp_tools:
            # 无配置文件但用户在悬浮窗运行配置卡临时选了工具 → 也带上（对齐技能临时语义）
            cfg_kwargs = {"allowed_tools": list(self._temp_tools)}

        if graph_choice is not None:
            # 即使项目尚无配置文件，本次勾选/取消也必须进入 SDK，不写回配置。
            cfg_kwargs.update(enable_code_analysis=cfg.enable_code_analysis,
                              mcp_servers=effective_servers(project_dir, cfg.mcp_servers, enabled=cfg.enable_code_analysis))
        # 项目记忆（agentmemory）：所有项目默认启用。没有配置文件的项目也按默认配置带上——
        # 「默认都用记忆」不依赖项目有没有 settings.yaml。
        cfg_kwargs.setdefault("enable_agent_memory", cfg.enable_agent_memory)
        cfg_kwargs.setdefault("agent_memory_handoff", cfg.agent_memory_handoff)
        if 'tools' in run_options and provider == 'claude':
            cfg_kwargs['allowed_tools'] = tools_for_run or None
        if 'skills' in run_options:
            cfg_kwargs['skills'] = skills_for_run
            if skills_for_run and not cfg_file_exists:
                ai_config.ensure_skills_registered(getattr(load_settings(), "skill_path", ""))

        if run_options.get("effort"):
            cfg_kwargs["effort"] = run_options["effort"]
        # 悬浮窗「扩展思考」显式开关 > 预设 > 项目配置（None = 未显式选择，不覆盖）
        if thinking_choice is not None:
            cfg_kwargs["thinking"] = thinking_choice

        if card_scope:
            # Remove project-wide prompt additions and implicit conversation continuation.
            cfg_kwargs.update(system_prompt_append='', continue_conversation=False,
                              add_dirs_note=None, skills=None)

        # —— 捕获「本次实际发送」的完整载荷快照（供「🧭 上下文镜」对话框记录「刚发送」）——
        # 只记 payload（prompt/system/config/会话/技能/继承结论）；tree-sitter 图谱/影响面
        # 是纯分析、不属于「发送内容」，留待「🔄 用当前状态重新计算」时实时算，避免拖慢真实运行。
        try:
            skill_def = ""
            if skills_for_run:
                skill_vars = getattr(cfg, "skill_variables", None) or {}
                try:
                    skill_def = get_skill_registry().build_prompt(
                        skills_for_run, variables=skill_vars,
                        descriptions=cfg.skill_descriptions or None,
                        mode=cfg.skill_context_mode)
                except Exception:  # noqa: BLE001
                    skill_def = ""
            self._last_snapshot = build_context_snapshot(
                project_dir or "",
                base_user_prompt=user_prompt,
                system_prompt=system_prompt,
                config_fields={
                    "provider": provider,
                    "auto_handoff_tokens": cfg.auto_handoff_tokens,
                    "model": extra.get("model", getattr(cfg, "model", "")),
                    "fallback_model": cfg_kwargs.get("fallback_model", getattr(cfg, "fallback_model", "")),
                    "allowed_tools": cfg_kwargs.get("allowed_tools") or tools_for_run or getattr(cfg, "allowed_tools", []),
                    "disallowed_tools": cfg_kwargs.get("disallowed_tools") or getattr(cfg, "disallowed_tools", []),
                    "max_turns": cfg_kwargs.get("max_turns", getattr(cfg, "max_turns", 0)),
                    "permission_mode": extra.get("permission_mode", getattr(cfg, "permission_mode", "")),
                    "thinking": cfg_kwargs.get("thinking", getattr(cfg, "thinking", "")),
                    "effort": cfg_kwargs.get("effort", getattr(cfg, "effort", "")),
                    "max_thinking_tokens": cfg_kwargs.get("max_thinking_tokens", getattr(cfg, "max_thinking_tokens", 0)),
                    "max_budget_usd": cfg_kwargs.get("max_budget_usd", getattr(cfg, "max_budget_usd", 0.0)),
                    "output_format": cfg_kwargs.get("output_format", getattr(cfg, "output_format", "")),
                    "init": extra_args.get("init", False),
                    "compact": bool(extra.get("compact", getattr(cfg, "compact", False))),
                    "strict": bool(extra.get("strict", getattr(cfg, "strict", False))),
                    "continue_conversation": cfg_kwargs.get("continue_conversation", getattr(cfg, "continue_conversation", False)),
                    "cwd": project_dir or "",
                    "env_vars": cfg_kwargs.get("env_vars") or (getattr(cfg, "env_vars", {}) or {}),
                    "mcp_servers": effective_servers(self._project.local_path, cfg_kwargs.get("mcp_servers") or getattr(cfg, "mcp_servers", []), enabled=cfg.enable_code_analysis),
                    "session_store_flush": cfg_kwargs.get("session_store_flush", getattr(cfg, "session_store_flush", "")),
                    "enable_hypium": cfg_kwargs.get("enable_hypium", getattr(cfg, "enable_hypium", True)),
                    "enable_user_tool": cfg.enable_user_tool,
                    "enable_code_analysis": cfg.enable_code_analysis,
                    "enable_ask_user": cfg.enable_ask_user,
                    "enable_actions": cfg.enable_actions,
                    "enable_history": cfg.enable_history,
                    "include_dir_tree": cfg.include_project_tree,
                    "skill_definition": skill_def,
                },
                add_dirs=add_dirs,
                skills=skills_for_run or [],
                inherited_context=inherited_context,
                session={"session_id": session_id_for_run or "", "resume": resume, "fork_session": fork_session},
                graph_edges={},
                blast=None,
                inventory=None,
                curated=curated,
                source="sent",
            )
        except Exception as e:  # noqa: BLE001
            self._last_snapshot = None
            print(f"[DEBUG] 捕获 last_snapshot 失败: {e}")

        # 调用 main_window.run_ai（workspace_key = 本项目的 workspace：
        # AI client/输出/任务队列随项目隔离，多 Tab 并行互不干扰）
        # 注意：init 参数需要显式传入，因为 _build_extra_args 不再返回 init 键
        # （init 键会导致 ClaudeAgentOptions 抛出 TypeError）
        output_target = None
        analysis_done = [False]
        analysis_run = ['']
        if analysis_owner:
            from ui.source_analysis import manager_for
            output_target = manager_for(project_dir).target(analysis_owner, session_title or run_label or scope_title, analysis_aliases)
            if json.loads(analysis_owner)[0] in ('loop', 'card'):
                manager_for(project_dir).append(analysis_owner, '\n\n【发送给 AI 的完整提示词】\n\n' + user_prompt + '\n\n')
            previous_finished = on_finished
            def analysis_finished(code, error=''):
                analysis_done[0] = True
                output_target._source_analysis_runs.pop(analysis_run[0], None)
                if previous_finished:
                    previous_finished(code, error)
            on_finished = analysis_finished
        run_id = main_window.run_ai(
            user_prompt=user_prompt,
            assistant=getattr(self, 'ai_assistant', None),
            assistant_scope=run_options.get('_assistant_scope', ('source', analysis_owner) if analysis_owner else
                                            getattr(getattr(self, 'ai_assistant', None), '_current_scope', None)),
            system_prompt=system_prompt,
            project_root=project_dir,
            cwd=cwd_override or project_dir,
            add_dirs=add_dirs,
            on_result=on_result,
            on_finished=on_finished,
            on_output=on_output,
            report_role='card' if card_scope else ('child' if session_sink is not None or not holds_session else 'main'),
            report_parent_session_id=(report_parent_session_id if report_parent_session_id is not None else project_session_id),
            session_id=session_id_for_run,
            resume=resume,
            fork_session=fork_session,
            on_session_id=_on_session_id,
            # 用量落盘：run 结束（ResultMessage）后把这一轮的 token/费用追加到
            # <项目>/.worknode/usage.jsonl（「token消费」对话框的数据源）。
            # 走 ctx.ai_on_usage 回主线程写，不新增信号/线程（见 CLAUDE.md #8/#10）。
            on_usage=lambda usage, _title=scope_title: self._record_usage(usage, _title),
            init=extra_args.get("init", False),
            workspace_key=self._workspace.key if self._workspace else None,
            run_label=run_label,
            session_title=session_title,
            output_widget=output_target,
            **extra,
            **cfg_kwargs,
        )
        if manage_running:
            if run_id and self._workspace:
                from core.ai_module import run_client_key
                stop_key[0] = run_client_key(self._workspace.key, run_id)
            elif not run_id:
                self.ai_assistant.remove_run(token)
        if output_target is not None and run_id and not analysis_done[0]:
            analysis_run[0] = run_id
            output_target._source_analysis_runs[run_id] = self._workspace.key if self._workspace else ''

        # 待确认答复是**一次性**的（对齐 consume_inherited_context）：真正发出去了
        # 才标已消费——组了词却没发出去（早退分支/异常）不该算已消费。
        # 过滤与组词同源（answers_session_filter）：每次 run 只消费它注入过的
        # 那些记录，别的会话的卡片留给自己的会话（流水线节点提示词无该段 →
        # 段标题不在 → no-op，现状不变）。
        if not card_scope:
            self._consume_pending_answers(user_prompt, session_filter=answers_session_filter)
        return run_id

    # ============================================================
    # 流水线（flowchart_ai）宿主串行执行
    # ============================================================

    def _on_flow_inspect_requested(self, name: str, task_title: str = '') -> None:
        from ui.components.flowchart_run_dialog import FlowchartRunDialog
        site = _displayed_step_title(self.editor) if not task_title else ''
        def stop():
            if pr := self._find_pipeline(name, task_title, site):
                self.stop_pipeline(pid=pr.pid)
        def failures():
            pr = self._find_pipeline(name, task_title, site)
            return dict(pr.runner.failures) if pr and pr.runner else {}
        try:
            dialog = FlowchartRunDialog(self, provider=lambda: (self.editor.editor_text, self.editor.document_text()),
                project_dir=self._project.local_path if self._project else '', name=name, task=task_title, site=site,
                run=lambda restart: self._on_flow_run_requested(name, task_title, restart=restart), stop=stop,
                failures=failures)
            dialog.exec()
        except ValueError as exc:
            QMessageBox.information(self, tr('无法查看流程'), str(exc))

    def _on_flow_run_requested(self, name: str, task_title: str = "", *, restart: bool = False) -> None:
        """仅含脚本或人工步骤的执行无需 AI 配置。"""
        if name:
            launch = functools.partial(self._start_flow_run, name, task_title,
                                       **({'restart': True} if restart else {}))
            site = _displayed_step_title(self.editor) if not task_title else ''
            if self._project:
                try:
                    source = project_definition_document(self.editor.document_text(), self._project.local_path)
                    chart = find_flowchart_by_name(source, name)
                    if chart:
                        state = find_flow_state(getattr(self.editor, 'editor_text', ''), name, task_title, exact=True) if not restart else None
                        pending = reset_flow_progress(chart) if restart else apply_flow_state(chart, state)
                        plans, _ = build_node_plan(pending)
                        if plans and all(p.execution.kind != 'ai' for p in plans):
                            return launch()
                except ValueError as error:
                    self.ai_output_signal.emit(f'无法读取流程：{error}\n')
                    return
            request_plugin_ai(self, ("重新执行 · " if restart else "") + f"流水线「{name}」" + (f" · {task_title}" if task_title else ""),
                              launch, source_identity=lambda: flow_request_identity(self, name, task_title),
                              scope=('flow', name.strip(), task_title.strip(), site))

    def _start_flow_run(self, name: str, task_title: str = "", user_input: str = "",
                        permission_mode: str = "acceptEdits", run_options: dict | None = None,
                        *, restart: bool = False) -> None:
        """预览里点了「▶ 执行流程」：物化调用处清单 → 校验 → 建执行器 → 起跑。

        ``task_title`` 是调用它的任务卡片标题（块头部那颗 ▶ / 散文 flowref 为空）
        ——它既是 ```flow_status``` 清单的两个定位维度之一（同名流水线被多个调用
        处引用时靠它区分），也是任务状态回传的目标。``(name, "")`` 且文档存在
        散文默认调用处（任务正文外的 flowref）→ **散文运行**：键保持 ""、不回退
        任务绑定、不写任务状态（set_task_status 本就按 ``pr.task_title`` 门控）。
        """
        if not name:
            return
        run_options = deepcopy(run_options or {})
        # 守卫**收窄到同一个调用处**：不同任务卡片各跑各的流水线是被允许的
        # （同项目并发 run，per-run client key + 输出分组，见 CLAUDE.md #10）。
        # 只有同一 (流水线名, 任务标题, 站点) 被重复起跑才是真冲突——两条执行器会
        # 争抢同一批 ```flow_status``` 清单行。以前这里是「全局只允许一条」+「AI 在跑
        # 就不许起流水线」，正是挡住「两个任务同时执行」的那两行。站点维度：散文
        # ""-键运行按**引用所在步骤**区分（写回已是文档级，#7/#8 可同时各跑各的）；
        # 带任务标题的运行键本就唯一、站点为 ""。
        site_step = _displayed_step_title(self.editor) if not task_title.strip() else ''
        source_owner = owner_key('flow', name, task_title, site_step)
        emit = functools.partial(self._analysis_log, source_owner)
        stopping = self.__dict__.get('_pipeline_stopping', {}).get(source_owner)
        if stopping is not None:
            if not stopping.is_set():
                emit(f"⏳ 流水线「{name}」正在停止，请稍后再执行\n")
                return
            self._pipeline_stopping.pop(source_owner, None)
        existing = self._find_pipeline(name, task_title, site_step)
        if existing is not None and existing.runner is not None and existing.runner.is_active:
            if restart:
                emit(f"⛔ 流水线「{name}」仍在执行，请先停止后再重新执行\n")
                return
            # 节点间隙**不是**「残留」：phase=RUNNING 时那条 singleShot 马上会起下一个
            # 节点，只是此刻 client 注册表恰好是空的（上一个节点已 remove_client）。
            # 少了这一档，正在跑的流水线会被自己的自愈分支误杀。
            if existing.local_job or existing.runner.is_between_nodes or self._any_run_alive(exclude_pid=existing.pid):
                emit(
                    f"⛔ 流水线「{name}」在该任务上已在执行中，"
                    "请先停止或等它跑完\n")
                return
            # 自愈：执行器处于 WAITING 且项目里已无任何在飞 AI run，说明完成回调
            # 丢了（工作区关闭时 _ws_alive 会丢掉排队的 finish 信号）。不复位的话
            # is_active 永远是 True、这条流水线再也起不来，用户只能重开项目 Tab。
            existing.runner.notify_stop("检测到残留执行器，已复位")
            emit("ℹ️ 检测到残留的流水线执行器，已复位\n")
        if self._project is None:
            emit("⛔ 未加载项目，无法执行流水线\n")
            return

        # 定义查找走**整份文档**（勿回退成 editor_text）：步骤式编辑只装当前步骤，
        # 而「定义集中在 # 项目任务计划、引用散在各 # 步骤」是常见写法——步骤内
        # 查找会报「找不到名为 X 的流水线」（真机报过）。站点/清单仍在当前步骤
        # （text），只有定义定位与结构指纹用 document_text。
        text = self.editor.editor_text
        doc_text = project_definition_document(self.editor.document_text(), self._project.local_path if self._project else "")
        if count_flowchart_name(doc_text, name) > 1:
            emit(
                f"⛔ 有多个名为「{name}」的流水线，无法确定执行哪一个，请先改名\n")
            return
        chart = find_flowchart_by_name(doc_text, name)
        if chart is None:
            emit(
                f"⛔ 找不到名为「{name}」的流水线（内容可能刚被修改，请刷新预览）\n")
            return

        from core.md_plugins.flowchart_graph import validated_node_order
        try:
            validated_node_order(chart)
        except ValueError as exc:
            emit('⛔ ' + str(exc) + '\n')
            return

        # 散文站点判定（在物化**之前**）：▶ 没带任务标题、而文档里存在 (name, "")
        # 的散文默认调用处（任务正文外的 flowref / 散文 @FLOW）→ 本次按 ""-键
        # 运行，下面的「回退 @FLOW 绑定任务」跳过——否则会先以 "" 物化、再以
        # (name, 绑定标题) 起跑，首节点写回 R3 中止（状态与运行两个键对不上）。
        prose_site = not task_title and find_flow_ref_site(text, name, "") == "prose"

        # 首次触发：把调用处的 ```flow_status``` 清单物化进引用位置（幂等，已有块
        # 则原样）。必须在 find_flow_state 之前——否则第一个节点找不到清单、写回
        # 全落空。返回 False（找不到匹配的 flowref/@FLOW 引用 / 流水线没有节点）
        # → 提示并取消：静默起跑的没有清单流水线会在首节点写回时 R3 中止，任务
        # 状态却被置 ▶，用户看到的就是「任务在进行、清单却始终不出现」。
        if not self.editor.materialize_flow_state(name, task_title):
            emit(
                f"⛔ 无法为任务「{task_title or name}」生成流水线状态清单"
                "（找不到它的 flowref/@FLOW 引用，或该流水线没有节点），已取消执行\n")
            return
        text = self.editor.editor_text
        state = find_flow_state(text, name, task_title, exact=True)
        # 用**覆盖后的 chart** 建执行器：清单里已把某节点标成 AI完成/完成时，
        # 它与「第 k/N 个节点」「跳过原因」必须和块上显示的一致，否则执行器会去跑
        # 一个块上写着「已完成」的节点。
        chart = apply_flow_state(chart, state)
        if restart:
            chart = reset_flow_progress(chart)
            if not build_node_plan(chart)[0]:
                emit("⛔ 该流水线没有可重新执行的节点\n")
                return

        # 会话：流水线一律走**独立会话**（@FLOW 哈希文件夹，core/flow_run_store）——
        # 不 resume 项目主线、不写回指针、不消费主线的一次性标志
        # （_force_new_session / _fork_source_session_id / inherited_context.md 都留给
        # 下一次主线 run）。system_prompt 的继承上下文固定走**只读**的分支提炼。
        inherited_context = self._branch_inherited_context()
        # system_prompt 每条流水线只算一次、N 次启动复用同一字符串：dir-tree 段预算
        # 4k token，逐节点重算等于白付 N 遍；前缀相同还能提高链式会话的缓存命中率。
        # 计划本身已由节点提示词承载，故这里不带任务/任务列表。
        try:
            self._ai_cfg = ai_config.load_config(self._project.local_path)
            system_prompt = self._build_system_prompt(
                {},
                use_task=False,
                use_task_list=False,
                inherited_context=inherited_context,
                curated=self._active_curated(),
                run_options=run_options,
            )
        except Exception as e:  # noqa: BLE001
            system_prompt = ""
            emit(f"[警告] 系统提示词构建失败，本次不带：{e}\n")

        run_options.setdefault('skills', pipeline_skill_names(self, run_options))
        # 任务状态回传的目标：正文里 `@FLOW <名>` / flowref 绑定了这条流水线的任务。
        # 优先用 ▶ 带来的（调用处清单的两个定位维度之一），块头部那颗 ▶ 没有任务
        # 标题时才回退到「正文里绑定了这条流水线的任务」；散文站点（prose_site）
        # 不回退——它的键就是 ""，回退会让运行键与清单块对不上。
        # 无可跑节点（全都已提交过）时不置位——否则 start() 会立刻以「没有待执行的
        # 节点」失败结束，任务白挂一个「正在进行」再也回不来。
        if not task_title and not prose_site:
            task_title = task_title or (
                self._pipeline_bound_task_title(chart) if build_node_plan(chart)[0] else ""
            )

        # —— 独立会话持久化（@FLOW 哈希文件夹）——
        # 键 = (chart_name, task_title, 站点) 终值（与 site 同一归一）；ensure 建文件夹并
        # 比对定义指纹（失配自动重置会话、结论保留），返回留存会话 id（无 = 本次新建）。
        # project_dir 为空（极端情况）时整段跳过：仅内存链式，节点间续接不受影响。
        chart_name_key = (chart.name or name or "").strip()
        task_title_key = (task_title or "").strip()
        # 站点维度（勿回退成共享 "" 键）：散文 flowref 省略 task 时全文档都落 (名, "")
        # 一个键——#7/#8 两个步骤各自引用同一条流水线会共享同一个 flow_runs 文件夹，
        # 后跑的 resume 先跑的会话（真机报过「8 用的也是 7 的会话 ID，导致 7 无法执行」）。
        # 这里给 ""-键运行加上**引用所在步骤标题**做第三维：不同步骤的散文引用各开各的
        # 文件夹（会话/结论/指纹互不串台，同一步骤内再点 ▶ 照常续接）。带任务标题的
        # 运行键本就唯一，站点保持 ""（存量文件夹不动，两参哈希与旧版逐位一致）。
        # 起跑步骤：store_site（散文 ""-键的站点维度）、origin_step（写回/goal
        # 取源定向）与 session_title 的步骤回退三处共用，只读一次。
        start_step = self.editor.current_step
        start_step_title = (
            (start_step.title or "").strip()
            if start_step is not None and start_step.level > 0 else ""
        )
        store_site = ""
        if not task_title_key:
            # 根级（level 0）没有「步骤」可言：站点保持 ""（与旧版两参哈希一致，
            # 存量根级运行文件夹不孤儿）
            store_site = start_step_title
        project_dir = self._project.local_path if self._project else ""
        if restart:
            from ui.pipeline_restart import restart_pipeline
            try:
                archive = restart_pipeline(self.editor, project_dir, chart, task_title_key, store_site)
            except Exception as exc:
                emit(f"⛔ 重新执行准备失败，未启动流水线：{exc}\n")
                return
            text = self.editor.editor_text
            emit(f"↻ 已重置本调用处的全部节点进度，将从头执行；上次记录：{archive}\n")
        # 会话标题（任务标题作为会话标题，**纯展示**、不进任何键）：任务绑定 →
        # 直接用任务标题；散文 → 引用站点最近的标题（tasklist 载体的标题行 /
        # 按行距最近的任务条目标题）；再回落起跑步骤标题 → 流水线显示名。
        # 随 meta.json 落盘（重开项目时可复原）并随每个节点 run 命名会话标签。
        session_title = resolve_pipeline_session_title(
            text, name, task_title_key,
            step_title=start_step_title, fallback=chart_label(chart),
        )
        session_id = ""
        prev_seed = ""
        if project_dir:
            stored_sid = flow_run_store.read_session_id(
                project_dir, chart_name_key, task_title_key, store_site)
            session_id = flow_run_store.ensure_run_state(
                project_dir, chart_name_key, task_title_key,
                flow_fence_fingerprint(project_definition_document(self.editor.document_text(), self._project.local_path if self._project else ""), name),
                store_site,
                session_title=session_title,
                rules_fingerprint=pipeline_rules_revision(self, run_options),
            )
            if stored_sid and not session_id:
                emit(
                    "♻️ 流程或技能规则已变更：流水线会话已重置（节点结论保留，将从当前节点以新会话续跑）\n"
                )
            if not chart.has_parameters:
                prev_seed = self._seed_prev_result(
                    project_dir, chart_name_key, task_title_key, chart, store_site)
            if session_id:
                emit(
                    f"🧵 流水线独立会话：续接 {session_id[:8]}…"
                    f"（.worknode/flow_runs/{flow_run_store.flow_run_hash(chart_name_key, task_title_key, store_site)}/）\n"
                )
            else:
                emit(
                    "🧵 流水线独立会话：本次新建（会话 id 与各节点结论将存到 "
                    ".worknode/flow_runs/ 下该流水线的文件夹）\n"
                )

        # origin_step：全部运行都记（与 store_site 语义不同）——写回已文档级、
        # 步骤守卫已删，用户跑动中切看别的步骤时，目标解析仍取这一步的文本
        from core.project.workflow_policy import working_directory
        try:
            working_dir = working_directory(project_dir)
        except (ValueError, OSError) as error:
            emit(f'⛔ {error}\n')
            return
        pr = PipelineRun(
            working_dir=working_dir,
            pid=self._new_pipeline_id(),
            chart=chart,
            chart_name=(chart.name or name).strip(),
            task_title=task_title,
            site=((name or "").strip(), (task_title or "").strip(), store_site),
            store_site=store_site,
            origin_step=start_step_title,
            system_prompt=system_prompt,
            user_input=user_input,
            permission_mode=permission_mode,
            run_options=run_options,
            prev_result=prev_seed,
            session_id=session_id,
            session_title=session_title,
        )
        pr.analysis_owner = source_owner
        from ui.source_analysis import manager_for
        manager_for(project_dir).target(source_owner)._source_analysis_cancel = lambda: self.stop_pipeline(pid=pr.pid)
        # 回调经 partial 前置本实例：pipeline_runner 的协议**一行不改**，两条
        # 流水线各拿各的 chart/任务标题/前序结论，写回不会串到别人的清单块。
        from core.md_plugins.flow_outputs import FlowOutputs
        pr.runner = PipelineRunner(
            chart,
            output_store=FlowOutputs(
                flow_run_store.run_folder(project_dir, chart_name_key, task_title_key, store_site),
                pipeline_rules_revision(self, run_options),
            ) if project_dir else None,
            compose=functools.partial(self._pipeline_compose, pr),
            launch=functools.partial(self._pipeline_launch, pr),
            cancel_node=functools.partial(self._cancel_pipeline_node, pr),
            write_back=functools.partial(self._pipeline_write_back, pr),
            # 指纹与起跑同源：都读整份文档（定义可在别的步骤，步骤内读恒空指纹
            # 会让「定义被改」守卫失明）。
            read_fingerprint=lambda: flow_fence_fingerprint(
                project_definition_document(self.editor.document_text(), self._project.local_path if self._project else ""), name)
                + pipeline_rules_revision(self, run_options),
            check_prompt=functools.partial(self._pipeline_check_prompt, pr),
            log=functools.partial(self._pipeline_log, pr),
            progress=functools.partial(self._on_pipeline_progress, pr),
            finished=functools.partial(self._on_pipeline_finished, pr),
            session_reset=functools.partial(self._pipeline_session_reset, pr),
            node_completed=functools.partial(self._pipeline_node_result, pr),
            parent=self,
        )
        self._pipelines[pr.pid] = pr

        emit(f"\n{'='*60}\n")
        emit(f"🔀 流水线「{chart_label(chart)}」开始\n")
        emit(f"{'='*60}\n\n")
        if pr.task_title and self.editor.set_task_status(
            pr.task_title, STATUS_IN_PROGRESS, step_title=pr.origin_step
        ):
            emit(f"📋 任务「{pr.task_title}」→ 正在进行\n")
        # 整条流水线只在起跑/结束时切一次运行态（节点间不来回切）
        self.ai_assistant.add_run(
            pr.pid, scope=pr.run_options.get('_assistant_scope', ('source', pr.analysis_owner)),
            stop=lambda: self.stop_pipeline(pid=pr.pid), stop_on_ui=True,
        )
        self.editor.detail_preview.update_flow_pipeline_state(name, "running", "", pr.task_title)
        pr.runner.start()

    def _seed_prev_result(
        self, project_dir: str, chart_name: str, task_title: str, chart, site: str = ""
    ) -> str:
        """重启续跑：给**第一个将执行的节点**从盘上结论找前序上下文。

        取 ``build_node_plan`` 的首个可跑节点（跳过判定单一真源 ``node_skip_reason``，
        与执行器一致——已完成节点的状态本就在 flow_status 清单里），在
        ``chart.ordered()`` 里**向前**找最近一个有结论文件的节点。找不到返回 ""。
        ``site`` 是 flow_runs 文件夹的站点维度（散文 ""-键运行 = 引用所在步骤标题，
        与起跑 ensure 同一键）。异常安全：任何失败都当作无 seed（等价于没有前序上下文）。
        """
        try:
            plans, _ = build_node_plan(chart)
            if not plans:
                return ""
            ordered_ids = [node.id for node in chart.ordered()]
            first_idx = ordered_ids.index(plans[0].id)
            for node_id in reversed(ordered_ids[:first_idx]):
                text = flow_run_store.read_node_conclusion(
                    project_dir, chart_name, task_title, node_id, site)
                if text:
                    self.ai_output_signal.emit(
                        f"📎 续接上次结论：节点「{node_id}」（作为首节点的前序上下文）\n")
                    return text
        except Exception:  # noqa: BLE001
            return ""
        return ""

    def _pipeline_bound_task_title(self, chart) -> str:
        """找正文里绑定这条流水线的任务（``@FLOW <名>``）的标题；没有返回 ""。

        用与 AI 投递**同一套**解析（``parse_task_sections`` + ``parse_tasklist_fences``
        + ``find_task_for_flow``），不另写一份匹配逻辑。任务状态回传只在任务卡片上
        有意义（没绑任务的流水线照常跑，只是没有任务状态可回传）。
        **无标题回退首个 = 空 task_title 语义**（find_task_for_flow 的既定行为，
        verify_pipeline_runner:654 源码断言钉着这行），勿改成精确匹配。
        """
        try:
            text = self.editor.editor_text
            tasks = parse_task_sections(text) + parse_tasklist_fences(text)
            task = find_task_for_flow(tasks, chart.name or "")
        except Exception:  # noqa: BLE001
            return ""
        return task.title if task is not None else ""

    # ---- 执行器回调（全部由 PipelineRunner 调用，见 ui/pipeline_runner.py）----
    # 每个回调的首参是**本实例**（由 functools.partial 前置绑定）：同项目可并发
    # 多条流水线，chart / 任务标题 / 前序结论一律从 pr 取，绝不读面板级单值字段
    # （那正是「第一条流水线的状态被写进第二条的清单块」的成因）。

    def _find_pipeline(
        self, chart_name: str, task_title: str, site_step: str = ""
    ) -> PipelineRun | None:
        """按**调用处身份**（流水线名 + ▶ 带来的原始任务标题 + 站点）找在册实例。

        与 ```flow_status``` 清单的选择器同一维度——同一 (名, 任务, 站点) 才是同一
        个调用处，不同任务卡片上引用同一条流水线是两个互不相干的调用处；写回已
        升级文档级，两个步骤各自的散文引用（""-键）也是两个调用处，**可同时跑**。
        """
        site = (
            (chart_name or "").strip(),
            (task_title or "").strip(),
            (site_step or "").strip(),
        )
        for pr in self._pipelines.values():
            if pr.site == site:
                return pr
        return None

    def _any_run_alive(self, exclude_pid: str = "") -> bool:
        """本项目是否还有 AI run 在飞（会话归属判定 + 残留执行器的自愈判定）。

        两条来源都算：

        1. **本面板在册的流水线**——只要有一条正处在**节点间隙**
           （``runner.is_between_nodes``）就算在飞。这一档不可省：``_handle_ai_finished``
           的 finally 里已经 ``remove_client`` 摘掉了上个节点的 client，下一个节点却要
           等 ``QTimer.singleShot(0)`` 才起——**这个窗口里 client 注册表是空的，
           但流水线确实在跑**。少算这一档，紧接着的并发起跑就会误判「项目空闲」→
           ``_holds_session()`` 返回 True → 抢走主线会话、resume 与第一条流水线**同一个
           session_id** → CLI 会话锁冲突 + 两条流水线共用/互相覆盖同一份会话历史
           （用户看到的就是「第二条的输出其实是第一条的」）。
        2. **client 注册表**——普通（非流水线）run 与流水线节点的在飞期都由它体现。
           每个 run 的 key 是 ``<ws_key>::<run_id>``，run_id 由 MainWindow 分配、本面板
           看不到，但 ``is_claude_running`` 的前缀匹配正好按 ws_key 收窄。

        ``exclude_pid`` 用于**自愈判定**：调用方要问的是「**除了**这条流水线，还有别人
        在跑吗」，故必须把被检查的那条排除掉——否则它在 RUNNING 间隙里会自己把自己判成
        「还活着」，自愈分支永远不可达（残留执行器不再被复位 → 又回到「只能重开 Tab」）。
        """
        if getattr(self, '_loops', None) and self._loops.active:
            return True
        for pr in self._pipelines.values():
            if pr.pid == exclude_pid or pr.runner is None:
                continue
            if pr.local_job or pr.runner.is_between_nodes:
                return True
        if self._workspace is None:
            return False
        return bool(is_claude_running(self._workspace.key))

    def _holds_session(self) -> bool:
        """本次 run 是否**持有项目会话**（主线）。并发分支 run 返回 False。

        会话是**工作区单例资源**：同一项目的多条并发 run 里只有一条能拿它。
        判定即「本项目此刻有没有别的 run 在飞」——在飞的那条就是持有者，
        故不需要额外的持有者记账（client 注册表 + 在册流水线的
        ``is_between_nodes`` 合起来就是权威状态，见 #18）。
        副作用是注册表若残留（真泄漏）会误判成分支、让本次 run 丢掉历史；
        run 结束已统一 `remove_client`，`stop_claude` 的前缀匹配也能自愈。

        ⚠️ 依赖 `_any_run_alive` **把节点间隙算作在飞**——少了那一档，第二条流水线
        会在第一条的节点间隙里判成「项目空闲」抢走主线会话（用户报过的
        「输出却是第一个的执行结果」，成因见 `_any_run_alive` 的 docstring）。

        **必须在 UI 线程、且紧邻发 run 之前求值**：中间没有事件循环重入，
        求值结果与真正 `run_claude` 时的注册表状态一致。
        """
        return not self._any_run_alive()

    def _branch_inherited_context(self) -> str:
        """并发分支 run 的「继承结论」段（实时提炼 + 并发说明）。

        与主线 run 的区别：**不消费**一次性的 ``inherited_context.md``——那是留给
        下一次主线 run 的，被分支抢走主线就静默丢了上下文（见 core.ai_module.session_context）。
        """
        if self._project is None or not self._project.local_path:
            return build_branch_context("", "")
        return build_branch_context(
            self._project.session_id, self._project.local_path
        )

    def _pipeline_goal_text(self, pr: PipelineRun) -> str:
        """目标解析的文本源：**起跑时所在步骤**的文本（勿改回 editor_text）。

        写回升级成文档级、步骤守卫删除后，用户可以在流水线跑动时切看别的步骤
        ——editor_text 变成了「此刻显示的步骤」，目标解析会拿到错步骤的任务/
        flowref 私有提示词（两条散文流水线并发时尤其致命：两条的键都是
        (名, "")，全文 goal 会命中对方步骤的站点）。按 ``pr.origin_step``
        （起跑时快照）切片取那一步的文本；步骤被改名/删除（切不出）时回落
        整份文档。
        """
        if pr.origin_step:
            sliced = self.editor.slice_step_text(pr.origin_step)
            if sliced is not None:
                return sliced
        return project_definition_document(self.editor.document_text(), self._project.local_path if self._project else "")

    def _pipeline_step_scope(self, pr: PipelineRun) -> str:
        """引用所属步骤的正文（标题 + 内容），供目标解析继承共享上下文。

        有绑定清单任务时使用该任务正文；没有时按引用站点继承当前步骤正文。
        插件过滤由 resolver 统一完成。起跑步骤被删除或改名时返回空串，
        不用整份文档兜底，避免混入其他任务内容。
        """
        if not pr.origin_step:
            return ""
        sliced = self.editor.slice_step_text(pr.origin_step)
        if sliced is None or not sliced.strip():
            return ""
        return f"{pr.origin_step}\n\n{sliced}"

    def _pipeline_compose(self, pr: PipelineRun, plan) -> str:
        """组该节点的自包含提示词（复用 flowchart_ai 的渲染，勿另写一份）。

        ``task_title`` 必须传给 ``resolve_pipeline_goal``：同名流水线被两个任务
        引用时，点第二个任务的 ▶ 若按「首个 @FLOW 绑定任务」解析目标，拿到的
        是第一个任务的正文（用户报过「运行的是第一个任务的提示词」）。
        """
        goal = resolve_pipeline_goal(
            self._pipeline_goal_text(pr),
            pr.chart,
            pr.user_input,
            task_title=pr.task_title,
            # 当前引用所属步骤；有绑定的清单任务时 resolver 优先取其正文。
            step_scope=self._pipeline_step_scope(pr),
        )
        return render_pipeline_for_node(
            pr.chart,
            plan.node,
            step=plan.order,
            total=len(pr.runner.plans),
            goal=goal,
            previous=pr.prev_result,
        )

    def _pipeline_check_prompt(self, pr: PipelineRun, prompt: str) -> tuple[bool, str]:
        """启动前预检（长度等）：不通过则**不烧一次 run** 直接中断。"""
        ok, message = check_input_length(prompt, pr.system_prompt)
        if not ok:
            return False, message
        self._pipeline_log(pr,
            f"  （当前节点提示词约 {estimate_tokens(prompt)} token）\n")
        return True, ""

    def _pipeline_launch(self, pr: PipelineRun, plan, prompt: str, on_finished) -> None:
        """Dispatch exactly one node to its configured executor."""
        result = []
        def received(text):
            if text:
                result[:] = [text]
        def finished(code, error_text=''):
            if pr.node_run_id == run_id:
                pr.node_run_id = ''
            on_finished(code, error_text, result[-1] if result else '')
        run_id = ''
        title = f"流水线节点「{plan.id}」"
        execution = getattr(plan, 'execution', None)
        if execution and execution.kind != 'ai':
            from ui.plugin_command import PluginCommand, UserNode

            def host_finished(code, error=''):
                pr.local_job = None
                if result:
                    from core.md_plugins.loop_completion import task_conclusion
                    self._pipeline_log(pr, task_conclusion(result[-1]) + '\n')
                finished(code, error)

            if execution.kind == 'user':
                self._pipeline_log(pr, title + ' 等待用户操作\n')
                job = UserNode(title, received, host_finished, parent=self)
            else:
                cwd = pr.working_dir
                self._pipeline_log(pr, f'{title} · {execution.terminal} · {cwd}\n')
                job = PluginCommand(cwd, received, host_finished, parent=self)
            pr.local_job = job
            try:
                from ui.plugin_command import start_host_job
                start_host_job(job, execution.terminal, prompt, plan.inputs, execution.parameters)
            except Exception:
                pr.local_job = None
                job.deleteLater()
                raise
            return
        self._pipeline_log(pr, f"\n{'='*60}\n")
        self._pipeline_log(pr, f"【发送给 AI 的完整提示词】{title}\n\n")
        self._pipeline_log(pr, prompt)
        self._pipeline_log(pr, f"\n{'='*60}\n\n")
        self._pipeline_log(pr, f"=== AI 开始处理: {title} ===\n")
        run_id = self._dispatch_ai_run(
            prompt,
            pr.system_prompt,
            title,
            {},  # 执行器不解析 slash 命令：这是宿主生成的提示词，不是用户输入
            permission_mode=pr.permission_mode,
            run_options_override=pr.run_options,
            on_result=received,
            on_finished=finished,
            manage_running=False,  # 起跑/结束各切一次运行态，不在节点间来回切
            run_label=f"{pr.chart_name} · {plan.id}",
            analysis_owner=pr.analysis_owner,
            # 独立会话：resume 链上会话（首节点为空 = 新建）；init 回传的 id 经
            # sink 更新 pr.session_id 并落盘文件夹（下次 ▶ 续接）
            session_resume_id=pr.session_id,
            session_sink=functools.partial(self._pipeline_session_started, pr),
            # 会话标题（任务标题，纯展示）：会话标签的显示名，随每个节点 run 带出
            session_title=pr.session_title,
            cwd_override=getattr(pr, 'working_dir', '') or None,
        ) or ''
        pr.node_run_id = run_id

    def _pipeline_session_started(self, pr: PipelineRun, session_id: str) -> None:
        """init 回传的会话 id：更新链上会话 + 落盘到哈希文件夹（重启续跑的锚点）。

        同 id 反复回传（resume 节点的 init）直接忽略，不刷日志。best-effort：
        落盘失败绝不影响 run。
        """
        if (self._pipelines.get(pr.pid) is not pr or
                not session_id or session_id == pr.session_id):
            return
        pr.session_id = session_id
        try:
            if self._project and self._project.local_path:
                flow_run_store.save_session_id(
                    self._project.local_path, pr.chart_name, pr.task_title,
                    session_id, pr.store_site)
            self._pipeline_log(pr,
                f"🧵 流水线会话已留存（下次续接）：{session_id[:8]}…\n")
        except Exception:  # noqa: BLE001
            pass

    def _pipeline_session_reset(self, pr: PipelineRun, node_id: str, error_text: str) -> bool:
        """会话过长自愈（PipelineRunner 的 session_reset 回调）。

        判定 400「提示词/会话历史过长」→ 删 ``flow_runs/<hash>/session.txt``
        （**节点结论保留**）+ 清 ``pr.session_id``（下一次 launch 即新建会话，
        init 回传的新 id 经 ``session_sink`` 照常落盘）。返回 True = 已重置，
        执行器以新会话重跑本节点。

        前置 ``pr.session_id`` 非空：本就是新会话还报过长，说明是**节点提示词
        本身**超限（check_input_length 预检的预算内没拦住的超大输入）——重跑
        无用，返回 False 照常中断。``is_prompt_too_long`` 吃文本，对网关原始
        报错与 ``prompt_too_long_message()`` 的友好文案都命中。
        """
        if not pr.session_id:
            return False
        if not is_prompt_too_long(error_text or ""):
            return False
        if not (self._project and self._project.local_path):
            return False
        if not flow_run_store.reset_session(
            self._project.local_path, pr.chart_name, pr.task_title, pr.store_site
        ):
            return False
        self._pipeline_log(pr,
            f"♻️ 节点「{node_id}」因会话历史过长失败：已重置流水线会话"
            "（节点结论保留），将以新会话重跑本节点\n")
        pr.session_id = ""
        return True

    def _pipeline_node_result(self, pr: PipelineRun, node_id: str, result: str) -> None:
        """只接收已验收的结论报告。未配置参数的旧流程仍可用作上下文。
        报告落盘到 .worknode/flow_runs/<hash>/nodes/，可引用参数另存。

        模型的原始答复先由 _pipeline_launch 暂存，验收前不更新 prev_result 或结论文件。
        空结论仍不清空已有前序信息，保持续跑和会话重置时的上下文。"""
        if result:
            pr.prev_result = result
            pr.final_result = result
        if result and self._project and self._project.local_path:
            try:
                flow_run_store.save_node_conclusion(
                    self._project.local_path, pr.chart_name, pr.task_title,
                    node_id, result, pr.store_site)
            except Exception:  # noqa: BLE001  落盘失败绝不影响 run
                pass

    def _pipeline_write_back(self, pr: PipelineRun, node_id: str, status: str) -> bool:
        """写回节点状态（与手动切状态同一份实现）。返回 False = 调用块不存在。

        带 ``step_title``（= 起跑步骤 ``origin_step``）：清单块在**起跑步骤**里——
        用户跑动中切看了别的步骤时，写回仍定向那一步骤的文本
        （见 ``set_flow_node_status``）。
        """
        return bool(self.editor.set_flow_node_status(
            node_id, status, pr.chart_name, pr.task_title,
            step_title=pr.origin_step,
        ))

    def _pipeline_log(self, pr: PipelineRun, text: str) -> None:
        self._analysis_log(pr.analysis_owner, text + "\n")

    def _restore_visible_flow_runs(self) -> None:
        for pr in self._pipelines.values():
            if pr.runner and pr.runner.is_active:
                self._on_pipeline_progress(pr, pr.runner.index, len(pr.runner.plans), '')

    def _on_pipeline_progress(self, pr: PipelineRun, done: int, total: int, node_id: str) -> None:
        if pr.chart_name and pr.origin_step == _displayed_step_title(self.editor):
            self.editor.detail_preview.update_flow_pipeline_state(
                pr.chart_name, "running", f"{done}/{total}", pr.task_title
            )

    def _on_pipeline_finished(self, pr: PipelineRun, reason: str, ok: bool) -> None:
        # ok=False 有两种收场：① 非阻塞失败后，计划已
        # 全部尝试、但有节点未通过验收（completed_all ∧ failures → ⚠️ warn 态，
        # 失败节点仍「正在进行」、可再点 ▶ 续跑）；② 阻塞或被守卫/用户打断（⛔ halted）。
        runner = pr.runner
        failures = runner.failures if runner is not None else []
        partial = bool(failures) and runner is not None and runner.completed_all
        if pr.chart_name and pr.origin_step == _displayed_step_title(self.editor):
            if ok:
                state, detail = "done", ""
            elif partial:
                state, detail = "warn", f"{len(failures)} 个节点未通过验收"
            else:
                state, detail = "halted", reason
            self.editor.detail_preview.update_flow_pipeline_state(
                pr.chart_name, state, detail, pr.task_title,
            )
        if partial:
            # 逐节点 ⚠️ 明细与 ⚠️ 聚合行已由执行器随跑随记；这里只补续跑指引
            self._pipeline_log(pr,
                "💡 未通过的节点仍保持「正在进行」，处理后可再点 ▶ 从该节点续跑\n")
        elif not ok:
            # 会话历史过长（400 max-length）已由 session_reset 自动重置并重跑过
            # （仍失败 = 节点提示词本身过长）；其余失败照常提示续跑路径。
            self._pipeline_log(pr,
                "💡 已完成节点与结论已留存，再点 ▶ 从断点续跑；若因内容过大仍失败，"
                "请精简该节点内容 / 任务列表后重试\n")
        # 任务状态回传：全部节点跑完且全部通过 → AI完成。有失败节点或中断都
        # **保持「正在进行」**——那正是实际状态，标成 AI完成会让用户以为可以
        # 人工验证了。
        if ok and pr.task_title:
            conclusion = (pr.final_result or reason).strip()
            rejected = []
            if self.editor.set_task_ai_result(
                pr.task_title, conclusion, step_title=pr.origin_step,
                on_rejected=rejected.append,
            ):
                pass  # 回填成功不打扰（✅ 完成横幅已有、任务清单状态可见，2026-11-20 拍板）
            else:
                detail = rejected[-1] if rejected else '任务未能写入，请检查目标任务列表'
                self._pipeline_log(pr,
                    _TASK_FAIL_RED.format(f'⛔ [任务回填] 任务「{pr.task_title}」未回填：{detail}。') + '\n')
        self.ai_assistant.remove_run(pr.pid)
        self._pipelines.pop(pr.pid, None)

    def stop_pipeline(self, reason: str = "用户已停止", pid: str | None = None) -> None:
        """中止流水线（幂等）。``pid=None`` = 本面板**全部**在跑的流水线。

        **工作区关闭时 MainWindow 必须显式调它**：那里 ``_ws_alive`` 会把排队中的
        finish 信号全部丢掉，不显式中止的话执行器会僵在「等那个在飞节点」上。

        ``notify_stop`` 可能**同步**触发 ``finished`` 回调（进而 pop 本字典），
        故先取快照再遍历——对在迭代中的 dict 做增删会抛 RuntimeError。
        """
        if pid is None and getattr(self, '_loops', None):
            self._loops.stop_all(reason)
        for pr in list(self._pipelines.values()):
            if pid is not None and pr.pid != pid:
                continue
            if pr.runner is not None:
                run_id, workspace = pr.node_run_id, self._workspace
                pr.runner.notify_stop(reason)
                if pid is not None and run_id and workspace and pr.node_run_id:
                    self._stop_pipeline_client(pr.analysis_owner, workspace.key, run_id)

    def _cancel_pipeline_node(self, pr):
        if pr.local_job is not None:
            pr.local_job.stop()
        elif pr.node_run_id and self._workspace:
            run_id, pr.node_run_id = pr.node_run_id, ''
            self._stop_pipeline_client(pr.analysis_owner, self._workspace.key, run_id,
                                       stopped=pr.runner.release_lease)

    def _stop_pipeline_client(self, owner, workspace_key, run_id, stopped=None):
        from threading import Event, Thread
        from core.ai_module import request_stop_claude
        from core.ai_module.client import run_client_key
        settled = self.__dict__.setdefault('_pipeline_stopping', {})[owner] = Event()
        key = run_client_key(workspace_key, run_id)
        request_stop_claude(key)

        def stop_worker():
            try:
                stop_claude(key)
                if stopped:
                    stopped()
            finally:
                settled.set()

        Thread(target=stop_worker, daemon=True).start()

    def _on_ai_stopped(self) -> None:
        """用户按了「停止/强杀」：立刻中止**所有**在跑的流水线。

        AIAssistant 已经清掉运行态登记了，这里只需让执行器别继续等那个永远
        不会来的完成回调（停止会让在飞 run 的 on_finished 以退出码 0 到达，
        与「跑完」无法区分——执行器先查自己的停止标志）。
        """
        self._task_completion_generation = getattr(self, '_task_completion_generation', 0) + 1
        self.stop_pipeline("用户已停止")

    def _persist_session_id(self, session_id: str) -> None:
        """将 session_id 写回项目的 .worknode/session_id.txt（跨进程重启续接）"""
        if not self._project or not self._project.local_path or not session_id:
            return
        try:
            session_file = os.path.join(
                self._project.local_path, ".worknode", "session_id.txt"
            )
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(session_id)
        except Exception as e:
            print(f"[DEBUG] 持久化 session_id 失败: {e}")

    def _on_ai_config(self) -> None:
        """⚙️ 按钮：打开本项目 AI 配置对话框（默认「概览」页）。"""
        self._open_ai_config()

    # ---- 「💻 代码」视图动作门面（façade） ----
    # 业务实现只在 StartWorkPanel 一份（勿复制到 MainWindow）；这些公开包装
    # 供 MainWindow._on_code_dev_action 路由到**激活 workspace** 的面板调用。
    # 技能入口 ``pick_temp_skills``（上面）与 ``ai_assistant.trigger()`` 已是公开的。

    def scan_project(self) -> None:
        """🔄 扫描项目（与面板内按钮同一实现）。"""
        self._scan_project_defaults()

    def open_device_mirror(self) -> None:
        from ui.mirror_process import launch_mirror
        if not release_hypium_for_mirror(self):
            return
        project = self._project.local_path if self._project else ''
        try:
            launch_mirror(project)
        except OSError as error:
            QMessageBox.warning(self, tr('无法打开设备投屏'), str(error))

    def open_ai_config(self, initial_page: str = "") -> None:
        """⚙️ AI 配置（initial_page 可直达导航页，如「技能」）。"""
        self._open_ai_config(initial_page)

    def open_session_manager(self) -> None:
        """📋 会话管理（与 AI 协助面板按钮同一实现）。"""
        self._on_session_manage_requested()

    def open_context_mirror(self, target: str = "") -> None:
        """🧭 上下文（target 非空时在知识图谱搜索文件）。"""
        self._on_context_mirror_focus(target)

    def _open_ai_config(self, initial_page: str = "") -> None:
        """打开本项目 AI 配置对话框（编辑 <项目>/.worknode/settings.yaml）。

        Args:
            initial_page: 直达的导航页名（右键菜单「技能列表」传「技能」）；空串=概览。
        """
        if not self._project or not self._project.local_path:
            QMessageBox.warning(self, tr("提示"), tr("请先选择一个项目"))
            return
        if not self.editor.save_if_modified():
            QMessageBox.warning(self, tr('AI 配置'), tr('请先保存当前任务的修改，再打开项目配置。'))
            return
        from ui.ai_config_dialog import AIConfigDialog

        dialog = AIConfigDialog(
            self._project.local_path, parent=self, initial_page=initial_page)
        # 「重启会话」：停掉当前 AI 并清 session_id，下次调用重新初始化
        dialog.restart_session_requested.connect(self._restart_ai_session)
        dialog.project_schedule_changed.connect(self._reload_project_schedule)
        dialog.exec()
        self._ai_cfg = ai_config.load_config(self._project.local_path)
        self._refresh_assistant_session_usage()
        self.editor._refresh_preview()
        # 配置可能改了技能/工具 → 悬浮窗运行配置卡的候选与勾选态重推
        self._sync_ai_window_choices()

    def _reload_project_schedule(self):
        """Follow the selected task when a workflow edit moves its stage."""
        from core.project.schedule_parser import parse_schedule
        if not self._project or not self.editor.save_if_modified():
            return
        path = self._project.schedule_path
        try:
            root = parse_schedule(path)
        except (OSError, ValueError) as error:
            self.log_signal.emit(f'无法重新载入任务树：{error}\n')
            return
        if root is None:
            return
        current = self.editor.current_step
        step = root
        old = self._project.root_step
        if current is not None and old is not None:
            for index in current.source_path or ():
                if index >= len(old.children):
                    step = root
                    break
                old = old.children[index]
                if index < len(step.children) and step.children[index].title == old.title:
                    step = step.children[index]
                else:
                    matches = [child for child in step.children if child.title == old.title]
                    if len(matches) != 1:
                        step = root
                        break
                    step = matches[0]
        self._project.root_step = root
        self.work_tree.sync(root)
        self._on_step_clicked(step)
        root_index = self.work_tree.item_model.index(0, 0)
        for index in step.source_path or ():
            root_index = self.work_tree.item_model.index(index, 0, root_index)
        if root_index.isValid():
            self.work_tree.setCurrentIndex(root_index)

    def _run_cfg_fallback(self):
        """cfg=None 时的兜底链：_ai_cfg 缓存 > 项目配置 > 默认配置。

        无项目（关 Tab 后悬浮窗信号迟到等）回默认配置，勿把 None 喂给
        load_config（TypeError）。"""
        cfg = getattr(self, "_ai_cfg", None)
        if cfg is not None:
            return cfg
        project_dir = self._project.local_path if self._project else None
        return (ai_config.load_config(project_dir) if project_dir
                else ai_config.default_config())

    def _configured_skills(self, cfg=None, curated=None) -> list[str]:
        """配置层技能列表（**不含** `_temp_skills` 临时覆盖）：上下文清单优先，否则项目配置。"""
        if cfg is None:
            cfg = self._run_cfg_fallback()
        if curated is None:
            curated = self._active_curated()
        if curated is not None and curated.skills is not None:
            return list(curated.skills)
        return list(cfg.skills) if getattr(cfg, "skills", None) else []

    def _skills_for_run(self, cfg=None, curated=None) -> list[str]:
        """本次 AI 调用实际携带的技能：临时覆盖（「查看任务」里改的）> 配置层。

        临时覆盖**只在内存**（`_temp_skills`），故这里的返回值与「查看任务」对话框里
        显示的一致，且重启后自然回到配置层。
        """
        if self._temp_skills is not None:
            return list(self._temp_skills)
        return self._configured_skills(cfg, curated)

    def _tools_for_run(self, cfg=None) -> list[str]:
        """本次 AI 调用的工具白名单：悬浮窗运行配置卡的临时覆盖 > 项目配置。

        与 `_skills_for_run` 同款会话级临时语义（内存态、重启恢复）；全不选时
        宿主已把 `_temp_tools` 落回 None → 返回配置层（配置层空表再由
        run_ai/配置加载回默认白名单，两层兜底语义一致）。
        """
        if self._temp_tools is not None:
            return list(self._temp_tools)
        if cfg is None:
            cfg = self._run_cfg_fallback()
        return list(getattr(cfg, "allowed_tools", None) or [])

    def _restart_ai_session(self) -> None:
        """对话框「重启会话」：停掉本项目 AI 会话并清项目 session_id，下次全新开始。"""
        if not self._project:
            return
        # **先通知流水线执行器再停 client**：被停的节点以退出码 0 收尾（client 的
        # _emit_error 对空文本给 0），不 notify_stop 的话执行器会把没跑完的节点
        # 写回 AI_DONE 并起下一个节点（虚假进度）。
        self.stop_pipeline("AI 会话已重启")
        from core.ai_module.main_sessions import clear_main_sessions
        clear_main_sessions(self._project.local_path)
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
            from ui.widgets.qt import QMessageBox
            QMessageBox.warning(self, tr("提示"), tr("请先选择一个项目"))
            return

        from ui.components.session_manager_dialog import SessionManagerDialog

        dialog = SessionManagerDialog(
            project_path=self._project.local_path,
            current_session_id=self._project.session_id if self._project else "",
            parent=self,
            provider=self.ai_assistant.get_run_options().get('provider', 'claude'),
        )

        def on_session_selected(sid: str) -> None:
            """用户选择并保存了新的会话"""
            if self._project:
                self._project.session_id = sid
                self._ai_session_started = bool(sid)
                self._force_new_session = not bool(sid)
                self._fork_source_session_id = None
                if not sid:
                    from core.ai_module.main_sessions import forget_main_session
                    forget_main_session(self._project.local_path, self.ai_assistant.get_run_options().get('provider', 'claude'))
                self.ai_output_signal.emit(f"\n✅ 已切换会话: {sid[:8]}...\n")

        dialog.session_selected.connect(on_session_selected)
        def on_session_modified(sid,operation):
            if self._fork_source_session_id==sid:
                self._fork_source_session_id=None
            if self._project and self._project.session_id==sid:
                self._ai_session_started=False
                self._force_new_session=operation=='delete'
                if operation=='delete':
                    self._project.session_id=''
                self.ai_output_signal.emit('已'+('清空当前会话内容；下次使用空白上下文。' if operation=='clear' else '删除当前会话；下次将创建新会话。')+'\n')
        dialog.session_modified.connect(on_session_modified)
        dialog.fork_requested.connect(self.set_fork_source)
        dialog.inherit_context_ready.connect(self._on_inherit_context_ready)
        dialog.exec()

    def _on_inherit_context_ready(self, source_session_id: str) -> None:
        """摘要续接：已提炼旧会话结论（inherited_context.md 已写入），
        下次 AI 调用强制新建会话并携带该结论。"""
        self._force_new_session = True
        self._fork_source_session_id = None
        self.ai_output_signal.emit(
            f"📄 已从会话 {source_session_id[:8]}... 提炼结论。\n"
            f"下次 AI 调用将作为**新会话**并携带旧结论（仅供背景参考）\n"
        )

    def set_fork_source(self, session_id: str) -> None:
        """设置分叉源：下次 AI 调用从该会话 fork 出新会话（继承其历史，老会话不变）。"""
        if not session_id:
            return
        self._fork_source_session_id = session_id
        self._force_new_session = False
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
                elif cmd == "/context-mirror":
                    extra_args["context-mirror"] = arg  # arg=可选目标文件，纯本地分析，不调 AI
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
            "/context-mirror [文件] - 查看本项目上下文；带文件则进入知识图谱搜索\n"
            "/help       - 显示此帮助\n"
            "Shift+Enter 换行，Enter 执行\n"
            "路径基准：相对路径默认相对于当前项目根目录；绝对路径按原路径处理。\n"
            "提交规则：未经明确要求或确认，AI 不得自行 commit、push 或执行等价提交/发布操作。\n"
            "loop 的仓库执行目录不会自动改变此基准；需要其他基准时请明确说明。\n"
            "找不到指定路径时，AI 应报告检查的绝对路径，不得擅自修改其他位置的同名文件。\n"
            "========================\n\n"
        )

    def _on_context_mirror_focus(self, target: str = "") -> None:
        """"开始工作」里「🧭 上下文」按钮和 `/context-mirror [文件]` → 打开**多标签完整上下文镜子**。

        与旧的只读清单不同，这里展示的是**本次真正喂给 AI 的全部载荷**：
        最终 user_prompt（含技能定义）/ system_prompt / 完整配置 / 附加目录 / 会话续接 /
        代码知识图谱，另加一个可临时/永久增删改的「✏️ 编辑上下文」标签。
        纯本地，零 token 成本；`target` 非空时在知识图谱中搜索该文件。
        """
        project_dir = self._project.local_path if self._project else None
        if not project_dir or not os.path.isdir(project_dir):
            self.ai_output_signal.emit("⚠️ 当前没有打开的项目，无法查看上下文。\n")
            return
        from ui.context_mirror_dialog import ContextMirrorDialog

        # 打开对话框只做轻量组装（prompt/配置/会话字符串，快），不跑 tree-sitter 图谱/清单——
        # 知识图谱由自己的「刷新 / 重建索引」管理，刷新上下文不触发源码分析。
        snapshot = self._assemble_context_snapshot(target=target, heavy=False)
        if self._mirror_dialog is None:
            dl = ContextMirrorDialog(
                snapshot, self._active_curated(), self._editor_defaults(), parent=self)
            dl.applied.connect(self._on_context_dialog_applied)
            dl.recompute_requested.connect(self._on_mirror_recompute)
            dl.handoff_requested.connect(self._on_context_handoff)
            self._mirror_dialog = dl
        else:
            dl = self._mirror_dialog
            dl.set_snapshot(snapshot, self._editor_defaults())
        dl.show()
        dl.raise_()
        dl.activateWindow()
        if target:
            dl.focus_graph(target)

    def _assistant_session_key(self):
        project = self._project
        from core.ai_module.main_sessions import main_session
        assistant = self.__dict__.get('ai_assistant')
        options = assistant.get_run_options() if assistant and hasattr(assistant, 'get_run_options') else {}
        provider = options.get('provider', 'claude')
        sid = self._fork_source_session_id or (project.session_id if project else '') or ''
        return (project.local_path if project else '',
                main_session(project.local_path if project else '', sid, provider),
                self._force_new_session)

    def _refresh_assistant_session_usage(self):
        if getattr(self, '_assistant_usage_loading', False):
            return
        from utils.async_worker import run_cpu
        from core.ai_module.session_handoff import session_estimate
        from core.ai_module.session_context import read_inherited_context
        from core.ai_module.constants import estimate_tokens
        from ui.components.context_usage_widget import fmt_tokens
        key = self._assistant_session_key()
        project, sid, pending = key
        options = self.ai_assistant.get_run_options() if hasattr(self.ai_assistant, 'get_run_options') else {}
        provider = options.get('provider', 'claude')
        if not project or (not sid and not pending):
            self.ai_assistant.set_session_usage('会话 token：0（新会话）')
            return
        self._assistant_usage_loading = True

        def calculate():
            if pending:
                return {'summary': estimate_tokens(read_inherited_context(project))}
            data = session_estimate(project, sid)
            if provider == 'claude':
                # 自动交接失败后的等待期：只读状态文件，不调模型。
                from core.ai_module.context_preflight import retry_pause
                data['pause'] = retry_pause(project, sid)
                # 旧会话的过程完整地在项目记忆里时，到阈值直接带记忆开新会话（只读覆盖记录，不碰服务）
                try:
                    from core.ai_module.mcp.agent_memory.session import handoff_covered
                    config_now = getattr(self, '_ai_cfg', None) or ai_config.load_config(project)
                    data['memory_handoff'] = handoff_covered(
                        project, sid, enabled=config_now.enable_agent_memory,
                        handoff=config_now.agent_memory_handoff)
                except Exception:  # noqa: BLE001 - 提示拿不到就按「要生成摘要」显示
                    data['memory_handoff'] = False
            return data

        def ready(data):
            self._assistant_usage_loading = False
            if self._assistant_session_key() != key:
                self._refresh_assistant_session_usage()
                return
            if pending:
                text = f'已准备压缩交接：摘要约 {fmt_tokens(data["summary"])} token；下次发送开启新会话'
                tip = '旧会话仍保留；下一次请求另含系统提示词、当前任务及工具入口。'
            else:
                tokens = data['tokens']
                text = ('会话 token：未知' if not tokens else
                        f'会话历史约 {fmt_tokens(tokens)} token（' +
                        ('历史不完整，上限未知）' if data['partial'] else
                         f'{fmt_tokens(int(tokens * .65))}–{fmt_tokens(int(tokens * 1.5))}）'))
                if data['last_request_tokens']:
                    text += f'\n上次请求输入：{fmt_tokens(data["last_request_tokens"])}（含缓存，仅供参考）'
                tip = data['note'] + '；范围为未再次压缩时的规划估算，不是完整请求用量或累计账单。'
                threshold = (getattr(self, '_ai_cfg', None) or ai_config.load_config(project)).auto_handoff_tokens
                if provider == 'claude' and threshold > 0 and (data['last_request_tokens'] or tokens) >= threshold and not self._fork_source_session_id:
                    pause = data.get('pause')
                    if pause:
                        # 等待期内不会自动交接——不能再写「下次发送将自动交接」。
                        from core.ai_module.context_preflight import wait_text
                        text += f'\n自动交接此前未完成，{wait_text(pause["until"])} 内不再自动重试'
                        tip += '；可点「压缩会话」手动交接，原始历史保留。'
                    elif data.get('memory_handoff'):
                        # 记录完整地在项目记忆里：不生成摘要，也就没有模型用量
                        text += '\n下次发送将带项目记忆开新会话（不生成摘要）'
                        tip += '；旧会话的过程已记在项目记忆里，原始历史保留。'
                    else:
                        text += '\n下次发送将自动交接新会话，摘要预算 ≤6K token'
                        tip += '；自动交接的摘要生成会产生额外模型用量，原始历史保留。'

            if provider == 'chatgpt':
                text = 'Codex 本地对话镜像：' + text
                tip += '；完整历史由 Codex 管理；本地镜像不含原生工具历史。需要原生压缩时可在发送内容前加 /compact。'
            elif provider != 'claude':
                from core.ai_module.providers import SPECS
                label = SPECS[provider].label if provider in SPECS else provider
                text = label + ' 本地对话镜像：' + text
                tip += '；原生历史由对应后端管理。本地镜像不代表完整上下文；发送前加 /compact 可原生压缩。'
            self.ai_assistant.set_session_usage(text, tip, provider == 'claude' and bool(sid) and not pending and not self._any_run_alive())

        def failed(error):
            self._assistant_usage_loading = False
            if self._assistant_session_key() == key:
                self.ai_assistant.set_session_usage('会话 token：读取失败', str(error))
        self._assistant_usage_worker = run_cpu(calculate, ready, failed)

    def _compress_assistant_session(self):
        if self.ai_assistant.get_run_options().get('provider', 'claude') != 'claude':
            self.ai_output_signal.emit('请在发送内容前加 /compact，使用所选后端的原生上下文压缩。\n')
            return
        project, sid, pending = self._assistant_session_key()
        if not project or not sid or pending:
            self._refresh_assistant_session_usage()
            return
        if self._any_run_alive():
            QMessageBox.warning(self, tr('无法压缩'), tr('请等待当前任务结束后再压缩会话。'))
            return
        from ui.components.session_handoff_dialog import SessionHandoffDialog
        dialog = SessionHandoffDialog(project, sid, self.ai_assistant._ai_window or self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._on_context_handoff(project, sid, dialog.content())
        self._refresh_assistant_session_usage()

    def _on_context_handoff(self, project_dir: str, sid: str, content: str) -> None:
        from core.ai_module.constants import estimate_tokens
        from core.ai_module.session_context import write_inherited_context
        from pathlib import Path
        from uuid import uuid4
        if not self._project or self._project.local_path != project_dir:
            QMessageBox.warning(self, tr('无法交接'), tr('当前项目已改变，请重新打开上下文后操作。'))
            return
        if self._any_run_alive():
            QMessageBox.warning(self, tr('无法切换'), tr('请等待当前任务结束后再确认交接，避免遗漏新产生的进度。'))
            return
        if not content.strip() or estimate_tokens(content) > 5000:
            QMessageBox.warning(self, tr('无法交接'), tr('交接内容不能为空，且不能超过 5,000 token。'))
            return
        try:
            archive = Path(project_dir) / '.worknode/handoffs'
            archive.mkdir(parents=True, exist_ok=True)
            (archive / (uuid4().hex + '.md')).write_text(content, encoding='utf-8')
            if not write_inherited_context(project_dir, content):
                raise OSError('无法保存交接内容')
        except OSError as exc:
            QMessageBox.warning(self, tr('保存失败'), str(exc))
            return
        self._on_inherit_context_ready(sid)
        if self._mirror_dialog:
            self._mirror_dialog.set_snapshot(self._assemble_context_snapshot(heavy=False), self._editor_defaults())
            self._mirror_dialog._handoff_status.setText(tr('✅ 交接已保存。下次发送将开启新会话，仅继承交接内容；原会话保留。'))

    def _assemble_context_snapshot(self, target: str = "", *, heavy: bool = False,
                                   analysis: tuple | None = None) -> AIContextSnapshot:
        """组装**完整上下文载荷快照**（所见即所发）。纯本地，零 AI 调用。

        复用与真实 run 完全相同的构建路径：``_parse_ai_command`` / ``_build_ai_prompt`` /
        ``_build_system_prompt`` / ``_build_ai_add_dirs``，技能正文用 ``get_skill_registry().build_prompt``
        （与 client.py 发送前拼接同路径），保证对话框里看到的就是即将/刚发送的内容。
        """
        project_dir = self._project.local_path if self._project else None
        cfg = getattr(self, "_ai_cfg", None) or ai_config.load_config(project_dir)
        # `_build_system_prompt`/_build_ai_prompt 内部直接读 self._ai_cfg，必须回填，
        # 否则从按钮/命令直接打开对话框（未经过 _run_ai_with_prompt）会 AttributeError。
        self._ai_cfg = cfg
        settings = load_settings()

        assistant = self.__dict__.get('ai_assistant')
        run_options = assistant.get_run_options() if assistant and hasattr(assistant, 'get_run_options') else {}
        from core.ai_module.providers import normalize_provider
        from core.ai_module.runtime_choices import project_config_for_run
        provider = normalize_provider(run_options.get('provider'))
        cfg = project_config_for_run(cfg, run_options)
        if 'enable_code_analysis' in run_options:
            cfg.enable_code_analysis = bool(run_options['enable_code_analysis'])

        # —— 与真实 run 相同的触发条件（「使用任务」/「包含任务列表」选择框）——
        use_task = self.ai_assistant.use_task()
        use_task_list = self.ai_assistant.use_task_list()
        step = self.editor.current_step if (use_task or use_task_list) else None
        editor_text = self.editor.editor_text if (use_task or use_task_list) else ""
        raw = self.ai_assistant.get_input()
        clean_prompt, extra_args = self._parse_ai_command(raw)

        if not use_task:
            scope_title = "用户请求"
        elif step:
            scope_title = "整个项目" if step.level == 0 else step.title
        else:
            scope_title = "整个项目"
        full_prompt = self._build_ai_prompt(
            clean_prompt, editor_text, scope_title, extra_args,
            use_task=use_task, use_task_list=use_task_list,
        )

        # —— 上下文清单（人工审阅/编辑版）——
        curated = self._active_curated()

        # 会话归属：若此刻本项目已有 run 在飞，那么下一次调用就是**分支 run**
        # （不 resume、不改项目指针），镜像必须跟着变，否则「所见即所发」就破了。
        holds_session = self._holds_session()

        # 摘要续接：只读不消费（视图非破坏性；真实 run 才会 consume_inherited_context）
        if not holds_session:
            inherited_context = self._branch_inherited_context()
        elif self._force_new_session:
            inherited_context = read_inherited_context(project_dir)
        elif curated and curated.inherited_context is not None:
            inherited_context = curated.inherited_context
        else:
            inherited_context = ""
            inherit_path = os.path.join(project_dir, ".worknode", "inherited_context.md")
            if project_dir and os.path.isfile(inherit_path):
                try:
                    with open(inherit_path, "r", encoding="utf-8") as f:
                        inherited_context = f.read()
                except OSError:
                    inherited_context = ""

        system_prompt = self._build_system_prompt(
            extra_args, use_task=use_task, use_task_list=use_task_list,
            inherited_context=inherited_context, curated=curated,
            run_options=run_options,
        )

        add_dirs = self._effective_add_dirs(cfg)

        # 技能正文（与 client.py 发送前拼接同路径；优先级同真实 run：临时覆盖 > 清单 > 配置）
        skills_for_run = self._skills_for_run(cfg, curated)
        skill_vars = getattr(cfg, "skill_variables", None) or {}
        try:
            skill_def = get_skill_registry().build_prompt(
                skills_for_run, variables=skill_vars,
                        descriptions=cfg.skill_descriptions or None,
                        mode=cfg.skill_context_mode)
        except Exception:  # noqa: BLE001
            skill_def = ""

        # —— 图谱 & 影响面 + 清单（tree-sitter, 纯本地，零 token）——
        # heavy=False 时跳过（tree-sitter 解析全量源码较慢），只留 prompt/配置/会话等轻量层；
        # 重分析由用户点「🔄 重新计算」/图谱页「加载」经 _on_mirror_recompute(heavy=True) 触发。
        if heavy:
            if analysis is not None:
                edges, blast, inventory = analysis
            else:
                edges, blast, inventory = self._compute_context_analysis(
                    project_dir, step, cfg, settings, editor_text, target)
            analysis_loaded = True
        else:
            edges, blast, inventory = {}, None, None
            analysis_loaded = False

        # —— 会话续接（镜像 _run_ai_with_prompt 的真实逻辑；勿读 cfg.session_id —— 恒空，
        #    真实会话 id 在 self._project.session_id，见 run 侧 L355-376）——
        from core.ai_module.main_sessions import main_session
        project_session_id = main_session(project_dir, self._project.session_id if self._project else '', provider)
        fork_source = self._fork_source_session_id
        if not holds_session:
            # 分支 run：不 resume / 不 fork / 不写回（会话归主线）
            resume_sess = False
            fork_sess = False
            session_id_for_run = None
        elif fork_source:
            resume_sess = True
            fork_sess = True
            session_id_for_run = fork_source
        else:
            # 摘要续接强制新建会话；未强制 + 本会话已启动 + 有项目 session_id 才 resume
            resume_sess = (
                not self._force_new_session
                and self._ai_session_started
                and bool(project_session_id)
            )
            fork_sess = False
            session_id_for_run = None if self._force_new_session else (project_session_id or None)
        sess = {
            "session_id": session_id_for_run or "",
            "resume": bool(resume_sess),
            "fork_session": bool(fork_sess),
        }

        return build_context_snapshot(
            project_dir or "",
            base_user_prompt=full_prompt,
            system_prompt=system_prompt,
            config_fields={
                "provider": provider,
                    "auto_handoff_tokens": cfg.auto_handoff_tokens,
                "model": extra_args.get('model') or run_options.get('model') or getattr(cfg, "model", ""),
                "fallback_model": getattr(cfg, "fallback_model", ""),
                "allowed_tools": self._tools_for_run(cfg) if provider == 'claude' else None,
                "disallowed_tools": getattr(cfg, "disallowed_tools", []),
                "max_turns": getattr(cfg, "max_turns", 0),
                "permission_mode": getattr(cfg, "permission_mode", ""),
                "thinking": getattr(cfg, "thinking", ""),
                "effort": run_options.get('effort') or getattr(cfg, "effort", ""),
                "max_thinking_tokens": getattr(cfg, "max_thinking_tokens", 0),
                "max_budget_usd": getattr(cfg, "max_budget_usd", 0.0),
                "output_format": getattr(cfg, "output_format", ""),
                "init": getattr(cfg, "init", False),
                "compact": getattr(cfg, "compact", False),
                "strict": getattr(cfg, "strict", False),
                "continue_conversation": getattr(cfg, "continue_conversation", False),
                "cwd": getattr(cfg, "cwd", "") or project_dir,
                "env_vars": getattr(cfg, "env_vars", {}) or {},
                "mcp_servers": effective_servers(self._project.local_path, getattr(cfg, "mcp_servers", []), enabled=cfg.enable_code_analysis),
                "enable_hypium": cfg.enable_hypium,
                "enable_user_tool": cfg.enable_user_tool,
                "enable_code_analysis": cfg.enable_code_analysis,
                "enable_ask_user": cfg.enable_ask_user,
                "enable_history": cfg.enable_history,
                "enable_actions": cfg.enable_actions,
                "mcp_prompts": cfg.mcp_prompts,
                "session_store_flush": getattr(cfg, "session_store_flush", ""),
                "include_dir_tree": cfg.include_project_tree,
                "skill_definition": skill_def,
            },
            add_dirs=add_dirs,
            skills=skills_for_run,
            inherited_context=inherited_context,
            session=sess,
            graph_edges=edges,
            blast=blast,
            inventory=inventory,
            curated=curated,
            target=target,
            source="current",
            analysis_loaded=analysis_loaded,
        )

    def _compute_context_analysis(self, project_dir, step, cfg, settings,
                                  editor_text: str, target: str = ""):
        """(edges, blast, inventory) —— tree-sitter 图谱 + 可选影响面 + 上下文清单。

        全部 try/except 守卫：任一分析缺包/失败都降级为「无」，不阻断对话框/运行。
        纯本地、零 AI 调用。
        """
        edges: dict[str, list[str]] = {}
        blast = None
        inventory = None
        if project_dir and os.path.isdir(project_dir):
            try:
                # 多线程加速解析（CPU 绑定 tree-sitter 并行），import 图不再单线程卡数秒
                cache = preparse_ast_cache(project_dir)
                edges = build_import_graph(project_dir, file_ast_cache=cache)
            except Exception:  # noqa: BLE001
                edges = {}
            if target:
                try:
                    blast = analyze_blast_radius(project_dir, [target])
                except Exception:  # noqa: BLE001
                    blast = None
            try:
                inventory = build_inventory(
                    project_dir, step=step, cfg=cfg, settings=settings, editor_text=editor_text)
            except Exception:  # noqa: BLE001
                inventory = None
        return edges, blast, inventory

    def _on_mirror_recompute(self) -> None:
        """Refresh the context payload; graph indexing has its own actions."""
        if self._mirror_dialog is None:
            return
        target = getattr(self._mirror_dialog._snapshot, 'target', '')
        snapshot = self._assemble_context_snapshot(target=target, heavy=False)
        self._mirror_dialog.set_snapshot(snapshot, self._editor_defaults())

    def _editor_defaults(self) -> dict:
        """编辑上下文标签的自动推导默认值（curated 字段非 None 时对话框以 curated 优先）。"""
        project_dir = self._project.local_path if self._project else None
        cfg = getattr(self, "_ai_cfg", None) or ai_config.load_config(project_dir)
        step = self.editor.current_step  # 当前选中步骤（ScheduleEditor.current_step 属性）
        inherit_text = ""
        inherit_path = os.path.join(project_dir, ".worknode", "inherited_context.md")
        if os.path.isfile(inherit_path):
            try:
                with open(inherit_path, "r", encoding="utf-8") as f:
                    inherit_text = f.read()
            except OSError:
                inherit_text = ""
        return {
            "project_dir": project_dir,
            "project_spec": (getattr(cfg, "project_spec", "") or ""),
            "skills": list(getattr(cfg, "skills", None) or []) + list(getattr(step, "skills", None) or []),
            "lessons": list(getattr(step, "lessons", None) or []),
            "inherited_context": inherit_text,
            "in_scope_files": list(getattr(step, "output_files", None) or []),
            "include_report": True,
        }

    def _on_context_dialog_applied(self, curated: CuratedContext, permanent: bool) -> None:
        """对话框确认后：临时=只存内存；永久=落盘 + 刷内存。再展示生效后的清单摘要。"""
        self._curated = curated
        if permanent:
            ok = curated.save()
            where = f"已永久保存到 `{curated.project_dir}/.worknode/context.json`" if ok \
                else "⚠️ 保存失败（检查目录权限）"
        else:
            where = "已临时生效（仅本次会话，重启丢弃）"
        self.ai_output_signal.emit(
            f"🧭 上下文清单已更新：{where}\n"
            + self._describe_curated(curated)
        )
        # 顺带在 AI 输出面板展示本次范围/缺口的清单（纯本地，不调 AI）
        try:
            cfg = getattr(self, "_ai_cfg", None) or ai_config.load_config(
                self._project.local_path)
            manifest = build_inventory(
                self._project.local_path,
                step=self.editor.current_step,
                cfg=cfg,
                settings=load_settings(),
                editor_text=self.editor.editor_text,
            )
            self.ai_output_signal.emit(render_manifest(manifest, blast=None))
        except Exception as e:  # noqa: BLE001
            self.ai_output_signal.emit(f"⚠️ 清单刷新失败: {e}\n")

    def _describe_curated(self, curated: CuratedContext) -> str:
        """把已生效的上下文清单压成一段摘要，方便用户确认。"""
        lines = ["- 项目规格: " + ("已设置（见对话框）" if curated.project_spec else "无"),
                 "- 技能: " + (", ".join(f"`{s}`" for s in curated.skills) if curated.skills else "无"),
                 "- 本地经验教训（不发送给 AI）: " + (f"{len(curated.lessons)} 条" if curated.lessons else "无"),
                 "- 继承结论: " + ("有" if curated.inherited_context else "无"),
                 "- 本次范围文件: " + (f"{len(curated.in_scope_files)} 个" if curated.in_scope_files else "无"),
                 "- 附加清单报告: " + ("是" if curated.include_report else "否")]
        return "\n".join(lines) + "\n"

    def _active_curated(self) -> CuratedContext | None:
        """返回当前生效的上下文清单：会话版优先，否则懒加载磁盘版。"""
        if self._curated is not None:
            return self._curated
        project_dir = self._project.local_path if self._project else None
        if project_dir:
            self._curated = CuratedContext.load(project_dir)
        return self._curated

    def _on_context_mirror(self, target: str, editor_text: str, step) -> None:
        """/context-mirror：构建并展示本项目上下文清单 + 可选影响面（纯本地，不调 AI）。

        - 无目标参数：只展示「上下文清单」（AI 将拥有什么 / 本次范围 / 可能缺失）。
        - 带目标参数（如 ``/context-mirror core/ai_module/config.py``）：额外算改该文件的影响面。
        """
        project_dir = self._project.local_path if self._project else None
        if not project_dir or not os.path.isdir(project_dir):
            self.ai_output_signal.emit("⚠️ 当前没有打开的项目，无法分析上下文。\n")
            return
        try:
            settings = load_settings()
            # _ai_cfg 只在 _run_ai_with_prompt 里临时设置；按钮直接进来时可能未定义 → 局部加载兜底
            cfg = getattr(self, "_ai_cfg", None) or ai_config.load_config(project_dir)
            manifest = build_inventory(
                project_dir,
                step=step,
                cfg=cfg,
                settings=settings,
                editor_text=editor_text,
                target=target,
            )
            blast = None
            if target:
                blast = analyze_blast_radius(project_dir, [target])
            self.ai_output_signal.emit(render_manifest(manifest, blast=blast))
        except Exception as e:  # noqa: BLE001
            self.ai_output_signal.emit(f"⚠️ 上下文分析失败: {e}\n")

    def _pending_answers_section(self, session_filter: str | None = None) -> str:
        """「用户已确认的待确认卡片」段（无未消费答复时返回空串）。

        非阻塞提问的答复攒在 ``<项目>/.worknode/pending_questions.json`` 里，
        用户在专用窗口确认后由这里注入提示词。消费点是 ``_dispatch_ai_run``
        （真正发出后 ``mark_consumed``），故**每段答复只会被注入一次**。

        ``session_filter``：**None = 本次 run 不注入**（用户拍板：非阻塞卡片
        的答复只能由用户主动触发——「▶ 立即处理」经 ``handle_pending_answers``
        显式传值；普通 AI 提问一律不带，连盘都不读）。非 None 时只注入属于
        该会话（``""`` = 存量旧记录）的记录——与 ``_consume_pending_answers``
        用同一个值，注入与消费严格一致，避免会话串线（流水线卡片漏进主线、
        主线卡片漏进流水线会话）。
        """
        if session_filter is None:
            return ""  # 未主动触发：不注入（也无需读盘）

        from core.ai_module.pending_questions import (
            records_for_session,
            render_answers_for_ai,
            unconsumed_answers,
        )

        project_dir = self._project.local_path if self._project else ""
        if not project_dir:
            return ""
        try:
            records = unconsumed_answers(project_dir)
        except Exception:  # noqa: BLE001  读盘失败 → 不注入，不伤提示词
            return ""
        records = records_for_session(records, session_filter)
        if not records:
            return ""
        section = render_answers_for_ai(records)
        if not section:
            return ""
        return clip_to_tokens(section, _PENDING_ANSWERS_TOKEN_BUDGET)

    def _pending_card_session_started(self, old_session_id: str, new_session_id: str) -> None:
        """卡片恢复 run 的 init 会话回执：把仍指旧 id 的卡片改指新 id。

        与 ``_pipeline_session_started`` 同构（sink 模式）。两类场景：

        - 正常恢复：新 id == 旧 id，早退（一行都不动）；
        - 降级换轨：resume 目标丢失/被占 → ``resolve_session_control``/
          ``_handle_run_error`` 自愈降级成全新会话，init 回传**新** id——
          此时把仍指旧 id 的记录（含 pending 的兄弟卡片）全部改指新 id，
          它们才不会悬空在一条再也不会被恢复的死会话上。

        **绝不写 ``project.session_id``**（主线指针的写回点全文件仅
        ``_dispatch_ai_run`` 主线分支一处，见 scripts_verify_session_mainline）。
        SDK 回调线程上 best-effort：失败只留痕，不影响 run。
        """
        from core.ai_module.pending_questions import read_pending, update_pending

        if not old_session_id or not new_session_id or old_session_id == new_session_id:
            return
        project_dir = self._project.local_path if self._project else ""
        if not project_dir:
            return
        try:
            moved = 0
            for rec in read_pending(project_dir):
                if str(rec.get("session_id") or "") != old_session_id:
                    continue
                if update_pending(project_dir, str(rec.get("id") or ""),
                                  session_id=new_session_id):
                    moved += 1
            self.ai_output_signal.emit(
                f"🔀 恢复会话时目标已失效，已降级为新会话 {new_session_id[:8]}…，"
                f"{moved} 张待确认卡片随之改指新会话\n"
            )
        except Exception as e:  # noqa: BLE001  卡片改指失败不影响 run
            self.ai_output_signal.emit(f"⚠️ 待确认卡片改指新会话失败: {e}\n")

    def _consume_pending_answers(self, user_prompt: str, session_filter: str | None = None) -> None:
        """把答复段真的发出去的那批记录标为已消费。

        **以提示词为准**：流水线执行器的节点提示词由 ``render_pipeline_for_node``
        生成、根本不走 ``_build_ai_prompt``，若在这里无条件消费，答复会在从没被
        注入过的情况下消失。故先认段标题，没带该段就什么都不做（答复留在盘上，
        等用户点「▶ 立即处理」主动注入——普通 run 不再自动携带）。

        ``session_filter`` 与组词时同源：**None = 本次 run 未注入**（段标题不在
        提示词里，天然早退）；非 None 只消费本次 run **注入过**的那批记录
        （``records_for_session``），别的会话的卡片留给自己的会话。
        """
        from core.ai_module.pending_questions import (
            ANSWERS_SECTION_HEADING,
            mark_consumed,
            records_for_session,
            unconsumed_answers,
        )

        project_dir = self._project.local_path if self._project else ""
        if not project_dir or not user_prompt or ANSWERS_SECTION_HEADING not in user_prompt:
            return
        try:
            records = unconsumed_answers(project_dir)
            if session_filter is not None:
                records = records_for_session(records, session_filter)
            ids = [str(r.get("id") or "") for r in records]
            ids = [i for i in ids if i]
            if ids and mark_consumed(project_dir, ids):
                self.ai_output_signal.emit(
                    f"📬 已把 {len(ids)} 项待确认答复提交给 AI（不会重复注入）\n"
                )
                # 就地翻卡：待确认窗口里对应的卡片当场切成「已提交给 AI」并置灰
                # 「▶ 立即处理」（用户原话：点了就该有反应，不该关窗重开才看到）
                mw = self._main_window
                if mw is not None:
                    mw.notify_pending_consumed(ids)
        except Exception:  # noqa: BLE001  消费失败不影响本次 run
            pass

    def _build_ai_prompt(
        self,
        clean_prompt: str,
        editor_text: str,
        scope_title: str,
        extra_args: dict,
        use_task: bool = True,
        use_task_list: bool = True,
        answers_session_filter: str | None = None,
    ) -> str:
        """构建 AI 用户提示词。

        use_task=True：工作步骤内容为核心任务，用户输入为辅助要求；
        use_task=False：仅使用用户输入内容作为提示词。
        use_task_list=True：只注入待处理的中括号 AI 任务。
        步骤正文始终剥离插件及任务章节，关闭任务列表也不会从正文绕过过滤。
        answers_session_filter：待确认答复段的注入开关 + 会话过滤——**None =
        本次 run 不注入**（普通 AI 提问不得擅自携带非阻塞卡片答复，用户拍板）；
        非 None 只注入该会话（""=存量旧记录）的答复，与消费侧同源（规则见
        core.ai_module.pending_questions.records_for_session）。
        """
        settings = load_settings()

        # Supplementary input follows the same source policy as editor content.
        typed_tasks = tasks_for_ai(clean_prompt) if use_task_list else []
        clean_prompt = self._process_step_content(clean_prompt, settings, skip_task_sections=True)
        if typed_tasks:
            clean_prompt += '\n\n' + render_tasks_for_ai(typed_tasks)

        # 任务列表章节（独立于步骤内容注入；`####` 章节 + ```tasklist``` 围栏都参与）
        # tasks_for_ai 是 AI 投递唯一入口：本地执行任务（`- ()`）整条剔除（连标题
        # 都不给 AI），@FLOW 行与 flowchart_ai / flow_status 围栏整段剥净
        tasks_section = ""
        if use_task_list and editor_text:
            tasks = tasks_for_ai(editor_text)
            if tasks:
                tasks_section = render_tasks_for_ai(tasks)
                # 任务列表只是背景参考，超预算优先裁掉尾部（保留未解决/进行中的条目在前）
                tasks_section = clip_to_tokens(tasks_section, _TASKS_SECTION_TOKEN_BUDGET)

        # 流水线（flowchart_ai / flow_status）**不进提示词**：由宿主的执行器本地
        # 逐节点执行，定义与状态清单都不是给 AI 的内容（用户明确要求，见
        # CLAUDE.md #16）。任务列表里的 `@FLOW` 行由 tasks_for_ai 整行剥离，
        # 本地执行任务（`- ()`）整条不投递。

        # 用户此前对**非阻塞**提问的确认结果（一次性消费，见 `_dispatch_ai_run`）；
        # 只在用户主动触发（「▶ 立即处理」传非 None 过滤值）时注入，按会话过滤
        pending_section = self._pending_answers_section(session_filter=answers_session_filter)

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
            if pending_section:
                prompt_parts.append("\n" + pending_section)
            prompt_parts.append(
                "\n请基于上述请求直接开展工作，不要编造，不知道的或觉得无法实现的，"
                "请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
            )
            return "\n".join(prompt_parts)

        # 1. 当前工作步骤内容作为核心任务（放在最前，明确是要执行的工作）
        prompt_parts.append(f"## 当前任务步骤：{scope_title}")
        selected = getattr(getattr(self, 'editor', None), 'current_step', None)
        path = getattr(selected, 'source_path', None)
        root = getattr(getattr(self, '_project', None), 'root_step', None)
        if selected and selected.title == scope_title and path and root and path[0] < len(root.children):
            prompt_parts.append(f'任务树一级步骤：{root.children[path[0]].title}（对照项目开发流程定位本次工作）')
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

        # 2. 待处理的 AI 任务；本地、AI完成、已完成均不发送
        if tasks_section:
            prompt_parts.append("\n" + tasks_section)

        # 2.7 用户已确认的待确认卡片：非阻塞提问的答复，本次要落实的工作
        if pending_section:
            prompt_parts.append("\n" + pending_section)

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
            "\n请严格基于上方【当前任务步骤】的内容开展工作，结合补充要求执行，先跟用户确认你对这个需求的理解，后开始工作。"
            "不要编造，不知道的或觉得无法实现的，请如实告知原因和缺少什么。修改代码要符合目标代码规范。"
        )
        return "\n".join(prompt_parts)

    def _build_system_prompt(
        self,
        extra_args: dict,
        use_task: bool = True,
        use_task_list: bool = True,
        inherited_context: str = "",
        curated: CuratedContext | None = None,
        run_options: dict | None = None,
    ) -> str:
        """构建 AI 系统提示词（项目信息、资源路径、约束等）。

        ``curated``：人工审阅/编辑后的上下文清单。非 None 时用它覆盖
        项目规格 / 技能 / 教训 / 继承结论 / 范围文件（字段为 None 表示回退自动推导）。
        """
        settings = load_settings()

        prompt_parts = []
        # Direct callers (loop/flow/context preview) need not have dispatched
        # an AI request yet. Establish config before any prompt section reads it.
        if getattr(self, '_ai_cfg', None) is None:
            project_dir = self._project.local_path if self._project else ''
            self._ai_cfg = ai_config.load_config(project_dir) if project_dir else ai_config.default_config()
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
            )
        else:
            prompt_parts.append("（未配置知识库）")

        # 2.5 项目规格（规格要求与约束）：来自每项目 AI 配置「项目规格」，用于规范本项目。
        # 此处为任务背景/补充规格；共用执行层仍独立注入磁盘上的完整项目固定约束。
        if curated and curated.project_spec is not None:
            spec = curated.project_spec
        else:
            spec = (getattr(self._ai_cfg, "project_spec", "") or "").strip()
        if spec:
            spec = clip_to_tokens(spec, _PROJECT_SPEC_TOKEN_BUDGET)
            prompt_parts.append("\n---------- 项目规格（必须遵循的规格要求与约束） ----------")
            prompt_parts.append(spec)

        # 2.6 上下文清单（人工审阅/编辑）：技能 / 教训 / 范围文件为 AI 提供「显性地图」
        if curated is not None:
            curated_lines: list[str] = []
            if curated.skills is not None:
                curated_lines.append(
                    "本次启用的技能: " + (", ".join(f"`{s}`" for s in curated.skills) if curated.skills else "无")
                )
            if curated.in_scope_files is not None:
                scope = curated.in_scope_files
                curated_lines.append(
                    "本次范围文件（重点，允许读取）: "
                    + (", ".join(f"`{s}`" for s in scope) if scope else "无")
                )
            if curated_lines:
                prompt_parts.append("\n---------- 上下文清单（已人工审阅/编辑） ----------")
                prompt_parts.extend(curated_lines)
            # 附上完整清单报告（项目规模/任务计数/可能缺失）：给 AI 一张地图
            if curated.include_report and not extra_args.get("init"):
                try:
                    m = build_inventory(
                        self._project.local_path,
                        step=self.editor.current_step,
                        cfg=getattr(self, "_ai_cfg", None),
                        settings=settings,
                        editor_text=self.editor.editor_text,
                        for_ai=True,
                        use_task=use_task, use_task_list=use_task_list,
                    )
                    prompt_parts.append("\n" + render_manifest(m, blast=None, for_ai=True))
                except Exception:  # noqa: BLE001
                    pass

        # 2.7 项目目录结构：**只列目录与源码文件名**（不读内容、不解析），让 AI 知道东西在哪，
        # 而不必先 ls/find 扫项目（行为约束里本就禁止漫游扫描）。init 模式允许探索建 CLAUDE.md，不注入。
        # **当前只给目录结构，"代码逻辑"（AST/CST + 符号调用/继承边）仍在研究中、暂不注入**
        # （研究完再启用 `code_context.build_code_context`，见其模块 docstring）。
        if not extra_args.get("init") and getattr(self._ai_cfg, "include_project_tree", False):
            proj_dir = self._project.local_path if self._project else ""
            if proj_dir and os.path.isdir(proj_dir):
                try:
                    tree = build_dir_tree(proj_dir, max_tokens=_DIR_TREE_TOKEN_BUDGET)
                except Exception:  # noqa: BLE001  扫描失败 → 不注入，不伤提示词
                    tree = ""
                if tree:
                    prompt_parts.append(
                        "\n---------- 项目目录结构（自动生成 · 仅目录与源码文件名，不含内容） ----------\n"
                        "以下是**整个项目**的目录结构（已排除 .gitignore 忽略的目录）。据此判断代码"
                        "分布位置；具体实现请读相应文件，不要凭目录名猜测实现。\n" + tree
                    )

        # 3. 约束：禁止漫游项目代码，但知识库/技能库可查
        if not extra_args.get("init"):
            prompt_parts.append("\n--- 行为约束 ---")
            if use_task:
                prompt_parts.append("⚠️ 当前工作步骤内容已在用户提示词中提供，直接基于该内容分析。")
            prompt_parts.append("⚠️ 禁止读取 .worknode/schedule.md 文件。")
            prompt_parts.append("先按已知文件路径定位；路径未知时允许在相关子目录定向 Glob/Grep，限制返回条数。避免全仓遍历和整文件重复读取。")
            # 上下文清单指定的范围文件是本次重点，允许读取
            if curated and curated.in_scope_files:
                prompt_parts.append(
                    "✅ 本次「上下文清单」列出的范围文件是本次重点，允许读取："
                    + ", ".join(f"`{s}`" for s in curated.in_scope_files)
                )
            prompt_parts.append("⚠️ 仅当用户明确要求修改某文件、或步骤内容指明具体文件路径时，才读取该源码文件。")
            prompt_parts.append("工具结果被截短时，允许按需分段读取提示中的 .worknode/tool_outputs 文件；"
                                "先看失败摘要和目标行，避免一次读回完整日志。")
            prompt_parts.append("✅ 上述知识库/技能库目录可以用 Grep/Glob 检索查询（这是允许的）。")
            prompt_parts.append("任务计划中的经验模板与围栏插件由宿主本地管理；不要根据历史记录或项目说明自行加载、补全或执行本次未提供的插件内容。")
            if use_task:
                prompt_parts.append("⚠️ 不要分析整个项目计划，只关注当前工作步骤的内容。")
            if use_task_list:
                prompt_parts.append(
                    "⚠️ 只处理本次提供的未开始、进行中、阻塞的 AI 任务，不推断或执行未提供的任务。"
                )
            prompt_parts.append(
                "\n--- 用户交互 ---\n"
                "当遇到需要用户确认、在多个方案间做选择、或缺少关键信息时，"
                "用宿主的提问工具向用户提问（提供 2-4 个互斥选项）：先 `mcp__worknode__describe`（name 填 "
                "`AskUserQuestion`）读取定义，再 `mcp__worknode__call`（name 填 `AskUserQuestion`，参数放 "
                "arguments）调用——没有可以直接调用的 `AskUserQuestion` 工具。"
                "调用后会暂停等待，用户在界面作答后结果会返回给你，再继续执行。"
                "不要因为信息不足就停止，优先通过提问消除歧义。"
            )
            if getattr(self._ai_cfg, "enable_user_tool", True):
                prompt_parts.append(
                    "阶段性成果需要用户验收（通过=PASS / 不通过=填写原因）而**不必停下等待**时，"
                    "调用 `mcp__user__confirm` 登记一张非阻塞确认卡片后继续工作；"
                    "用户的答复会随之后的运行自动回传。"
                )
            # 内建 MCP 使用注意事项（每项目 AI 配置「MCP」页可覆写；user 的提示词
            # 作为 mcp__user__confirm 工具描述生效、不在此重复注入）
            mcp_notes = self._mcp_prompt_notes(run_options)
            if mcp_notes:
                prompt_parts.append(
                    "\n--- 内建 MCP 使用注意事项（每项目 AI 配置可覆写） ---"
                )
                for name, text in mcp_notes:
                    prompt_parts.append(f"\n[{name}]\n{text}")

        return "\n".join(prompt_parts)

    def _mcp_prompt_notes(self, run_options: dict | None = None) -> list[tuple[str, str]]:
        """只注入按需入口说明；完整 MCP 注意事项随 describe 返回。"""
        notes = [("MCP 按需工具", "内建工具只公开 describe/call 入口。需要某项能力时先 describe 查看目录，再 describe(name) 读取完整定义和注意事项，最后 call(name, arguments)。旧技能中列出的原工具名作为 name 传入。")]
        cfg = getattr(self, '_ai_cfg', None)
        if run_options is None:
            assistant = self.__dict__.get('ai_assistant')
            run_options = assistant.get_run_options() if assistant and hasattr(assistant, 'get_run_options') else {}
        if run_options.get('enable_code_analysis', getattr(cfg, 'enable_code_analysis', False)):
            from core.context_mirror.codegraph import GRAPH_POLICY
            notes.append(('代码知识图谱', ai_config.resolve_mcp_prompt('codegraph-mcp', cfg) or GRAPH_POLICY))
        return notes


    def _build_ai_add_dirs(self, disabled_kinds=None) -> list[str]:
        """构建 AI 默认 add_dirs（知识库、技能库；经验库只供本地插件使用）。

        ``disabled_kinds`` 是已禁用的默认目录种类（path_attr 名：knowledge_path /
        skill_path，来自配置的 ``default_dirs_disabled``），命中的不入 context。
        """
        settings = load_settings()
        disabled = set(disabled_kinds or ())
        add_dirs: list[str] = []
        for path_attr in ("knowledge_path", "skill_path"):
            if path_attr in disabled:
                continue
            p = getattr(settings, path_attr, "")
            if p and os.path.isdir(p):
                add_dirs.append(p)
        return add_dirs

    def _effective_add_dirs(self, cfg=None) -> list[str]:
        """自动 add_dirs（知识库/技能库，按 cfg.default_dirs_disabled 排除）+ 配置的用户附加目录（去重）。

        cfg 为 AIProjectConfig（每项目 AI 配置「附加目录」页：默认目录勾选项 + 用户自定义附加目录）；
        None 时只返回自动目录（保持旧行为，供未绑定的调用方）。
        """
        disabled = set((cfg.default_dirs_disabled or []) if cfg is not None else ())
        add_dirs = self._build_ai_add_dirs(disabled)
        if cfg is not None and getattr(cfg, "add_dirs", None):
            for d in cfg.add_dirs:
                if d and d not in add_dirs:
                    add_dirs.append(d)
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
        """步骤只贡献散文及普通代码；插件、旧引用与任务章节始终剥离。

        skip_task_sections 保留调用兼容；任务列表只经 tasks_for_ai 单独投递。
        """
        # Always separate tasks from prose, including when the task-list option
        # is off. Only tasks_for_ai may select list entries for transmission.
        text = filter_plugin_content(text, keep_tasklists=True)
        text = task_prose(strip_task_sections(text))
        lines = text.splitlines()
        result: list[str] = []
        output_files: list[str] = []
        from core.md_plugins.fences import FenceState
        fence = FenceState()

        for line in lines:
            if fence.update(line) or fence.in_fence:
                result.append(line)
                continue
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
        #         result.append(f"  {os.path.join(self._project.local_path, '.worknode', f'results/{name}')}")

        return "\n".join(result)

    # ============================================================
    # 项目扫描 / 终端同步
    # ============================================================

    def _scan_project_defaults(self) -> None:
        if not self._project or not self._project.local_path:
            QMessageBox.information(self, tr("提示"), tr("请先选择一个项目"))
            return
        from core.specifications.project_defaults import scan_revision, save_defaults
        from ui.components.project_defaults_dialog import ProjectDefaultsDialog
        import yaml
        project_dir = self._project.local_path
        try:
            expected = scan_revision(project_dir)
        except (OSError, ValueError, yaml.YAMLError) as error:
            QMessageBox.warning(self, tr('无法扫描项目'), str(error))
            return
        self.log_signal.emit('开始只读扫描项目，使用 Spec Kit 生成默认项目配置…\n')
        provider = self.ai_assistant.get_run_options().get('provider', 'claude')
        dialog = ProjectDefaultsDialog(project_dir, ai_config.load_config(project_dir), self, provider=provider)
        try:
            if not dialog.exec():
                self.log_signal.emit('已取消扫描，项目配置未修改。\n')
                return
            config, updated, preserved = save_defaults(project_dir, dialog.generated, expected)
            self.log_signal.emit(f'项目扫描完成：生成 {len(updated)} 项默认配置，保留 {len(preserved)} 项用户配置。\n')
            if self._project and self._project.local_path == project_dir:
                self._ai_cfg = config
                self._sync_ai_window_choices()
                self._open_ai_config('项目配置')
        except (OSError, ValueError, yaml.YAMLError) as error:
            QMessageBox.warning(self, tr('扫描结果未保存'), str(error))
        finally:
            dialog.deleteLater()

    # ---- 本地执行任务（`- ()`）：宿主直接跑正文里的 exec 围栏，整条不经 AI ----

    def _on_task_followup_saved(self, title: str, question: str) -> None:
        """任务卡「💬 追问」保存（2026-11-24 用户纠正语义，勿回退成直接发起 run）。

        追问**仅写入任务正文**（引用块）+ 置进行中——不发起 AI run。用户下次
        用 AI 协助勾选「任务列表」时，追问随任务正文一并进入提示词交给 AI 分析；
        AI 的 WB_TASK_RESULT 回执走既有 ``task_result``/``task_finished`` 链自动
        写回（结论并入追问结果、追问块清除、状态 ai_done）。
        """
        question = (question or '').strip()
        if not question:
            return
        if not self._require_project():
            return
        if self.editor.set_task_followup(title, question):
            self.ai_output_signal.emit(
                f"💬 已记录对「{title}」的追问（任务置为进行中）；"
                "下次 AI 分析任务列表时会一并带上\n")

    def _on_task_run_requested(self, title: str) -> None:
        """预览里本地任务卡片的「▶ 本地执行」按钮。

        按标题找任务 → 校验（确是 `- ()` 形态、正文里确有 exec 围栏）→ 置为
        进行中 → 串行发第一条命令（完成回执见 ``_on_local_command_done``）。
        同一 workspace 同时只允许一条链（命令彼此依赖需串行）；**同标题重复点
        ▶ = 重启链**（链卡死后可重试，旧链在飞回执按 gen 作废），不同标题则拒绝。
        """
        task = None
        try:
            text = self.editor.editor_text
            for t in parse_task_sections(text) + parse_tasklist_fences(text):
                if t.title == title:
                    task = t
                    break
        except Exception:  # noqa: BLE001
            task = None
        if task is None:
            self.log_signal.emit(f"[本地任务] 未找到标题为「{title}」的任务\n")
            return
        if not task.local:
            self.log_signal.emit(
                f"[本地任务]「{title}」不是 `- ()` 本地执行任务（AI 任务请走 AI 按钮）\n"
            )
            return
        fences = extract_exec_fences(task.body)
        if not fences:
            self.log_signal.emit(
                f"[本地任务]「{title}」正文里没有 exec 围栏（gitbash/powershell/wsl），"
                "无命令可执行\n"
            )
            return

        run = self._local_task_run
        if run is not None and run.title != title:
            self.log_signal.emit(
                f"[本地任务] 已有「{run.title}」的命令链在执行（命令彼此依赖需"
                f"串行），请等它跑完再点「{title}」\n"
            )
            return
        self._local_task_seq += 1
        if run is not None:
            self.log_signal.emit(f"[本地任务] 重启「{title}」的命令链（旧链回执作废）\n")

        self._local_task_run = LocalTaskRun(
            title=title, fences=fences, pending=[cmd for _, cmd in fences],
            total=len(fences), gen=self._local_task_seq,
            exec_context=self.editor.detail_preview.execution_context(),
        )
        self.editor.set_task_status(title, STATUS_IN_PROGRESS)
        self.log_signal.emit(
            f"[本地任务]「{title}」开始：共 {len(fences)} 条命令（串行执行）\n"
        )
        self._send_next_local_command()

    def _send_next_local_command(self) -> None:
        """发本地任务链的下一条命令（预览内部一次性执行）。

        发不出去（未知终端类型等）中断链条、保持 ▶（勿挂等一个永远不会来的
        回执）。完成回执带链代号 gen——同标题重启链后，旧链仍在飞作业的迟到
        回执按代号丢弃，不会虚假推进新链。
        """
        run = self._local_task_run
        if run is None or not run.pending:
            return
        # pending 恒为 fences 命令序列的**后缀**（完成一条按文本 remove 首个匹配），
        # 故下一条 = fences[已发条数]；**勿按命令文本反查 fences**——同一命令文本
        # 在不同终端的围栏里重复出现时会拿错终端
        idx = run.total - len(run.pending)
        terminal_type, command = run.fences[idx]
        if command != run.pending[0]:  # 防御：同源不变量破了（不该走到）
            self.log_signal.emit(
                f"[本地任务]「{run.title}」命令链状态错乱，链条中断\n"
            )
            self._local_task_run = None
            return

        self.log_signal.emit(
            f"[本地任务] ({idx + 1}/{run.total}) [{terminal_type}] "
            f"{command.strip()[:80]}\n"
        )
        # 经本项目预览内部执行：结果块渲染在该预览里，完成回执带真实退出码
        # （链与用户手点 ▶ 共用同一 runner 的 FIFO 队列，链命令可能排队）
        ok = self.editor.detail_preview.run_exec_internal(
            terminal_type, command,
            context=run.exec_context,
            on_finished=lambda code, path, _c=command, _g=run.gen:
                self._on_local_command_done(_c, code, _g),
        )
        if not ok:
            self.log_signal.emit(
                f"[本地任务]「{run.title}」命令发送失败（未知终端类型），链条中断"
                "（状态保持进行中，问题解决后可再点 ▶ 重启）\n"
            )
            self._local_task_run = None

    def _on_local_command_done(self, command: str, exit_code: int = 0, gen: int = -1) -> None:
        """一条链命令跑完（预览内部执行回执，真实退出码）→ 推进本地任务链。

        gen 不符（重启链后旧链作业的迟到回执）/ 无链在跑 / 命令不在待发清单
        → 忽略；退出码非 0（含 ⏹ 停止的 -1）→ 记失败日志、清链、任务保持
        进行中（用户解决问题后可再点 ▶ 重启）；全部跑完 → 置已完成并清链。
        回调在 UI 线程（Qt 信号队列投递），set_task_status 安全。
        """
        run = self._local_task_run
        if run is None or gen != run.gen or command not in run.pending:
            return
        if exit_code != 0:
            self.log_signal.emit(
                f"[本地任务]「{run.title}」命令执行失败（exit {exit_code}），"
                "链条中断（状态保持进行中，问题解决后可再点 ▶ 重启）\n"
            )
            self._local_task_run = None
            return
        run.pending.remove(command)
        if run.pending:
            self._send_next_local_command()
            return
        self.editor.set_task_status(run.title, STATUS_DONE)
        self.log_signal.emit(
            f"[本地任务]「{run.title}」全部 {run.total} 条命令执行完成 ✅\n"
        )
        self._local_task_run = None
