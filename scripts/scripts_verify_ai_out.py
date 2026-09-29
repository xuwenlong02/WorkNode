"""验证 ai_out/ 会话分文件持久化 + 输出路由（真 AIOutputTabs 容器 + Fake preview）。

多项目并行后 MainWindow 的输出槽首参是 ProjectWorkspace（ctx）。本脚本用
FakeCtx（真 ProjectWorkspace 的 run 级状态机 + 真 AIOutputTabs 容器，只把
MarkdownPreview 换成记录器桩）+ __new__ 绕过 __init__ 的 MainWindow 壳验证：

- §1 core/ai_output 纯逻辑：路径/清洗/追加/列举 + 旧 ai_out.md 迁移幂等
- §2 绑定装载：legacy 迁移成「历史输出」标签、横幅落主线会话文件（无主线落
  `_main.md`）、空目录「通用」占位
- §3 run 路由：resume run 起跑即绑 sid 标签/直接落 sid 文件；新会话 run 的
  时序（临时标签 → backlog → init 绑定 → 按序 flush）；run 在 init 前结束
  → backlog 兜底落 `_main.md`（含结束标记）；SKILL 自定义目标不落盘
- §3a 双 workspace 的 ai_out/ 隔离
- §2a/§4 源码断言与输出 Dock 显隐规则

WebEngine 在沙箱必崩（见 CLAUDE.md 验证约定），故 preview 用 Fake 桩。
"""
import os
import sys
import tempfile
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PyQt6.QtCore import QObject  # noqa: E402
from PyQt6.QtWidgets import QApplication, QWidget  # noqa: E402

from core.ai_module import ai_output  # noqa: E402
from core.ai_module.ai_run_group import build_run_end_marker, build_run_marker  # noqa: E402
from ui.components.ai_output_tabs import AIOutputTabs, _EMPTY_PLACEHOLDER  # noqa: E402
from ui.project_workspace import ProjectWorkspace  # noqa: E402

app = QApplication.instance() or QApplication([])

# ---------- 1. core/ai_module/ai_output.py 纯逻辑 ----------
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projA")
    p = ai_output.session_output_path(proj, "sid-0001")
    assert p == os.path.join(proj, ".worknode", "ai_out", "sid-0001.md"), p
    # 清洗：非安全字符替换、空 → _main、限长 64
    assert ai_output._sanitize_sid("abc/DEF..ghi") == "abc_DEF__ghi"
    assert ai_output._sanitize_sid("   ") == "_main"
    assert len(ai_output._sanitize_sid("x" * 100)) == 64
    # 缺失文件读取返回空
    assert ai_output.read_session_output(proj, "sid-0001") == "", "缺失文件应返回空串"
    # 追加后读回；空文本 no-op；空 sid → _main.md
    ai_output.append_session_output(proj, "sid-0001", "## 分析过程\n")
    ai_output.append_session_output(proj, "sid-0001", "- 步骤1\n")
    ai_output.append_session_output(proj, "sid-0001", "")
    assert ai_output.read_session_output(proj, "sid-0001") == "## 分析过程\n- 步骤1\n", \
        "追加读回不一致（空文本不应写入）"
    ai_output.append_session_output(proj, "", "兜底横幅\n")
    assert ai_output.read_session_output(proj, "") == "兜底横幅\n", "空 sid 应落 _main.md"
    print("[OK] core/ai_module/ai_output.py 纯逻辑（路径/清洗/追加/空 sid 兜底）")

# 1b. 旧 ai_out.md 迁移幂等
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projM")
    assert ai_output.migrate_legacy_ai_out(proj) is None, "旧文件不存在应返回 None"
    # 空旧文件 → 直接删除，不产 _legacy
    os.makedirs(os.path.join(proj, ".worknode"))
    with open(os.path.join(proj, ".worknode", "ai_out.md"), "w", encoding="utf-8") as f:
        f.write("   \n")
    assert ai_output.migrate_legacy_ai_out(proj) is None, "空旧文件应返回 None"
    assert not os.path.exists(os.path.join(proj, ".worknode", "ai_out.md")), "空旧文件应删除"
    # 正常迁移：原子搬移 + 幂等
    with open(os.path.join(proj, ".worknode", "ai_out.md"), "w", encoding="utf-8") as f:
        f.write("# 旧时代的记录\n")
    dest = ai_output.migrate_legacy_ai_out(proj)
    assert dest == os.path.join(proj, ".worknode", "ai_out", "_legacy.md"), dest
    assert not os.path.exists(os.path.join(proj, ".worknode", "ai_out.md")), "旧文件应搬走"
    with open(dest, encoding="utf-8") as f:
        assert f.read() == "# 旧时代的记录\n"
    assert ai_output.migrate_legacy_ai_out(proj) is None, "二次迁移应无事发生"
    # 双存合并：dest 已存在 + 旧文件又出现 → 追加不覆盖
    with open(os.path.join(proj, ".worknode", "ai_out.md"), "w", encoding="utf-8") as f:
        f.write("# 追加的一批\n")
    ai_output.migrate_legacy_ai_out(proj)
    with open(dest, encoding="utf-8") as f:
        assert f.read() == "# 旧时代的记录\n# 追加的一批\n", "双存应追加合并"
    print("[OK] migrate_legacy_ai_out（空文件删除 / 原子搬移 / 幂等 / 双存合并）")


# ---- Fake preview（记录器桩，_append_log 语义与真 MarkdownPreview 对齐）----
class FakePreview(QWidget):
    def __init__(self):
        super().__init__()
        self.buffer = ""
        self.calls = []
        self._append_log = []
        self.cleared = 0

    def set_markdown(self, t):
        self.calls.append(("set_markdown", t))
        self.buffer = t
        self._append_log = [("md", t)]

    def append_markdown(self, t):
        self.calls.append(("append_markdown", t))
        self.buffer += t
        self._append_log.append(("md", t))

    def append_action_placeholder(self, aid, summary):
        self.calls.append(("placeholder", aid, summary))

    def append_action_result(self, aid, content, summary="", is_error=False, expanded=False):
        self.calls.append(("result", aid, content, is_error))

    def clear(self):
        self.cleared += 1
        self.buffer = ""


class FakeCtx(ProjectWorkspace):
    """真 ProjectWorkspace 的 **run 级状态机** + 真 AIOutputTabs（Fake 工厂）。

    **只换 preview、不换语义**：``runs``/``begin_run``/``display_target`` 与
    会话标签路由全走真实现——「新会话 backlog → init 绑定 → flush」的时序
    正是本次要验证的东西。不调 ``super().__init__()``：真 MarkdownPreview
    会实例化 QWebEngineView，在 Bash 沙箱必崩（exit 127）。
    """

    def __init__(self, key, lightweight: bool = False, panel=None):
        # 初始化 sip 侧（QObject），否则 `sip.isdeleted(ctx)` 对「未走 __init__
        # 的 QObject 子类」判为已删除 → MainWindow._ws_alive 全部返回 False
        QObject.__init__(self)
        self.key = key
        self.main_window = None
        self.panel = panel
        self.lightweight = lightweight
        self.ai_output = None if lightweight else AIOutputTabs(preview_factory=FakePreview)
        self.log_output = None if lightweight else FakePreview()
        self.terminals = {}
        self.editor_panel = None
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None
        self.deleted = False

    def deleteLater(self):
        self.deleted = True


def make_main_window():
    """绕过 __init__，手工拼一个带 workspace 的 MainWindow 逻辑壳子。"""
    import ui.main_window as mw_mod
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    ctx = FakeCtx("_default")
    win._workspaces = {"_default": ctx}
    win._active_key = "_default"
    win._pending_permission_meta = {}
    win._pending_ask_meta = {}
    win._refresh_pending_badge = lambda: None
    win.dock_ai_output = type("Dock", (), {"raise_": lambda s: None})()
    for name in (
        "_ws_alive", "_active_workspace", "_display_ai", "_take_run",
        "_persist_ai_text", "_maybe_raise_ai_dock", "_handle_session_bound",
        "_begin_run_group", "_end_run_group",
        "_append_ai_output_ctx", "append_ai_output",
        "_handle_ai_output", "_handle_ai_finished",
        "_bind_workspace_project", "_session_id_of",
    ):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    return win, ctx


# ---------- 2. _bind_workspace_project：装载 ai_out/ 目录 + legacy 迁移 ----------
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projB")
    os.makedirs(os.path.join(proj, ".worknode"))
    with open(os.path.join(proj, ".worknode", "ai_out.md"), "w", encoding="utf-8") as f:
        f.write("# 已有记录\n")
    ai_output.append_session_output(proj, "sid-2222", "# S2 内容\n")

    win, ctx = make_main_window()
    # 面板带主线会话 id（横幅要落主线文件）
    ctx.panel = SimpleNamespace(_project=SimpleNamespace(session_id="sid-2222"))
    win._bind_workspace_project(ctx, proj)
    assert ctx.ai_out_project_dir == proj, "ai_out_project_dir 未更新"
    assert ctx.ai_output_shown is True, "装载后不再抢 Dock"
    # legacy 已迁移为 ai_out/_legacy.md（文件保留；公共面板只装主线标签，
    # 非主线会话经「查看AI分析」独立窗口查看，legacy 不再进标签）
    tabs = ctx.ai_output
    assert not os.path.exists(os.path.join(proj, ".worknode", "ai_out.md")), "旧文件应被迁移"
    legacy_md = os.path.join(proj, ".worknode", "ai_out", "_legacy.md")
    with open(legacy_md, encoding="utf-8") as f:
        assert "已有记录" in f.read(), "旧内容应在 _legacy.md 保留"
    assert tabs.count() == 1 and tabs.tabText(0) == "主线·" + "sid-2222"[:8], \
        [tabs.tabText(i) for i in range(tabs.count())]
    # 主线激活（唯一标签）
    assert tabs.main_preview() is tabs.session_view("sid-2222"), "主线会话应被激活"

    # 横幅 → 主线会话文件 + 主线标签
    win._append_ai_output_ctx(ctx, "\n=== 新的分析 ===\n")
    assert ai_output.read_session_output(proj, "sid-2222") == "# S2 内容\n\n=== 新的分析 ===\n", \
        "横幅应追加进主线会话文件"
    assert "=== 新的分析 ===" in tabs.session_view("sid-2222").buffer

    # 无主线会话 id 的横幅 → _main.md
    ctx.panel = None
    win._append_ai_output_ctx(ctx, "无主线横幅\n")
    assert ai_output.read_session_output(proj, "") == "无主线横幅\n", "无主线横幅应落 _main.md"

    # 空目录绑定：单「通用」占位标签
    win._bind_workspace_project(ctx, os.path.join(tmp, "empty-proj"))
    assert ctx.ai_out_project_dir == os.path.join(tmp, "empty-proj")
    assert ctx.ai_output.count() == 1 and ctx.ai_output.tabText(0) == "通用"
    assert ctx.ai_output.main_preview().buffer == _EMPTY_PLACEHOLDER
    # 未绑定项目：不持久化，仅显示
    win._bind_workspace_project(ctx, "")
    assert ctx.ai_out_project_dir is None
    ctx.ai_output.main_preview().buffer = ""
    win._append_ai_output_ctx(ctx, "无项目输出\n")
    assert "无项目输出" in ctx.ai_output.main_preview().buffer

print("[OK] _bind_workspace_project（只装主线标签 / legacy 迁移保留 / 横幅落主线或 _main / 空目录占位）")

# 2a. Phase 3 后 workspace 不再切项目（面板一 Tab 一项目），
# 绑定方法不再承担「切换时停 AI」——主窗口源码不得再含切换停止调度
import ui.main_window as _mw
_src = open(_mw.__file__, encoding="utf-8").read()
assert "_on_ws_project_loaded" not in _src, "过渡期的 _on_ws_project_loaded 应已删除"
assert "已切换项目" not in _src, "切换项目停止 AI 的提示文案应已删除（Tab 模型无切换）"
# 会话分文件路由的关键接线（漂移护栏）
for needle in (
    "ai_session_bound_signal", "_handle_session_bound", "bind_run_session",
    "session_id=(session_id or \"\") if (resume and not fork_session) else \"\"",
    "load_sessions(\n            project_dir, mainline_sid=self._session_id_of(ctx), titles=titles\n        )",
    "flow_run_store.session_titles(project_dir)",
    "migrate_legacy_ai_out(project_dir)",
):
    assert needle in _src, f"main_window 应含 {needle!r}"
print("[OK] 过渡期切换停止逻辑已移除 + 会话路由接线源码断言")

# ---------- 3. run 路由：sid 绑定 / 新会话时序 / 兜底 / skill 目标 ----------
with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "projC")
    win2, ctx2 = make_main_window()
    win2._bind_workspace_project(ctx2, proj)
    tabs2 = ctx2.ai_output

    # 3.1 SKILL 自定义目标：不落盘、不进会话标签
    #     （assistant 首段前会先落一行 analysis 相位标记——`_set_output_phase`
    #      经 _display_ai 广播，自定义目标同样收到，属预期）
    skill_out = FakePreview()
    rs = ctx2.begin_run(output_widget=skill_out)
    win2._handle_ai_output(ctx2, rs.run_id, "一段流式文本", "assistant")
    assert skill_out.buffer.endswith("一段流式文本"), \
        f"自定义目标未收到流式输出，实际 {skill_out.buffer!r}"
    assert "AI_PHASE:analysis" in skill_out.buffer, "assistant 应先落 analysis 相位标记"
    win2._handle_ai_output(ctx2, rs.run_id, "🔧 Bash: ls", "tool_use(t_1)")
    assert ("placeholder", "t_1", "Bash: ls") in skill_out.calls, "占位符未路由到自定义目标"
    win2._handle_ai_output(ctx2, rs.run_id, "✅ 成功\n内容", "tool_result(t_1)")
    assert ("result", "t_1", "内容", False) in skill_out.calls, "结果未路由到自定义目标"
    assert ai_output.list_session_outputs(proj) == [], "SKILL 输出不应写任何会话文件"
    assert not any(k.startswith("sid:") for k in tabs2._views), \
        "SKILL run 不应物化任何会话标签"

    # 3.2 resume run：起跑即绑 sid 标签，输出直接落 sid 文件
    #     （assistant 首段前会先落一行 analysis 相位标记，与 §3.1 同理）
    rs2 = ctx2.begin_run(session_id="S1resume0000")
    assert tabs2._run_keys.get(rs2.run_id) == "sid:S1resume0000", "起跑即绑 sid 标签"
    win2._handle_ai_output(ctx2, rs2.run_id, "resume 的输出\n", "assistant")
    sid_text = ai_output.read_session_output(proj, "S1resume0000")
    assert sid_text.endswith("resume 的输出\n"), \
        f"resume run 应直接写 sid 文件，实际 {sid_text!r}"
    assert "AI_PHASE:analysis" in sid_text, "resume run 也应先落 analysis 相位标记"

    # 3.3 新会话时序：临时标签 → backlog → init 绑定 → 按序 flush
    rs3 = ctx2.begin_run(label="手动运行")
    rid3 = rs3.run_id
    win2._begin_run_group(ctx2, ctx2.run(rid3))
    marker3 = build_run_marker(rid3, rs3.label, rs3.color_idx)
    assert rs3.file_backlog == [marker3], "begin 标记应进 backlog（sid 未定不落盘）"
    assert tabs2._run_keys.get(rid3) == f"run:{rid3}", "新会话应是临时标签"
    # init 是 SDK 第一条消息，先于绑定信号到达（同线程发射序）；
    # system 行渲染成引用块（"> " 前缀）后落盘
    init_line3 = "> 📡 会话已建立: S1new0000000\n"
    win2._handle_ai_output(ctx2, rid3, "📡 会话已建立: S1new0000000\n", "system:init")
    assert rs3.file_backlog == [marker3, init_line3], \
        "init 行也应进 backlog（绑定信号在其后）"
    win2._handle_session_bound(ctx2, rid3, "S1new0000000")
    assert rs3.session_id == "S1new0000000", "绑定后 rs.session_id 应更新"
    assert rs3.file_backlog == [], "绑定后 backlog 应清空"
    assert tabs2._run_keys.get(rid3) == "sid:S1new0000000", "临时标签应改绑会话键"
    assert rs3.target is tabs2.session_view("S1new0000000"), "rs.target 应指向会话标签"
    assert ai_output.read_session_output(proj, "S1new0000000") == \
        marker3 + init_line3, "backlog 应按序 flush 进会话文件"
    # 绑定后的输出直接落会话文件
    win2._handle_ai_output(ctx2, rid3, "后续流式\n", "assistant")
    assert ai_output.read_session_output(proj, "S1new0000000").endswith("后续流式\n")
    ctx2.finish_run(rid3)
    win2._end_run_group(ctx2, rs3.target, rs3, rid3, "done")
    assert ai_output.read_session_output(proj, "S1new0000000").endswith(
        build_run_end_marker("done")), "结束标记应随会话落盘"

    # 3.4 run 在 init 前结束：backlog（含结束标记）兜底落 _main.md
    rs4 = ctx2.begin_run(label="秒败的 run")
    rid4 = rs4.run_id
    win2._begin_run_group(ctx2, rs4)
    win2._handle_ai_finished(ctx2, rid4, 1)
    marker4 = build_run_marker(rid4, rs4.label, rs4.color_idx)
    finish_banner = "\n=== AI 调用完成（退出码: 1）===\n"
    main_txt = ai_output.read_session_output(proj, "")
    assert main_txt == marker4 + finish_banner + build_run_end_marker("halted"), \
        f"backlog 应含 begin/收尾横幅/结束标记并整体落 _main.md，实际 {main_txt!r}"
    assert rs4.file_backlog == [], "兜底 flush 后 backlog 应清空"
    # 迟到的绑定信号被 _take_run 丢弃（run 已结束），不拆分已落盘内容
    before = ai_output.read_session_output(proj, "")
    win2._handle_session_bound(ctx2, rid4, "S1late00000000")
    assert ai_output.read_session_output(proj, "") == before
    assert ai_output.read_session_output(proj, "S1late00000000") == "", \
        "迟到绑定不得凭空开会话文件"

    # 3.5 已结束 run 的迟到流式信号被丢弃（两层守卫：_ws_alive + ctx.run(run_id)）
    before = tabs2.session_view("S1new0000000").buffer
    win2._handle_ai_output(ctx2, rid3, "迟到的输出", "assistant")
    assert tabs2.session_view("S1new0000000").buffer == before, \
        "run 结束后迟到信号不应再写面板"

    # 3.6 真轻量 ctx（"_skill"，ai_output=None）run 全链路不炸：begin 分组 /
    #     流式 / init 绑定 / 收尾都不许对 None 调 owns（真机事故：技能工作台
    #     「AI 审查」→ run_ai(workspace_key='_skill') → _begin_run_group 崩）
    skill_ctx = FakeCtx("_skill", lightweight=True)
    assert skill_ctx.ai_output is None, "轻量 ctx 不建 AI 输出容器"
    win2._workspaces["_skill"] = skill_ctx
    skill_out = FakePreview()
    before_keys = [o.key for o in ai_output.list_session_outputs(proj)]
    rs_sk = skill_ctx.begin_run(output_widget=skill_out)
    rid_sk = rs_sk.run_id
    win2._begin_run_group(skill_ctx, rs_sk)          # 曾在此 AttributeError
    win2._handle_ai_output(skill_ctx, rid_sk, "审查输出\n", "assistant")
    assert "审查输出" in skill_out.buffer, "轻量 ctx 流式应进自定义目标"
    win2._handle_session_bound(skill_ctx, rid_sk, "S1skill000000")  # owns 守卫
    assert rs_sk.session_id == "S1skill000000", "绑定仍应记录会话 id"
    win2._handle_ai_finished(skill_ctx, rid_sk, 0)   # 收尾 _end_run_group 守卫
    assert "=== AI 调用完成" in skill_out.buffer, "收尾横幅应进自定义目标"
    after_keys = [o.key for o in ai_output.list_session_outputs(proj)]
    assert after_keys == before_keys, f"轻量 ctx 不得新增会话文件：{after_keys}"
    del win2._workspaces["_skill"]

print("[OK] run 路由（skill 不落盘 / resume 直落 / 新会话时序 / 兜底 _main / 迟到信号 / 轻量 ctx 全链路）")

# ---------- 3a. 双 workspace 的 ai_out/ 隔离 ----------
with tempfile.TemporaryDirectory() as tmp:
    projA = os.path.join(tmp, "wsA")
    projB = os.path.join(tmp, "wsB")
    ai_output.append_session_output(projA, "sid-a", "# A 的记录\n")
    ai_output.append_session_output(projB, "sid-b", "# B 的记录\n")
    win4, ctxA = make_main_window()
    ctxB = FakeCtx("wsB")
    win4._workspaces["wsB"] = ctxB
    win4._bind_workspace_project(ctxA, projA)
    win4._bind_workspace_project(ctxB, projB)
    # 各自追加，互不污染对方文件
    win4._append_ai_output_ctx(ctxA, "A 的输出\n")
    win4._append_ai_output_ctx(ctxB, "B 的输出\n")
    assert ai_output.read_session_output(projA, "sid-a") == "# A 的记录\n", "A 文件被污染"
    assert ai_output.read_session_output(projB, "sid-b") == "# B 的记录\n", "B 文件被污染"
    # 无主线 id 的横幅各自落自己项目的 _main.md
    assert ai_output.read_session_output(projA, "") == "A 的输出\n"
    assert ai_output.read_session_output(projB, "") == "B 的输出\n"

print("[OK] 双 workspace ai_out/ 隔离通过")

# ---------- 4. 输出 Dock 显隐规则（_on_menu_changed → 页面门控 ∧ 意图） ----------
def fake_dock(name):
    d = type("Dock", (), {})()
    d._visible = None
    d._action_enabled = None
    d.objectName = lambda: name
    d.setVisible = lambda v: setattr(d, "_visible", v)
    d.raise_ = lambda: setattr(d, "_raised", True)
    action = type("A", (), {})()
    action.setEnabled = lambda en: setattr(d, "_action_enabled", en)
    d.toggleViewAction = lambda: action
    return d

def make_menu_window():
    import ui.main_window as mw_mod
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    win.project_picker = type("Picker", (), {"refresh": lambda s: None})()
    win._output_docks = [fake_dock(n) for n in ("AI 输出", "Log", "终端")]
    win.dock_ai_output = win._output_docks[0]
    win._dock_visible_intent = {}
    win._dock_vis_guard = False
    for name in ("_on_menu_changed", "_apply_dock_visibility_for_page",
                 "_is_start_page", "_output_area_visible",
                 "_restart_output_idle_timer",
                 "_on_output_area_context_changed"):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    # 导航折叠接线（_apply_nav_page_state）在壳上无 NavSidebar——整条桩掉
    # （本脚本只验证输出 Dock 的页面门控）；空闲计时器同理给假件（真 QTimer
    # 在 __new__ 壳上一触即 RuntimeError）
    win._apply_nav_page_state = lambda idx: None
    win._output_auto_hidden = False
    win._output_idle_timer = type("T", (), {"start": lambda s, ms=0: None,
                                            "stop": lambda s: None,
                                            "isActive": lambda s: False})()
    # 抽屉条桩（_apply_dock_visibility_for_page 收敛时会触碰）
    win._drawer_strip = type("Strip", (), {"setVisible": lambda s, v: None,
                                           "isHidden": lambda s: True})()
    win._sync_drawer_strip_arrow = lambda hidden: None

    class _Stack:
        """有状态页面栈（_on_menu_changed 现经 _is_start_page 读回状态）"""

        def __init__(self):
            self._idx = 0

        def setCurrentIndex(self, i):
            self._idx = i

        def currentIndex(self):
            return self._idx

        def currentWidget(self):
            return None

        def count(self):
            return 99

    win.stacked_widget = _Stack()

    # （合并「代码开发」后无编辑器栈：任务/代码切换在项目 Tab 容器内部，
    # 门控只看 _is_start_page——开始工作页 ∧ 项目 Tab，视图不参与）
    class _Tabs:
        """项目 Tab 桩：🏠 首页（Tab 0）不算开始工作态（_is_start_page 的
        第二条件），默认停在项目 Tab 模拟「已开项目」"""

        def __init__(self):
            self._idx = 1

        def currentIndex(self):
            return self._idx

    win.project_tabs = _Tabs()
    win._drawer_transition = None
    win.page_changed = type("PC", (), {"emit": lambda s, i: None})()
    win.menu_list = type("ML", (), {"count": lambda s: 6,
                                    "item": lambda s, i: type("I", (), {"setBackground": lambda s, c: None,
                                                                         "setForeground": lambda s, c: None})()})()
    return win

mw = make_menu_window()
mw._on_menu_changed(0)
assert all(d._visible is True for d in mw._output_docks), "开始工作界面应显示输出 Dock"
assert all(d._action_enabled is True for d in mw._output_docks), "开始工作页视图菜单可用"
assert mw._output_docks[0]._raised, "开始工作应提升 AI 输出 Dock"
mw._on_menu_changed(2)
assert all(d._visible is False for d in mw._output_docks), "其它界面应隐藏输出 Dock"
assert all(d._action_enabled is False for d in mw._output_docks), \
    "其它界面 toggleViewAction 置灰（防视图菜单把 Dock 拉进无关页面）"
# 任务/代码视图共享输出（用户需求，合并进项目 Tab 后）：门控只看
# 「开始工作页 ∧ 项目 Tab」——「💻 代码」视图不参与（ProjectWorkTab 纯 UI，
# 行为面由 scripts_verify_code_dev_page §6 / view_layout §2n / autohide §10 覆盖）。
# 现在的页 1 = 工作产出（非开始工作页）：同其它页全隐让位
mw._on_menu_changed(1)
assert all(d._visible is False for d in mw._output_docks), \
    "非开始工作页（工作产出）应隐藏输出 Dock"
assert all(d._action_enabled is False for d in mw._output_docks), \
    "非开始工作页 toggleViewAction 置灰（防视图菜单把 Dock 拉进无关页面）"
mw._on_menu_changed(0)
assert all(d._visible is True for d in mw._output_docks), \
    "开始工作页项目 Tab 内任务/代码两视图共享显示输出 Dock（同一组实例）"
assert mw._output_docks[0]._raised, "开始工作页提升 AI 输出 Dock"
# 用户关掉的 Dock（意图 False）切走再切回**仍然隐藏**，且意图不被门控污染
mw._dock_visible_intent["Log"] = False
mw._on_menu_changed(0)
assert mw._output_docks[1]._visible is False, "用户关掉的 Dock 不得被页面切换复活"
assert mw._output_docks[0]._visible is True and mw._output_docks[2]._visible is True
assert mw._dock_visible_intent == {"Log": False}, "页面门控不得写意图"

print("[OK] 输出 Dock 显隐规则（页面门控 ∧ 意图）通过")
print("\n=== ALL VERIFICATIONS PASSED ===")
