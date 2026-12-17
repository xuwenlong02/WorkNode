"""每项目工作区上下文：独占一套输出控件 + AI 运行状态。

多项目并行（勿回退）：「开始工作」页按项目开 tab，每项目一个
ProjectWorkspace。AI 输出/Log/终端/代码编辑器 Dock 的内容固定为
QStackedWidget，各 workspace 的同名控件作为 page 挂入；切换 workspace
只做 setCurrentWidget（零 reparent、零销毁）——隐藏页的 QWebEngineView/
PTY 照常运行，后台项目的 AI 流式输出继续写自己的面板与 ai_out.md。

**同项目内并发 run（勿回退）**：一个项目里可能同时有多条 AI run（用户点两次
普通运行、或多条任务流水线各跑各的）。为此 run 级状态**按 run_id 索引**
（``runs`` / ``RunState``），不再像以前那样存在 ctx 上的单值字段里——否则第二个
run 一开跑就会覆写第一个的收集区与回调，表现为「输出串台、回调被顶掉、
流水线永远等不到 on_finished」。

本类是纯状态/控件持有者（QObject），信号接线与业务路由在 MainWindow
（_wire_workspace / activate_workspace）；lightweight=True 的 workspace
（如 "_skill"）不创建任何输出控件，仅承载 run 级状态，流式输出走调用方
传入的 output_target。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Callable, Optional

from PyQt6.QtCore import QObject
from ui.components.developer_console import DeveloperConsole

from core.ai_module.ai_run_group import RUN_COLOR_COUNT
from ui.components.ai_output_tabs import AIOutputTabs
from ui.widgets.markdown_preview import MarkdownPreview


def build_log_output() -> DeveloperConsole:
    """构建 Log 输出控件（各 workspace 一份，样式统一）。"""
    return DeveloperConsole()


@dataclass
class RunState:
    """单次 AI run 的私有状态。

    一个项目里可以同时存在多份（``ProjectWorkspace.runs``），彼此不覆盖；
    ``run_id`` 同时是：client 注册表键的后缀、AI 输出分组标记的 id、
    跨线程信号的识别符。
    """

    run_id: str
    # 输出分组表头文字（流水线节点 = "流水线名 · 节点名"；普通 run = 输入首行）
    label: str = ""
    # 分组前缀（🅰🅱…）的下标，由 ctx 轮转分配
    color_idx: int = 0
    # 自定义输出目标（SKILL 面板自带输出区等）；None = 本 ctx 的 AI 输出页
    target: Optional[MarkdownPreview] = None
    # 本轮 AI 输出收集（subtype="success" 的文本，最终结果用）
    result_parts: list[str] = field(default_factory=list)
    code_changes_report: str = ''
    # 这条 run 用 Write/Edit 改过的文件（绝对路径；由 MainWindow._handle_code_change 逐条登记）。
    # 「产出文档同步」靠它知道 run 结束时哪些项目文件变了。
    changed_files: list = field(default_factory=list)
    on_result: Optional[Callable[[str], None]] = None
    output_observer: Optional[Callable[[str, str], None]] = None
    on_usage: Optional[Callable[[dict], None]] = None
    on_session_id: Optional[Callable[[str], None]] = None
    # 本轮 run 的完成回调，入参是**退出码 + 错误文本**（空串 = 无错误）。错误文本由
    # MainWindow._handle_ai_error 写进 error_text、随完成回调带出——错误信号先于
    # 完成信号入队（client 的 _emit_error 先调 on_error 再调 on_finished，同线程
    # 排队连接 FIFO），故 finished 时 error_text 一定是最终值。⚠️ 退出码 0 同时表示
    # 「跑完」与「用户取消」（见 core/ai_module/client.py 的 _emit_error），调用方不可
    # 用它判定成功——串行执行器先查自己的停止标志（见 ui/pipeline_runner.py）。
    on_finished: Optional[Callable[[int, str], None]] = None
    # 本 run 的错误文本（供 on_finished 第二参带出；见上）。空串 = 无错误。
    error_text: str = ""
    # Task 工具调用的 action_id 集合（这些工具的零散块不展示，统一进任务看板）
    task_tool_ids: set = field(default_factory=set)
    # 上次展示的 SystemMessage 状态行（连续相同去重，避免刷屏）
    last_system_line: str = ""
    # 高频 SystemMessage 子类型的最近展示时间（subtype -> monotonic 秒），
    # 用于 status/progress 等流式高频行节流，避免刷屏
    last_system_ts: dict[str, float] = field(default_factory=dict)
    # 末条非空助手消息（run 结束仍无 success 结果时，作为最终答复兜底展示——
    # 2026-11-24 真机：glm 网关 ResultMessage.result 为空、结论只在助手消息里，
    # 被折进「思考与分析」且横幅误报「未收到最终答复」）
    last_assistant_text: str = ""
    output_phase: str = "plain"
    output_phase_seq: int = 0
    # 本 run 的 Claude 会话 id。起跑即知的 run（resume 非 fork）在 begin_run
    # 时就绑定；新会话 run 由 init SystemMessage 回传后经 MainWindow
    # _handle_session_bound 补绑（fork 的 session_id 参数是分叉源 id，不能
    # 起跑即绑——init 回传的才是新会话 id）。
    session_id: str = ""
    # 会话 id 未定期间的持久化积压（按调用序）：init 是 SDK 发出的第一条
    # 消息、先于任何 assistant 输出，故这里至多装 run 分组开始标记 + init
    # 行；绑定时按序 flush 进会话文件，run 提前结束时由 _handle_ai_finished
    # 兜底落 `_main.md`。
    file_backlog: list[str] = field(default_factory=list)
    # 本 run 的会话标题（流水线运行：任务标题作为会话标签的显示名，纯
    # 展示、不进任何键；见 ``AIOutputTabs.set_session_title``）。非流水线
    # run 为空串（标签回落 id 前 8 位）。
    session_title: str = ""


class ProjectWorkspace(QObject):
    """单个项目的工作区上下文。

    字段分三组：
    - 输出控件：ai_output（会话标签容器）/ log_output 随 ctx 创建
      （要立即显示 ai_out 会话记录）；
      terminal_tabs（标签容器，零 PTY、便宜，首次激活即建）/ editor_panel 惰性
      创建；terminal_tabs 里的终端实例由用户经 ➕ 手动创建（**默认 0 个**——
      TerminalWidget 构造即 load xterm.html → frontendReady → spawn PTY，
      与可见性无关，不手动创建则开 N 项目 0 个 shell）
    - run 级状态：``runs``（run_id -> RunState），两个并发 run 互不覆盖
    - 面板引用：panel（"_default" 持唯一开始工作面板；
      "_skill" 等轻量 ctx 为 None）
    """

    def __init__(
        self,
        key: str,
        main_window,
        panel=None,
        lightweight: bool = False,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent or main_window)
        self.key = key
        self.registered_name = ""  # 独立目录和子项目按绝对路径恢复，不依赖标签文字
        self.main_window = main_window
        self.panel = panel
        self.lightweight = lightweight

        # ── 输出控件（轻量 ctx 不建，流式输出走 run 的 target）──
        # AI 输出页 = 会话标签容器（每会话一个标签，见 ui/components/ai_output_tabs）
        self.ai_output: Optional[AIOutputTabs] = (
            None if lightweight else AIOutputTabs(editor_file_links=True)
        )
        self.log_output: Optional[DeveloperConsole] = (
            None if lightweight else build_log_output()
        )
        self.terminals: dict = {}      # tid（如 "gitbash-3"）-> TerminalWidget（➕ 手动创建，默认 0 个）
        self.terminal_tabs = None      # TerminalTabs 标签容器（惰性，首次激活时由 MainWindow 创建）
        self.terminal_seq: int = 0     # 终端实例序号（tid 尾号，跨类型不撞）
        self.editor_panel = None       # 惰性（首次激活时由 MainWindow 创建）
        self.tab_view = None           # ProjectWorkTab 项目 Tab 容器（open_project 时由 MainWindow 注入；编辑器挂它的「代码」视图页）

        # 当前项目 AI 输出记录文件路径（未加载项目时为 None，不持久化）
        self.ai_out_project_dir: Optional[str] = None
        # AI 输出 Dock 是否已提升过（只在首次输出时 raise，避免频繁切换）。
        # **workspace 级而非 run 级**：它管的是「本次绑定项目后有没有抢过 Dock 焦点」，
        # 与哪条 run 无关——并发 run 只该抢一次。
        self.ai_output_shown: bool = False
        # 挂起中的权限请求元信息不在这里——request_id 全局唯一，MainWindow
        # 用全局 _pending_permission_meta 按 id 索引（含所属 ctx/run 与渲染
        # 目标），作答/回收时无需知道请求来自哪个 workspace

        # ── run 级状态（按 run_id 索引；同项目并发 run 各自一份）──
        self.runs: dict[str, RunState] = {}
        self._run_seq: int = 0
        # 最近一次启动、且尚未结束的 run（display_target() 无参调用的回退依据）
        self.current_run_id: Optional[str] = None

    # ------------------------------------------------------------------
    # run 级状态
    # ------------------------------------------------------------------
    def new_run_id(self) -> str:
        """生成 run id：4 位单调序号 + 8 位随机十六进制。

        必须**同时**满足两点：
        - 字符集 ``[0-9a-z]``、长度 6~32——它会被 ``core/ai_run_group`` 当作
          group_id 校验，还要拼进页面 HTML 属性与 CSS 选择器，不能含用户可控字符；
        - 与 `ai_out.md` 里**上一次运行残留**的分组标记不撞车：序号在进程重启后
          从 0 重来，只靠序号会命中旧分组（新 run 的输出被吸进上次的组里），
          故后缀必须带随机段。
        """
        self._run_seq += 1
        return f"{self._run_seq:04d}{uuid.uuid4().hex[:8]}"

    def begin_run(
        self,
        output_widget: Optional[MarkdownPreview] = None,
        on_result: Optional[Callable[[str], None]] = None,
        on_usage: Optional[Callable[[dict], None]] = None,
        on_finished: Optional[Callable[[int, str], None]] = None,
        label: str = "",
        session_id: str = "",
        session_title: str = "",
    ) -> RunState:
        """开一次 AI run，返回它的 RunState（由 MainWindow.run_ai 调用）。

        **不再重置任何 ctx 级字段**——两处同项目并发 run 的调用方各拿各的
        RunState，谁也不会把别人的回调顶掉。

        ``session_id``：起跑即知的会话 id（resume 非 fork）→ run 视图直接
        绑到该会话标签；为空（新会话/fork/分支）→ 「新会话」临时标签，
        init 回传 id 后由 MainWindow 改绑。仅当**未指定自定义输出控件**且
        ctx 有 AI 输出容器时才解析会话标签（SKILL 自定义控件与轻量 ctx
        语义不变）。

        ``session_title``：流水线运行的会话标题（任务标题）。resume 起跑
        即绑路径在这里预注册进容器（``ensure_run_view`` 建标签时即带标题）；
        新会话路径由 ``_handle_session_bound`` init 回绑时注册。
        """
        target = output_widget
        run_id = self.new_run_id()
        # 会话标题预注册：resume 起跑即绑时 ensure_run_view 的 _label_for
        # 即可命中标题（不然标签先按 id 前 8 位建好，还得回头改名）。
        if session_title and session_id and self.ai_output is not None:
            self.ai_output.set_session_title(session_id, session_title)
        if target is None and self.ai_output is not None:
            target = self.ai_output.ensure_run_view(run_id, session_id, label_hint=label)
        rs = RunState(
            run_id=run_id,
            label=label,
            color_idx=(self._run_seq - 1) % RUN_COLOR_COUNT,
            target=target,
            on_result=on_result,
            on_usage=on_usage,
            on_finished=on_finished,
            session_id=session_id,
            session_title=session_title,
        )
        self.runs[rs.run_id] = rs
        self.current_run_id = rs.run_id
        return rs

    def run(self, run_id: Optional[str]) -> Optional[RunState]:
        """取某次 run 的状态；已结束/未知 id → None。"""
        if not run_id:
            return None
        return self.runs.get(run_id)

    def current_run(self) -> Optional[RunState]:
        """最近启动且尚未结束的 run；没有则 None。"""
        return self.run(self.current_run_id)

    def finish_run(self, run_id: str) -> bool:
        """摘掉一次 run 的状态（幂等，可重复调用）。

        返回是否真的摘掉了。槽侧用 ``ctx.run(run_id) is None`` 丢弃迟到信号，
        故**必须在 run 收尾后调用**，否则 `runs` 随 run 数无界增长。
        """
        removed = self.runs.pop(run_id, None) is not None
        if self.current_run_id == run_id:
            # 回退到最近一个还活着的 run（dict 保序，reversed 取最新的）
            self.current_run_id = next(reversed(self.runs), None)
        return removed

    def display_target(self, run_id: Optional[str] = None) -> Optional[MarkdownPreview]:
        """流式输出的目标控件：该 run 的自定义目标优先，否则本 ctx 的 AI 输出页。

        ``run_id`` 缺省取最近的活 run（无参调用点的兼容回退）；run 已结束或
        未知时**回退到主线会话标签页**，绝不返回 None 把调用方逼进空指针
        （轻量 ctx 无 AI 输出容器时仍返回 None，保持旧语义）。
        """
        rs = self.run(run_id) if run_id is not None else self.current_run()
        if rs is not None and rs.target is not None:
            return rs.target
        return self.ai_output.main_preview() if self.ai_output is not None else None
