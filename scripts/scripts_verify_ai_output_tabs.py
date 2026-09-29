# -*- coding: utf-8 -*-
"""验证：AIOutputTabs — AI 输出的多会话标签容器（真 QTabWidget + Fake preview 工厂）。

用的是**真的 AIOutputTabs 类**（真 QTabWidget、真惰性物化、真键规则），
只把 MarkdownPreview 工厂换成记录器桩（WebEngine 在沙箱必崩，见
CLAUDE.md 验证约定），配合真 core/ai_output 的临时目录。

覆盖：
- load_sessions：**只装载主线会话一个标签**（非主线会话经「查看AI分析」
  独立窗口查看，不建标签）/ 无主线回落链（通用 → 历史输出 → 空「通用」
  占位）/ label 规则（sid[:8]、主线·前缀）
- 惰性物化：装载后只有激活页物化；currentChanged 才物化其它页（带文件全文）
- ensure_run_view：起跑即绑建 sid 标签并读文件；再绑复用既有标签；
  空 sid 建 run: 临时标签（label_hint 区分）
- bind_run_session：无冲突原地改键（内容/preview 不动）；有冲突重放 md 条目
  进既有标签 + 关临时标签（resume 降级换 id 场景）
- owns / session_view / main_preview（主线 → _main → 第一个 → 新建）
- append_shared 落主线；show_view 回流被关的标签
- set_mainline 换标签前缀
- clear 清全部（子 preview 都被清、注册表空）
- 信号续接：子 preview 的 ask_user_answered/permission_answered 连到容器
  同名信号（execute_command 已随预览内部执行删除）；_wb_answer_relay 标记
- 会话标题（流水线运行：任务标题作为会话标题）：set_session_title 登记 +
  就地改名 / 超 20 字截断（_SESSION_TITLE_MAX）/ 空标题回落 id 前 8 位 /
  tooltip 存全名 / ensure_run_view 起跑即绑命中标题 / bind_run_session 改键
  命中标题（新会话路径）/ load_sessions(titles=) 重建 / clear 清登记
"""
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PyQt6.QtWidgets import QApplication, QWidget

from core.ai_module.ai_output import (
    LEGACY_KEY,
    _MAIN_KEY,
    append_session_output,
    ai_out_dir,
    list_session_outputs,
)
from ui.components.ai_output_tabs import AIOutputTabs, _EMPTY_PLACEHOLDER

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


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


class FakeSignal:
    def __init__(self, name=""):
        self.name = name
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        # 兼容「槽本身是个 pyqtSignal 绑定信号」（signal→signal 续接）
        for slot in list(self._slots):
            getattr(slot, "emit", slot)(*args)


class FakePreview(QWidget):
    """MarkdownPreview 记录器桩：_append_log 语义与真类对齐
    （set_markdown 重置为单条 ("md", 全文)；append_markdown 追加）。"""

    def __init__(self):
        super().__init__()
        self.buffer = ""
        self._append_log: list[tuple[str, str]] = []
        self.cleared = 0
        self.cleanup_calls = 0
        self.project_paths: list[str] = []
        self.ask_user_answered = FakeSignal("ask_user_answered")
        self.permission_answered = FakeSignal("permission_answered")

    def set_project_path(self, p):
        self.project_paths.append(p)

    def set_markdown(self, t):
        self.buffer = t
        self._append_log = [("md", t)]

    def append_markdown(self, t):
        self.buffer += t
        self._append_log.append(("md", t))

    def clear(self):
        self.cleared += 1
        self.buffer = ""
        self._append_log = []

    def _cleanup_temp_html(self):
        self.cleanup_calls += 1


app = QApplication.instance() or QApplication([])

with tempfile.TemporaryDirectory() as tmp:
    # ---------- 1. load_sessions：只装载主线会话一个标签 ----------
    s1 = "aaaabbbbccccdddd"          # mtime 最新（非主线：不再装载）
    s2 = "1111222233334444"          # 主线
    append_session_output(tmp, s1, "# S1 内容\n")
    append_session_output(tmp, s2, "# S2 内容\n")
    p_legacy = os.path.join(ai_out_dir(tmp), LEGACY_KEY + ".md")
    with open(p_legacy, "w", encoding="utf-8") as f:
        f.write("旧时代的输出\n")

    tabs = AIOutputTabs(preview_factory=FakePreview)
    tabs.load_sessions(tmp, mainline_sid=s2)
    eq("只装载主线会话 → 1 个标签", tabs.count(), 1)
    eq("主线标签被激活", tabs.currentWidget(), tabs.session_view(s2))
    eq("主线标签 =「主线·」+ id 前 8 位", tabs.tabText(0), "主线·" + s2[:8])
    check("主线 tooltip 含完整 id", s2 in tabs.tabToolTip(0), tabs.tabToolTip(0))
    check("非主线会话不建标签",
          "sid:" + s1 not in tabs._widgets and "_legacy" not in tabs._widgets,
          str(list(tabs._widgets)))
    # 惰性物化：唯一标签即主线，装载即物化并带文件全文
    v_s2 = tabs._views.get("sid:" + s2)
    check("主线页已物化", v_s2 is not None, "")
    if v_s2 is not None:
        eq("物化时装载文件全文", v_s2.buffer, "# S2 内容\n")
        check("物化 preview 打 _wb_answer_relay 标记",
              getattr(v_s2, "_wb_answer_relay", False) is True, "")
        check("物化时设置 project_path", v_s2.project_paths == [tmp], str(v_s2.project_paths))
    # currentChanged → 物化未看过的占位标签（惰性物化的另一入口）
    s_lazy = "dddd000011112222"
    tabs._add_tab("sid:" + s_lazy)
    tabs._lazy_content["sid:" + s_lazy] = "# 按需内容\n"
    tabs.setCurrentWidget(tabs._widgets["sid:" + s_lazy])
    v_lazy = tabs._views.get("sid:" + s_lazy)
    check("currentChanged 物化目标页", v_lazy is not None, "")
    if v_lazy is not None:
        eq("物化时装载 lazy 全文", v_lazy.buffer, "# 按需内容\n")
    print("[OK] load_sessions（只装载主线 / label 规则 / 激活 / 物化带全文）")

    # ---------- 1b. 无主线回落链：通用 → 历史输出 → 空「通用」占位 ----------
    # 1b.1 只有 _main.md（无主线）→「通用」标签带内容
    d_main = os.path.join(tmp, "fb-main")
    append_session_output(d_main, "", "兜底横幅\n")
    tabs_m = AIOutputTabs(preview_factory=FakePreview)
    tabs_m.load_sessions(d_main, mainline_sid="")
    eq("无主线 → 1 个「通用」标签", (tabs_m.count(), tabs_m.tabText(0)), (1, "通用"))
    eq("通用标签带 _main.md 内容", tabs_m.main_preview().buffer, "兜底横幅\n")
    # 1b.2 主线 sid 无文件（如 session 输出被删）→ 回落「通用」而非空 sid 标签
    tabs_m2 = AIOutputTabs(preview_factory=FakePreview)
    tabs_m2.load_sessions(d_main, mainline_sid="nosuchsession0")
    eq("主线文件缺失 → 回落通用", tabs_m2.tabText(0), "通用")
    eq("主线键仍按 sid 记录（set_mainline/main_preview 语义不变）",
       tabs_m2._mainline_key, "sid:nosuchsession0")
    # 1b.3 只有 _legacy.md →「历史输出」标签（旧项目唯一可见历史）
    d_leg = os.path.join(tmp, "fb-legacy")
    os.makedirs(ai_out_dir(d_leg), exist_ok=True)
    with open(os.path.join(ai_out_dir(d_leg), LEGACY_KEY + ".md"), "w",
              encoding="utf-8") as f:
        f.write("旧时代的输出\n")
    tabs_l = AIOutputTabs(preview_factory=FakePreview)
    tabs_l.load_sessions(d_leg, mainline_sid="")
    eq("只有 legacy → 1 个「历史输出」标签", (tabs_l.count(), tabs_l.tabText(0)),
       (1, "历史输出"))
    eq("历史输出标签带旧内容", tabs_l.main_preview().buffer, "旧时代的输出\n")
    print("[OK] load_sessions 无主线回落链（通用 / 主线缺失 / 历史输出）")

    # ---------- 2. 空目录 → 单「通用」占位 ----------
    tabs2 = AIOutputTabs(preview_factory=FakePreview)
    tabs2.load_sessions(tmp + "_empty", mainline_sid="")
    eq("空目录 → 1 个标签", tabs2.count(), 1)
    eq("空目录标签 =「通用」", tabs2.tabText(0), "通用")
    eq("空目录物化占位文本", tabs2.main_preview().buffer, _EMPTY_PLACEHOLDER)
    print("[OK] 空目录占位")

    # ---------- 3. ensure_run_view ----------
    # 3.1 sid 无标签（装载只建主线；resume 起跑即绑）→ 建标签并读文件
    v = tabs.ensure_run_view("r-1", s1, label_hint="复用")
    eq("起跑绑 sid 建标签", tabs._tab_index("sid:" + s1) >= 0, True)
    eq("起跑绑 sid 读会话文件", v.buffer, "# S1 内容\n")
    # 3.2 再次 ensure 同 sid → 复用同一 preview，不新增标签
    before = tabs.count()
    eq("同 sid 再绑 → 返回同一 preview", tabs.ensure_run_view("r-1", s1) is v, True)
    eq("不新增标签", tabs.count(), before)
    # 3.2 sid 无标签（起跑即绑 resume）→ 建标签并读文件
    s3 = "ffff0000eeee9999"
    append_session_output(tmp, s3, "S3 的历史\n")
    v3 = tabs.ensure_run_view("r-2", s3, label_hint="")
    eq("起跑绑 sid 建标签", tabs._tab_index("sid:" + s3) >= 0, True)
    eq("起跑绑 sid 读会话文件", v3.buffer, "S3 的历史\n")
    check("ensure_run_view 切到该标签", tabs.currentWidget() is v3, "")
    # 3.3 空 sid → run: 临时标签，label_hint 区分并发
    va = tabs.ensure_run_view("r-3", "", label_hint="流水线甲 · 节点一")
    vb = tabs.ensure_run_view("r-4", "", label_hint="手动运行")
    check("临时标签用 label 前 12 字",
          "流水线甲 · 节点一"[:12] in [tabs.tabText(i) for i in range(tabs.count())],
          "; ".join(tabs.tabText(i) for i in range(tabs.count())))
    check("两个并发临时标签是不同控件", va is not vb, "")
    check("run 键登记", tabs._run_keys.get("r-3") == "run:r-3"
          and tabs._run_keys.get("r-2") == "sid:" + s3, str(tabs._run_keys))
    print("[OK] ensure_run_view（sid 复用 / 起跑建 / 临时标签区分）")

    # ---------- 4. bind_run_session ----------
    # 4.1 无冲突：r-3 的临时标签原地变 sid 标签，内容/preview 不动
    va.append_markdown("新会话的第一段输出\n")
    bound = tabs.bind_run_session("r-3", "newsid00001111", label_hint="")
    eq("改键后返回同一 preview（内容不动）", bound is va, True)
    eq("bound.buffer 含改键前的输出", "新会话的第一段输出" in va.buffer, True)
    eq("临时键已迁走", "run:r-3" in tabs._widgets, False)
    eq("sid 键已就位", "sid:newsid00001111" in tabs._widgets, True)
    check("标签文字换成 sid 前 8 位", tabs.tabText(tabs._tab_index("sid:newsid00001111"))
          in ("newsid0", "newsid00001111"[:8]), "")
    eq("run 键已更新", tabs._run_keys.get("r-3"), "sid:newsid00001111")
    # 4.2 有冲突（resume 降级换 id）：r-4 绑到一个已有 sid 标签 → 重放 + 关临时
    vb.append_markdown("r4 流式一段\n")
    merged = tabs.bind_run_session("r-4", s1, label_hint="")
    eq("冲突分支返回既有 sid preview", merged is tabs._views["sid:" + s1], True)
    eq("临时标签被关闭", tabs._tab_index("run:r-4") < 0, True)
    check("临时标签的 md 条目按序重放进既有标签",
          "r4 流式一段" in tabs._views["sid:" + s1].buffer
          and any(e == ("md", "r4 流式一段\n") for e in tabs._views["sid:" + s1]._append_log),
          "")
    print("[OK] bind_run_session（原地改键 / 冲突重放+关临时）")

    # ---------- 5. owns / main_preview / append_shared / show_view ----------
    check("owns 只认自己的子 preview",
          tabs.owns(va) and tabs.owns(tabs._views["sid:" + s1])
          and not tabs.owns(FakePreview()))
    eq("session_view 命中已物化", tabs.session_view(s1) is tabs._views["sid:" + s1], True)
    eq("session_view 未命中的 sid → None", tabs.session_view("no-such-sid"), None)
    # 主线仍是 s2
    eq("main_preview = 主线", tabs.main_preview() is tabs._views["sid:" + s2], True)
    # show_view 回流：关掉主线标签再 show_view
    idx = tabs._tab_index("sid:" + s2)
    tabs._on_tab_close_requested(idx)
    eq("关标签只摘视图（注册表保留）", tabs._tab_index("sid:" + s2) < 0
       and "sid:" + s2 in tabs._views, True)
    tabs.show_view(tabs._views["sid:" + s2])
    check("show_view 把标签加回并切换", tabs._tab_index("sid:" + s2) >= 0
          and tabs.currentWidget() is tabs._views["sid:" + s2], "")
    # append_shared 落主线
    before = tabs._views["sid:" + s2].buffer
    tabs.append_shared("一条横幅\n")
    eq("append_shared 写主线标签", tabs._views["sid:" + s2].buffer,
       before + "一条横幅\n")
    # set_mainline：换前缀
    tabs.set_mainline(s3)
    check("set_mainline 后新主线带前缀",
          tabs.tabText(tabs._tab_index("sid:" + s3)).startswith("主线·"),
          tabs.tabText(tabs._tab_index("sid:" + s3)))
    check("旧主线前缀被摘掉",
          not tabs.tabText(tabs._tab_index("sid:" + s2)).startswith("主线·"),
          tabs.tabText(tabs._tab_index("sid:" + s2)))
    eq("set_mainline 后 main_preview 换到新主线",
       tabs.main_preview() is tabs._views["sid:" + s3], True)
    print("[OK] owns / session_view / main_preview / append_shared / show_view / set_mainline")

    # ---------- 6. 信号续接（子 → 容器 → 宿主；作答双信号） ----------
    got_ask: list[tuple] = []
    got_perm: list[tuple] = []
    tabs.ask_user_answered.connect(lambda q, a: got_ask.append((q, a)))
    tabs.permission_answered.connect(lambda r, d: got_perm.append((r, d)))
    va.ask_user_answered.emit("q-1", '["是"]')
    va.permission_answered.emit("req-1", '{"decision":"allow"}')
    eq("子 preview 作答信号续接到容器信号", got_ask, [("q-1", '["是"]')])
    eq("子 preview 权限信号续接到容器信号", got_perm, [("req-1", '{"decision":"allow"}')])
    check("容器不再有 execute_command 中继（预览执行已内置）",
          not hasattr(tabs, "execute_command"), "")
    print("[OK] 信号续接 + _wb_answer_relay")

    # ---------- 7. clear ----------
    views = list(tabs._views.values())
    tabs.clear()
    eq("clear 摘掉全部标签", tabs.count(), 0)
    check("clear 清空全部子 preview", all(v.cleared == 1 for v in views), "")
    eq("注册表全空", (tabs._widgets, tabs._views, tabs._run_keys, tabs._lazy_content),
       ({}, {}, {}, {}))
    tabs._cleanup_temp_html()  # 不炸即可（转发入口）
    print("[OK] clear / _cleanup_temp_html")

# ---------- 8. list_session_outputs 分类与排序（容器数据源） ----------
with tempfile.TemporaryDirectory() as tmp:
    append_session_output(tmp, "", "兜底横幅\n")            # _main.md
    append_session_output(tmp, "zzzz", "旧会话\n")
    time.sleep(0.02)
    append_session_output(tmp, "aaaa", "新会话\n")
    entries = list_session_outputs(tmp)
    eq("全部条目", [e.kind for e in entries], ["sid", "sid", "main"])
    eq("mtime 降序（新在前）", [e.key for e in entries if e.kind == "sid"],
       ["aaaa", "zzzz"])
    # 非 .md 文件不列
    with open(os.path.join(ai_out_dir(tmp), "notes.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    eq("非 md 文件忽略", len(list_session_outputs(tmp)), 3)
    print("[OK] list_session_outputs（分类 / mtime 降序 / 只认 md）")

# ---------- 9. 会话标题（流水线运行：任务标题作为会话标签名） ----------
with tempfile.TemporaryDirectory() as tmp:
    from ui.components.ai_output_tabs import _SESSION_TITLE_MAX

    sid_a = "abc1234567890def"
    append_session_output(tmp, sid_a, "# 会话A\n")
    tabs = AIOutputTabs(preview_factory=FakePreview)
    tabs.load_sessions(tmp, mainline_sid=sid_a)

    # 9.1 登记 + 就地改名（标签/tooltip），主线前缀照常
    tabs.set_session_title(sid_a, "修复登录")
    eq("登记后标签 = 主线·标题",
       tabs.tabText(tabs._tab_index("sid:" + sid_a)), "主线·修复登录")
    check("tooltip 含标题与完整 id",
          "修复登录" in tabs.tabToolTip(tabs._tab_index("sid:" + sid_a))
          and sid_a in tabs.tabToolTip(tabs._tab_index("sid:" + sid_a)), "")
    # 9.2 超长截断（全名在 tooltip）
    long_title = "这是一个特别特别特别长的任务标题超过二十个字符"
    tabs.set_session_title(sid_a, long_title)
    shown = tabs.tabText(tabs._tab_index("sid:" + sid_a))
    eq("超长标题截断", shown, "主线·" + long_title[:_SESSION_TITLE_MAX] + "…")
    check("tooltip 仍存全名", long_title in tabs.tabToolTip(tabs._tab_index("sid:" + sid_a)), "")
    # 9.3 空标题 = 清除登记 → 回落 id 前 8 位
    tabs.set_session_title(sid_a, "")
    eq("空标题回落 id 前 8 位",
       tabs.tabText(tabs._tab_index("sid:" + sid_a)), "主线·" + sid_a[:8])
    eq("登记表清空", tabs._session_titles, {})
    # 9.4 空.sid 不炸（防御）
    before = tabs._session_titles
    tabs.set_session_title("", "无效")
    eq("空 sid 忽略", tabs._session_titles is before and not tabs._session_titles, True)

    # 9.5 ensure_run_view（resume 起跑即绑）命中已注册标题
    sid_b = "bbbb00001111cccc"
    tabs.set_session_title(sid_b, "优化首页")
    tabs.ensure_run_view("r-9", sid_b, label_hint="")
    eq("起跑即绑标签 = 标题（非主线无前缀）",
       tabs.tabText(tabs._tab_index("sid:" + sid_b)), "优化首页")
    # 9.6 新会话路径：临时标签 → init 回绑时改键命中标题（先注册后绑定）
    sid_c = "cccc22223333dddd"
    tabs.ensure_run_view("r-10", "", label_hint="手动")
    tabs.set_session_title(sid_c, "部署清单")
    tabs.bind_run_session("r-10", sid_c, label_hint="手动")
    eq("bind_run_session 改键后标签 = 标题（无主线前缀）",
       tabs.tabText(tabs._tab_index("sid:" + sid_c)), "部署清单")
    check("bind 后 tooltip 带标题",
          "部署清单" in tabs.tabToolTip(tabs._tab_index("sid:" + sid_c)), "")

    # 9.7 load_sessions(titles=) 重建：只装主线标签，标题登记整表保留
    append_session_output(tmp, sid_b, "# 会话B\n")
    append_session_output(tmp, sid_c, "# 会话C\n")
    tabs2 = AIOutputTabs(preview_factory=FakePreview)
    tabs2.load_sessions(tmp, mainline_sid=sid_a,
                        titles={sid_b: "优化首页", sid_c: "部署清单", "dead": "  "})
    eq("重装载只建主线标签", tabs2.count(), 1)
    check("无标题主线回落 id 前 8 位（主线·前缀照常）",
          tabs2.tabText(0) == "主线·" + sid_a[:8], tabs2.tabText(0))
    check("非主线会话标签不随装载创建",
          "sid:" + sid_b not in tabs2._widgets and "sid:" + sid_c not in tabs2._widgets,
          str(list(tabs2._widgets)))
    check("空白标题不登记", "dead" not in tabs2._session_titles, "")
    eq("load_sessions 覆盖旧登记", tabs2._session_titles,
       {"bbbb00001111cccc": "优化首页", "cccc22223333dddd": "部署清单"})
    # 标题登记供按需创建的标签用（ensure_run_view 起跑即绑命中标题）
    tabs2.ensure_run_view("r-11", sid_b, label_hint="")
    eq("按需创建的非主线标签 = 登记标题",
       tabs2.tabText(tabs2._tab_index("sid:" + sid_b)), "优化首页")
    # 9.8 clear 清登记
    tabs2.clear()
    eq("clear 清标题登记", tabs2._session_titles, {})
    print("[OK] 会话标题（set_session_title / 截断 / 回落 / 起跑绑 / init 绑 / 重装载 / clear）")

print()
if FAILED:
    print(f"=== {FAILED} FAILED, {PASSED} passed ===")
    sys.exit(1)
print(f"=== ALL VERIFICATIONS PASSED ({PASSED} checks) ===")
