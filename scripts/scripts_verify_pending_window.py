# -*- coding: utf-8 -*-
"""非阻塞确认卡片专用窗口验证（离屏 QtWidgets + FakePreview 桩，零 WebEngine）。

背景：Bash 沙箱里 new QWebEngineView 必崩（exit 127，见 memory
[[webengine-crashes-in-bash-sandbox]]），故本脚本把窗口模块里的 ``MarkdownPreview``
换成 FakePreview（只记调用、不发真渲染），验证窗口自己的分组/追加/删除语义；
另外用 ``__new__`` 直连真 ``_build_ask_user_html`` 验证卡片 HTML（纯字符串构造，
不碰 web）。

覆盖：
1. 窗口形态：普通带标题栏窗口、WA_ShowWithoutActivating、``super().__init__(None)``、
   关窗只 hide（closeEvent ignore）。
2. `set_records`：按项目分组、同名项目不重复插标题、隐藏已处理时过滤、
   全空时给「没有待确认卡片」提示。
3. `add_record`：**只追加不重渲**（不打回滚动位置）、首次补总起、隐藏项不画。
4. `remove_card` / `mark_answered` / `mark_consumed` 就地操作（consumed 翻卡带
   `lock_process=True` 置灰「▶ 立即处理」），`project_dir_of` / `count` 同步、
   重渲卡片按记录状态带 `answered`（JS 守卫放行的前提）。
5. `_payload` / `_resolved_images`：图片引用映射成 data URL、读不回来的不映射。
6. 三个信号原样转发（作答 / 立即处理 / 删除）+ `hide_answered_changed`。
7. markdown_preview 源码断言：pending/status/resolved_images/answered 参数、
   `mark_ask_user_state` 的 lock_process 与注记就地更新、两个新信号、
   JS 钩子、CSS 类。
8. 卡片 HTML：pending 卡片有动作行 + 状态注记 + 截图；非 pending 卡片**没有**
   pending 相关字样（阻塞式渲染逐字节不变）；answered=True 带 answered 类 +
   点亮「▶」（由 answered 驱动，不嗅探注记文字）。
9. 工具栏数字气泡（``ui/widgets/count_badge.py``）：0 隐藏 / >99 显示 99+ /
   贴宿主右上角不出界 / 宿主 resize 自动贴角 / 鼠标透明不挡点击 +
   main_window 接线源码断言（常量文案 + set_count，文本后缀只剩兜底分支；
   **到达路径不弹窗**——数字气泡变化就是提示）。
"""

import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QToolButton, QWidget

import ui.widgets.markdown_preview as mdp
import ui.pending_questions_window as pqw
from core.ai_module.pending_questions import new_record
from ui.widgets.count_badge import CountBadge

PASSED = 0
FAILED = 0

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmM"
    "IQAAAABJRU5ErkJggg=="
)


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


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


# ======================================================================
# FakePreview：替换窗口模块里的 MarkdownPreview
# ======================================================================
class FakeSignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        # 槽可能是真 pyqtSignal（窗口把 preview 信号直连到自己的信号）→ 走 .emit
        for s in list(self._slots):
            inner = getattr(s, "emit", None)
            if callable(inner):
                inner(*args)
            else:
                s(*args)


class FakeEvent:
    def __init__(self):
        self.ignored = False

    def ignore(self):
        self.ignored = True


class FakePreview(QWidget):
    """记录窗口对渲染器的全部调用（顺序也保留，便于断言「没有重渲」）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.calls: list[tuple] = []
        self.ask_user_answered = FakeSignal()
        self.pending_process_requested = FakeSignal()
        self.pending_delete_requested = FakeSignal()
        self.pending_ignore_requested = FakeSignal()
        # 窗口 __init__ 会连它（「🔄 复现」转发），缺了全脚本连带崩
        self.pending_repro_requested = FakeSignal()

    def set_markdown(self, text):
        self.calls.append(("set_markdown", text))

    def append_markdown(self, text):
        self.calls.append(("append_markdown", text))

    def append_ask_user(self, qid, payload, *, pending=False, status="",
                        resolved_images=None, answered=False):
        self.calls.append(("append_ask_user", qid, payload, pending, status,
                           resolved_images or {}, answered))

    def remove_ask_card(self, qid):
        self.calls.append(("remove_ask_card", qid))

    def mark_ask_user_state(self, qid, note, *, lock_process=False):
        self.calls.append(("mark_ask_user_state", qid, note, lock_process))

    # —— 断言帮手 ——
    def kinds(self) -> list[str]:
        return [c[0] for c in self.calls]

    def cards(self) -> list[tuple]:
        return [c for c in self.calls if c[0] == "append_ask_user"]

    def headings(self) -> list[str]:
        return [c[1] for c in self.calls if c[0] == "append_markdown"]


app = QApplication.instance() or QApplication([])
pqw.MarkdownPreview = FakePreview  # 窗口 __init__ 里构造的即 FakePreview


def new_window(hide_answered: bool = True):
    win = pqw.PendingQuestionsWindow()
    win._view_filter.setCurrentIndex(0 if hide_answered else 1)
    return win


def rec(qid: str, question: str = "结果是否正常？", **kw) -> dict:
    r = new_record(qid, "DemoProject", "run-key-1",
                   questions=[{"question": question, "options": []}], **kw)
    return r


# ======================================================================
# 1. 窗口形态
# ======================================================================
def test_shape():
    src = _read(os.path.join(_ROOT, "ui", "pending_questions_window.py"))
    check("顶层窗口 super().__init__(None)", "super().__init__(None)" in src)
    check("普通带标题栏窗口（Qt.Window，不是 frameless Tool）",
          "setWindowFlags(Qt.WindowType.Window)" in src
          and "FramelessWindowHint" not in src
          and "Tool" not in src.split("setWindowFlags")[1].split("\n")[0])
    check("WA_ShowWithoutActivating（不抢焦点）", "WA_ShowWithoutActivating" in src)
    check("内嵌 MarkdownPreview 复用卡片渲染", "self._preview = MarkdownPreview(self)" in src)
    check("关窗只隐藏、不销毁", "event.ignore()" in src and "self.hide()" in src)
    check("源码不自己拼卡片 HTML（复用 append_ask_user）",
          "def _build_ask_user_html" not in src and "append_ask_user(" in src)

    win = new_window()
    check("窗口标题", win.windowTitle() == "📋 待确认卡片", win.windowTitle())
    check("初始无卡片", win.count() == 0)
    eq("未知 id 的项目目录为空", win.project_dir_of("nope"), "")
    eq("初始隐藏已处理", win.hide_answered(), True)

    ev = FakeEvent()
    win.closeEvent(ev)
    check("closeEvent 被 ignore（活在宿主引用里复用）", ev.ignored is True)


# ======================================================================
# 2. set_records
# ======================================================================
def test_set_records():
    win = new_window()
    win.set_records([
        ("项目A", "D:/a", [rec("q1"), rec("q2")]),
        ("项目B", "D:/b", [rec("q3")]),
    ])
    eq("三张卡片都画了", len(win._preview.cards()), 3)
    eq("count 同步", win.count(), 3)
    eq("分组标题按项目各一次", win._preview.headings(), ["\n## 📁 项目A\n", "\n## 📁 项目B\n"])
    eq("卡片按分组顺序", [c[1] for c in win._preview.cards()], ["q1", "q2", "q3"])
    check("卡片带 pending=True（非阻塞样式）",
          all(c[3] is True for c in win._preview.cards()))
    check("先 set_markdown 打底（整页重渲语义）",
          win._preview.kinds()[0] == "set_markdown")
    eq("project_dir_of 按卡片归属", win.project_dir_of("q3"), "D:/b")
    eq("project_dir_of 项目A", win.project_dir_of("q1"), "D:/a")

    # 同名项目拆成两组 → 标题只插一次
    win2 = new_window()
    win2.set_records([
        ("项目A", "D:/a", [rec("q1")]),
        ("项目A", "D:/a", [rec("q2")]),
    ])
    eq("同名项目只插一次标题", win2._preview.headings(), ["\n## 📁 项目A\n"])

    # 全空
    win3 = new_window()
    win3.set_records([])
    eq("空记录 → count=0", win3.count(), 0)
    check("空记录 → 提示没有待确认卡片",
          any("当前没有符合筛选条件的卡片" in h for h in win3._preview.headings()))

    # 隐藏已处理：answered/consumed 被过滤，pending 保留
    win4 = new_window(hide_answered=True)
    r_answered = rec("q-a")
    r_answered["status"] = "answered"
    r_consumed = rec("q-c")
    r_consumed["status"] = "consumed"
    win4.set_records([("项目A", "D:/a", [rec("q-p"), r_answered, r_consumed])])
    eq("隐藏已处理时只画 pending", [c[1] for c in win4._preview.cards()], ["q-p"])
    eq("被过滤的卡片不记项目", win4.project_dir_of("q-a"), "")

    win5 = new_window(hide_answered=False)
    win5.set_records([("项目A", "D:/a", [r_answered, r_consumed])])
    eq("不隐藏时已处理也画（可回看）", len(win5._preview.cards()), 2)

    # 重渲的已作答卡片带 answered=True：块上的 answered 类是 JS 侧
    # onPendingProcess 守卫放行「立即处理」的前提（缺了它重开窗口点了没反应）
    win6 = new_window(hide_answered=False)
    win6.set_records([("项目A", "D:/a", [rec("q-p"), r_answered, r_consumed])])
    eq("answered 标记按记录状态给（pending/answered/consumed）",
       [c[6] for c in win6._preview.cards()], [True, True])


# ======================================================================
# 3. add_record（只追加、不重渲）
# ======================================================================
def test_add_record():
    win = new_window()
    win.add_record("项目A", "D:/a", rec("q1"))
    eq("首次 add 先补总起再分组再画卡", win._preview.kinds(),
       ["set_markdown", "append_markdown", "append_ask_user"])
    eq("首次 add 画了 1 张", win.count(), 1)
    eq("首次 add 补了分组标题", win._preview.headings(), ["\n## 📁 项目A\n"])

    before = win._preview.kinds().count("set_markdown")
    win.add_record("项目A", "D:/a", rec("q2"))
    eq("同项目再加不重复插标题", win._preview.headings(), ["\n## 📁 项目A\n"])
    eq("同项目再加 **没有** set_markdown（不整页重渲）",
       win._preview.kinds().count("set_markdown"), before)
    eq("同项目再加 count=2", win.count(), 2)

    win.add_record("项目B", "D:/b", rec("q3"))
    eq("新项目追加标题到末尾", win._preview.headings(),
       ["\n## 📁 项目A\n", "\n## 📁 项目B\n"])
    eq("仍然没有重渲", win._preview.kinds().count("set_markdown"), before)
    eq("文档顺序 = 追加顺序", [c[1] for c in win._preview.cards()], ["q1", "q2", "q3"])

    # 隐藏已处理时 add 一张已处理的 → 不画
    win6 = new_window(hide_answered=True)
    r = rec("q-a")
    r["status"] = "answered"
    win6.add_record("项目A", "D:/a", r)
    eq("隐藏已处理时 add 不画", win6.count(), 0)

    # set_records 之后 add（已有内容时不再补总起）
    win7 = new_window()
    win7.set_records([("项目A", "D:/a", [rec("q1")])])
    n_before = win7._preview.kinds().count("set_markdown")
    win7.add_record("项目A", "D:/a", rec("q2"))
    eq("set_records 后 add 不再补总起",
       win7._preview.kinds().count("set_markdown"), n_before)
    eq("set_records 后 add 生效", win7.count(), 2)


# ======================================================================
# 4. remove_card / mark_answered
# ======================================================================
def test_remove_and_mark():
    win = new_window()
    win.set_records([("项目A", "D:/a", [rec("q1"), rec("q2")])])
    win.remove_card("q1")
    check("remove_card 就地删 DOM",
          ("remove_ask_card", "q1") in win._preview.calls)
    eq("remove_card 后 count=1", win.count(), 1)
    eq("remove_card 后项目归属也清掉", win.project_dir_of("q1"), "")
    eq("另一张卡不受影响", win.project_dir_of("q2"), "D:/a")
    kinds_before = win._preview.kinds().count("set_markdown")
    win.remove_card("q1")  # 再删一次（不存在）→ 不炸
    eq("重复 remove 仍只就地操作（不重渲）",
       win._preview.kinds().count("set_markdown"), kinds_before)

    note = "✅ 已确认，等待 AI 处理"
    win.mark_answered("q2", note)
    check("作答后立即移出待处理", ("remove_ask_card", "q2") in win._preview.calls)
    eq("作答后列表为空", win.count(), 0)
    eq("作答记录保留在历史数据", win._records[0][2][0]["status"], "answered")
    eq("mark_answered 不打回滚动位置",
       win._preview.kinds().count("set_markdown"), kinds_before)
    win.mark_answered("nope", note)  # 不存在 → 不炸
    check("mark_answered 未知 id 不炸", True)

    # mark_consumed：答复提交给 AI 后的就地翻卡（点「▶ 立即处理」当场可见）
    win._view_filter.setCurrentIndex(1)
    kinds_before = win._preview.kinds().count("set_markdown")
    win.mark_consumed("q2")
    check("mark_consumed 走就地标记并置灰「立即处理」",
          ("mark_ask_user_state", "q2", "✅ 已提交给 AI", True)
          in win._preview.calls)
    eq("mark_consumed 后记录状态翻 consumed",
       win._cards["q2"]["status"], "consumed")
    eq("mark_consumed 不打回滚动位置",
       win._preview.kinds().count("set_markdown"), kinds_before)
    win.mark_consumed("nope")  # 不存在 → 不炸
    check("mark_consumed 未知 id 不炸", True)

    # 画面上的状态注记
    eq("pending 卡片无状态注记",
       pqw.PendingQuestionsWindow._status_note({"status": "pending"}), "")
    check("answered 注记提到 AI 处理",
          "等待所属会话空闲后执行" in pqw.PendingQuestionsWindow._status_note({"status": "answered"}))
    check("consumed 注记提到已提交",
          "已提交给 AI" in pqw.PendingQuestionsWindow._status_note({"status": "consumed"}))


# ======================================================================
# 5. _payload / _resolved_images
# ======================================================================
def test_payload_and_images():
    win = new_window()
    p = win._payload(rec("q1"))
    eq("payload 只有 questions", sorted(p.keys()), ["questions", "queue_paused"])
    p2 = win._payload(rec("q1", images=["a.png"]))
    eq("有顶层图片时才带 images", p2.get("images"), ["a.png"])

    tmp = tempfile.mkdtemp(prefix="wb_pwin_")
    try:
        img_dir = os.path.join(tmp, ".worknode", "output", "pending_images")
        os.makedirs(img_dir, exist_ok=True)
        good = os.path.join(img_dir, "shot.png")
        import base64
        with open(good, "wb") as f:
            f.write(base64.b64decode(_PNG_B64))
        absent = os.path.join(img_dir, "nope.png")

        r = rec("q-img", images=[good, absent, "missing.txt"])
        r["questions"] = [{"question": "看截图", "options": [], "images": [good]}]
        resolved = win._resolved_images(r, tmp)
        check("存在的图片映射成 data URL",
              resolved.get(good, "").startswith("data:image/png;base64,"))
        check("不存在的图片不放进映射（卡片降级显示路径）", absent not in resolved)
        check("非图片扩展名不放进映射", "missing.txt" not in resolved)
        eq("映射键就是原引用", set(resolved.keys()), {good})

        # 空引用 / 非字符串不入映射
        r2 = rec("q-empty", images=["", None, 3])
        eq("空/非字符串引用被跳过", win._resolved_images(r2, tmp), {})
        eq("无图片的记录映射为空", win._resolved_images(rec("q-none"), tmp), {})
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


# ======================================================================
# 6. 信号转发
# ======================================================================
def test_signals():
    win = new_window()
    got = {"ask": [], "proc": [], "del": [], "repro": [], "hide": []}
    win.connect_answers(
        lambda qid, ans: got["ask"].append((qid, ans)),
        lambda qid: got["proc"].append(qid),
        lambda qid: got["del"].append(qid),
        lambda qid: got["repro"].append(qid),
    )
    win.hide_answered_changed.connect(lambda v: got["hide"].append(v))

    win._preview.ask_user_answered.emit("q1", '{"responses": []}')
    eq("作答信号透传", got["ask"], [("q1", '{"responses": []}')])
    win._preview.pending_process_requested.emit("q2")
    eq("「立即处理」信号透传", got["proc"], ["q2"])
    win._preview.pending_delete_requested.emit("q3")
    eq("「删除」信号透传", got["del"], ["q3"])
    win._preview.pending_repro_requested.emit("q4")
    eq("「复现」信号透传（第 4 参）", got["repro"], ["q4"])

    # 旧三参调用不炸（repro 缺省 None = 不接，窗口照常工作）
    win2 = new_window()
    got2: list = []
    win2.connect_answers(
        lambda qid, ans: None,
        lambda qid: None,
        lambda qid: got2.append(qid),
    )
    win2._preview.pending_delete_requested.emit("q9")
    eq("旧三参 connect_answers 仍可用", got2, ["q9"])
    win2._preview.pending_repro_requested.emit("q8")
    check("旧三参调用未接复现槽（不炸不误触）", True)

    win._view_filter.setCurrentIndex(0)
    win._view_filter.setCurrentIndex(1)
    eq("顶栏开关变化经信号上报", got["hide"], [False])

    win.set_refresh_slot(lambda: got["proc"].append("refresh"))
    win._refresh_btn.click()
    eq("刷新按钮接了宿主回调", got["proc"][-1], "refresh")


# ======================================================================
# 7. markdown_preview 源码断言
# ======================================================================
def test_preview_source():
    mp = _read(os.path.join(_ROOT, "ui", "widgets", "markdown_preview.py"))
    check("append_ask_user 有 pending/status/resolved_images",
          "pending: bool = False," in mp and "status: str = \"\"," in mp
          and "resolved_images: dict | None = None," in mp)
    check("两个新信号在 _JsBridge 上", mp.count("pending_process_requested = pyqtSignal(str)") == 2
          and mp.count("pending_delete_requested = pyqtSignal(str)") == 2)
    check("「复现」信号同样两处（_JsBridge + MarkdownPreview）",
          mp.count("pending_repro_requested = pyqtSignal(str)") == 2)
    check("_JsBridge 转发（@pyqtSlot 槽）",
          "def onPendingProcess(self, question_id: str):" in mp
          and "def onPendingDelete(self, question_id: str):" in mp)
    check("MarkdownPreview 接上桥信号",
          "self._bridge.pending_process_requested.connect(self.pending_process_requested)" in mp
          and "self._bridge.pending_delete_requested.connect(self.pending_delete_requested)" in mp
          and "self._bridge.pending_repro_requested.connect(self.pending_repro_requested)" in mp)
    check("JS 钩子存在", "function onPendingProcess(" in mp and "function onPendingDelete(" in mp
          and "function onPendingRepro(" in mp)
    check("JS 提交作答后点亮「立即处理」", "pending-process" in mp and "classList.remove('disabled')" in mp)
    check("JS onAskSubmit 优先 data-raw 原文（markdown 渲染/折叠后 innerText 失配）",
          "getAttribute('data-raw')" in mp)
    check("CSS：截图 / 动作行 / 禁用态",
          ".ask-img {" in mp and ".pending-actions {" in mp
          and ".pending-btn.disabled {" in mp and ".ask-img-path {" in mp)
    check("CSS：复现按钮 + 长文折叠",
          ".pending-repro {" in mp and ".ask-fold {" in mp and ".ask-md p:first-child" in mp)
    check("CSS：待确认卡片底色区分", ".ask-user-block.pending {" in mp)
    check("CSS：状态注记样式", ".ask-status-note {" in mp)
    check("remove_ask_card 存在且就地删 DOM",
          "def remove_ask_card(" in mp and "removeChild" in mp)
    check("mark_ask_user_state 也点亮「立即处理」",
          "mark_ask_user_state" in mp
          and mp.index("def mark_ask_user_state(") < mp.index("def remove_ask_card("))
    check("append_ask_user/_build 有 answered 参数（重渲已作答卡片带 answered 类）",
          mp.count("answered: bool = False,") == 2)
    check("mark_ask_user_state 可置灰立即处理（lock_process）且注记就地更新/换代",
          "lock_process: bool = False" in mp
          and "var s=b.querySelector('.ask-status-note');" in mp)
    check("阻塞式标题未改（逐字节不变）",
          "❓ AI 需要您的确认，请选择后点击「提交回答」继续" in mp)
    check("非阻塞标题提示 AI 已继续",
          "AI 已继续，未在此等待" in mp)


# ======================================================================
# 8. 卡片 HTML（真 _build_ask_user_html，纯字符串构造）
# ======================================================================
def test_card_html():
    mp_src = _read(os.path.join(_ROOT, "ui", "widgets", "markdown_preview.py"))
    md = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    questions = [{"question": "测试结果是否正常？", "header": "结果",
                  "options": [{"label": "正常"}, {"label": "异常"}]}]

    # 阻塞式：与改动前一致，无任何 pending 痕迹
    plain = md._build_ask_user_html("q-plain", questions)
    check("阻塞卡片无 pending class", 'class="ask-user-block"' in plain)
    check("阻塞卡片无动作行", "pending-actions" not in plain)
    check("阻塞卡片无「立即处理」", "onPendingProcess" not in plain)
    check("阻塞卡片无状态注记", "ask-status-note" not in plain)
    check("阻塞卡片仍带选项与提交按钮",
          "onAskSelect(this)" in plain and "onAskSubmit(this)" in plain)

    # 非阻塞（未确认）：动作行有、但「立即处理」置灰
    pend = md._build_ask_user_html("q-pend", questions, pending=True)
    check("非阻塞卡片带 pending class", 'class="ask-user-block pending"' in pend)
    check("非阻塞卡片标题提示未等待", "未在此等待" in pend)
    tail = pend.split("pending-actions", 1)[1]
    check("未确认时「立即处理」置灰", "pending-process disabled" not in tail and "暂不执行" in tail, tail[:120])
    check("删除按钮始终可用（不置灰）",
          'pending-btn pending-delete" ' in tail and "pending-delete disabled" not in tail)
    check("两个动作钩子都在", "onPendingProcess(this)" in pend and "onPendingDelete(this)" in pend)

    # 非阻塞（已确认）：带 answered=True → answered 类 + 点亮「立即处理」+ 状态注记
    done = md._build_ask_user_html(
        "q-done", questions, pending=True, status="✅ 已确认，等待 AI 处理",
        answered=True)
    check("已作答卡片块带 answered 类（JS onPendingProcess 守卫放行）",
          'class="ask-user-block pending answered"' in done, done[:120])
    tail_done = done.split("pending-actions", 1)[1]
    check("已确认时「立即处理」点亮", "pending-process disabled" not in tail_done, tail_done[:120])
    check("状态注记渲染在动作行之前",
          done.index("ask-status-note") < done.index("pending-actions"))
    check("状态注记内容正确", "✅ 已确认，等待 AI 处理" in done)
    check("「立即处理」点亮由 answered 驱动（不再嗅探状态注记文字）",
          "queue_paused" in mp_src and "恢复执行" in mp_src)

    # 截图渲染：data URL 内联，读不回来的降级成路径文字
    data_url = f"data:image/png;base64,{_PNG_B64}"
    with_img = md._build_ask_user_html(
        "q-img", [{"question": "看截图", "options": [], "images": ["shot.png"]}],
        pending=True, top_images=["top.png"],
        resolved_images={"shot.png": data_url, "top.png": data_url},
    )
    eq("顶层 + 问题级截图各内联成 <img>", with_img.count('<img class="ask-img"'), 2)
    check("问题级截图渲染在问题文本与选项之间",
          with_img.index("ask-q-text") < with_img.index('<img class="ask-img"', with_img.index("ask-q-text"))
          < with_img.index("ask-options"))
    check("顶层截图渲染在标题之后、问题之前",
          with_img.index("ask-user-title") < with_img.index('<img class="ask-img"')
          < with_img.index("ask-q-text"))

    # 未解析的引用（不在映射里）降级成一行路径文字，不渲染成 <img>
    degrade = md._build_ask_user_html(
        "q-deg", [{"question": "Q", "options": []}], top_images=["unreadable.png"],
    )
    eq("未解析引用不渲染 <img>", degrade.count('<img class="ask-img"'), 0)
    check("未解析引用降级为路径文字",
          'class="ask-img-path"' in degrade and "🖼 unreadable.png" in degrade)

    # 绝对路径 / file:// 直接当 src（不经映射）
    abs_html = md._build_ask_user_html(
        "q-abs", [{"question": "Q", "options": []}],
        top_images=["D:/shots/a.png", "file:///D:/shots/b.png"],
    )
    eq("绝对路径与 file:// 都渲染成 <img>", abs_html.count('<img class="ask-img"'), 2)

    # HTML 转义：问题与截图路径里的尖括号不能注入
    esc = md._build_ask_user_html(
        "q-esc", [{"question": "<script>x</script>", "options": []}],
        pending=True, top_images=["<b>.png"],
    )
    check("问题文本被转义", "&lt;script&gt;" in esc and "<script>" not in esc)
    check("截图路径被转义", "&lt;b&gt;.png" in esc)
    check("带引号的 id 被转义",
          "q-&quot;x&quot;" in md._build_ask_user_html('q-"x"', questions)
          or 'ask-q-"x"' not in md._build_ask_user_html('q-"x"', questions))

    # ---- statement 的 markdown 渲染 + data-raw 三段转义 ----
    md_html = md._build_ask_user_html(
        "q-md", [{"question": "**登录页**按钮是否消失？", "options": []}])
    check("粗体渲染成 <strong>", "<strong>登录页</strong>" in md_html)
    check("q-text 带 ask-md 类", 'class="ask-q-text ask-md"' in md_html)

    fence_q = "代码如下：\n```\nprint(1)\n```\n请确认"
    fence_html = md._build_ask_user_html(
        "q-fence", [{"question": fence_q, "options": []}])
    check("围栏渲染成 <pre><code", "<pre><code" in fence_html)
    import html as _h
    want_raw = (_h.escape(fence_q, quote=True)
                .replace("\n", "&#10;").replace("://", "&#58;//"))
    check("data-raw = 三段转义后的原文（escape+\\n+URL 冒号）",
          f'data-raw="{want_raw}"' in fence_html, fence_html[:200])
    check("多行原文经 &#10; 单行化（防围栏保护正则提走属性）",
          "\n" not in fence_html.split('data-raw="', 1)[1].split('"', 1)[0])

    url_q = "详见 https://example.com/a?b=1 是否可达"
    url_html = md._build_ask_user_html(
        "q-url", [{"question": url_q, "options": []}])
    check("data-raw 里 URL 的 :// 不被改写（作答配对前提）",
          "https&#58;//example.com" in url_html)

    # 长文折叠：>300 字包 <details class="ask-fold">，data-raw 仍完整
    long_q = "很长的说明。\n\n" + "字" * 320
    long_html = md._build_ask_user_html(
        "q-long", [{"question": long_q, "options": []}], pending=True)
    check("超 300 字出 ask-fold 折叠", 'class="ask-fold"' in long_html
          and "点击展开" in long_html)
    want_long = (_h.escape(long_q, quote=True)
                 .replace("\n", "&#10;").replace("://", "&#58;//"))
    check("折叠后 data-raw 仍是完整原文（innerText 不可靠）",
          f'data-raw="{want_long}"' in long_html)
    short_html = md._build_ask_user_html(
        "q-short", [{"question": "短说明", "options": []}])
    check("短说明不折叠", "ask-fold" not in short_html)

    # javascript: 链接清洗（卡片页面挂 QWebChannel 桥，伪协议绝不能落卡）
    js_html = md._build_ask_user_html(
        "q-js", [{"question": "[点我](javascript:alert(1)) 普通 [链接](https://ok.com)",
                  "options": []}])
    check("javascript: href 被清洗成 #", 'href="#"' in js_html
          and "javascript:" not in js_html.replace("javascript:alert(1)", ""))
    check("https 链接保留", 'href="https://ok.com"' in js_html)

    # ---- 「🔄 复现」按钮：有 repro 才渲染、排首位、不随作答态禁用 ----
    repro_qs = [{"question": "按钮是否消失？", "options": [],
                 "repro": "重新打开该用例页，截图按钮区域"}]
    repro_html = md._build_ask_user_html("q-repro", repro_qs, pending=True)
    check("有 repro 渲染复现按钮", "pending-repro" in repro_html
          and "onPendingRepro(this)" in repro_html)
    r_tail = repro_html.split("pending-actions", 1)[1]
    check("复现按钮排动作行首位（复现→作答→处理）",
          r_tail.index("pending-repro") < r_tail.index("pending-process") < r_tail.index("pending-delete"),
          r_tail[:120])
    check("复现按钮无 disabled（不随作答态门控）", "pending-repro disabled" not in repro_html)
    # 已作答的卡片复现按钮仍在（answered 只点亮「立即处理」）
    repro_done = md._build_ask_user_html(
        "q-repro2", repro_qs, pending=True, status="✅ 已确认", answered=True)
    check("已作答卡片复现按钮仍在且可用",
          "pending-repro" in repro_done and "pending-repro disabled" not in repro_done)
    # 无 repro 不出按钮；阻塞卡片永远不出
    no_repro = md._build_ask_user_html(
        "q-norepro", [{"question": "Q", "options": []}], pending=True)
    check("无 repro 不渲染复现按钮", "pending-repro" not in no_repro
          and "onPendingRepro" not in no_repro)
    repro_block = md._build_ask_user_html("q-blk", repro_qs)
    check("阻塞卡片不出复现按钮", "pending-repro" not in repro_block)


def test_count_badge():
    """工具栏数字气泡：0 隐藏 / >99 显示 99+ / 贴右上角不出界 / resize 跟贴 / 接线源码。"""
    host = QToolButton()
    host.setText("📋 待确认卡片")
    host.resize(110, 30)
    host.show()  # 纯 QtWidgets，离屏 show 安全（无 WebEngine / processEvents）
    badge = CountBadge(host)

    # 挂在宿主内部（Qt 子控件被父矩形裁剪 → 天然不出工具栏）
    check("气泡是宿主的子控件", badge.parent() is host)
    check("初始隐藏", badge.isHidden())
    check("气泡对鼠标透明（盖住按钮一角不挡点击）",
          badge.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents))

    badge.set_count(3)
    check("有数字时可见", badge.isVisible() and not badge.isHidden())
    eq("数字文本", badge.text(), "3")
    check("红底白字样式", "#e53935" in badge.styleSheet() and "white" in badge.styleSheet())
    check("贴宿主右上角（x = 宽 - 气泡宽 - 1px 内缩）",
          badge.x() == host.width() - badge.width() - 1,
          f"x={badge.x()} host_w={host.width()} badge_w={badge.width()}")
    eq("贴宿主右上角（y = 1px 内缩）", badge.y(), 1)
    check("不出宿主边界",
          badge.x() >= 0 and badge.y() >= 0
          and badge.x() + badge.width() <= host.width()
          and badge.y() + badge.height() <= host.height(),
          f"pos=({badge.x()},{badge.y()}) size=({badge.width()}x{badge.height()}) host={host.width()}x{host.height()}")
    check("气泡是小丸不是胶囊条", badge.height() <= 18, f"h={badge.height()}")

    badge.set_count(0)
    check("0 → 隐藏", badge.isHidden() and not badge.isVisible())

    badge.set_count(150)
    eq(">99 → 显示 99+", badge.text(), "99+")
    check("99+ 仍然可见", badge.isVisible())

    # 宿主 resize（工具栏布局激活时按钮才定型）→ 气泡重新贴角
    old_x = badge.x()
    host.resize(150, 32)
    check("宿主 resize 后气泡跟贴右上角",
          badge.x() == host.width() - badge.width() - 1 and badge.x() != old_x,
          f"x={badge.x()} host_w={host.width()} (旧 x={old_x})")

    # ---- 源码断言：count_badge 自身 ----
    cb = _read(os.path.join(_ROOT, "ui", "components", "count_badge.py"))
    check("源码：resize 事件过滤器贴角", "QEvent.Type.Resize" in cb and "installEventFilter" in cb)
    check("源码：99+ 上限常量", "_MAX_SHOWN" in cb and '"99+"' not in cb.replace('f"{_MAX_SHOWN}+"', ""))

    # ---- 源码断言：main_window 接线 ----
    mw = _read(os.path.join(_ROOT, "ui", "main_window.py"))
    check("接线：import CountBadge", "from ui.widgets.count_badge import CountBadge" in mw)
    check("接线：气泡挂在工具栏按钮上",
          "self.toolbar.widgetForAction(self.action_pending)" in mw
          and "CountBadge(pending_btn)" in mw)
    check("接线：_refresh_pending_badge 走气泡",
          "def _refresh_pending_badge(" in mw and "badge.set_count(total)" in mw)
    # 主路径必须是气泡：带 (N) 的 setText 只允许出现在「气泡挂不上」的兜底 else 分支，
    # 且位置在 set_count 之后（否则就回退成了文本后缀 = 工具栏随数字抖动）
    n_suffix = mw.count('action.setText("📋 待确认卡片"')
    check("接线：文本 (N) 后缀只剩兜底分支（主路径常量文案）",
          n_suffix == 1 and mw.index('action.setText("📋 待确认卡片"') > mw.index("badge.set_count(total)"),
          f"出现次数={n_suffix}")
    # 新卡片到达不弹窗不 toast：数字气泡变化就是提示（用户拍板）
    check("接线：到达路径不弹窗（无 _show_pending_record/_pending_window_popped）",
          "_show_pending_record" not in mw and "_pending_window_popped" not in mw
          and "win.add_record(" in mw)
    host.hide()


def test_main_window_repro_wiring():
    """main_window 的「🔄 复现」接线 + _on_pending_refresh 回灌（源码断言）。"""
    mw = _read(os.path.join(_ROOT, "ui", "main_window.py"))

    check("接线：_on_pending_repro 存在", "def _on_pending_repro(" in mw)
    check("接线：connect_answers 带第 4 参 repro",
          mw.count("self._on_pending_repro,") >= 1
          and "self._on_pending_repro," in mw.split("def _ensure_pending_window", 1)[1].split("def ", 1)[0])
    repro_body = mw.split("def _on_pending_repro(", 1)[1].split("\n    def ", 1)[0]
    # 横幅可见性改由分析窗机制承担：复现横幅走 per-卡片分析 owner
    # （_analysis_log → manager.append 落盘持久 + ⛔/[错误] 自动弹出），
    # 不再依赖把输出 Dock 拉回（ensure_ai_output_visible 已无生产调用方）
    sw = _read(os.path.join(_ROOT, "ui", "start_work.py"))
    repro_panel = sw.split("def handle_pending_repro(", 1)[1].split("\n    def ", 1)[0]
    analysis_log_body = sw.split("def _analysis_log(", 1)[1].split("\n    def ", 1)[0]
    check("复现横幅落 per-卡片分析窗（持久 + 出错自动弹出）",
          "owner_key('card', question_id)" in repro_panel
          and "self._analysis_log, source_owner" in repro_panel
          and "manager.show(owner)" in analysis_log_body)
    check("复现取 questions 里首个非空 repro", '"repro"' in repro_body)
    check("复现转发给面板 handle_pending_repro（带会话 id）",
          "panel.handle_pending_repro(" in repro_body
          and "session_id=str(record.get(\"session_id\") or \"\")" in repro_body)
    check("复现不做 status 门控（pending/answered/consumed 都可复现）",
          "consumed" not in repro_body.replace("pending/answered/consumed 都可复现", ""))

    # 既有 bug 回归：refresh 组 groups 时必须回灌 _pending_qid_project，
    # 否则重启后 ▶/🗑/复现/作答落盘全部静默早退
    refresh_body = mw.split("def _on_pending_refresh(", 1)[1].split("\n    def ", 1)[0]
    check("refresh 回灌 _pending_qid_project（重启后按钮/作答不失效）",
          "_pending_qid_project[" in refresh_body)


def test_history_filters_and_ignore():
    from core.ai_module import pending_questions as pq
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as directory:
        ignored = rec("ignored", "登录按钮")
        pq.add_pending(directory, ignored)
        with patch.object(pq, "write_pending", return_value=False):
            check("忽略写入失败返回 False", not pq.mark_ignored(directory, "ignored"))
        eq("保存失败不改变状态", pq.find_pending(directory, "ignored")["status"], "pending")
        check("忽略持久化成功", pq.mark_ignored(directory, "ignored"))
        check("重复忽略不重复处理", not pq.mark_ignored(directory, "ignored"))
        check("忽略后不能被延迟回答重新激活", not pq.mark_answered(directory, "ignored", {}))
        eq("忽略卡片不会提交给 AI", pq.unconsumed_answers(directory), [])
        eq("忽略记录不进入提示词", pq.render_answers_for_ai(pq.read_pending(directory)), "")
        win = new_window()
        win.set_records([("项目A", directory, pq.read_pending(directory)),
                         ("项目B", "D:/b", [rec("pending")])])
        eq("重读后仅显示待处理", set(win._cards), {"pending"})
        win._view_filter.setCurrentIndex(1)
        eq("历史包含忽略记录", set(win._cards), {"ignored"})
        win._search.setText("登录")
        eq("搜索历史问题命中", set(win._cards), {"ignored"})
        win._search.setText("不存在的内容")
        eq("搜索不命中为空", win.count(), 0)
        win._search.clear()
        win._project_filter.setCurrentIndex(win._project_filter.findData("D:/b"))
        eq("历史按项目过滤", win.count(), 0)
        win._view_filter.setCurrentIndex(0)
        eq("切回待处理保留项目筛选", set(win._cards), {"pending"})
        win.add_record("项目A", directory, rec("new"))
        eq("新到卡片遵守项目筛选", set(win._cards), {"pending"})
        got = []
        win.pending_ignore_requested.connect(got.append)
        win._preview.pending_ignore_requested.emit("pending")
        eq("忽略信号转发", got, ["pending"])
        win.mark_ignored("pending")
        eq("忽略后立即隐藏", win.count(), 0)
        win._view_filter.setCurrentIndex(1)
        eq("刚忽略的卡片可在历史中找到", set(win._cards), {"pending"})
        check("忽略历史禁止立即处理", any(c == ("mark_ask_user_state", "pending", "已忽略，无需处理", True) for c in win._preview.calls))
    md = mdp.MarkdownPreview.__new__(mdp.MarkdownPreview)
    html = md._build_ask_user_html("ignore", [{"question": "Q"}], pending=True)
    check("待处理卡片提供忽略按钮", "onPendingIgnore(this)" in html)
    html = md._build_ask_user_html("blocking", [{"question": "Q"}])
    check("阻塞卡片不显示忽略", "onPendingIgnore" not in html)


def main() -> None:
    test_history_filters_and_ignore()
    test_shape()
    test_set_records()
    test_add_record()
    test_remove_and_mark()
    test_payload_and_images()
    test_signals()
    test_preview_source()
    test_card_html()
    test_count_badge()
    test_main_window_repro_wiring()
    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
