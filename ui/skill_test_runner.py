"""技能测试串行执行器 — 每用例「执行 → AI 评审」两步、扁平化共 2N 步的阶段机。

单一职责：只做「按序驱动 + 守卫 + 报告落盘」。**不碰 AI / 控件**——真正的
启动由调用方以 ``launch`` 回调注入（离屏可整机验证，零真实 AI 调用，验证脚本：
``scripts/scripts_verify_skill_test_runner.py``）。

逐条复刻 ``ui/pipeline_runner.py`` 的纪律
----------------------------------------
- **绝不内联启动**：``start()`` 与每步推进都经 ``QTimer.singleShot(0, ...)``
  （``run_ai`` 会 join 上一线程最多 10s，内联等于在 UI 线程上等）。
- **退出码不可信**：``on_done(code, ...)`` 的 code==0 兼表「跑完」与「用户取消」，
  故先查 ``_stop_requested`` 再看退出码。
- **generation 令牌**：每次 launch 自增，迟到/重复的回调按代号直接忽略。
- **RUNNING 间隙停止**：``notify_stop()`` 对 WAITING/RUNNING 一视同仁立即收尾——
  只置标志会把自己锁死在 RUNNING、finished 永不发（PipelineRunner 事故的专项回归）。

与 PipelineRunner 有意不同
--------------------------
单用例失败（exec 失败 / 空输出 / 评审失败）**不断整批**：记 error/inconclusive、
跳过该用例的评审步、继续下一条——测试要的是全景报告，不是首错即停。

报告增量落盘（``core/skill_testing``）：每条用例出结果就重写 report.json，
崩了也有半份；用例起跑先置 ``running`` 供中断时辨认，收尾统一回落 pending。
"""

from pathlib import Path
from typing import Callable, Optional

from PyQt6.QtCore import QObject, QTimer

from core.ai_module.constants import MAX_INPUT_TOKENS, estimate_tokens
from core import skill_testing as st

# ———— 执行阶段 ————
IDLE = "idle"        # 未启动
RUNNING = "running"  # 步骤间隙（准备 launch 下一步）
WAITING = "waiting"  # 已 launch、等该步 on_done
DONE = "done"        # 整批结束（完成 / 停止 / 空用例）


def _excerpt(text, limit=160):
    return ' '.join((text or '').split())[:limit]


class _Step:
    """扁平队列的一步：kind ∈ {'exec', 'judge'}。"""

    __slots__ = ('kind', 'case')

    def __init__(self, kind, case):
        self.kind = kind
        self.case = case


class SkillTestRunner(QObject):
    """一次测试执行的串行状态机（**一个实例只跑一次**，跑完即弃）。

    实例必须挂在调用方（面板）上防 GC；``finished`` 回调里应释放引用。

    Args:
        name: 技能名（报告落盘用）。
        cases: 归一后的用例列表（``core.skill_testing.normalize_cases`` 产物）。
        run_dir: 本轮报告目录（宿主先 ``st.new_run_dir`` 建好）。
        compose_exec: ``(case) -> user_prompt``，执行步提示词。
        compose_judge: ``(case, exec_output) -> user_prompt``，评审步提示词。
        launch: ``(kind, case, prompt, on_done) -> run_id``，真正起一次 AI run；
            ``on_done(code, error_text, output)`` 在主线程被调一次（output = 该 run
            的全部文本输出，空串 = 无输出）。返回 run_id 供宿主停止本 run。
        on_case_result: ``(report, case_id) -> None``，某用例出终态后回调
            （宿主就地更新表格行 / 健康徽章）。
        log: ``(text) -> None``。
        progress: ``(done_cases, total_cases, case_id) -> None``，每条用例终态后回调。
        finished: ``(summary, stopped) -> None``，**恰好调用一次**。
    """

    def __init__(
        self,
        name: str,
        cases: list,
        run_dir: Path,
        *,
        compose_exec: Callable[[dict], str],
        compose_judge: Callable[[dict, str], str],
        launch: Callable[[str, dict, str, Callable], str],
        on_case_result: Optional[Callable[[dict, str], None]] = None,
        log: Optional[Callable[[str], None]] = None,
        progress: Optional[Callable[[int, int, str], None]] = None,
        finished: Optional[Callable[[str, bool], None]] = None,
        parent: Optional[QObject] = None,
    ):
        super().__init__(parent)
        self.name = name
        self.cases = list(cases or [])
        self.run_dir = Path(run_dir)
        self.report: Optional[dict] = None
        self._compose_exec = compose_exec
        self._compose_judge = compose_judge
        self._launch = launch
        self._on_case_cb = on_case_result
        self._log_cb = log
        self._progress_cb = progress
        self._finished_cb = finished

        self._steps = [step for case in self.cases for step in (_Step('exec', case), _Step('judge', case))]
        self.phase = IDLE
        self.index = 0            # 已完成的步骤数
        self._awaiting = False
        self._stop_requested = False
        self._exec_output = ''    # 当前用例的执行输出（喂给评审提示词）
        self._cases_done = 0
        self._generation = 0
        self._current_run_id = ''

    # ------------------------------------------------------------------
    # 对外
    # ------------------------------------------------------------------
    @property
    def is_active(self) -> bool:
        """是否正在跑（busy 门 / 停止按钮可见性）。"""
        return self.phase in (RUNNING, WAITING)

    @property
    def current_run_id(self) -> str:
        """在飞 AI run 的 id（宿主据此 ``stop_claude``；空串 = 无在飞）。"""
        return self._current_run_id

    def start(self) -> None:
        """开始执行（幂等：非 IDLE 忽略）。"""
        if self.phase != IDLE:
            return
        if not self.cases:
            self.phase = DONE
            self._log('没有可执行的测试用例')
            if self._finished_cb is not None:
                self._finished_cb('没有可执行的测试用例', False)
            return
        self.report = st.new_report(self.name, self.cases)
        self._save()
        self._log(f'🧪 开始测试「{self.name}」：{len(self.cases)} 条用例 / {len(self._steps)} 步')
        self.phase = RUNNING
        # 绝不内联启动（见模块文档）
        QTimer.singleShot(0, self._launch_current)

    def notify_stop(self, reason: str = '用户已停止') -> None:
        """请求停止（幂等）。WAITING/RUNNING 一视同仁**立即收尾**，绝不干等。"""
        if self.phase == DONE:
            return
        self._stop_requested = True
        if self.phase == IDLE:
            self.phase = DONE
            if self._finished_cb is not None:
                self._finished_cb(reason, True)
            return
        self._finish(reason, True)

    # ------------------------------------------------------------------
    # 内部
    # ------------------------------------------------------------------
    def _log(self, text: str) -> None:
        if self._log_cb is not None:
            self._log_cb(text)

    def _save(self) -> None:
        """报告落盘（best-effort：失败记日志，绝不打断批）。"""
        if self.report is None:
            return
        try:
            st.save_report(self.run_dir, self.report)
        except OSError as exc:
            self._log(f'⚠ 测试报告写入失败：{exc}')

    def _write_text(self, case_id: str, filename: str, text: str) -> None:
        """exec.txt / judge.txt 落盘（best-effort）。"""
        try:
            (st.case_dir(self.run_dir, case_id) / filename).write_text(text or '', encoding='utf-8')
        except OSError:
            pass

    def _record(self, case: dict, verdict: str, reason: str, evidence: str = '') -> None:
        """记一条用例终态：更新报告 + 落盘 + 回调宿主。"""
        st.set_case_result(self.report, case['id'], verdict=verdict,
                           reason=reason[:2000], judge_evidence=evidence[:2000])
        self._cases_done += 1
        self._save()
        self._log(f"{st.VERDICT_BADGES.get(verdict, '·')} 用例「{case['id']}」{verdict}"
                  + (f"：{_excerpt(reason)}" if reason else ''))
        if self._progress_cb is not None:
            self._progress_cb(self._cases_done, len(self.cases), case['id'])
        if self._on_case_cb is not None:
            self._on_case_cb(self.report, case['id'])

    def _summary_text(self) -> str:
        counts = st.summary_counts(self.report)
        return (f"共 {counts['total']} 条：✅ {counts['pass']} · ❌ {counts['fail']} · "
                f"⚠️ {counts['error']} · ❓ {counts['inconclusive']} · 待跑 {counts['pending']}")

    def _advance(self) -> None:
        """推进到下一步（队列尾 → 收尾）。"""
        if self.index >= len(self._steps):
            self._finish(f'测试「{self.name}」结束：{self._summary_text()}', False)
            return
        self.phase = RUNNING
        QTimer.singleShot(0, self._launch_current)

    def _launch_current(self) -> None:
        """启动当前步骤（守卫顺序勿改：停止 → 边界 → 组提示词 → 预检 → 再查停止）。"""
        if self.phase != RUNNING or self._stop_requested:
            return
        if self.index >= len(self._steps):
            return
        step = self._steps[self.index]
        case = step.case
        if step.kind == 'exec':
            self._exec_output = ''
            st.set_case_result(self.report, case['id'], verdict='running')
            self._save()
            prompt = self._compose_exec(case)
        else:
            prompt = self._compose_judge(case, self._exec_output)
        # 预检：超 token 预算的提示词**不烧 run**，标记后继续整批
        if estimate_tokens(prompt) > MAX_INPUT_TOKENS:
            if step.kind == 'exec':
                self._record(case, 'error', '执行提示词超过 token 预算，已跳过（含评审）')
                self.index += 2
            else:
                self._record(case, 'inconclusive', '评审提示词超过 token 预算，已跳过')
                self.index += 1
            self._advance()
            return
        if self._stop_requested:  # compose 期间用户按了停止
            self._finish('用户已停止', True)
            return
        label = '执行' if step.kind == 'exec' else '评审'
        self._log(f"▶ 用例「{case['id']}」{label}开始")
        self._awaiting = True
        self.phase = WAITING
        self._generation += 1
        gen = self._generation
        run_id = self._launch(
            step.kind, case, prompt,
            lambda code, err, out, _g=gen: self._on_step_finished(code, err, out, _g),
        ) or ''
        # launch 内联回调（测试/同步宿主）可能已推进甚至收尾：只在仍在等这步时登记
        self._current_run_id = run_id if self._awaiting else ''

    def _on_step_finished(self, code: int, error_text: str = '', output: str = '',
                          generation: int = 0) -> None:
        """一步结束（AI run 的 on_done：退出码 + 错误文本 + 全部输出文本）。

        迟到/重复的回调直接忽略。单用例失败**不断整批**（见模块文档）。
        """
        if self.phase != WAITING or not self._awaiting or generation != self._generation:
            return
        self._awaiting = False
        step = self._steps[self.index]
        case = step.case
        # 顺序勿改：先查停止标志（用户停止以 code 0 到达，见模块文档）
        if self._stop_requested:
            self._finish('用户已停止', True)
            return
        if step.kind == 'exec':
            self._write_text(case['id'], 'exec.txt', output or error_text or '')
            if code != 0:
                self._record(case, 'error', f'执行运行失败（退出码 {code}）：{_excerpt(error_text)}')
                self.index += 2  # 跳过该用例的评审步
            elif not (output or '').strip():
                self._record(case, 'error', '执行未产生任何输出，已跳过评审')
                self.index += 2
            else:
                self._exec_output = output
                self.index += 1
        else:
            self._write_text(case['id'], 'judge.txt', output or error_text or '')
            if code != 0:
                verdict, reason, evidence = 'inconclusive', f'评审运行失败（退出码 {code}）：{_excerpt(error_text)}', ''
            else:
                parsed = st.parse_judge(output)
                verdict, reason, evidence = parsed['verdict'], parsed['reason'], parsed['evidence']
            self._record(case, verdict, reason, evidence)
            self.index += 1
        self._advance()

    def _finish(self, reason: str, stopped: bool) -> None:
        """收尾（恰好一次）：回落的 running 用例、置终态标志、落盘、回调。"""
        if self.phase == DONE:
            return
        for entry in (self.report or {}).get('cases') or []:
            if entry.get('verdict') == 'running':
                entry['verdict'] = ''  # 收尾卫生：中断后重开报告不显示假的 ▶
        if self.report is not None:
            self.report['stopped'] = bool(stopped)
            self.report['finished'] = True
            self._save()
        self.phase = DONE
        self._current_run_id = ''
        self._log(('⏹ ' if stopped else '✅ ') + reason)
        if self._finished_cb is not None:
            self._finished_cb(reason, stopped)
