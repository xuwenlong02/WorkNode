# -*- coding: utf-8 -*-
"""验证：同一条流水线被**两个任务**引用、先后点两颗 ▶ —— 端到端回归。

这是用户报的 bug 的可执行复现（勿删）：

> 当第一个任务在执行时，点击第二个任务开始，却把第一个给停止了，但是状态还是
> 运行状态。第二个显示正在执行，但是输出却是第一个的执行结果，不知道是会话串了，
> 还是执行的确实是第一个任务。

裸稿文档（两个 ```tasklist``` 项各带自己的 ```flow_status``` 清单）：
T1「按流程完成flutter_2d_amap」与 T2「按流程完成flutter_app_icon_changer」都
``@FLOW`` 同一条「适配测试流程」，`(名, 任务标题)` 是二维选择器 → 两个互不相干的
调用处，**允许并发**（CLAUDE.md #18）。

断言的**根因**（会话被抢，不是守卫误判）：`_any_run_alive` 过去只看 client
注册表，而 ``MainWindow._handle_ai_finished`` 的 finally 先 ``remove_client`` 摘掉
本节点 client、下一个节点要等 ``QTimer.singleShot(0)`` 才起 —— **节点间隙**里注册表
是空的但流水线还在跑。紧跟着起跑的第二条于是被判成「项目空闲」、``_holds_session()``
返回 True → resume 与第一条**同一个 session_id** → CLI 会话锁冲突 + 两条流水线共用
同一份会话历史（「输出却是第一个的」）。

与 ``scripts_verify_session_mainline.py`` 的分工：那边用**假 runner** 单测
``_any_run_alive`` 本身；这边用**真的** `_on_flow_run_requested` + 真的
`PipelineRunner` + 真的 ``core`` 写回函数跑完整链路，验的是接线与隔离。

第二个回归（§2b）：用户报「点的是第二个任务的 ▶，任务提示词里出现的都是
第一个任务的提示词」——`_pipeline_compose` 组目标时必须把 `pr.task_title`
传给 `resolve_pipeline_goal`（按**标题**命中点击的那个任务），只按流水线名
取「首个 @FLOW 绑定任务」会永远拿到 T1 的正文。顺带断言：节点提示词不列
完整流程、目标正文剥掉流水线围栏（流程定义/状态清单都不进提示词）。

三、**流水线独立会话持久化**（@FLOW 哈希文件夹，`core/flow_run_store`）：
- T1/T2 各自的 `.worknode/flow_runs/<hash>/` 文件夹（不同哈希），互不串会话；
- 节点间链式 resume：init 回传 id 经 sink 落盘 → 下一节点 resume 同一会话；
- 重启续跑：预置 session.txt + 前驱节点结论 → ▶ 时 resume 留存 id、
  `prev_result` 从盘上结论 seed；
- 定义指纹失配 → 只重置会话（结论保留）；
- 全程**不碰项目主线指针**（`project.session_id` 原样）。

四、**会话标题端到端**（§8）：任务标题作为会话标题（**纯展示、不进任何键**）——
起跑 `resolve_pipeline_session_title` 定一次 → PipelineRun 持有 → 每个节点
dispatch 带出 + 随 meta.json 落盘（`session_titles()` 重开项目复原标签名）。
任务绑定 → 任务标题；散文在 tasklist 载体 → 围栏标题行；散文无任务条目 →
起跑步骤标题。

**零真实 AI**（``_dispatch_ai_run`` 换成记录器）、**零 WebEngine**、**零事件循环**
（``pipeline_runner.QTimer`` 换成假件，``pump()`` 同步派发，绝不调 ``processEvents()``）。
"""
import json
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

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


# 假 QTimer 必须在 import pipeline_runner 之前塞进模块，让它绑定到假件
import ui.pipeline_runner as pr_mod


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


pr_mod.QTimer = _FakeQTimer

# 真件 _on_flow_run_requested 起跑时经 ui.source_analysis.manager_for 给每条流水线
# 建「查看AI分析」窗口（QDialog + 真 WebEngine）——离屏沙箱无 QApplication，建
# WebEngine 即原生中止（exit 127）。桩掉 manager：本脚本只测流水线链路与会话隔离。
import ui.source_analysis as _sa_mod


class _FakeAnalysisManager:
    def __init__(self, root):
        self.root = root

    def target(self, owner, title="", aliases=()):
        return self

    def append(self, owner, text):
        pass

    def show(self, owner):
        pass


_sa_mod.manager_for = _FakeAnalysisManager


def pump(limit=500):
    """同步派发排队的 singleShot。**绝不调 processEvents**（离屏沙箱会崩）。"""
    n = 0
    while _FakeQTimer.pending and n < limit:
        _FakeQTimer.pending.pop(0)()
        n += 1
    return n


from PyQt6.QtCore import QObject

from core.md_plugins import flowchart_ai as fa
from core.md_plugins import task_list as tl
from core.project.schedule_parser import normalize_title
import core.ai_module.flow_run_store as frs
import ui.start_work as sw
from ui.start_work import StartWorkPanel
from ui.components.schedule_editor import _HEADING_RE, _scan_heading_range


class _FakeClientRegistry:
    """client 注册表那一层（真 ``is_claude_running``）：只有这个被桩掉。

    真的 `_any_run_alive` 要在它**之上**跑 —— 把 `_any_run_alive` 自己桩掉等于把被测件
    替掉（本轮修 bug 时探针一度如此，导致修复后探针仍报错，白绕一圈）。
    """

    alive = False

    @classmethod
    def install(cls):
        cls._orig = sw.is_claude_running
        sw.is_claude_running = lambda key=None: cls.alive

    @classmethod
    def restore(cls):
        sw.is_claude_running = cls._orig


DOC = """## 适配补全

```flowchart_ai { name: "适配测试流程" }
[🤖] 适配补全: 补全适配代码
[🤖] 修复文档: 修复文档
[🤖] CodeCheck: 跑 CodeCheck
[🤖] 提交修复: 提交修复
[▶] 黑盒测试: 黑盒测试
[ ] 问题修复: 修复问题
[] 同步用例: 同步用例

适配补全 --> 修复文档 --> CodeCheck --> 提交修复 --> 黑盒测试 --> 问题修复 --> 同步用例
```

#### 任务列表

````tasklist { name: "任务列表" }
- [▶] 按流程完成flutter_2d_amap
@FLOW 适配测试流程
```flow_status { name: "适配测试流程", task: "按流程完成flutter_2d_amap" }
- [🤖] 适配补全
- [🤖] 修复文档
- [🤖] CodeCheck
- [🤖] 提交修复
- [▶] 黑盒测试
- [ ] 问题修复
- [] 同步用例
```
代码路径和库名： flutter_2d_amap

- [▶] 按流程完成flutter_app_icon_changer
代码路径: flutter_app_icon_changer
@FLOW 适配测试流程
```flow_status { name: "适配测试流程", task: "按流程完成flutter_app_icon_changer" }
- [▶] 适配补全
- [ ] 修复文档
- [ ] CodeCheck
- [ ] 提交修复
- [ ] 同步用例
- [ ] 黑盒测试
- [ ] 问题修复
```
````
"""

T1 = "按流程完成flutter_2d_amap"
T2 = "按流程完成flutter_app_icon_changer"
NAME = "适配测试流程"


# ----------------------------------------------------------------------
# 假件（**不桩任何被测方法**）
# ----------------------------------------------------------------------
class _FakePreview:
    def __init__(self):
        self.states = []          # [(name, state, detail, task)]

    def update_flow_pipeline_state(self, name, state, detail="", task_title=""):
        self.states.append((name, state, detail, task_title))

    def update_flow_node_status(self, *a, **k):
        pass


def _fake_locate_title_range(lines, title):
    """镜像真件 ``ScheduleEditor._locate_title_range``——直接委托真件的
    ``_scan_heading_range``（围栏感知：围栏里的 `#` 注释不是标题）。"""
    return _scan_heading_range(lines, title)


class _FakeEditor:
    """写回走**真的** core 函数，所以「改错块」会被如实暴露。

    镜像真件 ``ScheduleEditor`` 的**文档级**写回语义（§2g 跨步骤并发的前提）：
    - ``_doc`` = 盘上整份文档（None = 单步骤文档，编辑区即全文——§1-§7 场景）；
    - ``document_text()`` = 盘上全文 + 当前步骤区间换成编辑区内容
      （真件读盘，这里按 ``_doc`` 切段拼接；无步骤/根级/定位不到回落编辑区原文）；
    - ``set_task_status`` / ``set_flow_node_status`` 带 ``step_title``，两分支对齐
      真件 ``_write_document_transform``：目标 == 当前步骤 → 变换编辑区 +
      ``_fake_save``（编辑区内容拚回 ``_doc``，相当于 save() 写盘）；目标 ==
      其它步骤 → ``document_text`` 切出该步骤段变换后**整份写回 ``_doc``**
      （编辑区/预览不动）——两个步骤各有一条同键清单时，写回各落各的块。
    """

    def __init__(self, text, doc_text=None):
        self._text = text
        self._doc = doc_text            # None = 编辑区就是整份文档（单步骤）
        self.detail_preview = _FakePreview()
        self.current_step = None

    @property
    def editor_text(self):
        return self._text

    def document_text(self):
        if self._doc is None:
            return self._text
        step = self.current_step
        if step is None or step.level <= 0:
            return self._text            # 无步骤/根级：编辑区本就是全文（对齐真件）
        lines = self._doc.splitlines(keepends=True)
        start, end = _fake_locate_title_range(lines, step.title or "")
        if start < 0:
            return self._text            # 定位不到（真件回落 editor_text）
        if end < 0:
            end = len(lines)
        raw_lines = self._text.splitlines(keepends=True)
        if raw_lines and not raw_lines[-1].endswith("\n"):
            raw_lines[-1] += "\n"
        return "".join(lines[:start] + raw_lines + lines[end:])

    def slice_step_text(self, title):
        """镜像真件：按标题从 document_text 切某步骤文本（跨步骤 goal 取源用）。"""
        text = self.document_text()
        lines = text.splitlines(keepends=True)
        start, end = _fake_locate_title_range(lines, title)
        if start < 0:
            return None
        if end < 0:
            end = len(lines)
        return "".join(lines[start:end]).rstrip("\n")

    def _fake_save(self):
        """真件 save() 的等价物：编辑区内容写盘（当前步骤区间拚回整份文档）。"""
        if self._doc is None:
            return
        step = self.current_step
        if step is None or step.level <= 0:
            self._doc = self._text        # 根级：整份就是编辑区
            return
        lines = self._doc.splitlines(keepends=True)
        start, end = _fake_locate_title_range(lines, step.title or "")
        if start < 0:
            return
        if end < 0:
            end = len(lines)
        raw_lines = self._text.splitlines(keepends=True)
        if raw_lines and not raw_lines[-1].endswith("\n"):
            raw_lines[-1] += "\n"
        self._doc = "".join(lines[:start] + raw_lines + lines[end:])

    def _write_document_transform(self, transform, step_title=""):
        """镜像真件两分支：目标 == 当前步骤变换编辑区；其它步骤切段后整份写盘。"""
        step = self.current_step
        cur_title = (step.title or "").strip() if step is not None and step.level > 0 else ""
        target = (step_title or "").strip() or cur_title
        if target == cur_title:
            updated = transform(self._text)
            if updated == self._text:
                return False, None
            self._text = updated
            self._fake_save()
            return True, updated
        if self._doc is None:            # 真件：无盘上路径 → 宁可不写也不写错地方
            return False, None
        lines = self.document_text().splitlines(keepends=True)
        t_start, t_end = _fake_locate_title_range(lines, target)
        if t_start < 0:
            return False, None           # 目标步骤被改名/删除
        if t_end < 0:
            t_end = len(lines)
        seg = "".join(lines[t_start:t_end])
        new_seg = transform(seg)
        if new_seg == seg:
            return False, None
        self._doc = "".join(lines[:t_start]) + new_seg + "".join(lines[t_end:])
        return True, None

    def materialize_flow_state(self, chart_name, task_title=""):
        if fa.find_flow_state(self._text, chart_name, task_title, exact=True) is not None:
            return True
        chart = fa.find_flowchart_by_name(self.document_text(), chart_name)
        if chart is None or not chart.nodes:
            return False
        block = fa.build_flow_state_fence(
            chart_name, chart, task_title, fa.default_flow_state_entries(chart))
        new = fa.insert_flow_state_fence(self._text, chart_name, task_title, block)
        if new == self._text:
            return False
        self._text = new
        self._fake_save()
        return True

    def set_task_status(self, title, status, step_title=""):
        changed, _updated = self._write_document_transform(
            lambda text: tl.toggle_task_status_in_text(text, title, status),
            step_title=step_title,
        )
        return changed

    def set_task_ai_result(self, title, conclusion, step_title="", *, expected_task=None, on_rejected=None):
        return self.set_task_status(title, 'ai_done', step_title)

    def reset_flow_state(self, chart, task_title=""):
        self._write_document_transform(lambda text: fa.update_flow_state_entries(
            text, chart.name, task_title,
            fa.default_flow_state_entries(fa.reset_flow_progress(chart)), exact=True))
        return fa.find_flow_state(self._text, chart.name, task_title, exact=True) is not None

    def set_flow_node_status(self, node_id, status, chart_name="", task_title="",
                             step_title=""):
        changed, _updated = self._write_document_transform(
            # exact=True 对齐真件：""-键（散文）只命中无题块，不串到任务的带题块
            lambda text: fa.update_flow_state_in_text(
                text, chart_name, task_title, node_id, status, exact=True),
            step_title=step_title,
        )
        return changed


class _FakeSignal:
    def __init__(self):
        self.lines = []

    def emit(self, text):
        self.lines.append(text)

    def text(self) -> str:
        return "".join(self.lines)


class _FakeAssistant:
    def __init__(self):
        self.active = []

    def add_run(self, rid, *, scope=None, stop=None, stop_on_ui=False):
        self.active.append(rid)

    def remove_run(self, rid):
        if rid in self.active:
            self.active.remove(rid)

    def get_input(self):
        return ""


class _FakeProject:
    def __init__(self, local_path: str = ""):
        self.local_path = local_path
        self.session_id = "sess-main"


class _PanelStub(QObject):
    """把真的 `StartWorkPanel` 方法绑上来（不跑 __init__、不建任何控件）。

    ``PipelineRunner`` 的 parent 必须是 QObject，故本桩继承 QObject 并**真的**调一次
    ``QObject.__init__``（sip 对没跑过 __init__ 的 QObject 子类会把 isdeleted 判 True，
    那会让 `_ws_alive` 一类的守卫全数返回 False）。
    """

    # This suite starts after composer confirmation; popup gating has native UI tests.
    _on_flow_run_requested = StartWorkPanel._start_flow_run
    _find_pipeline = StartWorkPanel._find_pipeline
    _any_run_alive = StartWorkPanel._any_run_alive          # 被测件，勿桩
    _holds_session = StartWorkPanel._holds_session
    _pipeline_bound_task_title = StartWorkPanel._pipeline_bound_task_title
    _pipeline_goal_text = StartWorkPanel._pipeline_goal_text
    _pipeline_step_scope = StartWorkPanel._pipeline_step_scope
    _pipeline_compose = StartWorkPanel._pipeline_compose
    _pipeline_check_prompt = StartWorkPanel._pipeline_check_prompt
    _pipeline_launch = StartWorkPanel._pipeline_launch
    _cancel_pipeline_node = StartWorkPanel._cancel_pipeline_node
    _stop_pipeline_client = StartWorkPanel._stop_pipeline_client
    _pipeline_session_started = StartWorkPanel._pipeline_session_started
    _pipeline_session_reset = StartWorkPanel._pipeline_session_reset
    _seed_prev_result = StartWorkPanel._seed_prev_result
    _pipeline_node_result = StartWorkPanel._pipeline_node_result
    _pipeline_write_back = StartWorkPanel._pipeline_write_back
    _pipeline_log = StartWorkPanel._pipeline_log
    _on_pipeline_progress = StartWorkPanel._on_pipeline_progress
    _on_pipeline_finished = StartWorkPanel._on_pipeline_finished
    _new_pipeline_id = StartWorkPanel._new_pipeline_id

    def __init__(self, text, project_dir: str = "", doc_text=None):
        QObject.__init__(self)
        self._pipelines = {}
        self._pipeline_seq = 0
        self._force_new_session = False
        self._project = _FakeProject(project_dir)
        self.editor = _FakeEditor(text, doc_text=doc_text)
        self.ai_assistant = _FakeAssistant()
        self.ai_output_signal = _FakeSignal()
        self._workspace = type("W", (), {"key": r"/proj"})()
        # [(run_label, prompt, session_resume_id, session_sink, on_finished,
        #   session_title)]
        self.dispatched = []
        # 与 dispatched 同序的 on_result 回调（真实收尾顺序：先文本后码，测试里
        # 手动按这个顺序回调）
        self.result_cbs = []

    # —— 只桩会碰真 AI / 真项目的方法（输出分组、系统提示词、用量）——
    def _analysis_log(self, owner, text):
        # 真件经 ui.source_analysis 的 manager 落盘并弹窗；测试只关心横幅文本
        self.ai_output_signal.lines.append(text)

    def _branch_inherited_context(self):
        return "<branch-ctx>"

    def _build_system_prompt(self, *a, **k):
        return "SYS"

    def _active_curated(self):
        return None

    def _consume_pending_answers(self, prompt):
        pass

    def _finish_ai_run(self, result, label):
        pass

    def _dispatch_ai_run(self, prompt, system_prompt, title, commands, **kw):
        from tests.pipeline_completion_stub import accepted_pipeline_result
        def finished(code, error=''):
            if code == 0 and not error:
                kw['on_result'](accepted_pipeline_result(prompt))
            kw['on_finished'](code, error)
        self.dispatched.append(
            (kw.get("run_label"), prompt, kw.get("session_resume_id"),
             kw.get("session_sink"), finished,
             kw.get("session_title")))
        self.result_cbs.append(kw.get("on_result"))

    # —— 便捷 ——
    def pipes(self):
        return list(self._pipelines.values())

    def pipe_of(self, task_title):
        for pr in self._pipelines.values():
            if pr.site[1] == task_title:
                return pr
        return None

    def status(self, task, node):
        return fa.find_flow_state_status(self.editor.editor_text, NAME, task, node)

    def mark(self, title):
        for t in tl.parse_tasklist_fences(self.editor.editor_text):
            if t.title == title:
                return t.status
        return "?"


# ══════════════════════════════════════════════════════════════════
# 1. 两个调用处真的是两个 site（不是同名冲突）
# ══════════════════════════════════════════════════════════════════
states = fa.extract_flow_states(DOC)
check("裸稿解析出两个 flow_status 调用处", len(states) == 2, str(len(states)))
check("两个 site 不同（(名, 任务标题) 二维选择器）",
      {(s.name, s.task_title) for s in states} == {(NAME, T1), (NAME, T2)})
check("两个任务各被 tasklist 解析到、且都 @FLOW 同一流水线",
      [t.title for t in tl.parse_tasklist_fences(DOC)] == [T1, T2]
      and all(tl.parse_flow_ref(t.body) == NAME
              for t in tl.parse_tasklist_fences(DOC)),
      str([(t.title, tl.parse_flow_ref(t.body)) for t in tl.parse_tasklist_fences(DOC)]))
check("定义围栏只有一条（count_flowchart_name == 1）",
      fa.count_flowchart_name(DOC, NAME) == 1)


# ══════════════════════════════════════════════════════════════════
# 2. 第一条流水线在飞（节点在飞）时点 T2 的 ▶
# ══════════════════════════════════════════════════════════════════
TMP = tempfile.mkdtemp(prefix="wb_2pipes_")
_FakeClientRegistry.install()
try:
    panel = _PanelStub(DOC, os.path.join(TMP, "p2"))
    panel._on_flow_run_requested(NAME, T1)
    pump()
    p1 = panel.pipe_of(T1)
    check("T1 起跑：注册了一条流水线（独立会话模式，不碰项目主线指针）",
          p1 is not None and p1.session_id == "" and len(panel.pipes()) == 1
          and panel._project.session_id == "sess-main")
    check("T1 起跑：会话说明（本次新建，哈希文件夹）",
          "流水线独立会话：本次新建" in panel.ai_output_signal.text())
    check("T1 起跑：任务标记转「进行中」", panel.mark(T1) == "in_progress", panel.mark(T1))

    _FakeClientRegistry.alive = True          # ← 节点在飞
    t1_node_before = panel.status(T1, "黑盒测试")
    p1_ref = p1
    panel._on_flow_run_requested(NAME, T2)
    pump()

    check("T2 未被误拒（不同任务 = 不同调用处，允许并发）",
          "已在执行中" not in panel.ai_output_signal.text())
    check("T2 起跑：两条流水线并存", len(panel.pipes()) == 2, str(len(panel.pipes())))
    check("T2 也是独立会话（自己的哈希文件夹，不抢主线也不抢 T1 的会话）",
          panel.pipe_of(T2).session_id == ""
          and panel._project.session_id == "sess-main")
    check("T2 真的起了新 AI run（session_resume_id 空 = 新建、带 sink）",
          panel.dispatched[-1][2] == "" and panel.dispatched[-1][3] is not None,
          str(panel.dispatched[-1][2]))
    check("T1/T2 哈希文件夹不同（(名, 标题) 组合区分）",
          frs.run_folder(TMP, NAME, T1) != frs.run_folder(TMP, NAME, T2))

    # ════════════════════════════════════════════════════════════════
    # 2b. ★ 目标按**标题**命中（用户报的第二个 bug，勿删）：
    #     「我点击的是运行任务列表的第二个，但是实际运行的是第一个任务。
    #       它的任务提示词中出现的都是第一个任务的提示词。」
    #     成因：_pipeline_compose 调 resolve_pipeline_goal 时没传 task_title，
    #     目标按「首个 @FLOW 绑定任务」解析 → 永远拿到 T1 的正文。
    # ════════════════════════════════════════════════════════════════
    _p1, _p2 = panel.dispatched[0][1], panel.dispatched[-1][1]
    check("T1 的节点提示词用 T1 自己的目标（T1 正文在列）",
          "flutter_2d_amap" in _p1 and "代码路径和库名" in _p1, _p1[:200])
    check("★ T2 的节点提示词用 T2 自己的目标（不是 T1 的）",
          "flutter_app_icon_changer" in _p2 and "flutter_2d_amap" not in _p2,
          _p2[:300])
    check("★ 目标正文剥掉流水线围栏（定义/清单不进提示词）",
          "flow_status" not in _p2 and "flowchart_ai" not in _p2
          and "代码路径: flutter_app_icon_changer" in _p2, _p2[:300])
    check("★ 节点提示词不列完整流程（流程定义不投递）",
          "完整流程" not in _p2 and "问题修复" not in _p2 and "修复文档" not in _p2,
          _p2[:300])
    check("T1 的流水线实例原封不动（没被 stop / 没被摘）",
          panel.pipe_of(T1) is p1_ref and p1_ref.runner.is_active is True)
    check("T1 的清单状态未被 T2 起跑串改",
          panel.status(T1, "黑盒测试") == t1_node_before)
    check("T1 清单条目数不变（7 条，没被插进 T2 的）",
          len(fa.find_flow_state(panel.editor.editor_text, NAME, T1).entries) == 7)
    check("T2 用的是**自己那份**清单（7 条、独立于 T1）",
          len(fa.find_flow_state(panel.editor.editor_text, NAME, T2).entries) == 7)
    check("按钮状态按 (名, 任务) 分别推送（不串台）",
          {(s[0], s[3]) for s in panel.editor.detail_preview.states}
          == {(NAME, T1), (NAME, T2)},
          str(panel.editor.detail_preview.states))

    # ════════════════════════════════════════════════════════════════
    # 2d. ★ 独立会话的链式续接：sink 落盘 → 下一节点 resume 同一会话
    # ════════════════════════════════════════════════════════════════
    t1_sink = panel.dispatched[0][3]    # functools.partial(_pipeline_session_started, pr)
    t1_sink("sess-T1-001")
    check("★ sink 更新链上会话（pr.session_id）",
          panel.pipe_of(T1).session_id == "sess-T1-001")
    check("★ sink 落盘 session.txt（T1 自己的哈希文件夹）",
          frs.read_session_id(panel._project.local_path, NAME, T1) == "sess-T1-001")
    check("★ sink 落盘不串 T2 的文件夹",
          frs.read_session_id(panel._project.local_path, NAME, T2) == "")
    t1_sink("sess-T1-001")              # 同 id 再回传：幂等
    check("★ sink 同 id 幂等（链上 id 不变、留存说明只出一次）",
          panel.pipe_of(T1).session_id == "sess-T1-001"
          and panel.ai_output_signal.text().count("流水线会话已留存") == 1)
    panel.dispatched[0][4](0, "")       # T1 节点 1（黑盒测试）完成（码 + 错误文本）
    pump()                              # → T1 节点 2（问题修复）起跑
    check("★ T1 节点 2 resume 节点 1 留下的会话（链式续接）",
          panel.dispatched[-1][2] == "sess-T1-001", str(panel.dispatched[-1][2]))

    # ════════════════════════════════════════════════════════════════
    # 2c. ★ 用户报的原场景：**只点 T2**（T1 没在跑）——目标/提示词仍是 T2 的
    # ════════════════════════════════════════════════════════════════
    _FakeClientRegistry.alive = False
    solo = _PanelStub(DOC)
    solo._on_flow_run_requested(NAME, T2)
    pump()
    check("★ 只点 T2：目标按标题命中 T2（不是首个绑定的 T1）",
          "flutter_app_icon_changer" in solo.dispatched[0][1]
          and "flutter_2d_amap" not in solo.dispatched[0][1],
          solo.dispatched[0][1][:300])
    check("★ 只点 T2：T2 任务标记转「进行中」、T1 不被动",
          solo.mark(T2) == "in_progress" and solo.mark(T1) == "in_progress",
          f"{solo.mark(T1)}/{solo.mark(T2)}")  # T1 裸稿本来就是 [▶]
    # 源码守卫：_pipeline_compose 必须把 pr.task_title 传下去（丢了就复现 bug）
    _sw_src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "ui", "start_work.py"), encoding="utf-8").read()
    check("源码：_pipeline_compose 传 task_title=pr.task_title",
          "task_title=pr.task_title" in _sw_src)
    # 源码守卫：⛔ 横幅必须有着落——旧机制（ensure_ai_output_visible 拉回 AI 输出
    # 面板）已被 source_analysis 的「查看AI分析」窗口替代：横幅落 owner 专属窗口，
    # ⛔ 开头的行自动 show 弹出（面板被收起也看得到）。
    check("源码：⛔ 横幅落查看AI分析窗口并自动弹出（_analysis_log → manager.show）",
          "manager.show(owner)" in _sw_src and "startswith(('⛔'" in _sw_src)

    # ════════════════════════════════════════════════════════════════
    # 2e. ★ flowref 私有提示词（围栏正文 = 该调用处的「本次目标」，端到端）：
    #     用户原话「```flowref 内容``` 中间如果有内容，内容也是作为提示词的
    #     一部分。而且是私有提示词，不跟其他任务共享」——T2 的目标取 T2 引用
    #     围栏里的正文，T1 的正文与 T1 的私有提示都不得混入。
    # ════════════════════════════════════════════════════════════════
    DOC_PRIV = (
        "## 适配补全\n\n"
        "```flowchart_ai { name: \"适配测试流程\" }\n"
        "[ ] 适配补全: 补全适配代码\n"
        "[ ] 问题修复: 修复问题\n\n"
        "适配补全 --> 问题修复\n```\n\n"
        "#### 任务列表\n\n"
        "````tasklist { name: \"任务列表\" }\n"
        "- [ ] 按流程完成flutter_2d_amap\n"
        "```flowref { name: \"适配测试流程\" }\n"
        "T1 私有：只跑 flutter_2d_amap 的 List 组件\n"
        "```\n"
        "代码路径和库名： flutter_2d_amap\n\n"
        "- [ ] 按流程完成flutter_app_icon_changer\n"
        "```flowref { name: \"适配测试流程\" }\n"
        "T2 私有：只跑 flutter_app_icon_changer 的 Dialog 组件\n"
        "```\n"
        "代码路径: flutter_app_icon_changer\n"
        "````\n"
    )
    _FakeClientRegistry.alive = False
    priv = _PanelStub(DOC_PRIV, os.path.join(TMP, "p_priv"))
    priv._on_flow_run_requested(NAME, T2)
    pump()
    _pp = priv.dispatched[0][1]
    check("★ flowref 私有提示词成为 T2 的目标（端到端）",
          "T2 私有：只跑 flutter_app_icon_changer 的 Dialog 组件" in _pp, _pp[:300])
    check("★ 私有目标不带 T1 的私有提示（站点级隔离）",
          "T1 私有" not in _pp and "List 组件" not in _pp, _pp[:300])
    check("★ 私有提示词合并当前任务正文，正文只投递一次",
          _pp.count("代码路径: flutter_app_icon_changer") == 1, _pp[:300])
    check("★ 私有目标也不进流程定义（剥链照旧）",
          "flowchart_ai" not in _pp and "适配补全 -->" not in _pp, _pp[:300])
    priv2 = _PanelStub(DOC_PRIV, os.path.join(TMP, "p_priv2"))
    priv2._on_flow_run_requested(NAME, T1)
    pump()
    check("★ T1 端同样只拿 T1 自己的私有提示词",
          "T1 私有" in priv2.dispatched[0][1]
          and "T2 私有" not in priv2.dispatched[0][1]
          and "Dialog 组件" not in priv2.dispatched[0][1],
          priv2.dispatched[0][1][:300])
    check("★ 私有提示词站点也物化自己的清单（flowref 站点归属）",
          fa.find_flow_state(priv.editor.editor_text, NAME, T2) is not None,
          priv.editor.editor_text[:400])

    # ════════════════════════════════════════════════════════════════
    # 2f. ★ 跨步骤定义（真机 bug：second 项目报「找不到名为「适配测试流程」
    #     的流水线」）：定义围栏在 # 项目任务计划 步骤、flowref 在
    #     # 7. bluetooth_low_energy 步骤——步骤内查找必扑空，定义定位必须
    #     走整份文档（document_text），清单物化/写回仍落当前步骤。
    # ════════════════════════════════════════════════════════════════
    STEP7_TITLE = "# 7. bluetooth_low_energy"
    DOC_XDEF = (
        "# 项目任务计划 [正在进行]\n\n"
        "```flowchart {name: \"适配测试流程\", direction: \"TD\"}\n"
        "[ ] 适配补全: 补全适配代码\n"
        "[ ] 问题修复: 修复问题\n\n"
        "适配补全 --> 问题修复\n```\n\n"
        "## 步骤 1: 了解项目 [已完成]\n\n"
        "先看 README。\n\n"
        f"{STEP7_TITLE} [未开始]\n"
        "```gitbash\n"
        "cd bluetooth_low_energy\n"
        "git remote add gitcode https://gitcode.com/hxa-flutter/bluetooth_low_energy.git\n"
        "```\n\n"
        "```flowref { name: 适配测试流程 }\n"
        "```\n"
    )
    # 步骤 7 装进编辑区的文本（真件 = set_step 的区间切片，含标题行）
    _x7 = DOC_XDEF.index(STEP7_TITLE)
    STEP7_TEXT = DOC_XDEF[_x7:]
    check("2f 夹具自查：步骤切片里没有定义（跨步骤前提）",
          fa.find_flowchart_by_name(STEP7_TEXT, NAME) is None
          and fa.count_flowchart_name(STEP7_TEXT, NAME) == 0)
    check("2f 夹具自查：全文里定义恰一条",
          fa.count_flowchart_name(DOC_XDEF, NAME) == 1)

    _FakeClientRegistry.alive = False
    xdef = _PanelStub(STEP7_TEXT, os.path.join(TMP, "p_xdef"),
                      doc_text=DOC_XDEF)
    xdef.editor.current_step = type(
        "S", (), {"title": "7. bluetooth_low_energy", "level": 1,
                  "source_path": None})()
    xdef._on_flow_run_requested(NAME, "")     # 散文 flowref（▶ 不带任务标题）
    pump()
    check("★ 跨步骤定义不再报「找不到流水线」（步骤 7 的 ▶ 直接起跑）",
          "找不到名为" not in xdef.ai_output_signal.text()
          and "无法为任务" not in xdef.ai_output_signal.text(),
          xdef.ai_output_signal.text()[:300])
    check("★ 真的起跑了首个节点 run（chart 来自别的步骤）",
          len(xdef.dispatched) == 1, str(len(xdef.dispatched)))
    check("★ 节点提示词带流水线名与首节点（定义跨步骤可见）",
          NAME in xdef.dispatched[0][1] and "适配补全" in xdef.dispatched[0][1],
          xdef.dispatched[0][1][:200])
    check("★ 清单物化在当前步骤的编辑区（(名, \"\") 散文键）",
          fa.find_flow_state(xdef.editor.editor_text, NAME, "", exact=True)
          is not None,
          xdef.editor.editor_text[:400])
    _xpr = xdef.pipes()[0]
    # 步骤 7 装在编辑区起跑的散文运行：站点 = "7. bluetooth_low_energy"（第三维）
    check("★ 独立会话指纹 = 定义在**全文**里的结构指纹（非空，守卫不失明）",
          _xpr is not None and os.path.isfile(os.path.join(
              frs.run_folder(xdef._project.local_path, NAME, "",
                             "7. bluetooth_low_energy"),
              "fingerprint.txt")),
          "fingerprint.txt 缺失")
    with open(os.path.join(
            frs.run_folder(xdef._project.local_path, NAME, "",
                           "7. bluetooth_low_energy"),
            "fingerprint.txt"), encoding="utf-8") as f:
        check("★ 指纹内容与 flow_fence_fingerprint(全文) 一致",
              f.read() == fa.flow_fence_fingerprint(DOC_XDEF, NAME))
    xdef.dispatched[0][4](0, "")              # 首节点完成 → 写回当前步骤清单
    pump()
    check("★ 节点写回落当前步骤的 (名, \"\") 清单（第二个节点接着起跑）",
          fa.find_flow_state_status(
              xdef.editor.editor_text, NAME, "适配补全", "", exact=True
          ) == "ai_done"
          and len(xdef.dispatched) == 2,
          xdef.editor.editor_text[:400])

    # 源码守卫：定义定位/指纹必须走 document_text（回退成 editor_text 即复发）
    _sw_src2 = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "ui", "start_work.py"), encoding="utf-8").read()
    check("源码：count/find 定义定位走 doc_text（整份文档）",
          "count_flowchart_name(doc_text, name)" in _sw_src2
          and "chart = find_flowchart_by_name(doc_text, name)" in _sw_src2)
    check("源码：起跑指纹与 read_fingerprint 守卫同源整份文档（含预定义工作流合订）",
          len(re.findall(r"flow_fence_fingerprint\(\s*"
                         r"project_definition_document\(self\.editor\.document_text\(\)",
                         _sw_src2)) == 2
          and "flow_fence_fingerprint(self.editor.editor_text, name)" not in _sw_src2)
    _se_src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "ui", "components", "schedule_editor.py"),
        encoding="utf-8").read()
    check("源码：materialize_flow_state 定义查找走 definition_document（整份文档）",
          "find_flowchart_by_name(self.definition_document(), chart_name)" in _se_src)

    # —— 真件 document_text() 本体（真方法绑假件：盘上全文 + 当前步骤区间
    #    换成编辑区内容；不实例化 ScheduleEditor/Qt）——
    from ui.components.schedule_editor import ScheduleEditor as _SE

    class _FakeDetailEdit:
        def __init__(self, t):
            self._t = t

        def toPlainText(self):
            return self._t

    class _FakeSEditor:
        document_text = _SE.document_text
        _find_heading_range = _SE._find_heading_range

    _dt_dir = os.path.join(TMP, "doc_text")
    os.makedirs(_dt_dir, exist_ok=True)
    _dt_path = os.path.join(_dt_dir, "schedule.md")
    with open(_dt_path, "w", encoding="utf-8") as f:
        f.write(DOC_XDEF)
    _step7 = type("S", (), {"title": "7. bluetooth_low_energy", "level": 1,
                            "source_path": None})()

    _fe = _FakeSEditor()
    _fe.detail_edit = _FakeDetailEdit(STEP7_TEXT + "\n```flowref 附加上没存的改动\n")
    _fe._current_step = _step7
    _fe._schedule_path = _dt_path
    _doc = _fe.document_text()
    check("★ 真件 document_text：定义步骤原样 + 当前步骤换成编辑区未存改动",
          fa.count_flowchart_name(_doc, NAME) == 1
          and "附加上没存的改动" in _doc
          and "先看 README" in _doc, _doc[:200])
    check("★ 真件 document_text：当前步骤区间被替换（标题不重复、改动收尾）",
          _doc.count(STEP7_TITLE) == 1 and _doc.endswith("附加上没存的改动\n"))
    _fe2 = _FakeSEditor()                     # 定位不到（标题没写进盘上文件）→ 回落
    _fe2.detail_edit = _FakeDetailEdit("只有编辑区")
    _fe2._current_step = type("S", (), {"title": "不存在", "level": 1,
                                        "source_path": None})()
    _fe2._schedule_path = _dt_path
    check("★ 真件 document_text：定位失败回落 editor_text",
          _fe2.document_text() == "只有编辑区")
    _fe3 = _FakeSEditor()                     # 根步骤：编辑区本就是全文
    _fe3.detail_edit = _FakeDetailEdit("# 根全文")
    _fe3._current_step = type("S", (), {"title": "根", "level": 0,
                                        "source_path": None})()
    _fe3._schedule_path = ""
    check("★ 真件 document_text：根步骤直接返回编辑区全文",
          _fe3.document_text() == "# 根全文")

    # ══════════════════════════════════════════════════════════════════
    # 2g. ★ 跨步骤散文引用的会话隔离 + **文档级并发写回**（真机 bug：second 项目
    #     「#7、#8 两个任务里同时执行工作流，结果会话串了，8 用的也是 7 的会话 ID，
    #     导致 7 无法执行」）：两个步骤的散文 flowref 都省略 task → 调用键同为
    #     (名, "") → 共享一个 flow_runs 文件夹。修法 = 站点第三维（""-键运行带上
    #     引用所在步骤标题）+ 写回升级文档级（step_title = origin_step 定向到
    #     起跑步骤的清单块）。#7/#8 各开各的文件夹、**可同时跑**：同站点重复 ▶
    #     才被同键守卫拒；节点写回各落各步骤的块（编辑区停在另一个步骤上也不受
    #     扰动）、链上各 resume 各的会话；全跑完后同站点再点 ▶ → 「没有待执行的
    #     节点」。
    # ══════════════════════════════════════════════════════════════════
    STEP8_TITLE = "# 8. audio_adapter"
    DOC_XS = DOC_XDEF + (
        f"\n{STEP8_TITLE} [未开始]\n"
        "适配音频链路的说明文字。\n\n"
        "```flowref { name: 适配测试流程 }\n"
        "```\n"
    )
    _x8 = DOC_XS.index(STEP8_TITLE)
    STEP8_TEXT = DOC_XS[_x8:]
    _fake_step = lambda t, lv=1: type(
        "S", (), {"title": t, "level": lv, "source_path": None})()

    _FakeClientRegistry.alive = False
    xs = _PanelStub(STEP7_TEXT, os.path.join(TMP, "p_xsite"), doc_text=DOC_XS)
    xs.editor.current_step = _fake_step("7. bluetooth_low_energy")
    xs._on_flow_run_requested(NAME, "")          # 步骤 7 的散文 ▶
    pump()
    _xs7 = xs.pipes()[0]
    check("★ #7 散文运行：store_site = 引用所在步骤标题（第三维生效）",
          _xs7 is not None and _xs7.store_site == "7. bluetooth_low_energy",
          str(getattr(_xs7, "store_site", None)))
    check("★ #7 的 origin_step = 起跑步骤（写回定向用，全部运行都记）",
          _xs7.origin_step == "7. bluetooth_low_energy",
          str(_xs7.origin_step))
    _site7_dir = frs.run_folder(xs._project.local_path, NAME, "", "7. bluetooth_low_energy")
    check("★ #7 的会话文件夹按站点开（(名, \"\", 步骤7)）",
          os.path.isfile(os.path.join(_site7_dir, "fingerprint.txt")))
    check("★ 旧共享键 (名, \"\") 未被新建（不带任务标题也不再落共享文件夹）",
          not os.path.isdir(frs.run_folder(xs._project.local_path, NAME, "")))
    xs.dispatched[0][3]("sess-7")                 # init 回传会话 id → sink 落盘
    check("★ #7 的会话落进自己的站点文件夹",
          frs.read_session_id(xs._project.local_path, NAME, "", "7. bluetooth_low_energy")
          == "sess-7")

    # —— 同站点（步骤 7）再点 ▶：同键守卫照拒（并发只在**不同站点**间放开）——
    _FakeClientRegistry.alive = True
    xs._on_flow_run_requested(NAME, "")
    check("★ 同站点重复 ▶ 仍被同键守卫拒绝（(名, \"\", 步骤7) 已在飞）",
          "已在执行中" in xs.ai_output_signal.text(),
          xs.ai_output_signal.text()[-200:])

    # —— #7 在飞时切到步骤 8 再点 ▶：**放行**（站点不同 = 两个调用处）★核心 ——
    xs.editor._text = STEP8_TEXT                  # 用户切步骤（编辑区换成步骤 8）
    xs.editor.current_step = _fake_step("8. audio_adapter")
    _before8 = len(xs.ai_output_signal.lines)     # 缓冲是累计的：只看本次 ▶ 的新增行
    xs._on_flow_run_requested(NAME, "")
    _new8 = "".join(xs.ai_output_signal.lines[_before8:])
    check("★ 跨步骤同时跑：#8 的 ▶ 放行（不再是「先后跑」边界）",
          "已在执行中" not in _new8,
          _new8[-200:])
    pump()
    _xs8 = xs.pipes()[-1]
    check("★ #8 起跑：store_site = 步骤 8 标题（各开各的文件夹）",
          _xs8.store_site == "8. audio_adapter"
          and _xs8 is not _xs7)
    check("★ 两条流水线同时在飞（跨步骤并发，互不中止）",
          len(xs.pipes()) == 2 and _xs7.runner.is_active and _xs8.runner.is_active)
    check("★ #8 用新会话（不 resume #7 的 sess-7）★核心",
          _xs8.session_id == "" and xs.dispatched[-1][2] == "",
          str(_xs8.session_id))
    _site8_dir = frs.run_folder(xs._project.local_path, NAME, "", "8. audio_adapter")
    check("★ #8 文件夹 ≠ #7 文件夹（同项目下按站点分开）",
          _site8_dir != _site7_dir
          and os.path.isfile(os.path.join(_site8_dir, "fingerprint.txt")))
    check("★ #7 的会话未被 #8 起跑动过",
          frs.read_session_id(xs._project.local_path, NAME, "", "7. bluetooth_low_energy")
          == "sess-7")
    xs.dispatched[-1][3]("sess-8")                # #8 的 init 落盘
    check("★ #8 的会话落进自己的站点文件夹",
          frs.read_session_id(xs._project.local_path, NAME, "", "8. audio_adapter")
          == "sess-8")
    check("★ goal 取源按 origin_step 切片（编辑区在步骤 8 仍取步骤 7 文本）",
          "bluetooth_low_energy" in xs._pipeline_goal_text(_xs7)
          and "audio_adapter" not in xs._pipeline_goal_text(_xs7),
          xs._pipeline_goal_text(_xs7)[:120])
    # —— 散文运行的「步骤即范围」：goal 落空时起跑步骤的正文成为「本次目标」，
    #     节点提示词带上范围声明与范围约束（真机 second 项目报过：散文 flowref
    #     起跑后 AI 把项目里所有库都当成自己的执行对象）——
    check("★ 散文运行的目标 = 起跑步骤范围（本次目标段带上步骤 7 的范围声明）",
          "本次目标" in xs.dispatched[0][1]
          and "bluetooth_low_energy" in xs.dispatched[0][1],
          xs.dispatched[0][1][:300])
    check("★ #7 的目标不掺步骤 8 的内容（并发各范围各的）",
          "audio_adapter" not in xs.dispatched[0][1],
          xs.dispatched[0][1][:300])
    check("★ #8 的目标 = 步骤 8 范围（不掺步骤 7 内容，各步骤各自声明）",
          "audio_adapter" in xs.dispatched[1][1]
          and "bluetooth_low_energy" not in xs.dispatched[1][1],
          xs.dispatched[1][1][:300])
    check("★ 节点提示词约束段划定工作范围（限制执行对象）",
          "工作范围以「本次目标」划定的对象为准" in xs.dispatched[0][1],
          xs.dispatched[0][1][-200:])

    # —— #7 的首节点收尾（编辑区停在步骤 8）：不中止，状态写进**步骤 7 的块** ——
    _FakeClientRegistry.alive = False
    xs.dispatched[0][4](0, "")
    pump()                                        # → 文档级写回 + 节点 2 起跑
    check("★ #7 未被切步骤中止（文档级写回，步骤守卫已删）",
          _xs7.runner.is_active and "编辑步骤已切换" not in xs.ai_output_signal.text(),
          xs.ai_output_signal.text()[-200:])
    _step7_now = xs.editor.slice_step_text("7. bluetooth_low_energy")
    _step8_now = xs.editor.slice_step_text("8. audio_adapter")
    check("★ #7 首节点 ai_done 落在步骤 7 的清单块（盘上文档，跨步骤定向）",
          fa.find_flow_state_status(_step7_now, NAME, "适配补全", "", exact=True)
          == "ai_done",
          _step7_now[-200:])
    check("★ 步骤 8 的块不受 #7 写回影响（各写各的）",
          fa.find_flow_state_status(_step8_now, NAME, "适配补全", "", exact=True)
          != "ai_done",
          _step8_now[-200:])
    check("★ 编辑区（步骤 8）文本不被跨步骤写回扰动",
          fa.find_flow_state_status(
              xs.editor.editor_text, NAME, "适配补全", "", exact=True) != "ai_done")
    check("★ #7 的节点 2 续接自己的会话（resume sess-7）",
          xs.dispatched[-1][2] == "sess-7", str(xs.dispatched[-1][2]))

    # —— #8 的首节点收尾：写进步骤 8 自己的块，链上续接 sess-8 ——
    xs.dispatched[1][4](0, "")
    pump()
    check("★ #8 首节点 ai_done 落在步骤 8 的清单块（编辑区所在步骤）",
          fa.find_flow_state_status(
              xs.editor.slice_step_text("8. audio_adapter"),
              NAME, "适配补全", "", exact=True) == "ai_done")
    check("★ #8 的节点 2 续接自己的会话（resume sess-8）",
          xs.dispatched[-1][2] == "sess-8", str(xs.dispatched[-1][2]))
    check("★ 步骤 7 的块此时只有 #7 动过（问题修复 in_progress 来自 #7 的节点 2）",
          fa.find_flow_state_status(
              xs.editor.slice_step_text("7. bluetooth_low_energy"),
              NAME, "问题修复", "", exact=True) == "in_progress")

    # —— 两条各自跑完：写回链互不串台 ——
    xs.dispatched[2][4](0, "")                    # #7 节点 2（问题修复）完成
    pump()
    check("★ #7 全部节点完成（未被 #8 干扰）",
          _xs7.runner.phase == pr_mod.DONE, str(_xs7.runner.phase))
    xs.dispatched[3][4](0, "")                    # #8 节点 2（问题修复）完成
    pump()
    check("★ #8 全部节点完成",
          _xs8.runner.phase == pr_mod.DONE, str(_xs8.runner.phase))
    _step7_final = xs.editor.slice_step_text("7. bluetooth_low_energy")
    _step8_final = xs.editor.slice_step_text("8. audio_adapter")
    check("★ 步骤 7 两个节点全 ai_done",
          fa.find_flow_state_status(_step7_final, NAME, "适配补全", "", exact=True)
          == "ai_done"
          and fa.find_flow_state_status(_step7_final, NAME, "问题修复", "", exact=True)
          == "ai_done")
    check("★ 步骤 8 两个节点全 ai_done（与步骤 7 的清单各自独立）",
          fa.find_flow_state_status(_step8_final, NAME, "适配补全", "", exact=True)
          == "ai_done"
          and fa.find_flow_state_status(_step8_final, NAME, "问题修复", "", exact=True)
          == "ai_done")

    # —— 切回步骤 7 再点 ▶：清单全 ai_done → 「没有待执行的节点」——
    xs.editor._text = xs.editor.slice_step_text("7. bluetooth_low_energy")
    xs.editor.current_step = _fake_step("7. bluetooth_low_energy")
    xs._on_flow_run_requested(NAME, "")
    pump()
    check("★ 同站点全完成后重跑：没有待执行的节点（清单按站点独立计数）",
          "没有待执行的节点" in xs.ai_output_signal.text(),
          xs.ai_output_signal.text()[-200:])

    # ══════════════════════════════════════════════════════════════
    # 3. ★ 节点间隙：注册表空、但 T1 的流水线仍在跑 → T2 起跑不得抢会话
    #
    # 真实事件序列：_handle_ai_finished 的 finally 先 remove_client 摘掉本节点
    # client（注册表 → 空），on_finished 里把 phase 置回 RUNNING 并排一个
    # singleShot（下一个节点）。**这个窗口里事件循环会处理用户的点击。**
    # ══════════════════════════════════════════════════════════════
    _FakeClientRegistry.alive = False          # ← 起跑前项目空闲
    gap = _PanelStub(DOC, os.path.join(TMP, "p3"))
    gap._on_flow_run_requested(NAME, T1)
    pump()                                     # 节点 1 起跑
    g1 = gap.pipe_of(T1)
    check("间隙场景：T1 起跑（独立会话，主线指针不动）",
          g1.session_id == "" and gap._project.session_id == "sess-main")

    _FakeClientRegistry.alive = True           # 节点在飞
    check("间隙场景：节点在飞 → _holds_session()=False",
          gap._holds_session() is False)

    _FakeClientRegistry.alive = False          # ← 摘掉 client，停在间隙（**不 pump**）
    gap.dispatched[0][4](0, "")                # 节点 1 收尾（码 + 错误文本）→ phase 回 RUNNING
    check("间隙场景：phase=RUNNING 且 is_between_nodes=True",
          g1.runner.phase == pr_mod.RUNNING and g1.runner.is_between_nodes is True,
          str(g1.runner.phase))
    check("★ 节点间隙算「在飞」（注册表空但流水线还在跑）",
          gap._any_run_alive() is True)
    check("★ 节点间隙里 _holds_session()=False（不抢主线会话）",
          gap._holds_session() is False)

    gap._on_flow_run_requested(NAME, T2)
    pump()
    check("★ 间隙里点 T2：独立会话（不 resume T1 的会话、不碰主线指针）",
          gap.dispatched[-1][2] == "" and gap._project.session_id == "sess-main",
          str(gap.dispatched[-1][2]))
    check("★ 间隙里点 T2：未被守卫误拒",
          "已在执行中" not in gap.ai_output_signal.text())
    check("★ T1 的流水线仍活着（没被自己的自愈分支误杀）",
          gap.pipe_of(T1) is g1 and g1.runner.is_active is True)

    # ══════════════════════════════════════════════════════════════
    # 4. 自愈分支仍可达：真卡在 WAITING（完成回调丢了）→ 点自己的 ▶ 应复位
    # ══════════════════════════════════════════════════════════════
    _FakeClientRegistry.alive = False
    stuck = _PanelStub(DOC)
    stuck._on_flow_run_requested(NAME, T1)
    pump()                                     # 节点在飞，on_finished 永不回调
    s1 = stuck.pipe_of(T1)
    check("残留执行器：phase=WAITING 且 is_active=True",
          s1.runner.phase == pr_mod.WAITING and s1.runner.is_active is True)
    stuck._on_flow_run_requested(NAME, T1)     # 同调用处再点一次 ▶
    check("自愈仍可达（节点间隙的判定没把自愈分支挡死）",
          "已复位" in stuck.ai_output_signal.text(),
          stuck.ai_output_signal.text()[:200])

    # ════════════════════════════════════════════════════════════════
    # 5. ★ 重启续跑：文件夹里有会话 id + 前驱结论 → resume + prev_result seed
    #    （T1 清单前 4 节点 🤖 → 首个可跑节点 = 黑盒测试，其前驱 = 提交修复）
    # ════════════════════════════════════════════════════════════════
    _FakeClientRegistry.alive = False
    rs_dir = os.path.join(TMP, "restart")
    frs.save_session_id(rs_dir, NAME, T1, "sess-old")
    frs.save_node_conclusion(rs_dir, NAME, T1, "提交修复", "提交修复的结论（预置）")
    _rs_folder = frs.run_folder(rs_dir, NAME, T1)
    with open(os.path.join(_rs_folder, "fingerprint.txt"), "w", encoding="utf-8") as f:
        f.write(fa.flow_fence_fingerprint(DOC, NAME))   # 与当前定义一致 → 不触发重置

    rs = _PanelStub(DOC, rs_dir)
    rs._on_flow_run_requested(NAME, T1)
    pump()
    r1 = rs.pipe_of(T1)
    check("★ 重启续跑：首个 dispatch resume 文件夹里的会话 id",
          rs.dispatched[0][2] == "sess-old", str(rs.dispatched[0][2]))
    check("★ 重启续跑：pr.session_id 带上留存 id", r1.session_id == "sess-old")
    check("★ 重启续跑：首个节点是清单里第一个未完成节点（黑盒测试）",
          "黑盒测试" in rs.dispatched[0][1], rs.dispatched[0][1][:120])
    check("★ 重启续跑：prev_result 从盘上结论 seed（黑盒测试 ← 提交修复）",
          "提交修复的结论（预置）" in r1.prev_result, r1.prev_result[:120])
    check("★ 续接说明可见（…续接 sess-old）",
          "续接 sess-old" in rs.ai_output_signal.text())
    check("★ seed 说明可见（节点「提交修复」）",
          "节点「提交修复」" in rs.ai_output_signal.text())
    check("★ 重启续跑：已完成节点不重跑（黑盒测试之前无 dispatch）",
          rs.dispatched[0] is rs.dispatched[-1] or "适配补全" not in rs.dispatched[0][1])

    # ════════════════════════════════════════════════════════════════
    # 6. ★ 定义指纹失配：只重置会话（结论保留），不误报已完成的跳过语义
    # ════════════════════════════════════════════════════════════════
    fp_dir = os.path.join(TMP, "fpreset")
    frs.save_session_id(fp_dir, NAME, T2, "sess-stale")
    frs.save_node_conclusion(fp_dir, NAME, T2, "适配补全", "适配结论（应保留）")
    _fp_folder = frs.run_folder(fp_dir, NAME, T2)
    with open(os.path.join(_fp_folder, "fingerprint.txt"), "w", encoding="utf-8") as f:
        f.write("stale-fingerprint")                    # 与当前定义失配

    fr = _PanelStub(DOC, fp_dir)
    fr._on_flow_run_requested(NAME, T2)
    pump()
    check("★ 指纹失配：会话已重置（dispatch resume id 为空 = 新建）",
          fr.dispatched[0][2] == "", str(fr.dispatched[0][2]))
    check("★ 指纹失配：session.txt 已清",
          frs.read_session_id(fp_dir, NAME, T2) == "")
    check("★ 指纹失配：节点结论保留",
          frs.read_node_conclusion(fp_dir, NAME, T2, "适配补全") == "适配结论（应保留）")
    check("★ 指纹失配：重置说明可见",
          "流程或技能规则已变更" in fr.ai_output_signal.text())
    check("★ 指纹失配：指纹已覆写为当前定义",
          open(os.path.join(_fp_folder, "fingerprint.txt"), encoding="utf-8").read()
          == fa.flow_fence_fingerprint(DOC, NAME))

    # ══════════════════════════════════════════════════════════════════
    # 7. ★ 会话过长自动重置续跑（端到端：真 _on_flow_run_requested + 真执行器
    #    + 真 flow_run_store）。用户报的 bug：「会话失败（超出最大上下文长度）后
    #    无法创建新会话，只能手动删掉旧会话文件」——现在执行器把错误文本交给
    #    宿主的 session_reset 回调，判定 400 过长 → 自动删 session.txt、清
    #    pr.session_id、同节点以新会话重跑（同节点只自愈一次）。
    # ══════════════════════════════════════════════════════════════════
    TOO_LONG = "API Error: 400 Prompt exceeds max length"
    _FakeClientRegistry.alive = False
    ar_dir = os.path.join(TMP, "autoreset")
    frs.save_session_id(ar_dir, NAME, T1, "sess-old")          # 重启续跑 → resume 链
    frs.save_node_conclusion(ar_dir, NAME, T1, "提交修复", "提交修复的结论（seed）")
    _ar_folder = frs.run_folder(ar_dir, NAME, T1)
    with open(os.path.join(_ar_folder, "fingerprint.txt"), "w", encoding="utf-8") as f:
        f.write(fa.flow_fence_fingerprint(DOC, NAME))

    ar = _PanelStub(DOC, ar_dir)
    ar._on_flow_run_requested(NAME, T1)
    pump()
    ar1 = ar.pipe_of(T1)
    check("过长重置：起跑 resume 留存会话（链上有 id 才有得重置）",
          ar.dispatched[0][2] == "sess-old" and ar1.session_id == "sess-old",
          f"{ar.dispatched[0][2]}/{ar1.session_id}")
    check("过长重置：prev_result 从盘上结论 seed",
          "提交修复的结论（seed）" in ar1.prev_result, ar1.prev_result[:120])

    # 真实收尾顺序：_handle_ai_finished 在 code≠0 时也先 on_result("") 再
    # on_finished(1, 错误文本)——空结论必须不清 prev_result（清了重跑就丢前序上下文）
    ar.result_cbs[0]("")
    check("★ 空结论不清 prev_result（失败 run 的空 on_result 先到）",
          "提交修复的结论（seed）" in ar1.prev_result, ar1.prev_result[:120])
    ar.dispatched[0][4](1, TOO_LONG)
    pump()                                   # → 自愈：重置会话 + 同节点重跑
    check("★ 会话过长：session.txt 自动删（不用手动删）",
          frs.read_session_id(ar_dir, NAME, T1) == "")
    check("★ 会话过长：pr.session_id 清空", ar1.session_id == "")
    check("★ 同节点以新会话重发（resume id 空、提示词仍是黑盒测试）",
          len(ar.dispatched) == 2 and ar.dispatched[1][2] == ""
          and "黑盒测试" in ar.dispatched[1][1],
          f"n={len(ar.dispatched)} resume={ar.dispatched[-1][2]}")
    check("★ 未 halt（重跑中，phase=WAITING）",
          ar1.runner.phase == pr_mod.WAITING, str(ar1.runner.phase))
    check("★ 重置说明可见（♻️ …已重置流水线会话）",
          "已重置流水线会话" in ar.ai_output_signal.text(),
          ar.ai_output_signal.text()[-300:])
    check("★ prev_result 仍保留（重跑不丢前序上下文）",
          "提交修复的结论（seed）" in ar1.prev_result)

    # 新会话**再**失败（= 提示词本身过长，重跑无用）→ 不再重试 → 记入失败清单、
    # 跳过该节点继续后续（验收未通过不中止，最后统一汇报）
    ar.dispatched[1][4](1, TOO_LONG)
    pump()
    check("★ 新会话再失败不重试（同节点只自愈一次：重置只发生一次）",
          ar.ai_output_signal.text().count("已重置流水线会话") == 1
          and len(ar.dispatched) == 3,
          f"n={len(ar.dispatched)} resets={ar.ai_output_signal.text().count('已重置流水线会话')}")
    check("★ 再失败记入失败清单并继续下一节点（不再中断）",
          [f[0] for f in ar1.runner.failures] == ["黑盒测试"]
          and ar1.runner.phase in (pr_mod.RUNNING, pr_mod.WAITING),
          f"phase={ar1.runner.phase} failures={ar1.runner.failures}")
    check("★ 失败摘要进 ⚠️ 日志（不再只有「退出码 1」）",
          "exceeds max length" in ar.ai_output_signal.text(),
          ar.ai_output_signal.text()[-200:])

    # ══════════════════════════════════════════════════════════════════
    # 8. ★ 会话标题端到端（任务标题作为会话标题，**纯展示、不进任何键**）：起跑
    #    resolve_pipeline_session_title 定一次 → PipelineRun 持有 → 每个节点
    #    dispatch 带出（run_ai → 会话标签显示名）+ 随 meta.json 落盘（重开项目
    #    session_titles() 复原标签名）。任务绑定 → 任务标题；散文在 tasklist
    #    载体 → 围栏标题行；散文无任务条目 → 起跑步骤标题。
    # ══════════════════════════════════════════════════════════════════
    _FakeClientRegistry.alive = False
    st_dir = os.path.join(TMP, "stitle_task")
    st = _PanelStub(DOC, st_dir)
    st._on_flow_run_requested(NAME, T1)
    pump()
    _st1 = st.pipe_of(T1)
    check("★ 任务绑定：PipelineRun 带会话标题（= 任务标题）",
          _st1 is not None and _st1.session_title == T1,
          str(getattr(_st1, "session_title", None)))
    check("★ 任务绑定：每个节点 dispatch 带出 session_title",
          st.dispatched and all(d[5] == T1 for d in st.dispatched),
          str([d[5] for d in st.dispatched]))
    _st_meta = json.loads(open(os.path.join(
        frs.run_folder(st_dir, NAME, T1), "meta.json"), encoding="utf-8").read())
    check("★ 任务绑定：meta.json 落盘 session_title",
          _st_meta.get("session_title") == T1, str(_st_meta.get("session_title")))
    st.dispatched[0][3]("sess-ST1")          # init 回传 → sink 落会话
    check("★ 任务绑定：session_titles() 聚合（重开项目复原标签名）",
          frs.session_titles(st_dir) == {"sess-ST1": T1},
          str(frs.session_titles(st_dir)))

    # 散文在 tasklist 载体（清单标题后、首个任务条目前）→ 围栏标题行
    DOC_ST = (
        "# 项目任务计划\n\n"
        "```flowchart {name: \"适配测试流程\"}\n"
        "[ ] 适配补全: 补全适配代码\n"
        "[ ] 问题修复: 修复问题\n\n"
        "适配补全 --> 问题修复\n```\n\n"
        "# 5. 杂项 [未开始]\n"
        "````tasklist\n"
        "部署清单：\n"
        "```flowref { name: 适配测试流程 }\n"
        "```\n"
        "- [ ] 手动核对\n"
        "````\n"
    )
    sb_dir = os.path.join(TMP, "stitle_fence")
    sb = _PanelStub(DOC_ST, sb_dir)
    sb.editor.current_step = _fake_step("5. 杂项")
    sb._on_flow_run_requested(NAME, "")
    pump()
    _sb = sb.pipes()[0]
    check("★ 散文在 tasklist 载体：会话标题 = 围栏标题行（部署清单：）",
          _sb is not None and _sb.session_title == "部署清单：",
          str(getattr(_sb, "session_title", None)))
    check("★ 散文在载体：每个 dispatch 带出同一标题",
          sb.dispatched and all(d[5] == "部署清单：" for d in sb.dispatched),
          str([d[5] for d in sb.dispatched]))
    _sb_meta = json.loads(open(os.path.join(
        frs.run_folder(sb_dir, NAME, "", "5. 杂项"), "meta.json"),
        encoding="utf-8").read())
    check("★ 散文在载体：meta.json 落盘 session_title（站点文件夹）",
          _sb_meta.get("session_title") == "部署清单：",
          str(_sb_meta.get("session_title")))

    # 散文无任务条目（§2g 的 #7/#8 场景）→ 起跑步骤标题（两条各带各的）
    check("★ 散文无任务条目：会话标题回落起跑步骤标题",
          _xs7 is not None and _xs7.session_title == "7. bluetooth_low_energy",
          str(getattr(_xs7, "session_title", None)))
    check("★ 散文无任务条目：dispatch 带出步骤标题（#7/#8 各带各的）",
          xs.dispatched[0][5] == "7. bluetooth_low_energy"
          and _xs8.session_title == "8. audio_adapter",
          f"{xs.dispatched[0][5]} / {getattr(_xs8, 'session_title', None)}")
    # 重新执行必须走真实宿主：清单、旧会话、旧结论与其它调用处均纳入验证。
    restart_dir = os.path.join(TMP, 'restart')
    rr = _PanelStub(DOC, restart_dir)
    old_fp = fa.flow_fence_fingerprint(DOC, NAME)
    frs.ensure_run_state(restart_dir, NAME, T1, old_fp)
    frs.save_session_id(restart_dir, NAME, T1, 'sess-old')
    frs.save_node_conclusion(restart_dir, NAME, T1, '提交修复', '旧结论不应带入新一轮')
    rr._on_flow_run_requested(NAME, T1, restart=True)
    pump()
    fresh = rr.pipe_of(T1)
    check('重新执行：从第一个节点开始，全部 7 个节点进入计划',
          len(fresh.runner.plans) == 7 and rr.dispatched[0][0].endswith(' · 适配补全'))
    check('重新执行：新建会话且没有旧前序结论',
          rr.dispatched[0][2] == '' and fresh.prev_result == ''
          and '旧结论不应带入新一轮' not in rr.dispatched[0][1])
    check('重新执行：不修改定义及其它任务调用处',
          fa.flow_fence_fingerprint(rr.editor.editor_text, NAME) == old_fp
          and fa.find_flow_state(rr.editor.editor_text, NAME, T2, exact=True).entries
          == fa.find_flow_state(DOC, NAME, T2, exact=True).entries)
    _before_restart = rr.editor.editor_text
    rr._on_flow_run_requested(NAME, T1, restart=True)
    pump()
    check('执行中重新执行被拒绝，不重置当前进度',
          len(rr.dispatched) == 1 and rr.editor.editor_text == _before_restart)
    old_dispatch = rr.dispatched[0]
    old_dispatch[4](1, '模拟失败')
    pump()
    check('失败原因只输出一次', rr.ai_output_signal.text().count('节点「适配补全」失败（退出码 1）') == 1)
    check('失败不中止：记入失败清单、跳过并继续后续节点（验收未通过最后统一汇报）',
          len(rr.dispatched) == 2 and rr.pipe_of(T1) is fresh
          and [f[0] for f in fresh.runner.failures] == ['适配补全'],
          f"n={len(rr.dispatched)} failures={fresh.runner.failures}")
    # 把剩余节点跑完 → ⚠️ 统一汇报收场；失败节点保持「正在进行」（重跑会续跑它）
    while rr.pipe_of(T1) is not None and rr.dispatched[-1] is not old_dispatch:
        rr.dispatched[-1][4](0)
        pump()
    check('跑完统一汇报：⚠️ 聚合行 + 失败节点仍「正在进行」',
          '1 个节点未通过验收（适配补全）' in rr.ai_output_signal.text()
          and any(e.title == '适配补全' and e.status == 'in_progress' for e in fa.find_flow_state(
              rr.editor.editor_text, NAME, T1, exact=True).entries),
          rr.ai_output_signal.text()[-200:])
    rr._on_flow_run_requested(NAME, T1, restart=True)
    pump()
    current = rr.pipe_of(T1)
    check('部分通过后仍能重新执行，仍从首节点开始（全部 7 个节点进入计划）',
          current is not None and current is not fresh
          and len(current.runner.plans) == 7
          and rr.dispatched[-1][0].endswith(' · 适配补全'))
    current.session_id = 'sess-current'
    frs.save_session_id(restart_dir, NAME, T1, 'sess-current')
    _dispatch_before_late = len(rr.dispatched)
    before_late = rr.editor.editor_text
    old_dispatch[3]('late-old-session')
    old_dispatch[4](0)
    pump()
    check('重新执行：旧运行迟到的完成和会话回调不污染新一轮',
          rr.editor.editor_text == before_late and len(rr.dispatched) == _dispatch_before_late
          and frs.read_session_id(restart_dir, NAME, T1) == 'sess-current')
    while rr.pipe_of(T1) is not None:
        rr.dispatched[-1][4](0)
        pump()
    check('重新执行：7 个节点按序完成',
          all(e.status == 'ai_done' for e in fa.find_flow_state(
              rr.editor.editor_text, NAME, T1, exact=True).entries))
    rr._on_flow_run_requested(NAME, T1, restart=True)
    pump()
    check('全部完成后仍能重新执行，仍从首节点开始',
          len(rr.pipe_of(T1).runner.plans) == 7
          and rr.dispatched[-1][0].endswith(' · 适配补全'))

    from unittest.mock import patch
    from core.ai_module.skills import SkillRegistry
    import ui.pipeline_rules as rules
    rule_dir = os.path.join(TMP, 'rule-refresh')
    os.makedirs(rule_dir, exist_ok=True)
    skill_file = os.path.join(rule_dir, 'SKILL.md')
    with open(skill_file, 'w', encoding='utf-8') as f:
        f.write('Old acceptance: remote install and signing')
    reg = SkillRegistry()
    reg.register_file(skill_file, name='acceptance')
    old_rules = reg.revision(['acceptance'])
    frs.ensure_run_state(rule_dir, NAME, T1, old_fp, rules_fingerprint=old_rules)
    frs.save_session_id(rule_dir, NAME, T1, 'session-with-old-rules')
    frs.save_node_conclusion(rule_dir, NAME, T1, '提交修复', '已完成备份和修复')
    with open(skill_file, 'w', encoding='utf-8') as f:
        f.write('Current acceptance: local path; no app signing')
    changed_rules = _PanelStub(DOC, rule_dir)
    with patch.object(rules, 'get_skill_registry', return_value=reg), \
         patch.object(rules.ai_config, 'ensure_skills_registered'):
        changed_rules._on_flow_run_requested(NAME, T1, run_options={'skills': ['acceptance']})
        pump()
        updated = changed_rules.pipe_of(T1)
        check('技能更新：新建会话，从未完成节点续跑并保留前序结论',
              changed_rules.dispatched[0][2] == ''
              and changed_rules.dispatched[0][0].endswith(' · 黑盒测试')
              and updated.prev_result == '已完成备份和修复')
        check('技能更新：已完成的前四个节点保持完成',
              all(e.status == 'ai_done' for e in fa.find_flow_state(
                  changed_rules.editor.editor_text, NAME, T1, exact=True).entries[:4]))
        changed_rules.dispatched[0][4](0)
        with open(skill_file, 'w', encoding='utf-8') as f:
            f.write('Rules changed between nodes')
        pump()
        check('运行期间技能变更：停止陈旧计划，不再启动下一节点',
              changed_rules.pipe_of(T1) is None and len(changed_rules.dispatched) == 1
              and '技能规则已变更' in changed_rules.ai_output_signal.text())

    # A valid blocked receipt must halt only its invocation, including through
    # the real host callbacks, persisted flow_status and analysis button state.
    from tests.pipeline_completion_stub import accepted_pipeline_result
    blocked_panel = _PanelStub(DOC, os.path.join(TMP, 'blocked'))
    blocked_panel._on_flow_run_requested(NAME, T1)
    pump()
    blocked_run = blocked_panel.pipe_of(T1)
    blocked_dispatch = blocked_panel.dispatched[0]
    blocked_panel._on_flow_run_requested(NAME, T2)
    pump()
    other_run = blocked_panel.pipe_of(T2)
    blocked_panel.result_cbs[0](accepted_pipeline_result(blocked_dispatch[1], status='blocked',
        summary='要求的发布任务无法完成', remaining=['缺少 Git 元数据']))
    blocked_dispatch[4](1, '调用同时报错')  # retain the explicit receipt in this stub
    pump()
    check('blocked：宿主立即结束当前流水线，不再启动后续节点',
          blocked_panel.pipe_of(T1) is None and len(blocked_panel.dispatched) == 2
          and blocked_run.runner.phase == pr_mod.HALTED and not blocked_run.runner.completed_all)
    check('blocked：当前节点状态落盘为阻塞，任务不谎报 AI完成',
          fa.find_flow_state_status(blocked_panel.editor.editor_text, NAME, '黑盒测试', T1, exact=True) == 'blocked'
          and blocked_panel.mark(T1) == 'in_progress')
    check('blocked：原因和停止反馈进入分析窗口',
          '流水线已停止' in blocked_panel.ai_output_signal.text()
          and '缺少 Git 元数据' in blocked_panel.ai_output_signal.text())
    check('blocked：其它调用处的流水线继续运行，互不停止',
          blocked_panel.pipe_of(T2) is other_run and other_run.runner.is_active)
    blocked_panel._on_flow_run_requested(NAME, T1)
    pump()
    check('blocked：解决后点击执行，仍从阻塞节点续跑',
          blocked_panel.dispatched[-1][0].endswith(' · 黑盒测试')
          and blocked_panel.pipe_of(T1) is not blocked_run)
finally:
    _FakeClientRegistry.restore()
    shutil.rmtree(TMP, ignore_errors=True)


print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'}"
      f" ({PASSED} passed) ===")
sys.exit(1 if FAILED else 0)
