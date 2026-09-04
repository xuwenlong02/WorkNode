"""每项目工作区上下文：独占一套输出控件 + AI 运行状态。

多项目并行（勿回退）：「开始工作」页按项目开 tab，每项目一个
ProjectWorkspace。AI 输出/Log/终端/代码编辑器 Dock 的内容固定为
QStackedWidget，各 workspace 的同名控件作为 page 挂入；切换 workspace
只做 setCurrentWidget（零 reparent、零销毁）——隐藏页的 QWebEngineView/
PTY 照常运行，后台项目的 AI 流式输出继续写自己的面板与 ai_out.md。

本类是纯状态/控件持有者（QObject），信号接线与业务路由在 MainWindow
（_wire_workspace / activate_workspace）；lightweight=True 的 workspace
（如 "_skill"）不创建任何输出控件，仅承载 run 级状态，流式输出走调用方
传入的 output_target。
"""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QTextEdit

from ui.markdown_preview import MarkdownPreview


def build_log_output() -> QTextEdit:
    """构建 Log 输出控件（各 workspace 一份，样式统一）。"""
    log = QTextEdit()
    log.setReadOnly(True)
    # 背景交给全局主题（亮/暗），只保留功能性的等宽字体
    log.setStyleSheet("font-family: Consolas, monospace; font-size: 12px;")
    return log


class ProjectWorkspace(QObject):
    """单个项目的工作区上下文。

    字段分三组：
    - 输出控件：ai_output / log_output 随 ctx 创建（要立即显示 ai_out.md）；
      terminals / editor_panel 惰性创建（首次激活才建——TerminalWidget 构造
      即 load xterm.html → frontendReady → spawn PTY，与可见性无关，不惰性
      则开 N 项目 = 3N 个 shell）
    - run 级状态：原 MainWindow 的单值字段（_ai_output_target /
      _task_tool_ids / _last_system_line ...）随 ctx 隔离，两个并发 run
      互不覆盖
    - 面板引用：panel（Phase 2 过渡期 "_default" 持唯一开始工作面板；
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
        self.main_window = main_window
        self.panel = panel
        self.lightweight = lightweight

        # ── 输出控件（轻量 ctx 不建，流式输出走 output_target）──
        self.ai_output: Optional[MarkdownPreview] = (
            None if lightweight else MarkdownPreview()
        )
        self.log_output: Optional[QTextEdit] = (
            None if lightweight else build_log_output()
        )
        self.terminals: dict = {}      # TerminalEntry.key -> TerminalWidget（惰性）
        self.editor_panel = None       # 惰性（首次激活时由 MainWindow 创建）

        # ── AI run 级状态（每轮 run 由 begin_run 重置）──
        # Task 工具调用的 action_id 集合（这些工具的零散块不展示，统一进任务看板）
        self.task_tool_ids: set = set()
        # 上次展示的 SystemMessage 状态行（连续相同去重，避免刷屏）
        self.last_system_line: str = ""
        # 高频 SystemMessage 子类型的最近展示时间（subtype -> monotonic 秒），
        # 用于 status/progress 等流式高频行节流，避免刷屏
        self.last_system_ts: dict[str, float] = {}
        # 当前项目 AI 输出记录文件路径（未加载项目时为 None，不持久化）
        self.ai_out_project_dir: Optional[str] = None
        # AI 输出目标控件：None = 本 ctx 的 AI 输出 Dock（含文件持久化）；
        # 非 None（如 SKILL 面板的自带输出区）时流式输出路由到该控件
        self.output_target: Optional[MarkdownPreview] = None
        # 挂起中的权限请求元信息不在这里——request_id 全局唯一，MainWindow
        # 用全局 _pending_permission_meta 按 id 索引（含所属 ctx 与渲染目标），
        # 作答/回收时无需知道请求来自哪个 workspace
        # 本轮 AI 输出收集（subtype="success" 的文本，最终结果用）
        self.ai_result_parts: list[str] = []
        self.ai_on_result: Optional[Callable[[str], None]] = None
        self.ai_on_usage: Optional[Callable[[dict], None]] = None
        # AI 输出 Dock 是否已提升过（只在首次输出时 raise，避免频繁切换）
        self.ai_output_shown: bool = False

    # ------------------------------------------------------------------
    # run 级状态
    # ------------------------------------------------------------------
    def begin_run(
        self,
        output_widget: Optional[MarkdownPreview] = None,
        on_result: Optional[Callable[[str], None]] = None,
        on_usage: Optional[Callable[[dict], None]] = None,
    ) -> None:
        """新一轮 AI 调用的 run 级状态重置（由 MainWindow.run_ai 调用）。"""
        self.ai_result_parts = []
        self.output_target = output_widget
        self.ai_on_result = on_result
        self.ai_on_usage = on_usage
        self.last_system_line = ""
        self.last_system_ts = {}

    def display_target(self) -> Optional[MarkdownPreview]:
        """本轮流式输出的目标控件（自定义目标优先，否则本 ctx 的 AI 输出页）。"""
        return self.output_target or self.ai_output
