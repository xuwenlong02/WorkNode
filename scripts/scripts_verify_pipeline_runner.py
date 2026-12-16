# -*- coding: utf-8 -*-
"""流水线串行执行器（ui/pipeline_runner.py）验证 —— **零真实 AI、零 WebEngine**。

执行器的 launch/compose/write_back 全部由调用方以回调注入，故这里用假件整机驱动：
`launch` 只记录 (node_id, prompt) 并按测试需要**手动**回调 `on_finished(code)`，
使「等待中」这一状态可观测。

调度不靠事件循环：把 `pipeline_runner.QTimer` 换成假件，`singleShot` 只入队、
由 `pump()` 同步派发 —— 确定性、不调 `processEvents()`（离屏沙箱里那会崩）。

覆盖（对应计划的 12 组断言）：
  1. 完成协议语义：用户停止后迟到的 code 0 **不得**写回 [🤖]
  2. 顺序与串行：按拓扑序；同时只有一个在飞
  3. 跳过：不提交/本地执行/无定义行 各有日志；计划为空不 launch
  4. 成功路径：code 0 且本次节点验收通过 → write_back 恰好一次 → 再启下一个
  5. 失败路径（验收未通过**不中止**，最后统一汇报）：code != 0 / 验收未通过 →
     不写回、记入 failures、跳过并继续后续节点；计划跑完 → ok=False + ⚠️ 聚合汇报
     （completed_all=True，区别于守卫/用户中断的 ⛔）
  6. 中途停止：立即 finished；迟到的 code 0 无写回无 launch
  7. 重复 finished：同一节点回调两次只推进一次
  8. 写回失败：write_back 返回 False → halt
  9. 陈旧计划：指纹变化 → 下一个节点不 launch
 10. 切步骤：写回已**文档级**（步骤守卫已删）——步骤键变化**不再**中止：在飞节点
     照常写回、下一节点照常 launch（ScheduleEditor._write_document_transform 把
     变化写到它该落的步骤，当前编辑区不受扰动）
 11. 预检未通过：零次 launch
 12. build_node_plan：含环图能终止、按声明顺序、无重复
 13. **真实耦合回归**（写回真的改文档、指纹真的读同一份文档）：状态写回不得让
     计划「过期」。「流水线跑完第 1 个节点就中止」的根因正是这条耦合，而前面的
     FakeDriver 把 write_back 与 read_fingerprint 做成两个互不相干的假件**掩盖了它**
     ——这一段是防它复发的守卫，勿删。
 14. 状态回传接线：launch 写「正在进行」、完成写「AI完成」；任务列表侧由
     start_work 在起跑/全部完成时回传任务状态（源码断言）。
"""
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.pipeline_completion_stub import accepted_pipeline_result

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


# ----------------------------------------------------------------------
# 假 QTimer：singleShot 只入队，由 pump() 同步派发（不依赖事件循环）
# ----------------------------------------------------------------------
class _FakeQTimer:
    pending = []

    @classmethod
    def singleShot(cls, ms, cb):
        cls.pending.append(cb)

    def __init__(self, parent=None):
        pass

    def setSingleShot(self, flag):
        pass

    def start(self, ms):
        pass

    def stop(self):
        pass

    def deleteLater(self):
        pass


def pump(limit=200):
    """派发所有待处理回调（含回调里再排队的）。"""
    n = 0
    while _FakeQTimer.pending and n < limit:
        cb = _FakeQTimer.pending.pop(0)
        cb()
        n += 1
    return n


class FakeDriver:
    """假面板：记录 launch/write_back/log，手动回调 on_finished。"""

    def __init__(self, chart, *, write_back_ok=True,
                 fingerprint="fp1", check_ok=True):
        self.launches = []          # [(node_id, prompt)]
        self.writes = []            # [(node_id, status)]
        self.logs = []
        self.progress = []
        self.finished = []          # [(reason, ok)]
        self._callback = None
        self._result_override = None
        self._write_back_ok = write_back_ok
        self._fingerprint = fingerprint
        self._check_ok = check_ok
        self.runner = None
        self.chart = chart

    # ---- 注入给执行器的回调 ----
    def compose(self, plan):
        return f"PROMPT<{plan.id}>"

    def launch(self, plan, prompt, on_finished):
        self.launches.append((plan.id, prompt))
        # _result_override：测试注入「验收未通过」等坏声明（None = 默认通过）
        self._callback = lambda code, err='': on_finished(
            code, err,
            self._result_override if self._result_override is not None
            else accepted_pipeline_result(prompt))

    def write_back(self, node_id, status):
        self.writes.append((node_id, status))
        return self._write_back_ok

    def writes_for(self, status):
        """按状态过滤的写回记录。

        每个节点会被写**两次**（launch 时「正在进行」、完成时「AI完成」），故断言
        要针对具体状态，不能再看整个 ``writes`` 列表的长度。
        """
        return [w for w in self.writes if w[1] == status]

    def read_fingerprint(self):
        return self._fingerprint

    def check_prompt(self, prompt):
        return (True, "") if self._check_ok else (False, "超长")

    def log(self, text):
        self.logs.append(text)

    def progress_cb(self, done, total, node_id):
        self.progress.append((done, total, node_id))

    def finished_cb(self, reason, ok):
        self.finished.append((reason, ok))

    # ---- 测试驱动 ----
    def finish_node(self, code, error_text=""):
        """回调在飞节点的 on_finished（退出码 + 错误文本）。"""
        cb = self._callback
        self._callback = None
        if cb is not None:
            cb(code, error_text)

    def build(self, **kwargs):
        from ui.pipeline_runner import PipelineRunner
        self.runner = PipelineRunner(
            self.chart,
            compose=self.compose,
            launch=self.launch,
            write_back=self.write_back,
            read_fingerprint=self.read_fingerprint,
            check_prompt=self.check_prompt,
            log=self.log,
            progress=self.progress_cb,
            finished=self.finished_cb,
            **kwargs,
        )
        return self.runner

    @property
    def in_flight(self):
        return self._callback is not None


def chart_of(text, name=""):
    from core.md_plugins.flowchart_ai import parse_flowchart_content
    return parse_flowchart_content(text, name=name)


CHAIN3 = """graph TD
[ ] A: 第一步
[ ] B: 第二步
[ ] C: 第三步
A --> B --> C
"""


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    try:
        import ui.pipeline_runner as pr
    except Exception as e:  # noqa: BLE001
        print(f"[SKIP] 无法导入 ui.pipeline_runner: {e}")
        return

    pr.QTimer = _FakeQTimer  # 调度改由 pump() 同步派发
    from core.md_plugins.task_list import STATUS_AI_DONE, STATUS_IN_PROGRESS

    # ———— 1. 完成协议语义：停止后迟到的 code 0 不得写回 ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    check("1a 起跑后进入等待", r.phase == pr.WAITING and len(d.launches) == 1)
    r.notify_stop("用户已停止")
    check("1b 等待中停止立即结束", r.phase == pr.HALTED and len(d.finished) == 1)
    d.finish_node(0)  # 迟到的「完成」
    pump()
    check("1c 迟到的 code 0 不写回 AI完成", d.writes_for(STATUS_AI_DONE) == [], f"writes={d.writes}")
    check("1d 迟到的 code 0 不再 launch", len(d.launches) == 1)
    check("1e finished 恰好一次", len(d.finished) == 1)

    # ———— 2. 顺序与串行 ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    check("2a 起跑只启第一个节点", [x[0] for x in d.launches] == ["A"], f"{d.launches}")
    pump()
    check("2b 前一节点未完成时不起下一个", len(d.launches) == 1)
    check("2c 同时只有一个在飞", d.in_flight)
    d.finish_node(0)
    pump()
    check("2d 完成后按序启下一个", [x[0] for x in d.launches] == ["A", "B"])
    d.finish_node(0)
    pump()
    d.finish_node(0)
    pump()
    check("2e 三个节点依次跑完",
          [x[0] for x in d.launches] == ["A", "B", "C"] and r.phase == pr.DONE)
    check("2f 提示词来自 compose 并附节点验收要求",
          d.launches[0][1].startswith("PROMPT<A>\n") and 'pipeline_result' in d.launches[0][1])

    # ———— 3. 跳过 ————
    skip_chart = chart_of("""graph TD
[ ] A: 第一步
[🤖] B: 已 AI 完成
[✓] C: 已完成
[ ] D: 本地执行
```gitbash
echo hi
```
A --> B
A --> C
A --> D
""")
    d = FakeDriver(skip_chart)
    r = d.build()
    r.start()
    pump()
    check("3a 只启可跑节点（依次）", [x[0] for x in d.launches] == ["A"], f"{d.launches}")
    joined = "\n".join(d.logs)
    check("3b 跳过有日志（AI完成/完成）", "B" in joined and "C" in joined and "跳过节点" in joined,
          joined)
    check("3c 本地执行节点被跳过", "D" in joined and "本地执行" in joined)
    invalid = FakeDriver(chart_of('[] A: 第一步\nA --> E'))
    invalid_runner = invalid.build()
    invalid_runner.start()
    pump()
    check("3d 未定义节点在起跑前拒绝执行", not invalid.launches and invalid_runner.phase == pr.HALTED
          and any('未定义节点' in line for line in invalid.logs))

    # 计划为空：全部节点都已提交过
    empty = chart_of("graph TD\n[🤖] A: 已完成\n[✓] B: 也完成\nA --> B\n")
    d = FakeDriver(empty)
    r = d.build()
    r.start()
    pump()
    check("3e 计划为空不 launch", d.launches == [])
    check("3f 计划为空以失败结束", d.finished and d.finished[0][1] is False,
          f"{d.finished}")

    # ———— 4. 成功路径 ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(0)
    pump()
    check("4a 每节点写两次：launch 写「正在进行」、完成写「AI完成」",
          d.writes[:2] == [("A", STATUS_IN_PROGRESS), ("A", STATUS_AI_DONE)]
          and len(d.writes_for(STATUS_AI_DONE)) == 1, f"{d.writes}")
    check("4b 进度回调带序号", d.progress and d.progress[0][0] == 0 and d.progress[0][1] == 3,
          f"{d.progress}")
    check("4c 未结束（还有下一个）", r.phase in (pr.RUNNING, pr.WAITING))
    for _ in range(2):
        d.finish_node(0)
        pump()
    check("4d 全部完成后成功结束",
          r.phase == pr.DONE and d.finished and d.finished[-1][1] is True, f"{d.finished}")

    # ———— 5. 失败路径：验收未通过不中止，跳过并继续，最后统一汇报 ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(1)          # A 失败（退出码 1）
    pump()                    # → 记失败、跳过，B 照常起跑
    check("5a 失败不写回 AI完成（节点留在「正在进行」）",
          d.writes_for(STATUS_AI_DONE) == []
          and d.writes == [("A", STATUS_IN_PROGRESS), ("B", STATUS_IN_PROGRESS)],
          f"{d.writes}")
    check("5b 失败不中止：跳过该节点、继续起下一个",
          r.phase == pr.WAITING and [x[0] for x in d.launches] == ["A", "B"],
          f"phase={r.phase} launches={d.launches}")
    check("5c 失败原因进 ⚠️ 日志（含退出码）",
          any(l.startswith("⚠️") and "退出码" in l and "跳过" in l for l in d.logs),
          f"{d.logs}")
    check("5d 失败记入 failures 清单", bool(r.failures) and r.failures[0][0] == "A"
          and "退出码" in r.failures[0][1], f"{r.failures}")
    d.finish_node(0)
    pump()                    # B 通过
    d.finish_node(0)
    pump()                    # C 通过 → 计划跑完，统一汇报
    check("5e 后续节点照常执行（失败只影响失败的那个节点）",
          [x[0] for x in d.launches] == ["A", "B", "C"]
          and d.writes_for(STATUS_AI_DONE) == [("B", STATUS_AI_DONE), ("C", STATUS_AI_DONE)],
          f"launches={d.launches} writes={d.writes}")
    check("5f 跑完统一汇报：ok=False + completed_all + 聚合原因含失败节点",
          r.phase == pr.HALTED and r.completed_all is True
          and bool(d.finished) and d.finished[-1][1] is False
          and "1 个节点未通过验收" in d.finished[-1][0] and "A" in d.finished[-1][0]
          and len(r.failures) == 1,
          f"phase={r.phase} finished={d.finished} failures={r.failures}")
    check("5g 最终行是 ⚠️ 部分通过（区别于 ⛔ 中断）",
          any(l.startswith("⚠️") and "流水线" in l and "未通过验收" in l for l in d.logs),
          f"{d.logs}")

    # 5h-5j. code 0 但验收未通过（status != completed）同样跳过并继续
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d._result_override = accepted_pipeline_result(d.launches[0][1], status='failed')
    d.finish_node(0)
    pump()
    check("5h code 0 验收未通过：不写 AI完成、继续下一节点",
          r.phase == pr.WAITING and [x[0] for x in d.launches] == ["A", "B"]
          and d.writes_for(STATUS_AI_DONE) == [],
          f"phase={r.phase} launches={d.launches} writes={d.writes}")
    check("5i 验收未通过的原因进 failures（含「未通过验收」）",
          bool(r.failures) and r.failures[0][0] == "A"
          and "未通过验收" in r.failures[0][1], f"{r.failures}")
    d._result_override = None
    d.finish_node(0)
    pump()
    check("5j 后续节点照常推进（坏声明只坑那一个节点）",
          r.phase in (pr.RUNNING, pr.WAITING) and len(r.failures) == 1
          and d.writes_for(STATUS_AI_DONE) == [("B", STATUS_AI_DONE)],
          f"phase={r.phase} failures={r.failures} writes={d.writes}")

    # ———— 6. 中途停止 ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    r.notify_stop()
    check("6a 停止立即结束", r.phase == pr.HALTED and len(d.finished) == 1)
    check("6b 停止不写回 AI完成", d.writes_for(STATUS_AI_DONE) == [], f"{d.writes}")
    r.notify_stop("再来一次")  # 幂等
    check("6c notify_stop 幂等", len(d.finished) == 1)
    d.finish_node(0)
    pump()
    check("6d 停止后迟到回调无副作用",
          d.writes_for(STATUS_AI_DONE) == [] and len(d.launches) == 1, f"{d.writes}")

    # ———— 6e-6l. RUNNING 空隙内停止（第二个死锁，勿回退）————
    # RUNNING 不等于「没人在跑」：start() 之后、_launch_current 被 singleShot 触发之前，
    # 以及 _on_node_finished 把 phase 置回 RUNNING 之后都是它的窗口。此处只置
    # _stop_requested 而不收尾，被排队的 _launch_current 会直接 return →
    # phase 永远停在 RUNNING、finished 永不发、is_active 永远为真。
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    check("6e start() 后、首个节点启动前 phase 是 RUNNING（停止窗口存在）",
          r.phase == pr.RUNNING and r.is_active is True, f"phase={r.phase}")
    r.notify_stop("用户已停止")
    check("6f RUNNING 窗口内停止 → 立即收尾，不锁死在 RUNNING",
          r.phase == pr.HALTED and len(d.finished) == 1,
          f"phase={r.phase} finished={d.finished}")
    check("6g 窗口内停止后 is_active 为假（▶ 守卫不再被永久拦住）",
          r.is_active is False)
    check("6h 被排队的 _launch_current 不再启动节点",
          pump() >= 1 and d.launches == [], f"{d.launches}")
    r.notify_stop()
    check("6i RUNNING 窗口内停止幂等（finished 仍只 1 条）", len(d.finished) == 1)

    # 节点与节点之间的空隙（每个节点边界都会出现）
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(0)
    check("6j 节点完成、下一个启动之前 phase 也是 RUNNING（逐节点复现）",
          r.phase == pr.RUNNING and d.writes_for(STATUS_AI_DONE) == [("A", STATUS_AI_DONE)],
          f"phase={r.phase}")
    r.notify_stop("用户已停止")
    check("6k 节点空隙内停止 → 收尾",
          r.phase == pr.HALTED and len(d.finished) == 1,
          f"phase={r.phase} finished={d.finished}")
    pump()
    check("6l 空隙内停止后不再启动下一个节点",
          len(d.launches) == 1 and d.writes_for(STATUS_AI_DONE) == [("A", STATUS_AI_DONE)],
          f"launches={d.launches} writes={d.writes}")

    # ———— 7. 重复 finished ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    cb = d._callback
    d.finish_node(0)
    pump()
    if cb is not None:
        cb(0, "")  # 同一个节点的回调再来一次
    pump()
    check("7a 重复 finished 只推进一次",
          d.writes_for(STATUS_AI_DONE) == [("A", STATUS_AI_DONE)]
          and [x[0] for x in d.launches] == ["A", "B"],
          f"writes={d.writes} launches={[x[0] for x in d.launches]}")

    # ———— 8. 写回失败 ————
    d = FakeDriver(chart_of(CHAIN3), write_back_ok=False)
    r = d.build()
    r.start()
    pump()
    d.finish_node(0)
    pump()
    check("8a 写回失败即 halt", r.phase == pr.HALTED)
    check("8b halt 原因为写回失败", d.finished and "写回失败" in d.finished[-1][0],
          f"{d.finished}")
    check("8c 写回失败不再 launch", len(d.launches) == 1)

    # ———— 9. 陈旧计划（指纹变化） ————
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(0)
    d._fingerprint = "fp2"   # 节点 1 跑完，用户改了该流水线围栏
    pump()
    check("9a 指纹变化后不再 launch", [x[0] for x in d.launches] == ["A"])
    check("9b 指纹变化的 halt 原因含「变更」",
          d.finished and "变更" in d.finished[-1][0], f"{d.finished}")

    # ———— 10. 切步骤（写回已文档级，步骤守卫已删） ————
    # 旧语义（切步骤 → halt）随文档级写回一并删除：写回到 ScheduleEditor
    # set_flow_node_status 后，变化落在哪个步骤就写哪个步骤的盘上文本，用户切走
    # 步骤不再需要中止流水线（跨步骤并发跑的既定边界就此打开）。
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(0)   # 假装期间用户切了步骤：执行器已无从感知，也不需要感知
    pump()
    check("10a 切步骤后照常写回（文档级）",
          [w[0] for w in d.writes_for(STATUS_AI_DONE)] == ["A"], f"{d.writes}")
    check("10b 不 halt、流水线继续", r.phase in (pr.RUNNING, pr.WAITING))
    check("10c 继续 launch 下一个", [x[0] for x in d.launches] == ["A", "B"],
          f"{[x[0] for x in d.launches]}")
    d.finish_node(0)
    pump()
    d.finish_node(0)
    pump()
    check("10d 全链跑完正常收尾", d.finished and d.finished[-1][1] is True,
          f"{d.finished}")
    # 源码守卫：步骤键机制整体删除（执行器不再感知编辑步骤）
    src = inspect.getsource(pr)
    check("10e 执行器源码无步骤键守卫", "step_key" not in src)
    check("10f 执行器守卫只剩指纹", "_read_fingerprint" in src)

    # ———— 11. 预检未通过 ————
    d = FakeDriver(chart_of(CHAIN3), check_ok=False)
    r = d.build()
    r.start()
    pump()
    check("11a 预检不过零次 launch", d.launches == [])
    check("11b 预检不过立即 halt", r.phase == pr.HALTED)

    # ———— 12. build_node_plan ————
    plans, skips = pr.build_node_plan(chart_of(CHAIN3))
    check("12a 计划按声明顺序无重复",
          [p.id for p in plans] == ["A", "B", "C"] and len(plans) == 3, f"{[p.id for p in plans]}")
    check("12b 序号 1-based", [p.order for p in plans] == [1, 2, 3])
    check("12c 无可跳过项", skips == [], f"{skips}")

    cyclic = chart_of("graph TD\n[ ] A: 一\n[ ] B: 二\nA --> B\nB --> A\n")
    plans, _ = pr.build_node_plan(cyclic)
    check("12d 含环图能终止且无重复",
          sorted(p.id for p in plans) == ["A", "B"] and len(plans) == 2,
          f"{[p.id for p in plans]}")

    # 起跑后重复 start() 幂等
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    r.start()
    pump()
    check("12e 重复 start 幂等", len(d.launches) == 1)

    # is_active / label
    d = FakeDriver(chart_of(CHAIN3, name="我的流程"))
    r = d.build()
    check("12f label 用流水线名", r.label == "我的流程", r.label)
    check("12g 起跑前 is_active 为假", r.is_active is False)
    r.start()
    pump()
    check("12h 在飞时 is_active 为真", r.is_active is True)

    # ———— 13. 真实耦合回归：写回会改文档，指纹读的就是同一份文档 ————
    from core.md_plugins.flowchart_ai import (
        find_flow_state_status, find_flowchart_by_name, flow_fence_fingerprint,
        structure_body, update_flow_state_in_text,
    )

    # 真实形态：定义围栏 + 任务卡片（```tasklist 载体）里的 @FLOW 与状态清单。
    # 载体用 **4 反引号**（程序在插入清单块时会把载体加宽到 N+1，见 core.md_plugins.task_list
    # 的 widen_tasklist_carrier_at）——3 反引号载体装 3 反引号清单会被提前截断。
    FENCE_DOC = """# 步骤

````tasklist
清单
- [ ] 任务甲

  @FLOW 回归流程

  ```flow_status { name: "回归流程", task: "任务甲" }
  - [ ] A
  - [ ] B
  - [ ] C
  ```
````

```flowchart_ai { name: "回归流程" }
[] A: 第一步
[] B: 第二步
[] C: 第三步
A --> B --> C
```
"""

    # 13A：纯函数层 —— structure_body 只抹平状态，其余逐字保留
    base = "[] A: 内容\nA --> B\n"
    check("13a1 状态变化后结构指纹不变",
          structure_body("[] A: 内容\nA --> B\n").replace("[]", "[🤖]")
          == structure_body("[🤖] A: 内容\nA --> B\n").replace("[]", "[🤖]")
          and flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\n```', "f")
          == flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[🤖] A: 内容\n```', "f"),
          "状态字符不得参与结构指纹")
    check("13a2 无括号↔有括号同样不改变指纹",
          flow_fence_fingerprint('```flowchart_ai { name: "f" }\nA: 内容\n```', "f")
          == flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[▶] A: 内容\n```', "f"))
    check("13a3 内容变化 → 指纹变化",
          flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\n```', "f")
          != flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 改过了\n```', "f"))
    check("13a4 加节点 → 指纹变化",
          flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\n```', "f")
          != flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\n[] B: 新\n```', "f"))
    check("13a5 改边 → 指纹变化",
          flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\nA --> B\n```', "f")
          != flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: 内容\nA --> C\n```', "f"))
    check("13a6 代码围栏内的伪定义行原样保留（不归一化）",
          "```\n[] A: x\n```" not in structure_body("```\nA: x\n```")
          and "A: x" in structure_body("```\nA: x\n```"),
          f"{structure_body('```\nA: x\n```')!r}")
    check("13a7 结构指纹找不到该名时返回空串",
          flow_fence_fingerprint('```flowchart_ai { name: "f" }\n[] A: x\n```', "别的") == "")
    # 13a8：写**调用处清单**（状态的新家）不动定义结构 → 指纹必须不变。
    # 这是上一轮那个 bug 的同款回归：写回自己把计划判过期。
    _fp_src = ('```flowchart_ai { name: "回归流程" }\n[] A: 内容\nA --> B\n```\n'
               "\n@FLOW 回归流程\n\n"
               '```flow_status { name: "回归流程", task: "任务甲" }\n- [ ] A\n- [ ] B\n```\n')
    check("13a8 写调用处清单不改变定义结构指纹",
          flow_fence_fingerprint(
              update_flow_state_in_text(_fp_src, "回归流程", "任务甲", "A", "done"),
              "回归流程")
          == flow_fence_fingerprint(_fp_src, "回归流程"))

    # 13B：整机 —— 真实写回 + 真实指纹作用在同一份文档上，三个节点必须跑完
    doc = {"text": FENCE_DOC}
    real_launches = []
    real_finished = []
    slot = {"cb": None}

    def _read_status(node_id):
        return find_flow_state_status(doc["text"], "回归流程", node_id, "任务甲")

    def _real_write_back(node_id, status):
        updated = update_flow_state_in_text(
            doc["text"], "回归流程", "任务甲", node_id, status)
        if updated == doc["text"]:
            return False
        doc["text"] = updated
        return True

    def _real_launch(plan, prompt, on_finished):
        real_launches.append((plan.id, prompt))
        slot["cb"] = lambda code, err='': on_finished(code, err, accepted_pipeline_result(prompt))

    def _real_finish(code, error_text=""):
        cb, slot["cb"] = slot["cb"], None
        if cb is not None:
            cb(code, error_text)

    r13 = pr.PipelineRunner(
        find_flowchart_by_name(doc["text"], "回归流程"),
        compose=lambda plan: f"PROMPT<{plan.id}>",
        launch=_real_launch,
        write_back=_real_write_back,
        read_fingerprint=lambda: flow_fence_fingerprint(doc["text"], "回归流程"),
        log=lambda t: None,
        finished=lambda reason, ok: real_finished.append((reason, ok)),
    )
    r13.start()
    pump()
    # 节点 A 在飞：此刻文档里 A 必须已是「正在进行」
    check("13b1 launch 时就把当前节点写成「正在进行」",
          _read_status("A") == STATUS_IN_PROGRESS,
          f"A={_read_status('A')}")
    check("13b2 提示词是在写「正在进行」之后组的",
          real_launches and real_launches[0][1].startswith("PROMPT<A>\n")
          and 'pipeline_result' in real_launches[0][1])
    _real_finish(0)
    pump()
    check("13b3 节点 A 完成写回 AI完成",
          _read_status("A") == STATUS_AI_DONE,
          f"A={_read_status('A')}")
    # ↓↓ 关键：写回改了围栏正文，但下一个节点必须照常起（曾经在这里中止）
    check("13b4 状态写回后下一个节点照常启动（不再「计划已过期」）",
          [x[0] for x in real_launches] == ["A", "B"], f"{[x[0] for x in real_launches]}")
    check("13b5 每节点 launch 时写「正在进行」",
          _read_status("B") == STATUS_IN_PROGRESS,
          f"B={_read_status('B')}")
    _real_finish(0)
    pump()
    _real_finish(0)
    pump()
    check("13b6 三个节点全部跑完（DONE，非 HALTED）",
          r13.phase == pr.DONE and [x[0] for x in real_launches] == ["A", "B", "C"],
          f"phase={r13.phase} launches={[x[0] for x in real_launches]}")
    check("13b7 三节点最终都是 AI完成",
          [_read_status(n) for n in ("A", "B", "C")]
          == [STATUS_AI_DONE] * 3,
          f"{[_read_status(n) for n in ('A', 'B', 'C')]}")
    check("13b8 结束原因不含「过期」",
          real_finished and "过期" not in real_finished[-1][0], f"{real_finished}")

    # 13C：结构性改动仍须让计划过期（守卫没被削弱）
    doc2 = {"text": FENCE_DOC}
    slot2 = {"cb": None}
    r13c = pr.PipelineRunner(
        find_flowchart_by_name(doc2["text"], "回归流程"),
        compose=lambda plan: f"PROMPT<{plan.id}>",
        launch=lambda plan, prompt, cb: slot2.__setitem__("cb",
            lambda code, err='': cb(code, err, accepted_pipeline_result(prompt))),
        write_back=lambda node_id, status: True,
        read_fingerprint=lambda: flow_fence_fingerprint(doc2["text"], "回归流程"),
        log=lambda t: None,
        finished=lambda reason, ok: None,
    )
    r13c.start()
    pump()
    doc2["text"] = doc2["text"].replace("[] B: 第二步", "[] B: 用户改写了内容")
    slot2["cb"](0, "")
    pump()
    check("13c 用户改内容仍触发「计划已过期」",
          r13c.phase == pr.HALTED, f"phase={r13c.phase}")

    # ———— 14. 状态回传接线（源码断言） ————
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _src(rel):
        import io
        with io.open(os.path.join(_root, rel), encoding="utf-8") as f:
            return f.read()

    runner_src = _src(os.path.join("ui", "pipeline_runner.py"))
    sw_src = _src(os.path.join("ui", "start_work.py"))
    ed_src = _src(os.path.join("ui", "components", "schedule_editor.py"))
    fc_src = _src(os.path.join("core", "md_plugins", "flowchart_ai.py"))

    check("14a 执行器 launch 前写「正在进行」",
          "self._write_back(plan.id, STATUS_IN_PROGRESS)" in runner_src
          and runner_src.index("self._write_back(plan.id, STATUS_IN_PROGRESS)")
          < runner_src.index("prompt = self._compose(plan)"))
    check("14b 执行器 launch 写回失败不中止（仅记一行）",
          "状态已是「正在进行」，无需改写" in runner_src
          and "STATUS_AI_DONE" in runner_src)
    check("14c 指纹改用结构体（状态不计入）",
          "hashlib.sha1(structure_body(body).encode(\"utf-8\")).hexdigest()" in fc_src)
    check("14d 编辑器有程序化任务状态写回入口 set_task_status",
          "def set_task_status(" in ed_src and 'step_title: str = ""' in ed_src
          and "toggle_task_status_in_text(text, title, status)" in ed_src)
    check("14e 下拉框复用 set_task_status（不写平行实现）",
          "if self.set_task_status(title, status):" in ed_src)
    check("14f start_work 起跑时回传任务「正在进行」",
          "if pr.task_title and self.editor.set_task_status(\n"
          "            pr.task_title, STATUS_IN_PROGRESS, step_title=pr.origin_step\n        ):" in sw_src)
    check("14g start_work 全部完成时原子回传「AI完成 + AI 结论」",
          "self.editor.set_task_ai_result(" in sw_src
          and "pr.task_title, conclusion, step_title=pr.origin_step" in sw_src
          and "pr.final_result or reason" in sw_src)
    check("14h 中断时保持「正在进行」（不谎报 AI完成）",
          "if ok and pr.task_title:" in sw_src)
    check("14i 绑定任务用与 AI 投递同一套解析",
          "find_task_for_flow(tasks, chart.name or \"\")" in sw_src
          and "parse_task_sections(text) + parse_tasklist_fences(text)" in sw_src)
    check("14j 任务标题按流水线实例持有，面板上不留单值字段",
          # 同项目多条流水线并发（勿回退）：单值字段会让第一条的任务标题被第二条
          # 覆盖 → set_task_status(别人的标题, ...)。这里断言它彻底消失。
          not any(f"self.{n}" in sw_src for n in (
              "_pipeline_task_title", "_pipeline_prev_result",
              "_pipeline_system_prompt", "_pipeline_runner"))
          and "self._pipelines: dict[str, PipelineRun] = {}" in sw_src)
    check("14k 无可跑节点时不置「正在进行」（否则任务永远挂在进行中）",
          "self._pipeline_bound_task_title(chart) if build_node_plan(chart)[0] else \"\"" in sw_src)
    check("14l 空计划判定复用执行器的 build_node_plan（不另写一份跳过规则）",
          "from ui.pipeline_runner import PipelineRunner, build_node_plan" in sw_src)
    # —— 状态下沉到 @FLOW 调用处后的接线（勿回退）——
    check("14m 写回带上 (chart_name, task_title) 两个定位维度",
          "node_id, status, pr.chart_name, pr.task_title" in sw_src)
    # The initial read-only executor check can inspect state before the user authorizes a run.
    launch_src = sw_src.split("def _start_flow_run(", 1)[1].split("\n    def ", 1)[0]
    check("14n ▶ 起跑先物化调用处清单，再取状态覆盖 chart",
          "self.editor.materialize_flow_state(name, task_title)" in launch_src
          and launch_src.index("materialize_flow_state(name, task_title)")
          < launch_src.index("state = find_flow_state(")
          and "chart = apply_flow_state(chart, state)" in launch_src)
    check("14o 执行器用**覆盖后的 chart** 建（跳过判定与块一致）",
          sw_src.index("chart = apply_flow_state(chart, state)")
          < sw_src.index("runner = PipelineRunner("))
    check("14p 任务标题优先取 ▶ 带来的，再回退 @FLOW 绑定",
          "task_title = task_title or (" in sw_src)
    check("14q 进度/结束回传按钮态也带任务标题（含 ⚠️ 部分通过态）",
          '"running", f"{done}/{total}", pr.task_title' in sw_src
          and 'state, detail = "warn", f"{len(failures)} 个节点未通过验收"' in sw_src
          and 'state, detail = "halted", reason' in sw_src
          and 'update_flow_pipeline_state(\n                pr.chart_name, state, detail, pr.task_title,' in sw_src)
    check("14r 流水线不进提示词（用户明确要求：本地执行的流程不投递）",
          "render_flowcharts_for_ai" not in sw_src)
    check("14r2 目标解析带任务标题（同名流水线点第二个 ▶ 不拿第一个的正文）",
          "task_title=pr.task_title" in sw_src)
    from core.md_plugins.prompt_context import task_prose
    check("14s 步骤正文剥离 flow_status 清单（宿主记账不进提示词）",
          task_prose('保留目标\n```flow_status flow | task\n- [▶] A\n```\n') == '保留目标')
    check("14t 编辑器写回落落 update_flow_state_in_text（exact 匹配，空键不挂带题块）",
          "update_flow_state_in_text(\n                text, chart_name, task_title, node_id, status, exact=True\n            )" in ed_src
          and "_write_document_transform(" in ed_src)
    check("14u 编辑器失败分支用 find_flow_state_status 复位下拉框",
          "find_flow_state_status(" in ed_src)
    check("14v 编辑器插入围栏前加宽载体",
          "self._widen_carrier_at_caret(text)" in ed_src)
    check("14w 执行器 write_back docstring 改为「调用块不存在」",
          "调用块不存在" in runner_src)

    # —— 文档级写回 + 步骤守卫删除（用户拍板「写回本来要求就是文档级写回」）——
    writers = [ed_src.split("def " + name + "(", 1)[1].split("\n    def ", 1)[0]
               for name in ("set_task_status", "set_task_followup", "set_task_ai_result", "set_flow_node_status")]
    check("14w2 写回公共底座 _write_document_transform（任务、追问、结论和节点状态共用）",
          "def _write_document_transform(" in ed_src
          and all("self._write_document_transform(" in writer for writer in writers)
          and "def slice_step_text(self, title: str) -> str | None:" in ed_src)
    check("14w3 执行器/宿主不再感知编辑步骤（step-key 守卫已删）",
          "read_step_key" not in runner_src and "read_step_key" not in sw_src)
    check("14w4 目标解析按起跑步骤切片（origin_step + _pipeline_goal_text）",
          "origin_step: str = \"\"" in sw_src
          and "def _pipeline_goal_text(self, pr: PipelineRun) -> str:" in sw_src
          and "self._pipeline_goal_text(pr)," in sw_src
          and "self.editor.slice_step_text(pr.origin_step)" in sw_src)
    check("14w5 写回定向起跑步骤（step_title 全链贯通，跨步骤并发不写错块）",
          # 整文档首处命中在「两条同键 (名, "") 清单分属两个步骤」时会写错块：
          # 三个写回调用点都带 step_title=origin_step，编辑器按目标步骤切段
          sw_src.count("step_title=pr.origin_step") == 3
          and "step_title: str = \"\"" in ed_src
          and all('step_title: str = ""' in writer and 'step_title=step_title' in writer for writer in writers)
          and "def _locate_title_range(self, lines: list[str], title: str)" in ed_src)
    check("14w6 根级（level 0）不记站点/起跑步骤（与旧版两参哈希一致）",
          # 根级文档没有步骤标题可定位：站点/origin 保持 ""，否则根级散文运行的
          # store 文件夹被换新哈希（存量孤儿）+ 写回定位不到标题而假失败
          "if step is not None and step.level > 0 else ''" in sw_src
          and "_displayed_step_title(self.editor)" in launch_src
          and 'if start_step is not None and start_step.level > 0 else ""' in sw_src)

    # —— 同项目多条流水线并发（用户报的 bug：两个任务同时执行，输出冲突）——
    check("14x 守卫收窄到同一调用处（不同任务放行）",
          # 以前是「全局只允许一条流水线」——那正是挡住用户诉求的那一行
          "self._find_pipeline(name, task_title, site_step)" in sw_src
          and "existing.runner.is_active" in sw_src
          and "⛔ 已有流水线在执行中" not in sw_src)
    check("14y 删掉「AI 在跑就不许起流水线」的全局守卫",
          # per-run client key 之后它不再必要（并发 run 不再互相 kill）
          "self.ai_assistant.is_running()" not in sw_src)
    check("14z 调用处身份 = (流水线名, ▶ 带来的原始任务标题, 站点) 三元组",
          "def _find_pipeline(\n        self, chart_name: str, task_title: str, site_step: str = \"\"\n    )" in sw_src
          and "if pr.site == site:" in sw_src
          and "site=((name or \"\").strip(), (task_title or \"\").strip(), store_site)" in sw_src)
    check("14aa 执行器回调经 partial 前置实例（pipeline_runner 协议不变）",
          "compose=functools.partial(self._pipeline_compose, pr)" in sw_src
          and "finished=functools.partial(self._on_pipeline_finished, pr)" in sw_src
          and "write_back=functools.partial(self._pipeline_write_back, pr)" in sw_src
          and "launch=functools.partial(self._pipeline_launch, pr)" in sw_src)
    check("14ab 每个回调首参是实例、绝不读面板级字段",
          "def _pipeline_compose(self, pr: PipelineRun, plan) -> str:" in sw_src
          and "def _pipeline_write_back(self, pr: PipelineRun, node_id: str, status: str) -> bool:"
          in sw_src
          # 空结论不清空 prev_result（失败 run 的空 on_result 先到，清空会丢前序
          # 上下文——「会话过长自动重跑」依赖它）。旧可执行形态是 8 空格缩进的
          # 独立行（docstring 里的「勿改回」引用不算）。
          and "\n        if result:\n            pr.prev_result = result" in sw_src
          and "\n        pr.prev_result = result or \"\"" not in sw_src
          and "len(pr.runner.plans)" in sw_src
          and "pr.final_result = result" in sw_src)
    check("14ac 残留执行器自愈（不必重开项目 Tab）",
          'existing.runner.notify_stop("检测到残留执行器，已复位")' in sw_src
          and "def _any_run_alive(self, exclude_pid: str = \"\") -> bool:" in sw_src)
    check("14ah 节点间隙算「在飞」（否则第二条流水线抢走主线会话）",
          # _handle_ai_finished 先 remove_client 摘掉本节点 client，下一个节点要等
          # QTimer.singleShot 才起 —— 这个窗口里注册表是空的，但流水线还在跑。
          # 少算这一档，紧跟着起跑的第二条会被判成「项目空闲」→ resume 同一条
          # session_id → 会话锁冲突 + 输出串台（用户报的 bug）。
          "if pr.local_job or pr.runner.is_between_nodes:" in sw_src
          # 自愈判定必须能排除被检查的那条，否则它在间隙里自己判自己「在飞」
          and "self._any_run_alive(exclude_pid=existing.pid)" in sw_src
          and "if existing.local_job or existing.runner.is_between_nodes or self._any_run_alive(exclude_pid=existing.pid):"
          in sw_src)
    # is_between_nodes 的**本体**：用真的 PipelineRunner 逐相位核
    _r = pr.PipelineRunner(
        chart_of(CHAIN3),
        compose=lambda plan: "", launch=lambda plan, p, cb: None,
        write_back=lambda nid, st: True,
        read_fingerprint=lambda: "fp",
    )
    between = []
    active = []
    for phase in (pr.IDLE, pr.RUNNING, pr.WAITING, pr.HALTED, pr.DONE):
        _r.phase = phase
        between.append(_r.is_between_nodes)
        active.append(_r.is_active)
    check("14ai is_between_nodes 就是 phase == RUNNING",
          between == [False, True, False, False, False], str(between))
    check("14ai2 节点间隙（RUNNING）同时算「在跑」（is_active）",
          active == [False, True, True, False, False], str(active))
    _r.deleteLater()
    check("14ad stop_pipeline 按实例、None = 全部，且先取快照再遍历",
          # notify_stop 可能同步触发 finished 回调（进而 pop 本字典）
          "def stop_pipeline(self, reason: str = \"用户已停止\", pid: str | None = None)"
          in sw_src
          and "for pr in list(self._pipelines.values()):" in sw_src)
    check("14ae 运行态按钮计数制（A 结束不注销还在跑的 B）",
          "pr.pid, scope=pr.run_options.get('_assistant_scope', ('source', pr.analysis_owner))" in sw_src
          and "self.ai_assistant.remove_run(pr.pid)" in sw_src
          and "token = self._next_ai_token()" in sw_src
          and "self.ai_assistant.set_running(" not in sw_src)
    check("14af 普通 run 也带分组表头（并发时能分辨谁是谁）",
          "run_label=self._plain_run_label(clean_prompt)" in sw_src
          and 'run_label=f"{pr.chart_name} · {plan.id}"' in sw_src
          and "run_label=run_label," in sw_src)
    check("14ag 流水线实例被面板持有（跑一半不被 GC）",
          "self._pipelines[pr.pid] = pr" in sw_src
          and "self._pipelines.pop(pr.pid, None)" in sw_src)

    # ———— 15. 会话过长自愈：session_reset 重置会话重跑同一节点（勿回退）————
    # 用户报的 bug：会话失败（如超出最大上下文长度）后只能手动删 session.txt。
    # 修复 = 错误文本随 on_finished(code, error_text) 全链路带出 + 执行器把
    # (node_id, error_text) 交给宿主的 session_reset 回调，返回 True 即重跑本节点。
    TOO_LONG = "API Error: 400 Prompt exceeds max length"

    def _reset_ok(node_id, error_text, seen=[]):
        seen.append((node_id, error_text))
        return True

    # 15a-15c：失败 + 过长 → 重置 → 同节点重跑 → 成功续完全程
    seen = []
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build(session_reset=lambda nid, err: _reset_ok(nid, err, seen))
    r.start()
    pump()
    d.finish_node(1, TOO_LONG)
    pump()
    check("15a 过长失败 + reset=True → 不 halt、同节点重跑",
          r.phase == pr.WAITING and [x[0] for x in d.launches] == ["A", "A"],
          f"phase={r.phase} launches={[x[0] for x in d.launches]}")
    check("15b reset 回调收到 (node_id, 错误文本)",
          seen == [("A", TOO_LONG)], f"{seen}")
    check("15c 重跑节点未推进 index（A 重跑、B 还没起）",
          r.index == 0, f"index={r.index}")
    d.finish_node(0)   # 重跑成功
    pump()
    d.finish_node(0)
    pump()
    d.finish_node(0)
    pump()
    check("15d 重跑成功后继续后续节点跑完",
          [x[0] for x in d.launches] == ["A", "A", "B", "C"] and r.phase == pr.DONE,
          f"{[x[0] for x in d.launches]} phase={r.phase}")
    check("15e 重试期间写回正常（A 两次进行中、AI完成恰每节点一次）",
          d.writes_for(STATUS_IN_PROGRESS)
          == [("A", STATUS_IN_PROGRESS)] * 2
          + [("B", STATUS_IN_PROGRESS), ("C", STATUS_IN_PROGRESS)]
          and d.writes_for(STATUS_AI_DONE)
          == [(n, STATUS_AI_DONE) for n in ("A", "B", "C")],
          f"{d.writes}")

    # 15f：同节点只自愈一次（新会话再失败 = 提示词本身过长，重跑无用）
    d = FakeDriver(chart_of(CHAIN3))
    calls = []
    r = d.build(session_reset=lambda nid, err: (calls.append(nid) or True))
    r.start()
    pump()
    d.finish_node(1, TOO_LONG)
    pump()
    d.finish_node(1, TOO_LONG)   # 新会话仍失败
    pump()
    check("15f 同节点只自愈一次，第二次失败记入失败清单并继续后续节点",
          r.phase == pr.WAITING and len(calls) == 1
          and [x[0] for x in d.launches] == ["A", "A", "B"]
          and len(r.failures) == 1 and r.failures[0][0] == "A",
          f"phase={r.phase} calls={calls} launches={d.launches} failures={r.failures}")

    # 15g：不同节点各自可自愈一次
    d = FakeDriver(chart_of(CHAIN3))
    calls = []
    r = d.build(session_reset=lambda nid, err: (calls.append(nid) or True))
    r.start()
    pump()
    d.finish_node(1, TOO_LONG)   # A 过长 → 重置重跑
    pump()
    d.finish_node(0)             # A 成功
    pump()
    d.finish_node(1, TOO_LONG)   # B 过长 → 重置重跑（不同节点，允许）
    pump()
    d.finish_node(0)             # B 成功
    pump()
    d.finish_node(0)             # C 成功
    pump()
    check("15g 不同节点各自可自愈一次",
          calls == ["A", "B"] and r.phase == pr.DONE
          and [x[0] for x in d.launches] == ["A", "A", "B", "B", "C"],
          f"calls={calls} phase={r.phase}")

    # 15h：reset 返回 False（非过长错误 / 新会话本就为空）→ 不重试，记失败并继续
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build(session_reset=lambda nid, err: False)
    r.start()
    pump()
    d.finish_node(1, "network error")
    pump()
    check("15h reset=False 不重试、记入失败并继续（不 halt）",
          r.phase == pr.WAITING and len(d.launches) == 2
          and len(r.failures) == 1 and "network error" in r.failures[0][1],
          f"phase={r.phase} launches={d.launches} failures={r.failures}")

    # 15i：错误文本进失败记录与 ⚠️ 日志（不再只有「退出码 1」）
    d = FakeDriver(chart_of(CHAIN3))
    r = d.build()
    r.start()
    pump()
    d.finish_node(1, TOO_LONG)
    pump()
    check("15i 错误摘要进失败记录与 ⚠️ 日志",
          bool(r.failures) and "exceeds max length" in r.failures[0][1]
          and any(l.startswith("⚠️") and "exceeds max length" in l for l in d.logs),
          f"failures={r.failures} logs={d.logs}")

    # 15j：on_finished 两参协议 + 错误文本全链路接线（源码断言）
    mw_src = _src(os.path.join("ui", "main_window.py"))
    check("15j on_finished(code, error_text) 全链路（RunState→main_window→执行器）",
          "rs.on_finished(code, rs.error_text)" in mw_src
          and "rs.error_text = text" in mw_src
          and "Callable[..., None]" in runner_src
          and "lambda code, err='', result='', _g=gen: self._on_node_finished(code, err, _g, result)" in runner_src
          and "on_finished(code, error_text, result[-1] if result else '')" in sw_src
          and "_cb(code, error_text)" in sw_src,
          "见 _handle_ai_error/_handle_ai_finished/pipeline_runner._launch_current/_finished_then_release")

    # 15k：宿主自愈回调接线（is_prompt_too_long 判定 + reset_session + 清 session_id）
    check("15k _pipeline_session_reset 接线（判定/重置/清 id）",
          "def _pipeline_session_reset(self, pr: PipelineRun, node_id: str, error_text: str) -> bool:"
          in sw_src
          and "if not is_prompt_too_long(error_text or \"\"):" in sw_src
          and "flow_run_store.reset_session(" in sw_src
          and "session_reset=functools.partial(self._pipeline_session_reset, pr)" in sw_src
          and '提示手删' not in sw_src)

    # 15l：停止路径修复（非阻塞 + 强杀升级 + 重启会话通知执行器，源码断言）
    asst_src = _src(os.path.join("ui", "components", "ai_assistant.py"))
    client_src = _src(os.path.join("core", "ai_module", "claude", "client.py"))
    _stop_body = (asst_src.split("def _stop_ai", 1)[1].split("def _on_stop_done", 1)[0]
                  if "def _stop_ai" in asst_src else "")
    _stop_pre = _stop_body.split("def _do_stop", 1)[0]   # _stop_ai 体内、_do_stop 闭包之前
    check("15l 停止非阻塞（run_stopped 同步发、实际停走后台线程）",
          "threading.Thread(target=_do_stop, daemon=True).start()" in asst_src
          and "self.run_stopped.emit()" in asst_src
          and "stop_claude(key)" not in _stop_pre
          and "force_kill_claude(key)" not in _stop_pre,
          "停止的实际调用必须在 _do_stop 后台线程里（UI 线程同步 join 会冻窗 ~10s）")
    _fk_body = (client_src.split("def force_kill", 1)[1].split("def is_running", 1)[0]
                if "def force_kill" in client_src else "")
    check("15m 💀 强杀真升级（跳过 interrupt 直接强断）",
          "def force_kill(self) -> bool:" in client_src
          and "_schedule_interrupt" not in _fk_body
          and "return self.stop()" not in _fk_body
          and "disconnected = self._force_disconnect()" in _fk_body,
          "强杀若只是 stop() 换皮，卡住时同样要吃满 2×5s join")
    check("15n 重启会话先停流水线（防虚假进度）",
          'self.stop_pipeline("AI 会话已重启")' in sw_src)

    print(f"\n===== pipeline_runner: {PASSED} passed, {FAILED} failed =====")
    if FAILED:
        sys.exit(1)


if __name__ == "__main__":
    main()
