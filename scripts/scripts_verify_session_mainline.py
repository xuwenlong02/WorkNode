# -*- coding: utf-8 -*-
"""验证：同项目并发 run 的**会话归属**（session 走主线）。

背景（用户报的 bug 的下一层）：同项目允许并发 run 后，两条 run 都会读同一个
``project.session_id`` 并各自 resume 同一条会话 —— CLI 的会话锁按 session_id
独占，第二条撞「Session ID ... is already in use」→ 被 ``_handle_run_error``
自愈降级成**空白会话**，而那个空白会话的新 id 又被 init 回写覆盖
``project.session_id`` → 项目就此「忘记」用户真正的那条对话。

选定语义（用户原话「那还是用串行 session 吧」）：**保留并发，session 走主线**——
- 主线 run（起跑时本项目没有别的 run 在飞）照旧 resume / fork / 写回指针；
- 并发分支 run 开全新会话（不 resume、不 fork）、**不回写** ``project.session_id``，
  改由实时提炼的最近结论 + 并发说明补上下文（``core.ai_module.session_context.build_branch_context``）。

本脚本**不建任何 Qt 控件**（`_dispatch_ai_run` 是纯 Qt-free 的编排方法，用普通对象
当 self 直接调真实方法），故不会有 WebEngine 崩溃风险。
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# GBK 控制台编码不了 🧵/🔀/📄 等输出里的符号（仓库既有约定）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


# ══════════════════════════════════════════════════════════════════
# 1. core.ai_module.session_context.build_branch_context（纯逻辑，零 Qt）
# ══════════════════════════════════════════════════════════════════
import core.ai_module.session_context as sc

note = sc.build_branch_context("", "")
check("无会话 id → 只返回并发说明", note == sc.BRANCH_CONTEXT_NOTE, repr(note[:80]))
check("并发说明写明没有主线历史",
      "没有**主线会话的对话历史" in note or "没有**主线会话的对话历史" in note, note[:200])
check("并发说明写明工作目录共享（防互相覆盖）",
      "共享" in note and "互相覆盖" in note)
check("并发说明写明不要代做另一条 run 的活", "不要代做" in note)

# 有会话 id 但提炼不到结论 → 仍只返回说明（不抛、不空手）
check("提炼不到结论 → 仍返回说明",
      sc.build_branch_context("s-x", "E:/nonexistent-project-xyz") == sc.BRANCH_CONTEXT_NOTE)

# 提炼到结论 → 结论在前、说明在后
_orig = sc.extract_session_conclusions
sc.extract_session_conclusions = lambda sid, path, max_chars=4000: "# 旧会话结论\n- 修好了 A"
try:
    both = sc.build_branch_context("s-x", "E:/p")
    check("有结论时：结论在前、并发说明在后",
          both.startswith("# 旧会话结论") and both.rstrip().endswith(sc.BRANCH_CONTEXT_NOTE.rstrip()))
    # 提炼抛异常 → 降级为只返回说明，绝不把异常抛给 run
    sc.extract_session_conclusions = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    check("提炼抛异常 → 降级返回说明（不抛给 run）",
          sc.build_branch_context("s-x", "E:/p") == sc.BRANCH_CONTEXT_NOTE)
finally:
    sc.extract_session_conclusions = _orig


# ══════════════════════════════════════════════════════════════════
# 2. _dispatch_ai_run 的会话决策（调**真实方法**，self 用普通对象）
# ══════════════════════════════════════════════════════════════════
from ui.start_work import StartWorkPanel


class _FakeSignal:
    def __init__(self):
        self.lines = []

    def emit(self, text: str) -> None:
        self.lines.append(text)


class _FakeMainWindow:
    """只接住 run_ai 的实参（真正的发送由 client 层负责，不在这里）。"""

    def __init__(self):
        self.kwargs = None

    def run_ai(self, **kwargs):
        self.kwargs = kwargs


class _Panel:
    """`_dispatch_ai_run` 的 self：真方法 + 桩依赖（零 Qt/零 WebEngine）。

    **绑真方法而非镜像假件**：会话决策（resume/fork/写回）正是要验的东西，
    另写一份假决策等于把 bug 抄一遍（对齐 CLAUDE.md #18 的 FakeCtx 约定）。
    """

    def __init__(self, *, running: bool, session_id: str = "S-MAIN"):
        self._running = running
        self._project = SimpleNamespace(session_id=session_id, local_path="", name="p")
        self._workspace = SimpleNamespace(key="ws")
        self._main_window = _FakeMainWindow()
        self.ai_output_signal = _FakeSignal()
        self._ai_cfg = None
        self._curated = None
        self._last_snapshot = None
        self._ai_session_started = True
        self._force_new_session = False
        self._fork_source_session_id = None
        self._ai_run_seq = 0
        self.persisted: list[str] = []
        self.consumed_answers: list[str] = []
        self.usage: list = []
        # —— 桩依赖（本脚本不验这些）——
        self.ai_assistant = SimpleNamespace(add_run=lambda *a, **k: None,
                                            remove_run=lambda *a: None)
        self._build_extra_args = lambda extra: {}
        self._effective_add_dirs = lambda cfg=None: []
        self._active_curated = lambda: None
        self._skills_for_run = lambda cfg=None, curated=None: []
        # 悬浮窗运行选项（模型/预设/思考/工具临时选择）新增的分发依赖：
        # 工具清单给空、_temp_tools 给 None（未用悬浮窗临时选工具）
        self._tools_for_run = lambda cfg=None: []
        self._temp_tools = None
        # 记 (prompt, session_filter) 二元组——消费过滤与注入同源是本次要验的契约
        self._consume_pending_answers = (
            lambda prompt, session_filter=None:
                self.consumed_answers.append((prompt, session_filter))
        )
        self._record_usage = lambda usage, title="": self.usage.append(usage)
        self._persist_session_id = self.persisted.append
        self._next_ai_token = lambda: "sw0001"

    # 真实方法（绑定到本对象）
    _holds_session = StartWorkPanel._holds_session
    _branch_inherited_context = StartWorkPanel._branch_inherited_context
    _dispatch_ai_run = StartWorkPanel._dispatch_ai_run

    def _any_run_alive(self) -> bool:
        """真实 `_holds_session` 唯一的依赖：本项目此刻有没有 run 在飞。"""
        return self._running

    # 便捷：与真实调用方同构——先定会话归属，再连同 inherited_context 一起传下去
    def dispatch(self, **kw):
        kw.setdefault("holds_session", self._holds_session())
        self._dispatch_ai_run("PROMPT", "SYS", "scope", {}, manage_running=False, **kw)
        return self._main_window.kwargs

    def out(self) -> str:
        return "".join(self.ai_output_signal.lines)


# ---- 2.1 主线 run：照旧 resume + 写回指针（不回归）----
p = _Panel(running=False)
check("主线判定：无别的 run 在飞 → 持有会话", p._holds_session() is True)
kw = p.dispatch()
check("主线 run: session_id = 项目会话", kw["session_id"] == "S-MAIN", kw["session_id"])
check("主线 run: resume=True", kw["resume"] is True)
check("主线 run: fork_session=False", kw["fork_session"] is False)
kw["on_session_id"]("S-NEW")
check("主线 run: 新会话 id 写回项目并持久化",
      p._project.session_id == "S-NEW" and p.persisted == ["S-NEW"],
      f"{p._project.session_id} / {p.persisted}")

# 主线 run 未指定时也拿到 branch 之外的原逻辑（_branch_inherited_context 不被调用）
check("主线 run 不注入并发说明", "并发分支运行说明" not in kw["system_prompt"])

# ---- 2.2 分支 run：不 resume、不 fork、**不写回指针**（本 bug 的核心）----
p2 = _Panel(running=True)
check("分支判定：已有 run 在飞 → 不持有会话", p2._holds_session() is False)
kw2 = p2.dispatch()
check("分支 run: 不指定 session_id", kw2["session_id"] is None, kw2["session_id"])
check("分支 run: resume=False（否则撞会话锁 → 降级空白会话）", kw2["resume"] is False)
check("分支 run: fork_session=False（fork 也是 resume，同样撞锁）",
      kw2["fork_session"] is False)
kw2["on_session_id"]("S-BRANCH")
check("分支 run: **不回写** project.session_id（否则项目忘记主线会话）",
      p2._project.session_id == "S-MAIN", p2._project.session_id)
check("分支 run: 分支会话不落盘到 session_id.txt", p2.persisted == [], p2.persisted)
check("分支 run: 输出里留痕（一次性分支会话）", "分支会话" in p2.out(), p2.out()[:200])
check("分支 run: 起跑时提示「不续接主线历史」", "不续接主线历史" in p2.out())

# ---- 2.3 一次性标志归主线，分支不消费 ----
p3 = _Panel(running=True)
p3._force_new_session = True
p3._fork_source_session_id = "S-FORK"
kw3 = p3.dispatch()
check("分支 run: 不消费 _force_new_session（留给主线）", p3._force_new_session is True)
check("分支 run: 不消费 _fork_source_session_id", p3._fork_source_session_id == "S-FORK")
check("分支 run: 不 emit 分叉提示", "🔀" not in p3.out(), p3.out()[:200])

p4 = _Panel(running=False)
p4._force_new_session = True
p4._fork_source_session_id = "S-FORK"
kw4 = p4.dispatch()
check("主线 run: 分叉源生效（session_id/resume/fork_session）",
      kw4["session_id"] == "S-FORK" and kw4["resume"] is True
      and kw4["fork_session"] is True)
check("主线 run: fork 时 _force_new_session 被覆盖复位（fork 优先）",
      p4._force_new_session is False)
kw4["on_session_id"]("S-FORKED")   # SDK 分叉后回传的是**新** id
check("主线 run: 分叉出的新会话写回项目", p4._project.session_id == "S-FORKED")
check("主线 run: 分叉完成后清空分叉源（一次性）", p4._fork_source_session_id is None)

p5 = _Panel(running=False)
p5._force_new_session = True
kw5 = p5.dispatch()
# 摘要续接：不 resume（不重放旧会话全文），但 id 仍带着——与改动前逐字一致
check("主线 run: 摘要续接强制新会话（resume=False）", kw5["resume"] is False)
check("主线 run: 摘要续接不 fork", kw5["fork_session"] is False)
check("主线 run: 新会话不复用旧 ID", kw5["session_id"] is None)
check("主线 run: 启动失败前保留新会话意图", p5._force_new_session is True)
kw5["on_session_id"]("S-INHERITED")
check("主线 run: 新会话 init 成功后消费标志", p5._force_new_session is False)

# Failed startup preserves the summary; only an actual session init consumes it.
import tempfile
with tempfile.TemporaryDirectory() as directory:
    retry = _Panel(running=False)
    retry._project.local_path = directory
    retry._force_new_session = True
    sc.write_inherited_context(directory, "saved summary")
    attempt = retry.dispatch(inherited_context="saved summary")
    check("启动前保留继承结论", sc.read_inherited_context(directory) == "saved summary")
    again = retry.dispatch(inherited_context="saved summary")
    check("启动失败后重试仍申请新 ID", again["session_id"] is None and again["resume"] is False)
    again["on_session_id"]("SUCCESS")
    check("新会话初始化后才消费结论", sc.read_inherited_context(directory) == "")

# ---- 2.4 分支 run 的上下文：走 build_branch_context（不碰一次性继承文件）----
p6 = _Panel(running=True)
check("分支上下文含并发说明",
      "并发分支运行说明" in p6._branch_inherited_context())
p6._force_new_session = True
p6.dispatch()
check("分支 run 不消费 inherited_context.md（留给下一次主线 run）",
      "📄" not in p6.out(), p6.out()[:200])

# ---- 2.5 快照留痕与真实发送一致（所见即所发）----
p7 = _Panel(running=True)
kw7 = p7.dispatch()
snap7 = p7._last_snapshot
if snap7 is None:
    check("分支 run: 快照已生成（供「上下文镜」记录刚发送）", False, "last_snapshot 为 None")
else:
    check("分支 run: 快照的会话段 = 真实发送（不 resume / 无 id / 不 fork）",
          snap7.resume is False and not snap7.session_id
          and snap7.fork_session is False,
          f"{snap7.session_id!r}/{snap7.resume}/{snap7.fork_session}")

p8 = _Panel(running=False)
kw8 = p8.dispatch()
snap8 = p8._last_snapshot
if snap8 is None:
    check("主线 run: 快照已生成", False, "last_snapshot 为 None")
else:
    check("主线 run: 快照的会话段 = 真实发送（resume + 项目会话 id）",
          snap8.resume is True and snap8.session_id == "S-MAIN",
          f"{snap8.session_id!r}/{snap8.resume}")

# ---- 2.6 holds_session 省略时的兜底（防将来新调用方忘记传 → 静默撞锁）----
p9 = _Panel(running=True)
p9._dispatch_ai_run("P", "SYS", "scope", {}, manage_running=False)
kw9 = p9._main_window.kwargs
check("省略 holds_session：兜底现算 → 分支（不 resume、无 id）",
      kw9["resume"] is False and kw9["session_id"] is None,
      f"{kw9['session_id']!r}/{kw9['resume']}")
p10 = _Panel(running=False)
p10._dispatch_ai_run("P", "SYS", "scope", {}, manage_running=False)
kw10 = p10._main_window.kwargs
check("省略 holds_session：兜底现算 → 主线（resume 项目会话）",
      kw10["resume"] is True and kw10["session_id"] == "S-MAIN",
      f"{kw10['session_id']!r}/{kw10['resume']}")

# ---- 2.7 流水线独立会话模式（session_sink 优先于主线/分支判定，@FLOW 哈希文件夹）----
p11 = _Panel(running=True)   # 即便「已有 run 在飞」也不影响：流水线有自己的会话
sunk: list[str] = []
p11._dispatch_ai_run("P", "SYS", "scope", {}, manage_running=False,
                     session_resume_id="S-PIPE", session_sink=sunk.append)
kw11 = p11._main_window.kwargs
check("流水线模式: resume 自己文件夹的会话 id",
      kw11["session_id"] == "S-PIPE" and kw11["resume"] is True,
      f"{kw11['session_id']!r}/{kw11['resume']}")
check("流水线模式: 绝不 fork", kw11["fork_session"] is False)
check("流水线模式: 不走并发分支的 emit/语义（它是第三种模式）",
      "并发分支运行" not in p11.out())
kw11["on_session_id"]("S-PIPE-NEW")
check("流水线模式: init 回传 id 交给 sink（不写项目指针）",
      sunk == ["S-PIPE-NEW"] and p11._project.session_id == "S-MAIN",
      f"{sunk} / {p11._project.session_id}")
check("流水线模式: 不落盘项目 session_id.txt", p11.persisted == [])
snap11 = p11._last_snapshot
if snap11 is None:
    check("流水线模式: 快照已生成", False, "last_snapshot 为 None")
else:
    check("流水线模式: 快照会话段 = 真实发送（resume 自己的 id、不 fork）",
          snap11.resume is True and snap11.session_id == "S-PIPE"
          and snap11.fork_session is False,
          f"{snap11.session_id!r}/{snap11.resume}/{snap11.fork_session}")

# 空 resume id = 首节点新建会话（文件夹里还没有 id）
p12 = _Panel(running=False)
p12._force_new_session = True   # 主线一次性标志：流水线不消费（留给主线）
sunk2: list[str] = []
p12._dispatch_ai_run("P", "SYS", "scope", {}, manage_running=False,
                     session_resume_id="", session_sink=sunk2.append)
kw12 = p12._main_window.kwargs
check("流水线模式: 空 resume id → 新建会话（不 resume 项目主线）",
      kw12["resume"] is False and kw12["session_id"] is None,
      f"{kw12['session_id']!r}/{kw12['resume']}")
kw12["on_session_id"]("S-PIPE-1")
check("流水线模式: 新建会话的 id 同样只进 sink",
      sunk2 == ["S-PIPE-1"] and p12._project.session_id == "S-MAIN")
check("流水线模式: 不消费 _force_new_session（一次性标志归主线）",
      p12._force_new_session is True)

# ---- 2.8 「▶ 立即处理」卡片恢复（与流水线共用 sink 模式；用户报的会话串线）----
# 卡片记录提问时的会话 id（RunState.session_id，流水线 run 也有）→ 恢复**那个**
# 会话继续执行，绝不落到主线会话（旧行为：恢复跑进主线 → 流水线上下文丢失）
p13 = _Panel(running=True)   # 主线/别的 run 在飞也不影响：卡片会话是独立的
sunk13: list[str] = []
p13._dispatch_ai_run("PROMPT-ANSWERS", "SYS", "scope", {}, manage_running=False,
                     session_resume_id="S-CARD", session_sink=sunk13.append,
                     answers_session_filter="S-CARD")
kw13 = p13._main_window.kwargs
check("卡片恢复: resume 卡片记录的会话 id（不串进主线）",
      kw13["session_id"] == "S-CARD" and kw13["resume"] is True,
      f"{kw13['session_id']!r}/{kw13['resume']}")
check("卡片恢复: 绝不 fork", kw13["fork_session"] is False)
check("卡片恢复: 不写回主线指针（写回点全文件仅主线一处）",
      p13._project.session_id == "S-MAIN", p13._project.session_id)
check("卡片恢复: 不落盘项目 session_id.txt", p13.persisted == [])
kw13["on_session_id"]("S-CARD")   # id 未变：sink 早退语义由 _pending_card_session_started 保证
check("卡片恢复: init 回传 id 交给 sink", sunk13 == ["S-CARD"])
check("卡片恢复: 消费收到同源过滤参数（注入=消费）",
      p13.consumed_answers == [("PROMPT-ANSWERS", "S-CARD")],
      p13.consumed_answers)

# 降级换轨：resume 目标丢失 → SDK 降级新会话 → init 回传**新** id → sink 把
# 仍指旧 id 的卡片（含 pending 兄弟卡）改指新 id（_pending_card_session_started）
p13b = _Panel(running=False)
sunk13b: list[str] = []
p13b._dispatch_ai_run("P", "SYS", "scope", {}, manage_running=False,
                      session_resume_id="S-CARD-OLD", session_sink=sunk13b.append)
p13b._main_window.kwargs["on_session_id"]("S-CARD-NEW")
check("卡片恢复·降级: 新 id 同样只进 sink、不碰主线指针",
      sunk13b == ["S-CARD-NEW"] and p13b._project.session_id == "S-MAIN")

# ---- 2.8b 真 _consume_pending_answers：只消费本次 run 注入过的那批记录 ----
import tempfile

from core.ai_module import pending_questions as _pq


def _followup_record(qid: str, session_id: str, run_key: str = "ws::run-1"):
    """human_tasks 语义下「答完还要交给 AI」的卡片：question 带
    ``needs_ai_followup: True``，mark_answered 才会落 status="answered" +
    queue_requested=True（无 followup 的卡片作答即 completed、不进消费链）。"""
    return _pq.new_record(qid, "DemoProject", run_key, session_id=session_id,
                          questions=[{"question": "继续执行吗？", "needs_ai_followup": True}])


_tmp = tempfile.mkdtemp(prefix="wb_sm_pending_")
for qid, sid in (("q-card", "S-CARD"), ("q-other", "S-OTHER"), ("q-legacy", "")):
    _pq.add_pending(_tmp, _followup_record(qid, sid))
    _pq.mark_answered(_tmp, qid, {"responses": []})

_card_panel = SimpleNamespace(
    _project=SimpleNamespace(local_path=_tmp),
    ai_output_signal=_FakeSignal(),
    _main_window=None,
)
_consume = StartWorkPanel._consume_pending_answers.__get__(_card_panel)
_consume("前文\n" + _pq.ANSWERS_SECTION_HEADING + "\n后续", session_filter="S-CARD")
_left = {r["id"]: r["status"] for r in _pq.read_pending(_tmp)}
check("消费·过滤: 卡片会话 + 旧记录被消费",
      _left["q-card"] == "consumed" and _left["q-legacy"] == "consumed", _left)
check("消费·过滤: 别的会话的卡片留给自己的会话（不串线）",
      _left["q-other"] == "answered", _left)
check("消费·留痕行提到条数", "已把 2 项待确认答复提交给 AI" in _card_panel.ai_output_signal.lines[0],
      _card_panel.ai_output_signal.lines[:1])
# 过滤为 None（分支 run 不过滤）→ 全部带走（旧行为）
_pq.add_pending(_tmp, _followup_record("q-branch", "S-BR", "ws::run-2"))
_pq.mark_answered(_tmp, "q-branch", {"responses": []})
_pq.add_pending(_tmp, _followup_record("q-card2", "S-CARD", "ws::run-3"))
_pq.mark_answered(_tmp, "q-card2", {"responses": []})
_card_panel.ai_output_signal.lines.clear()
_consume("前文\n" + _pq.ANSWERS_SECTION_HEADING, session_filter=None)
_left2 = {r["id"]: r["status"] for r in _pq.read_pending(_tmp)}
check("消费·无过滤（分支 run）: 全部带走", _left2["q-other"] == "consumed"
      and _left2["q-branch"] == "consumed" and _left2["q-card2"] == "consumed", _left2)
# 段标题不在（流水线节点提示词）→ no-op：一条都不动（既有语义不回归）
_pq.add_pending(_tmp, _followup_record("q-node", "", "ws::run-4"))
_pq.mark_answered(_tmp, "q-node", {"responses": []})
_card_panel.ai_output_signal.lines.clear()
_consume("只有当前节点的提示词，没有答复段", session_filter="S-CARD")
check("消费·段标题不在 → no-op（流水线节点不吃掉答复）",
      next(r for r in _pq.read_pending(_tmp) if r["id"] == "q-node")["status"] == "answered")

# ---- 2.8c 真 _pending_card_session_started：降级换轨时兄弟卡片改指新会话 ----
_tmp2 = tempfile.mkdtemp(prefix="wb_sm_cards_")
for qid, sid, status in (("q1", "S-CARD-OLD", "pending"), ("q2", "S-CARD-OLD", "answered"),
                         ("q3", "S-OTHER", "answered"), ("q4", "", "answered")):
    _pq.add_pending(_tmp2, _followup_record(qid, sid))
    if status == "answered":
        _pq.mark_answered(_tmp2, qid, {"responses": []})
_repoint = StartWorkPanel._pending_card_session_started.__get__(SimpleNamespace(
    _project=SimpleNamespace(local_path=_tmp2),
    ai_output_signal=_FakeSignal(),
))
_repoint("S-CARD-OLD", "S-CARD-NEW")
_after = {r["id"]: r.get("session_id") for r in _pq.read_pending(_tmp2)}
check("改指: 旧会话的卡片（pending+answered）都改指新会话",
      _after["q1"] == "S-CARD-NEW" and _after["q2"] == "S-CARD-NEW", _after)
check("改指: 别的会话/旧记录不动",
      _after["q3"] == "S-OTHER" and _after["q4"] == "", _after)
_repoint("", "S-X")          # 旧 id 为空 → 早退
_repoint("S-CARD-NEW", "")   # 新 id 为空 → 早退
_repoint("S-X2", "S-X2")     # id 相同 → 早退
check("改指: 空串/相同 id 早退（不误伤）",
      next(r for r in _pq.read_pending(_tmp2) if r["id"] == "q3")["session_id"] == "S-OTHER")

# ---- 2.9 真 _run_ai_with_prompt：答复段只随用户主动触发注入（注入/消费同源）----
# 两次真机事故钉住的行为：
# ① 赋值块曾放在 `_build_ai_prompt` 调用之后 → 普通 run 必炸 UnboundLocalError
#   （修法已固化：过滤值改为**参数直传**，函数体内无局部赋值，结构性消除该事故面）。
# ② 普通 AI 提问曾把非阻塞卡片的答复段自动塞进提示词（「默认攒着」路径）——
#   用户报 bug 拍板「非阻塞卡片的问题只能由用户主动触发，不能擅自加到别的
#   AI 上下文中」：唯一注入通道 = handle_pending_answers 显式传
#   `answers_session_filter`，其余 run 一律 None = 不注入不消费。
# 绑真方法全链路走一遍：注入（组词）与消费（dispatch 末尾）必须同源。
class _PromptPanel(_Panel):
    """`_run_ai_with_prompt` 的 self：真方法 + 桩边界（重活之外的全部）。"""

    _run_ai_with_prompt = StartWorkPanel._run_ai_with_prompt
    _plain_run_label = staticmethod(StartWorkPanel._plain_run_label)
    _ai_step_scope = StartWorkPanel._ai_step_scope

    def __init__(self, *, running: bool, session_id: str = "S-MAIN"):
        super().__init__(running=running, session_id=session_id)
        self.built_filter = "<unset>"
        self.built_use_task = "<unset>"
        self.editor = SimpleNamespace(
            current_step=SimpleNamespace(title="示例步骤", level=1), editor_text="",
            save_if_modified=lambda: True)
        self.ai_assistant = SimpleNamespace(
            get_input=lambda: "", use_task=lambda: True,
            use_task_list=lambda: True, clear_input=lambda: None,
            add_run=lambda *a, **k: None, remove_run=lambda *a: None)
        self._parse_ai_command = lambda raw: (raw, {})
        self._build_system_prompt = lambda *a, **k: "SYS"
        self._pending_card_session_started = lambda *a, **k: None

        def _cap_build(*args, **kwargs):
            self.built_filter = kwargs.get("answers_session_filter", "<missing>")
            self.built_use_task = kwargs.get("use_task", "<missing>")
            return "PROMPT"

        self._build_ai_prompt = _cap_build


# 普通 run（主线、选中步骤）：**不注入答复段**（用户拍板：非阻塞卡片只能由
# 「▶ 立即处理」主动触发，普通 AI 提问不得擅自携带）
pp = _PromptPanel(running=False)
pp._run_ai_with_prompt("看能否降低依赖库的版本")
check("普通 run: 不再 UnboundLocalError（走到 dispatch 即通过）",
      pp._main_window.kwargs is not None)
check("普通 run: 注入过滤 = None（不注入，即使主线有会话）",
      pp.built_filter is None, pp.built_filter)
check("普通 run: 消费过滤同样 None（不消费，卡片留待用户主动触发）",
      pp.consumed_answers == [("PROMPT", None)], pp.consumed_answers)

# 代码开发页不要求先在工作树选择步骤。默认勾选「使用任务」时，没有步骤应
# 自动降级为项目级用户请求并照常 dispatch，而不是被前置提示拦截。
pn = _PromptPanel(running=False)
pn.editor.current_step = None
pn._run_ai_with_prompt("直接修改当前代码")
check("普通 run: 未选步骤仍会 dispatch",
      pn._main_window.kwargs is not None)
check("普通 run: 未选步骤按项目级用户请求构建",
      pn._main_window.kwargs is not None
      and pn.built_use_task is False)

# 分支 run（另有 run 在飞）：同样不注入
pf = _PromptPanel(running=False)
pf.editor.save_if_modified = lambda: False
pf._run_ai_with_prompt("执行新插入的任务")
check("步骤保存失败时不启动 AI，也不构建过期任务提示词",
      pf._main_window.kwargs is None and pf.built_filter == "<unset>")

# 分支 run（另有 run 在飞）：同样不注入
pb = _PromptPanel(running=True)
pb._run_ai_with_prompt("第二条并发任务")
check("分支 run: 注入过滤 = None（不注入）", pb.built_filter is None, pb.built_filter)
check("分支 run: 消费过滤同样 None", pb.consumed_answers == [("PROMPT", None)],
      pb.consumed_answers)

# 卡片恢复（▶ 立即处理）：显式传 answers_session_filter 才注入——该会话的记录
pc = _PromptPanel(running=False)
pc._run_ai_with_prompt("请处理我已确认的待确认卡片", no_step_required=True,
                       session_resume_id="S-CARD", answers_session_filter="S-CARD")
check("卡片恢复: 注入过滤 = 卡片会话（用户主动触发显式传值）",
      pc.built_filter == "S-CARD", pc.built_filter)
check("卡片恢复: 消费过滤同源", pc.consumed_answers == [("PROMPT", "S-CARD")],
      pc.consumed_answers)
check("卡片恢复: dispatch 走 sink 模式（resume 卡片会话）",
      pc._main_window.kwargs.get("session_id") == "S-CARD")

# 只传 session_resume_id、不传 answers_session_filter → 不注入（显式参数是
# 唯一通道：恢复会话 ≠ 携带答复，防将来新增调用方悄悄回到「自动注入」）
po = _PromptPanel(running=False)
po._run_ai_with_prompt("帮我看下上下文", no_step_required=True,
                       session_resume_id="S-CARD")
check("resume 但未显式要答复 → 过滤 None（显式参数是唯一注入通道）",
      po.built_filter is None and po.consumed_answers == [("PROMPT", None)],
      (po.built_filter, po.consumed_answers))

# 存量旧卡片（记录里 session_id 为空）主动处理：filter=""（注入旧记录、走主线）
pe = _PromptPanel(running=False)
pe._run_ai_with_prompt("请处理我已确认的待确认卡片", no_step_required=True,
                       answers_session_filter="")
check("存量旧卡: 主动处理时过滤 = 空串（注入 session_id==\"\" 的旧记录）",
      pe.built_filter == "" and pe.consumed_answers == [("PROMPT", "")],
      (pe.built_filter, pe.consumed_answers))


# ══════════════════════════════════════════════════════════════════
# 3b. ★ 节点间隙的「在飞」判定（会话被抢的**真正成因**，回归守卫）
#
# 用户报的 bug：「第一个任务在执行时，点击第二个任务开始，却把第一个给停止了…
# 第二个显示正在执行，但是输出却是第一个的执行结果」。根因不是守卫误判，
# 而是 **_any_run_alive 只看 client 注册表**：
#   `_handle_ai_finished` 的 finally 先 `remove_client(run_client_key(...))` 摘掉
#   本节点的 client，下一个节点却要等 `QTimer.singleShot(0)` 才起 —— 这个**节点间隙**
#   里注册表是空的，但流水线确实还在跑。
# 于是紧跟着起跑的第二条流水线被判成「项目空闲」→ `_holds_session()` 返回 True
# → 抢走主线会话、resume 与第一条**同一个 session_id** → CLI 会话锁冲突 +
# 两条流水线共用/互相覆盖同一份会话历史（「输出却是第一个的」）。
# ══════════════════════════════════════════════════════════════════
import ui.start_work as _sw_mod
from ui.pipeline_runner import RUNNING, WAITING, HALTED


class _FakeRunner:
    """只带 phase（真 `PipelineRunner` 的 `is_between_nodes` 语义由本地脚本 14 节钉住）。"""

    def __init__(self, phase: str):
        self.phase = phase

    @property
    def is_between_nodes(self) -> bool:
        return self.phase == RUNNING


class _FakePipe:
    def __init__(self, pid: str, phase: str):
        self.pid = pid
        self.runner = _FakeRunner(phase)
        self.local_job = None


class _AlivePanel:
    """`_any_run_alive` 的 self：**真方法** + 桩掉 client 注册表那一层。"""

    _any_run_alive = StartWorkPanel._any_run_alive
    _holds_session = StartWorkPanel._holds_session

    def __init__(self, pipelines, client_alive: bool):
        self._pipelines = {p.pid: p for p in pipelines}
        self._workspace = SimpleNamespace(key="ws")
        _CLIENT_ALIVE["fn"] = lambda key: client_alive


_CLIENT_ALIVE = {"fn": lambda key: False}
_ORIG_IS_RUNNING = _sw_mod.is_claude_running
_sw_mod.is_claude_running = lambda key=None: _CLIENT_ALIVE["fn"](key)
try:
    local = _FakePipe("local", WAITING)
    local.local_job = object()
    local_panel = _AlivePanel([local], client_alive=False)
    check("脚本或用户节点运行时也须持有会话", local_panel._any_run_alive() is True)
    check("本地任务可以排除自身", local_panel._any_run_alive(exclude_pid="local") is False)
    # 节点间隙：注册表空(is_claude_running=False)，但有流水线在 RUNNING → 仍在飞
    gap = _AlivePanel([_FakePipe("p1", RUNNING)], client_alive=False)
    check("★ 节点间隙：注册表空但流水线在 RUNNING → 判为在飞",
          gap._any_run_alive() is True)
    check("★ 节点间隙：_holds_session()=False（不抢主线会话）",
          gap._holds_session() is False)

    # 两个并发调用处：T1 在间隙里，T2 起跑 → 必须判为分支
    two = _AlivePanel([_FakePipe("p1", RUNNING), _FakePipe("p2", WAITING)],
                      client_alive=False)
    check("★ T1 在间隙、T2 已在飞 → 仍在飞（不抢会话）",
          two._any_run_alive() is True)

    # 节点在飞（WAITING）：由 client 注册表体现（既有语义不回归）
    flying = _AlivePanel([_FakePipe("p1", WAITING)], client_alive=True)
    check("节点在飞（WAITING + 注册表有）→ 判为在飞", flying._any_run_alive() is True)
    # 已中断/已完成的流水线不算在飞
    done = _AlivePanel([_FakePipe("p1", HALTED)], client_alive=False)
    check("已中断（HALTED）的流水线不算在飞", done._any_run_alive() is False)
    check("无任何流水线 + 注册表空 → 空闲（主线）",
          _AlivePanel([], client_alive=False)._holds_session() is True)

    # exclude_pid：自愈判定必须能排除「被检查的那条」，否则它在 RUNNING 间隙里
    # 会自己把自己判成在飞 → 自愈分支永不可达 → 残留执行器不再被复位
    only_self = _AlivePanel([_FakePipe("p1", RUNNING)], client_alive=False)
    check("exclude_pid 排除自身 → 只剩自己在跑时判为空闲（自愈可达）",
          only_self._any_run_alive(exclude_pid="p1") is False)
    check("exclude_pid 不排除别人（别的流水线在跑仍算在飞）",
          two._any_run_alive(exclude_pid="p2") is True)
finally:
    _sw_mod.is_claude_running = _ORIG_IS_RUNNING


# ══════════════════════════════════════════════════════════════════
# 3. 流水线：独立会话（@FLOW 哈希文件夹）——起跑 ensure、整条链沿用、不碰主线（源码断言）
# ══════════════════════════════════════════════════════════════════
_SWPATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "ui", "start_work.py")
with open(_SWPATH, encoding="utf-8") as f:
    sw = f.read()


def _func_body(name: str) -> str:
    """截取 start_work.py 里某方法的源码切片（到下一个类级 def 为止）。"""
    i = sw.index(f"def {name}(")
    j = sw.index("\n    def ", i + 10)
    return sw[i:j]


flow_body = _func_body("_start_flow_run")
# PipelineRun 持有独立会话（holds_session 字段已随主线/分支二分法一起退役）
_pr_i = sw.index("class PipelineRun")
check("PipelineRun 有 session_id 字段（独立会话，整条链沿用）",
      'session_id: str = ""' in sw[_pr_i:sw.index("\nclass ", _pr_i + 5)])
# 起跑：ensure 哈希文件夹（指纹比对/自动重置）+ 续跑 seed，且**不参与主线**
check("起跑时 ensure_run_state（哈希文件夹 + 指纹比对）",
      "flow_run_store.ensure_run_state(" in flow_body)
check("起跑时 seed 前序结论（重启续跑）", "self._seed_prev_result(" in flow_body)
check("流水线起跑不再判主线（holds_session 不进起跑路径）",
      "holds_session" not in flow_body)
check("流水线起跑不消费一次性继承文件（留给下一次主线 run）",
      "consume_inherited_context" not in flow_body)
check("流水线继承上下文固定走只读分支提炼",
      "inherited_context = self._branch_inherited_context()" in flow_body)
# 节点起跑：resume 链上会话 + sink 落盘（**不逐节点重判**——中途变卦会掐断链式续接）
check("节点起跑传 session_resume_id=pr.session_id（整条链沿用）",
      "session_resume_id=pr.session_id" in sw)
check("节点起跑挂 session_sink（init 回传更新 pr + 落盘文件夹）",
      "session_sink=functools.partial(self._pipeline_session_started, pr)" in sw)
# 上下文镜镜像同一次判定（所见即所发）
check("上下文镜镜像分支归属（所见即所发）",
      "if not holds_session:\n            # 分支 run：不 resume / 不 fork / 不写回（会话归主线）" in sw
      or "if not holds_session:" in sw)

# 在飞判定必须把「节点间隙」和「排除自身」都算上（见 3b 节的真实方法验证）
check("_any_run_alive 读 pr.runner.is_between_nodes（节点间隙算在飞）",
      "if pr.local_job or pr.runner.is_between_nodes:" in sw)
check("_any_run_alive 支持 exclude_pid（自愈判定可排除被检查的那条）",
      "def _any_run_alive(self, exclude_pid: str = \"\") -> bool:" in sw
      and "if pr.pid == exclude_pid or pr.runner is None:" in sw)

# _run_ai_with_prompt：答复段只随「▶ 立即处理」显式参数注入（注入与消费同源）。
# ① 曾把赋值块放在 _build_ai_prompt 调用之后 → 引用先于赋值，普通 run 必炸
#   UnboundLocalError（真机事故，见 2.9 节的运行时回归）；修法已固化为**参数
#   直传**——函数体内不得再出现局部赋值/三档推导。
# ② 普通 run 曾自动携带主线会话的答复段（用户报 bug 拍板否决）——不得回退。
rap_body = _func_body("_run_ai_with_prompt")
check("_run_ai_with_prompt: 过滤值参数直传（无局部赋值块，UnboundLocalError 结构性消除）",
      "answers_session_filter: str | None = None" in rap_body
      and "answers_session_filter =" not in rap_body)
check("_run_ai_with_prompt: 无三档自动推导（普通 run 不再自动携带答复段，勿回退）",
      "elif holds_session:" not in rap_body
      and "self._project.session_id" not in rap_body)
check("_run_ai_with_prompt: 注入与消费用同一个过滤值",
      rap_body.count("answers_session_filter=answers_session_filter") == 2)
# 「▶ 立即处理」入口（human_tasks 重构后）：一律入队，排空侧统一判忙闲；
# 卡片 run 的内容/会话语义都在 _launch_pending_card（card_prompt 提示词本体 +
# 隔离子会话，见 2.10 节）
_hp_body = _func_body("handle_pending_answers")
check("handle_pending_answers: 忙时入队（不再拒绝，连续执行）",
      "self._enqueue_pending_cards(qids)" in _hp_body
      and "请等它跑完后再点" not in _hp_body)
check("handle_pending_answers: 入队即武装排空（忙闲判定统一在排空侧）",
      "_arm_pending_card_drain" in _func_body("_enqueue_pending_cards")
      and "_launch_pending_card" not in _hp_body)
_lp_body = _func_body("_launch_pending_card")
check("_launch_pending_card: 卡片内容唯一注入通道 = card_prompt 提示词本体",
      "card_prompt(record)" in _lp_body
      and "answers_session_filter" not in _lp_body)
check("_launch_pending_card: 每张卡都是隔离子会话（session_resume_id 空、原会话只作归属）",
      "session_resume_id=''" in _lp_body
      and "report_parent_session_id=session_id" in _lp_body)
check("_launch_pending_card: card_scope 标记 + 会话回执交 CardRun.session",
      "card_scope=True" in _lp_body and "session_sink=run.session" in _lp_body)
check("残留执行器的自愈分支：本地任务和节点间隙不算残留 + 排除自身",
      "if existing.local_job or existing.runner.is_between_nodes or self._any_run_alive(exclude_pid=existing.pid):" in sw)

# 写回 project.session_id 的只有主线那一处（防将来把回写也复制进分支路径）
check("全文件只有一处写回 project.session_id",
      sw.count("self._project.session_id = new_sid") == 1)
check("该写回在主线的 _on_session_id 里（分支那处只留痕）",
      sw.index("self._project.session_id = new_sid")
      < sw.index("🧵 本次为并发分支运行"))

# 卡片按所在会话执行（本次需求的源码守卫）
check("卡片会话回执 _pending_card_session_started 存在",
      "def _pending_card_session_started(" in sw)
_cardfn = _func_body("_pending_card_session_started")
check("卡片改指走 update_pending（含 pending 兄弟卡）",
      "update_pending(project_dir," in _cardfn)
check("卡片改指**绝不写主线指针**（sink 模式）",
      "self._project.session_id" not in _cardfn)
check("卡片恢复的注入/消费过滤同源（records_for_session）",
      sw.count("records_for_session(records, session_filter)") >= 2)

# ══════════════════════════════════════════════════════════════════
# 2.10 ★ 「▶ 立即处理」队列 + 隔离子会话卡片 run（零 Qt，真方法 + 真落盘 store）
#
# human_tasks 重构后的语义：① 忙时不再拒绝——同会话多张卡片进 FIFO 队列
# 「等前一个执行完了，接着执行下一个，连续执行」（忙闲判定在排空侧，按
# 所属会话细分）；② 每张卡片都是**隔离子会话** run（session_resume_id 空，
# 不 resume 卡片原会话——超长历史天然免疫，压缩续接不再需要）；③ 卡片
# 内容经 card_prompt 进提示词本体，卡片状态机由 CardRun 落盘驱动
# （processing → completed/failed/interrupted）。
# ══════════════════════════════════════════════════════════════════
from core.ai_module.session_store import session_history_bytes

check("★ 队列: 排空重试间隔常量（2s 兜底回头）",
      "_PENDING_DRAIN_RETRY_MS = 2_000" in sw)

_QTMP = tempfile.mkdtemp(prefix="wb_sm_queue_")


class _FakeQTimer:
    """零 Qt 脚本的 QTimer 桩（同步泵，对齐 pipeline_runner 验证的假 QTimer）：
    singleShot 立即执行——推迟语义由源码断言钉住。"""

    fired = 0

    @staticmethod
    def singleShot(ms, fn):
        _FakeQTimer.fired += 1
        fn()


_ORIG_QTIMER = _sw_mod.QTimer
_sw_mod.QTimer = _FakeQTimer


class _QueuePanel:
    """队列链的 self：真方法（handle/enqueue/drain/finish/launch/改指/忙闲）+ 桩边界。

    不建真 QTimer（零 Qt 约定）：_arm_pending_card_drain 是计数桩；QTimer 的
    创建/启动由本节末尾的源码断言钉住。卡片 run 的 dispatch 桩在回传 run_id 前
    同步调 on_result/on_finished——对齐 FakeQTimer 同步泵，一次触发跑完整条链
    （run.finish 落盘 CardRun 终态 → singleShot 排空 → 下一张）。
    """

    handle_pending_answers = StartWorkPanel.handle_pending_answers
    _enqueue_pending_cards = StartWorkPanel._enqueue_pending_cards
    _drain_pending_cards = StartWorkPanel._drain_pending_cards
    _on_pending_card_run_finished = StartWorkPanel._on_pending_card_run_finished
    _launch_pending_card = StartWorkPanel._launch_pending_card
    _pending_card_session_started = StartWorkPanel._pending_card_session_started
    _pending_session_busy = StartWorkPanel._pending_session_busy

    def __init__(self, *, project_dir: str, busy_sessions=()):
        self._project = SimpleNamespace(local_path=project_dir)
        self.ai_output_signal = _FakeSignal()
        self._pending_card_queue = []
        self._pending_card_timer = None
        self.launched: list[dict] = []  # 每次 _dispatch_ai_run 的实参
        self.armed = 0                  # _arm_pending_card_drain 桩调用次数
        # 排空侧忙闲判定的数据源：workspace.runs 挂这些会话 id（清空 = run 结束）
        self._workspace = SimpleNamespace(runs={
            f"run-{i}": SimpleNamespace(session_id=s)
            for i, s in enumerate(busy_sessions)})
        self._pipelines = {}

    def _require_project(self):
        return True

    def _any_run_alive(self, exclude_pid: str = "") -> bool:
        return bool(self._workspace.runs)

    def _arm_pending_card_drain(self):
        self.armed += 1

    def _dispatch_ai_run(self, prompt, system, scope, extra, **kwargs):
        self.launched.append({"prompt": prompt, "system": system, "scope": scope, **kwargs})
        if callable(kwargs.get("on_result")):
            kwargs["on_result"]("处理完成：已落实答复要求")  # CardRun 有结论 → completed
        if callable(kwargs.get("on_finished")):
            kwargs["on_finished"](0, "")  # 同步收尾 → 假 QTimer 泵同步排空下一张
        return "run-42"


# 三张卡片同属会话 S1（已答复）——S1 的 run 在飞：入队、无人发 run
qp = _QueuePanel(project_dir=_QTMP, busy_sessions=("S1",))
for qid in ("qA", "qB", "qGone"):
    _pq.add_pending(_QTMP, _followup_record(qid, "S1"))
    _pq.mark_answered(_QTMP, qid, {"responses": []})
qp.handle_pending_answers(["qA", "qB", "qGone"], session_id="S1")
check("★ 队列: 忙时三张卡全部入队（不再拒绝）",
      qp._pending_card_queue == ["qA", "qB", "qGone"] and qp.launched == [],
      (qp._pending_card_queue, len(qp.launched)))
check("★ 队列: 入队横幅可见 + 武装排空重试",
      any("已把 3 张已确认卡片加入处理队列" in ln for ln in qp.ai_output_signal.lines)
      and qp.armed == 1, qp.ai_output_signal.lines[:1])
qp.handle_pending_answers(["qA"], session_id="S1")
check("★ 队列: 重复点同一张卡去重（不重复排队）",
      qp._pending_card_queue == ["qA", "qB", "qGone"])
qp._drain_pending_cards()
check("★ 队列: 所属会话仍忙时排空 → 不发 run、重新武装稍后重试",
      qp.launched == [] and qp.armed == 3)  # 2 次入队 + 1 次忙时排空都武装

# 模拟降级换轨：真改指函数把兄弟卡片从 S1 改指 S2。排空从盘上**现读**卡片
# 记录（不信任入队时的快照）→ 后续卡片的归属会话跟着走新 id。
qp._pending_card_session_started("S1", "S2")
_repointed = {r["id"]: r.get("session_id") for r in _pq.read_pending(_QTMP)}
check("★ 队列: 降级改指后兄弟卡片全指新会话 S2（真函数）",
      _repointed["qA"] == "S2" and _repointed["qB"] == "S2", _repointed)
_pq.delete_pending(_QTMP, "qGone")  # 队列里第三张被删除 → 排空时应跳过
qp._workspace.runs = {}  # S1/S2 的 run 都结束了（client 注册表已摘）

# 一次排空触发整条链（dispatch 桩同步收尾 + 假 QTimer 同步泵）：
# qA 发起→完成→排空→qB 发起→完成→排空→qGone 已删跳过。
qp._drain_pending_cards()
check("★ 队列: 连续执行（第一、二张先后发出）+ 失效卡片跳过不卡队列",
      len(qp.launched) == 2 and qp._pending_card_queue == []
      and any("已失效" in ln for ln in qp.ai_output_signal.lines),
      (len(qp.launched), qp._pending_card_queue))
_first = qp.launched[0] if qp.launched else {}
check("★ 队列: 卡片内容进提示词本体（card_prompt，不用 answers_session_filter）",
      "继续执行吗" in str(_first.get("prompt")) and "card_scope" not in (), bool(_first))
check("★ 队列: 每张卡都是隔离子会话（resume 空）+ 归属按改指后的 S2 现读",
      _first.get("session_resume_id") == ""
      and _first.get("report_parent_session_id") == "S2"
      and _first.get("card_scope") is True
      and str(_first.get("run_label")).startswith("卡片处理"), _first)
check("★ 队列: 会话回执交 CardRun.session（processing_session_id 落盘钩子）",
      _first.get("session_sink") is not None
      and _first.get("session_title", "").startswith("卡片处理"), _first)
_card_states = {r["id"]: r["status"] for r in _pq.read_pending(_QTMP)}
check("★ 队列: CardRun 状态机落盘（有结论的 run → completed）",
      _card_states.get("qA") == "completed" and _card_states.get("qB") == "completed",
      _card_states)
check("★ 队列: 完成回调真的走了推迟排空（假 QTimer 泵同步触发 2 次）",
      _FakeQTimer.fired == 2, _FakeQTimer.fired)
_sw_mod.QTimer = _ORIG_QTIMER  # 恢复真 QTimer（后续节不再触发）

# 隔离子会话后压缩续接不再需要（卡片 run 从不 resume 原会话）；session_history_bytes
# 仍是会话存储的通用度量，保留纯函数回归。
_sess_dir = os.path.join(_QTMP, ".worknode", "sessions", "pk")
os.makedirs(_sess_dir, exist_ok=True)
with open(os.path.join(_sess_dir, "S-BIG.jsonl"), "wb") as f:
    f.write(b"x" * (400_000 + 1))
check("★ 历史: session_history_bytes 计入超阈值转录（含子目录语义）",
      session_history_bytes(_QTMP, "S-BIG") > 400_000)
check("★ 历史: 空串/找不到的会话 → 0 字节（绝不抛）",
      session_history_bytes(_QTMP, "") == 0
      and session_history_bytes(_QTMP, "S-MISSING") == 0)

# 源码守卫：QTimer 只允许出现在 _arm_pending_card_drain（零 Qt 脚本不建真计时器）
_arm_body = _func_body("_arm_pending_card_drain")
check("★ 队列: 兜底计时器 = 单发 QTimer + _PENDING_DRAIN_RETRY_MS",
      "QTimer(self)" in _arm_body and "timer.start(_PENDING_DRAIN_RETRY_MS)" in _arm_body
      and "setSingleShot(True)" in _arm_body)
_drain_body = _func_body("_drain_pending_cards")
check("★ 队列: 排空从盘上现读卡片（find_pending + answer_ready 才发）",
      "pq.find_pending(" in _drain_body and "pq.answer_ready(record)" in _drain_body)
check("★ 队列: 盘上队列回灌（重开项目不丢已确认卡片）",
      "unconsumed_answers(project_dir)" in _drain_body)
check("★ 队列: 所属会话忙则重新排队（同会话严格一张接一张）",
      "_pending_session_busy(" in _drain_body)
check("★ 队列: 发起一张即返回等 on_finished（不并发，严格一张接一张）",
      "return" in _drain_body and "_launch_pending_card(" in _drain_body)
_fin_body = _func_body("_on_pending_card_run_finished")
check("★ 队列: 完成回调经 singleShot(0) 推迟排空（不内联，对齐流水线执行器）",
      "QTimer.singleShot(0, self._drain_pending_cards)" in _fin_body)

from core.ai_module.task_completion import completion_request, completed_tasks
from core.md_plugins.tasklist_edit import task_unchanged, write_task_ai_result
from core.md_plugins.task_list import STATUS_AI_DONE, parse_tasklist_fences
from core.ai_module.task_prompt import render_tasks_for_ai
from core.ai_module.task_prompt import tasks_for_ai

task_text = '```tasklist\n- [ ] Analyze\nDetails\n- [ ] Other\n- [x] Verified\n- ( ) Local\n```\n'
task_prompt = render_tasks_for_ai(tasks_for_ai(task_text))
receipts, instruction = completion_request(task_text, task_prompt)
check('completion: only actionable AI tasks', [t.title for t in receipts.values()] == ['Analyze', 'Other'])
receipt = next(iter(receipts))
result_receipt = (f'Analysis complete\n<!-- {receipt} -->\n'
                  f'<!-- WB_TASK_CONCLUSION:{receipt}\nImplemented login validation and verified tests.\n-->')
reported = completed_tasks(result_receipt, receipts)
check('completion: partial report selects one task with conclusion',
      [(t.title, c) for t, c in reported] ==
      [('Analyze', 'Implemented login validation and verified tests.')])
check('completion: ordinary response never marks all done', not completed_tasks('finished', receipts))
check('completion: done marker without conclusion is rejected',
      not completed_tasks(f'<!-- {receipt} -->', receipts))
check('completion: stale body rejected', not task_unchanged(task_text.replace('Details', 'Changed'), reported[0][0]))
check('completion: human status preserved', not task_unchanged(task_text.replace('[ ] Analyze', '[x] Analyze'), reported[0][0]))
check('completion: clipped tasks excluded', not completion_request(task_text, '')[0])
duplicate = task_text.replace('- [ ] Other', '- [ ] Analyze')
check('completion: duplicate titles excluded', not completion_request(duplicate, task_prompt)[0])

from ui.components.schedule_editor import ScheduleEditor
for changed_body in (False, True):
    state = {'text': task_text.replace('Details', 'Changed') if changed_body else task_text}
    patches, saves = [], []
    def write_transform(transform, step_title=''):
        old = state['text']
        state['text'] = transform(old)
        return state['text'] != old, state['text']
    editor = SimpleNamespace(_write_document_transform=write_transform,
                             detail_preview=SimpleNamespace(update_task_item_status=lambda *a, **k: patches.append(a)),
                             save=lambda: saves.append(True))
    changed = ScheduleEditor.set_task_status(editor, 'Analyze', STATUS_AI_DONE, expected_task=reported[0][0])
    check(f'completion real editor write guard: changed={changed_body}', changed != changed_body
          and len(saves) == (0 if changed_body else 1)
          and len(patches) == (0 if changed_body else 1))

written = write_task_ai_result(task_text, reported[0][0], 'First conclusion\nSecond line')
parsed_written = parse_tasklist_fences(written)
check('completion: status and conclusion written atomically',
      parsed_written[0].status == STATUS_AI_DONE
      and '**🤖 AI 结论**' in parsed_written[0].body
      and '> First conclusion\n> Second line' in parsed_written[0].body)
rewritten = write_task_ai_result(written, parsed_written[0], 'Replacement conclusion')
check('completion: repeated run replaces old conclusion',
      'First conclusion' not in rewritten and rewritten.count('wb-ai-conclusion:start') == 1
      and 'Replacement conclusion' in rewritten)
state = {'text': task_text}
preview_results, result_saves = [], []
def write_result_transform(transform, step_title=''):
    old = state['text']
    state['text'] = transform(old)
    return state['text'] != old, state['text']
result_editor = SimpleNamespace(
    _write_document_transform=write_result_transform,
    detail_preview=SimpleNamespace(
        update_task_ai_result=lambda *args: preview_results.append(args)),
    save=lambda: result_saves.append(True),
)
changed = ScheduleEditor.set_task_ai_result(
    result_editor, 'Analyze', 'Integrated result', expected_task=reported[0][0])
check('completion real editor writes body and updates DOM once',
      changed and len(preview_results) == 1 and len(result_saves) == 1
      and preview_results[0][:2] == ('Analyze', 'Integrated result'))

# Pipeline completion has no dispatch-time TaskEntry snapshot.  It may still write
# against the latest document, but only when the title is unique.
state['text'] = task_text
preview_results.clear()
result_saves.clear()
changed = ScheduleEditor.set_task_ai_result(
    result_editor, 'Analyze', 'Pipeline final result')
check('completion pipeline path resolves one current task safely',
      changed and 'Pipeline final result' in state['text']
      and len(preview_results) == 1 and len(result_saves) == 1)
state['text'] = duplicate
preview_results.clear()
result_saves.clear()
changed = ScheduleEditor.set_task_ai_result(
    result_editor, 'Analyze', 'Must not choose a duplicate')
check('completion pipeline path rejects duplicate titles',
      not changed and 'Must not choose a duplicate' not in state['text']
      and not preview_results and not result_saves)

for outcome in ('success', 'failure', 'stopped', 'project_changed'):
    panel = _PromptPanel(running=False)
    panel.editor.editor_text = task_text
    panel._build_ai_prompt = lambda *a, **k: task_prompt
    writes, finished = [], []
    panel.editor.set_task_ai_result = lambda *a, **k: writes.append((a, k)) or True
    panel._finish_ai_run = lambda *a: None
    panel._run_ai_with_prompt('Analyze tasks', on_finished=lambda *a: finished.append(a))
    callbacks = panel._main_window.kwargs
    import re
    key = re.search(r'WB_TASK_DONE:[a-f0-9]+:1', callbacks['user_prompt']).group(0)
    callbacks['on_result'](
        f'Completed\n<!-- {key} -->\n'
        f'<!-- WB_TASK_CONCLUSION:{key}\nImplemented and verified.\n-->'
    )
    if outcome == 'stopped':
        panel._task_completion_generation = 1
    if outcome == 'project_changed':
        panel._project = SimpleNamespace(local_path='different')
    callbacks['on_finished'](1 if outcome == 'failure' else 0, '')
    check(f'completion callback: {outcome}', len(writes) == (1 if outcome == 'success' else 0))
    check(f'completion callback preserved: {outcome}', len(finished) == 1)
    if writes:
        check('completion: conclusion and original step',
              writes[0][0] == ('Analyze', 'Implemented and verified.')
              and writes[0][1]['step_title'] == '示例步骤')

import json
for mode in ('both', 'legacy_missing_marker', 'missing_receipt', 'modified_task', 'write_exception'):
    panel = _PromptPanel(running=False)
    panel.editor.editor_text = task_text
    panel._build_ai_prompt = lambda *a, **k: task_prompt
    panel._finish_ai_run = lambda *a: None
    writes, finished = [], []

    def apply_result(title, conclusion, **kwargs):
        writes.append(title)
        if title == 'Analyze' and mode == 'modified_task':
            kwargs['on_rejected']('任务内容在运行期间已修改')
            return False
        if title == 'Analyze' and mode == 'write_exception':
            raise OSError('fixture save error')
        return True

    panel.editor.set_task_ai_result = apply_result
    panel._run_ai_with_prompt('Analyze both tasks', on_finished=lambda *a: finished.append(a))
    callbacks = panel._main_window.kwargs
    keys = re.findall(r'WB_TASK_DONE:[a-f0-9]+:\d+', callbacks['user_prompt'])
    check(f'completion protocol: {mode} has two single-block receipts',
          len(keys) == 2 and callbacks['user_prompt'].count('<!-- WB_TASK_RESULT\n') == 2)
    if mode == 'legacy_missing_marker':
        result = (f'<!-- {keys[0]} -->\n'
                  f'<!-- WB_TASK_CONCLUSION:{keys[0]}\nFirst task complete.\n-->\n'
                  f'<!-- WB_TASK_CONCLUSION:{keys[1]}\nSecond task complete.\n-->')
    else:
        selected = keys[:1] if mode == 'missing_receipt' else keys
        result = '\n'.join('<!-- WB_TASK_RESULT\n' + json.dumps(
            dict(id=key, status='ai_done', conclusion='Implemented and verified.')) + '\n-->'
            for key in selected)
    callbacks['on_result'](result)
    callbacks['on_finished'](0, '')
    output = panel.out()
    check(f'completion integration: {mode} reaches each accepted task independently',
          writes == (['Analyze'] if mode == 'missing_receipt' else ['Analyze', 'Other']))
    if mode in ('both', 'legacy_missing_marker'):
        check(f'completion integration: {mode} reports one aggregate backfill line',
              output.count('已回填 2 个任务') == 1 and '→ AI完成，结论已回填' not in output,
              '成功回填不再逐条刷屏（2026-11-20 拍板：只报失败+标红）')
    else:
        expected_reason = {'missing_receipt': '未收到有效任务回执',
                           'modified_task': '任务内容在运行期间已修改',
                           'write_exception': 'fixture save error'}[mode]
        check(f'completion integration: {mode} explains the rejected task', expected_reason in output)
        check(f'completion integration: {mode} marks the rejection in red',
              'color:#e53935' in output and '未回填' in output)
        check(f'completion integration: {mode} still writes the other valid task',
              output.count('已回填 1 个任务') == 1)
    check(f'completion integration: {mode} preserves final callback', finished == [(0, '')])

print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'}"
      f" ({PASSED} passed) ===")
sys.exit(1 if FAILED else 0)
