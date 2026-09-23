"""流水线串行执行器 — 按拓扑序**逐节点**驱动多次 AI run。

单一职责：只做「按序驱动 + 守卫 + 状态机」。**不碰 AI / 控件 / 文件**——
真正的启动、提示词组装、状态写回、日志、超时杀进程全部由调用方以**回调注入**
（见 ``PipelineRunner.__init__`` 的参数），因此可以在离屏 Qt 下用假件整机验证，
**零真实 AI 调用**（验证脚本：``scripts/scripts_verify_pipeline_runner.py``）。

为什么必须严格串行
------------------
``ClaudeAIClient.run()`` 开头是 ``if self.is_running(): self.stop()`` —— 同一
``client_key``（= workspace.key）上并发起 run 会**杀掉前一个**。故必须等前一个
``on_finished`` 才起下一个（本执行器全程用同一个 client_key，节点间共享会话）。

退出码不可信（关键）
--------------------
``on_finished(code, error_text)`` 的 ``code == 0`` 兼表「跑完」与「用户取消」
（``core/ai_module/client.py`` 的 ``_emit_error`` 是 ``on_finished(1 if text else 0)``）。
故 ``_on_node_finished`` **先查 ``_stop_requested``，再看退出码**——否则用户中途一按
「停止」就会把没跑完的节点写回 ``[🤖]`` 并继续跑下一个（虚假进度）。

会话过长自愈
------------
节点失败时执行器把错误文本交给 ``session_reset`` 回调（宿主判定——例如
``core/ai_module/constants.is_prompt_too_long``）：回调返回 True 表示已把该流水线
的会话重置（节点结论仍在盘上），执行器**以新会话重跑同一节点**（index 不推进）。
**同一节点只自动重置一次**（``_session_reset_nodes``）——新会话再失败说明是节点
提示词本身过长，重跑无用，照常中断。


看门狗默认关闭
--------------
``node_timeout_ms=0``：误判超时会**杀掉正在正常工作的长任务**，比挂起更糟。
真实挂起源（取消不发 finished、关 Tab 吞 finish）已在 client.py / ``stop_pipeline``
两侧封堵。参数保留，需要时再开。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from PyQt6.QtCore import QObject, QTimer

from core.md_plugins.flowchart_ai import FlowChart, FlowNode, chart_label, node_skip_reason
from core.md_plugins.task_list import STATUS_AI_DONE, STATUS_IN_PROGRESS

# ———— 执行阶段 ————
IDLE = "idle"        # 未启动
RUNNING = "running"  # 在节点边界（准备 launch 下一个）
WAITING = "waiting"  # 已 launch，等该节点的 on_finished
HALTED = "halted"    # 已中断（失败 / 停止 / 守卫命中）
DONE = "done"        # 全部节点跑完


@dataclass
class NodePlan:
    """一个待执行的节点（``order`` 是 1-based 序号，供「第 k/N 个节点」文案）。"""

    node: FlowNode
    order: int

    @property
    def id(self) -> str:
        return self.node.id


def build_node_plan(chart: FlowChart) -> tuple[list[NodePlan], list[str]]:
    """按 ``chart.ordered()``（拓扑序）算出待跑节点 + 每条跳过原因（不静默丢弃）。

    跳过判定与渲染侧共用 ``core.md_plugins.flowchart_ai.node_skip_reason``（单一真源）：
    - 无定义行（只在边里出现过）—— 能跑但**永远写不回状态**，进度会静默丢失；
    - ``ai_done`` / ``done`` —— 已按规则不提交；
    - ``is_local`` —— 本地执行节点（用户明确「暂时不考虑」自动编排）。
    """
    plans: list[NodePlan] = []
    skips: list[str] = []
    for node in chart.ordered():
        reason = node_skip_reason(node)
        if reason:
            skips.append(f"跳过节点「{node.id}」：{reason}")
            continue
        plans.append(NodePlan(node=node, order=len(plans) + 1))
    return plans, skips


class PipelineRunner(QObject):
    """一条流水线的串行执行器（**一个实例只跑一次**，跑完即弃）。

    实例必须挂在调用方（面板）上，否则跑一半可能被 GC；``finished`` 回调里应置回 None。

    Args:
        chart: 要执行的流水线（``core.md_plugins.flowchart_ai.FlowChart``）
        compose: ``(plan) -> user_prompt``，组该节点的提示词（调用方调
            ``core.md_plugins.flowchart_ai.render_pipeline_for_node``，带 goal/前序结论）
        launch: ``(plan, prompt, on_finished) -> None``，真正起一次 AI run；
            ``on_finished`` 会在主线程被调一次（退出码 + 错误文本，空串 = 无错误）
        write_back: ``(node_id, status) -> bool``，写回状态；**返回 False = 文本没变**
            （调用块不存在，即调用处的 ```flow_status``` 清单被删/改名），
            执行器据此中断而非假装成功
        read_fingerprint: ``() -> str``，当前该流水线围栏正文的指纹（陈旧计划守卫）
        check_prompt: ``(prompt) -> (ok, message)``，启动前预检（长度等），
            返回 False 则**不烧一次 run** 直接中断
        log: ``(text) -> None``
        progress: ``(done, total, node_id) -> None``
        finished: ``(reason, ok) -> None``，**恰好调用一次**
        session_reset: ``(node_id, error_text) -> bool``，节点失败时的会话自愈回调：
            返回 True = 宿主已重置该流水线的会话（如 400 会话过长，节点结论保留），
            执行器以新会话**重跑同一节点**；同一节点只自愈一次。None = 不自愈。
        node_timeout_ms: 单节点看门狗超时（0 = 关闭，默认）
    """

    def __init__(
        self,
        chart: FlowChart,
        *,
        compose: Callable[[NodePlan], str],
        launch: Callable[[NodePlan, str, Callable[[int, str], None]], None],
        write_back: Callable[[str, str], bool],
        read_fingerprint: Callable[[], str],
        check_prompt: Optional[Callable[[str], tuple[bool, str]]] = None,
        log: Optional[Callable[[str], None]] = None,
        progress: Optional[Callable[[int, int, str], None]] = None,
        finished: Optional[Callable[[str, bool], None]] = None,
        session_reset: Optional[Callable[[str, str], bool]] = None,
        node_timeout_ms: int = 0,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self.chart = chart
        self._compose = compose
        self._launch = launch
        self._write_back = write_back
        self._read_fingerprint = read_fingerprint
        self._check_prompt = check_prompt
        self._log_cb = log
        self._progress_cb = progress
        self._finished_cb = finished
        self._session_reset_cb = session_reset
        self._node_timeout_ms = max(0, int(node_timeout_ms or 0))

        self.plans: list[NodePlan] = []
        self.skips: list[str] = []
        self.phase = IDLE
        self.index = 0            # 已完成的节点数
        self._awaiting = False    # 已 launch、等 on_finished
        self._stop_requested = False
        self._current_id = ""     # 在飞节点的 id（日志/停止提示用）
        self._start_fingerprint = ""
        self._watchdog: Optional[QTimer] = None
        # 每次 launch 自增的代号：回调按代号认领，**上一个节点的迟到回调不会被
        # 当成当前节点的完成**（只按 phase/_awaiting 判断挡不住——下一个节点已经
        # 在飞时 phase 又是 WAITING，迟到的 code 0 会被误认成它的成功）
        self._generation = 0
        # 已按「会话过长」自愈重跑过的节点 id（同节点只自愈一次，防死循环——
        # 新会话再失败说明节点提示词本身过长，重跑无用）
        self._session_reset_nodes: set[str] = set()

    # ------------------------------------------------------------------
    # 对外
    # ------------------------------------------------------------------
    @property
    def is_active(self) -> bool:
        """是否正在跑（用于「AI 在跑时不启动新流程」等前置校验）。"""
        return self.phase in (RUNNING, WAITING)

    @property
    def is_between_nodes(self) -> bool:
        """是否处在**节点间隙**（phase=RUNNING）：上一个节点的 run 已收尾、下一个
        节点的 ``singleShot`` 已排队但还没触发。

        这个窗口里 ``is_claude_running(<ws>)`` 是 **False**——上一个节点的 client
        已由 ``MainWindow._handle_ai_finished`` 的 ``remove_client`` 摘掉，下一个
        还没注册（见 :280 把 phase 置回 RUNNING 后 ``QTimer.singleShot``）。但这条
        流水线**确实还在跑**。任何「项目此刻有没有 run 在飞」的判定都必须把这一档
        算作在跑，否则并发起跑的那条 run 会误判自己拿到了主线会话 → resume 同一条
        ``session_id`` → CLI 会话锁冲突 + 两条流水线共用/互相覆盖同一份会话历史
        （表现为「第二条的输出其实是第一条的」）。
        """
        return self.phase == RUNNING

    @property
    def label(self) -> str:
        return chart_label(self.chart)

    def start(self) -> None:
        """开始执行（幂等：已在跑/已结束时忽略）。"""
        if self.phase != IDLE:
            return
        self.plans, self.skips = build_node_plan(self.chart)
        total = len(self.plans)
        self._start_fingerprint = self._read_fingerprint()
        self._log(f"🔀 开始执行流水线「{self.label}」：共 {total} 个节点")
        for line in self.skips:
            self._log("⏭ " + line)
        if not self.plans:
            self._finish("没有待执行的节点", False)
            return
        self.phase = RUNNING
        # **绝不内联启动**：ClaudeAIClient.run() 会 thread.join(timeout=10) 等上一轮
        # 线程收尾，内联启动等于在 UI 线程上等 → 节点边界卡 UI 最多 10 秒。
        QTimer.singleShot(0, self._launch_current)

    def notify_stop(self, reason: str = "用户已停止") -> None:
        """请求停止（幂等）。**只要还在飞就立刻收尾**，绝不留在 RUNNING 干等。

        RUNNING 不是「没有人在跑」——它是**节点之间的空隙**：``start()`` 之后、
        ``_launch_current`` 被 ``QTimer.singleShot`` 触发之前，以及 ``_on_node_finished``
        把 phase 置回 RUNNING 之后、下一个节点启动之前（``:280``）。这两处都排着一个
        ``singleShot``。若此时只置 ``_stop_requested`` 就返回，被排队的 ``_launch_current``
        第一行（``:199``）会因该标志直接 return → **phase 永远停在 RUNNING、finished
        永不发、is_active 永远为 True** → 之后每次「▶ 执行流程」都答「已有流水线在执行中」，
        只能重开项目 Tab 才能恢复。故 RUNNING 必须与 WAITING 同等对待。
        """
        if self.phase in (HALTED, DONE):
            return
        self._stop_requested = True
        if self.phase in (WAITING, RUNNING):
            # WAITING：在飞节点可能收不到 finished（_ws_alive 丢信号 / 强断不回调），
            #   不能在这里干等——迟到的 on_finished 会被 _awaiting=False 忽略。
            # RUNNING：见 docstring，只置标志会把自己锁死在 RUNNING。
            self._halt(reason)
        elif self.phase == IDLE:
            self._finish(reason, False)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------
    def _log(self, text: str) -> None:
        if self._log_cb is not None:
            self._log_cb(text)

    def _launch_current(self) -> None:
        """启动当前节点（守卫顺序勿改：先停止，再指纹，再预检）。

        不再有「编辑步骤已切换」守卫：写回已是**文档级**的（ScheduleEditor
        ``_write_document_transform``——变化落在哪个步骤就写哪个步骤的盘上
        文本，当前编辑区不受扰动），用户切走步骤不再中止流水线。
        """
        if self.phase != RUNNING or self._stop_requested:
            return
        if self.index >= len(self.plans):
            return
        if self._read_fingerprint() != self._start_fingerprint:
            self._halt("流水线内容已变更，计划已过期，执行中止（可重新点「▶ 执行流程」）")
            return
        plan = self.plans[self.index]
        # 先写「正在进行」再组提示词：块上立刻可见进度，且 AI 收到的「完整流程」
        # 里当前节点就是进行中。写回失败**不中止**——它在这里几乎只表示「本来就是
        # 进行中」（重跑/用户已手动置过），不是节点缺失（指纹守卫刚证明结构完好）。
        if not self._write_back(plan.id, STATUS_IN_PROGRESS):
            self._log(f"ℹ 节点「{plan.id}」状态已是「正在进行」，无需改写")
        prompt = self._compose(plan)
        if self._check_prompt is not None:
            ok, message = self._check_prompt(prompt)
            if not ok:
                self._halt(f"节点「{plan.id}」预检未通过：{message}")
                return
        if self._stop_requested:  # compose/预检期间用户按了停止
            self._halt("用户已停止")
            return
        total = len(self.plans)
        self._current_id = plan.id
        self._log(f"▶ 节点 {plan.order}/{total}「{plan.id}」开始")
        if self._progress_cb is not None:
            self._progress_cb(self.index, total, plan.id)
        self._awaiting = True
        self.phase = WAITING
        self._arm_watchdog()
        self._generation += 1
        gen = self._generation
        self._launch(
            plan, prompt,
            lambda code, err, _g=gen: self._on_node_finished(code, err, _g),
        )

    def _arm_watchdog(self) -> None:
        if self._node_timeout_ms <= 0:
            return
        self._watchdog = QTimer(self)
        self._watchdog.setSingleShot(True)
        self._watchdog.timeout.connect(
            lambda: self._halt(f"节点「{self._current_id}」超时（{self._node_timeout_ms}ms）")
        )
        self._watchdog.start(self._node_timeout_ms)

    def _disarm_watchdog(self) -> None:
        if self._watchdog is not None:
            self._watchdog.stop()
            self._watchdog.deleteLater()
            self._watchdog = None

    def _on_node_finished(self, code: int, error_text: str = "", generation: int = 0) -> None:
        """节点结束（AI run 的 on_finished：退出码 + 错误文本）。

        迟到/重复的回调直接忽略。错误文本用于两处：① 交给 ``session_reset``
        自愈回调（400 会话过长 → 重置会话重跑本节点）；② 不自愈时拼进中断
        原因——用户在 ⛔ 行与预览块上直接看到真实报错，不再只有「退出码 1」。
        """
        if self.phase != WAITING or not self._awaiting or generation != self._generation:
            return
        self._awaiting = False
        self._disarm_watchdog()
        node_id = self._current_id
        # 顺序勿改：**先查自己的停止标志**（用户停止以 code 0 到达，见模块文档）
        if self._stop_requested:
            self._halt("用户已停止")
            return
        if code != 0:
            # 会话过长自愈：宿主判定错误文本并重置会话（结论保留）→ 同一节点
            # 以新会话重跑（index 未推进）。同节点只自愈一次；停止请求抑制自愈。
            if (
                self._session_reset_cb is not None
                and node_id not in self._session_reset_nodes
                and self._session_reset_cb(node_id, error_text)
            ):
                self._session_reset_nodes.add(node_id)
                self._log(f"♻️ 已自动重置流水线会话，以新会话重跑节点「{node_id}」")
                self.phase = RUNNING
                QTimer.singleShot(0, self._launch_current)
                return
            # 不写回：节点保留原状态，用户能一眼看出断在哪
            excerpt = (error_text or "").strip().replace("\n", " ")[:160]
            detail = f"：{excerpt}" if excerpt else ""
            self._halt(f"节点「{node_id}」失败（退出码 {code}）{detail}")
            return
        # 写回是文档级的：清单块在哪个步骤，状态就写进哪份文本——用户中途切了
        # 步骤也不受影响（编辑区/预览不动，另一步骤的盘上文本已更新）
        if not self._write_back(node_id, STATUS_AI_DONE):
            self._halt(f"节点「{node_id}」状态写回失败（节点可能已被删除或改名）")
            return
        self._log(f"✅ 节点「{node_id}」完成")
        self.index += 1
        self._current_id = ""
        if self.index >= len(self.plans):
            self._finish(f"流水线「{self.label}」全部节点已完成", True)
            return
        self.phase = RUNNING
        QTimer.singleShot(0, self._launch_current)

    def _halt(self, reason: str) -> None:
        if self.phase in (HALTED, DONE):
            return
        self._awaiting = False
        self._disarm_watchdog()
        self._log("⛔ " + reason)
        self._finish(reason, False)

    def _finish(self, reason: str, ok: bool) -> None:
        if self.phase in (HALTED, DONE):
            return
        self.phase = DONE if ok else HALTED
        if self._finished_cb is not None:
            self._finished_cb(reason, ok)
