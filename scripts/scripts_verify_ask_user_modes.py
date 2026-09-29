# -*- coding: utf-8 -*-
"""AskUserQuestion 两种模式验证（纯 Python + 源码断言，零 Qt/WebEngine）。

覆盖：
1. schema：顶层 `blocking`（boolean）+ `images`，每个 question 也有 `images`；
   `required` 仍只有 `questions`（新增字段全部可选 → 老调用方不受影响）。
2. `_make_payload`：`blocking` 缺省 True、显式 False 透传；`_blocking` 进 payload；
   `_images` 只在非空字符串列表时出现；`_question_id` 每调用一个 uuid。
3. **非阻塞**：`ask(payload, blocking=False)` **立刻返回**、不建 Future、不进 `_pending`、
   payload 已推给 UI、`resolve_any` 对该 id 自然返回 False（UI 据此走落盘分支）。
4. **阻塞**：`ask(payload)`（默认）行为与改动前一致——挂起等 Future、`resolve` 唤醒、
   返回答案 dict、`_pending` 清理干净；超时常量仍是 3600。
5. 工具 description 写清两种模式（模型唯一能看到的说明书）。
6. 两个 handler（legacy 单例 / per-run bridge）都走 `_make_payload` → `ask(blocking=)`。
7. 宿主接线源码断言（main_window 分流 / 扫描跳过非阻塞 / 兜底落盘）。
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # GBK 控制台打不出 ▶ 等

from core.ai_module import ask_user_tool as aut
from core.bridge import ask_user as ask_bridge

PASSED = 0
FAILED = 0

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
# 1. schema
# ======================================================================
def test_schema() -> None:
    props = aut._ASK_USER_SCHEMA["properties"]
    eq("schema required 仍只有 questions", aut._ASK_USER_SCHEMA["required"], ["questions"])
    check("顶层有 blocking", "blocking" in props)
    eq("blocking 是 boolean", props["blocking"]["type"], "boolean")
    check("blocking 说明两种模式",
          "阻塞式" in props["blocking"]["description"]
          and "非阻塞式" in props["blocking"]["description"])
    check("顶层有 images", "images" in props and props["images"]["type"] == "array")
    eq("images 元素是 string", props["images"]["items"]["type"], "string")
    qprops = props["questions"]["items"]["properties"]
    check("每个 question 也有 images",
          "images" in qprops and qprops["images"] is props["images"])
    check("question 的 required 未加新字段",
          qprops["images"] is not None
          and props["questions"]["items"]["required"] == ["question", "options"])


# ======================================================================
# 2. _make_payload
# ======================================================================
def test_make_payload() -> None:
    payload, blocking = aut._make_payload({"questions": [{"question": "Q", "options": []}]})
    eq("blocking 缺省 True", blocking, True)
    eq("payload._blocking 缺省 True", payload["_blocking"], True)
    check("payload 带 _question_id", bool(payload.get("_question_id")))
    check("无 images 时不出 _images 键", "_images" not in payload)

    payload2, blocking2 = aut._make_payload(
        {"questions": [], "blocking": False, "images": ["a.png", "b.png"]}
    )
    eq("显式 blocking=False 透传", blocking2, False)
    eq("payload._blocking=False", payload2["_blocking"], False)
    eq("images 转字符串列表", payload2["_images"], ["a.png", "b.png"])

    p3, _ = aut._make_payload({"questions": [], "images": []})
    check("空 images 列表不出键", "_images" not in p3)
    p4, _ = aut._make_payload({"questions": [], "images": "不是列表"})
    check("非列表 images 不出键", "_images" not in p4)
    p5, _ = aut._make_payload({
        "questions": [], "images": ["x.png", None, 7],
    })
    eq("images 元素强制 str（None→'None' 保留位置）", p5["_images"], ["x.png", "None", "7"])

    id1 = aut._make_payload({"questions": []})[0]["_question_id"]
    id2 = aut._make_payload({"questions": []})[0]["_question_id"]
    check("每次调用新 uuid", id1 != id2)

    # 字符串问题容错仍生效
    p6, _ = aut._make_payload({"questions": ["纯字符串问题"]})
    eq("字符串问题被规整成 dict", p6["questions"][0]["question"], "纯字符串问题")


# ======================================================================
# 3./4. 非阻塞 vs 阻塞
# ======================================================================
def test_modes() -> None:
    async def run() -> None:
        # ── 非阻塞 ──
        bridge = ask_bridge.AskUserBridge()
        pushed: list[tuple[str, dict]] = []
        bridge.configure(lambda qid, p: pushed.append((qid, p)))
        payload = {"_question_id": "nb-1", "_blocking": False, "questions": []}

        result = await bridge.ask(payload, blocking=False)
        eq("非阻塞立刻返回 answered=False", result.get("answered"), False)
        eq("非阻塞回执 pending=True", result.get("pending"), True)
        check("非阻塞回执提示不要等待",
              "不要等待" in result.get("reason", "") and "继续" in result.get("reason", ""))
        eq("非阻塞不建 Future", bridge._pending, {})
        eq("非阻塞仍推给 UI 一次", len(pushed), 1)
        eq("推给 UI 的 id 正确", pushed[0][0], "nb-1")
        eq("resolve_any 对非阻塞 id 返回 False",
           ask_bridge.resolve_any("nb-1", {"responses": []}), False)

        # ── 阻塞（行为不回归）──
        bridge2 = ask_bridge.AskUserBridge()
        pushed2: list[tuple[str, dict]] = []
        bridge2.configure(lambda qid, p: pushed2.append((qid, p)))
        payload2 = {"_question_id": "blk-1", "questions": [{"question": "Q", "options": []}]}

        task = asyncio.create_task(bridge2.ask(payload2))
        await asyncio.sleep(0.05)
        check("阻塞式在作答前挂起（未完成）", not task.done())
        eq("阻塞式进了 _pending", list(bridge2._pending), ["blk-1"])
        eq("阻塞式推给 UI", [q for q, _ in pushed2], ["blk-1"])

        answer = {"responses": [{"question": "Q", "answers": ["A"]}]}
        check("resolve 唤醒返回 True", bridge2.resolve("blk-1", answer) is True)
        got = await asyncio.wait_for(task, timeout=2)
        eq("阻塞式拿到答案", got, answer)
        eq("阻塞式结束后 _pending 清空", bridge2._pending, {})
        check("重复 resolve 返回 False", bridge2.resolve("blk-1", answer) is False)

        # cancel_all 仍能取消挂起中的阻塞问题（停止/中断路径）
        bridge3 = ask_bridge.AskUserBridge()
        payload3 = {"_question_id": "blk-2", "questions": []}
        task3 = asyncio.create_task(bridge3.ask(payload3))
        await asyncio.sleep(0.05)
        bridge3.cancel_all()
        try:
            await asyncio.wait_for(task3, timeout=2)
            check("cancel_all 后任务结束（不挂到超时）", True)
        except asyncio.CancelledError:
            check("cancel_all 后任务结束（不挂到超时）", True)
        eq("cancel_all 清空 _pending", bridge3._pending, {})

        # 未注册回调时 ask 不炸
        quiet = ask_bridge.AskUserBridge()
        r = await quiet.ask({"_question_id": "nb-2"}, blocking=False)
        eq("未配置 on_ask 返回未登记（非阻塞）", r.get("pending"), False)

    asyncio.run(run())


# ======================================================================
# 5./6. description 与 handler
# ======================================================================
def test_description_and_handler() -> None:
    desc = aut._ASK_USER_DESCRIPTION
    check("description 提阻塞式", "阻塞式" in desc)
    check("description 提非阻塞式", "非阻塞式" in desc)
    check("description 说明非阻塞立刻返回", "立刻返回" in desc)
    check("description 指向待确认卡片窗口", "待确认卡片" in desc)
    check("description 提截图证据", "截图" in desc)
    eq("阻塞超时常量未变（3600s 语义不动）", ask_bridge.ASK_USER_TIMEOUT_SEC, 3600)

    src = _read(os.path.join(_ROOT, "core", "ai_module", "ask_user_tool.py"))
    eq("两处 handler 都走 _make_payload", src.count("payload, blocking = _make_payload(args)"), 2)
    eq("两处 handler 都传 blocking", src.count("await bridge.ask(payload, blocking=blocking)"), 1)
    eq("legacy handler 传 blocking", src.count("await get_bridge().ask(payload, blocking=blocking)"), 1)
    src = _read(os.path.join(_ROOT, "core", "bridge", "ask_user.py"))
    check("ask 签名带 blocking 参数且默认 True",
          "async def ask(self, payload: dict, blocking: bool = True)" in src)
    check("非阻塞分支在拿 loop 之前（不建 Future）",
          src.index("if not blocking:") < src.index("loop = asyncio.get_running_loop()"))


# ======================================================================
# 7. 宿主接线源码断言
# ======================================================================
def test_host_wiring() -> None:
    mw = _read(os.path.join(_ROOT, "ui", "main_window.py"))
    check("main_window 读 _blocking 分流",
          'payload.get("_blocking") is False' in mw)
    check("main_window 有 _handle_pending_question",
          "def _handle_pending_question(" in mw)
    check("非阻塞走专用窗口、不渲染进 AI 输出面板",
          "_handle_pending_question(" in mw)
    check("非阻塞调用带上提问 run 自己的会话 id（卡片按所在会话恢复）",
          'run_session_id=str(getattr(rs, "session_id", "") or "")' in mw)
    # 调用点关键字参数必须与 store 的 new_record 真签名一致（真机事故：
    # 调用方写成 project_name= 而 new_record 只收 project= → TypeError 崩溃）
    import inspect
    import re

    from core.ai_module import pending_questions as pq_mod

    _fn = mw[mw.index("def _handle_pending_question("):]
    _fn = _fn[:_fn.index("\n    def ")]
    _call = _fn[_fn.index("pq.new_record("):]
    _call = _call[:_call.index("\n        )")]
    _kwargs = set(re.findall(r"\b([A-Za-z_]\w*)\s*=(?!=)", _call))
    _params = set(inspect.signature(pq_mod.new_record).parameters)
    check("new_record 调用点关键字与 store 签名一致（无 project_name= 漂移）",
          _kwargs <= _params,
          f"多余关键字={sorted(_kwargs - _params)} 合法参数={sorted(_params)}")
    check("落盘用 pending_questions.add_pending", "pq.add_pending(" in mw)
    check("截图物化在用前调用", "pq.materialize_images(" in mw)
    check("新卡片到达不弹窗（无 _pending_window_popped 弹出语义，只 add_record + 角标）",
          "_pending_window_popped" not in mw and "win.add_record(" in mw)
    check("「立即处理」消费后就地翻卡（notify_pending_consumed → mark_consumed）",
          "def notify_pending_consumed(" in mw and "win.mark_consumed(" in mw)
    check("作答兜底落盘 _save_pending_answer",
          "def _save_pending_answer(" in mw and "pq.mark_answered(" in mw)
    check("角标刷新 _refresh_pending_badge",
          "def _refresh_pending_badge(" in mw)
    check("菜单/工具栏入口 _on_pending_focus",
          "def _on_pending_focus(" in mw and "action_pending" in mw)
    check("入口文案带角标计数",
          '"📋 待确认卡片' in mw)
    check("「立即处理」委派面板 handle_pending_answers（带卡片记录的会话 id）",
          "panel.handle_pending_answers(" in mw
          and 'session_id=str(record.get("session_id") or "")' in mw)
    check("删除走 delete_pending", "pq.delete_pending(" in mw)

    sw = _read(os.path.join(_ROOT, "ui", "start_work.py"))
    check("start_work 有 _pending_answers_section",
          "def _pending_answers_section(" in sw)
    check("start_work 的答复段用 unconsumed_answers",
          "unconsumed_answers(project_dir)" in sw)
    check("start_work 有消费点 _consume_pending_answers",
          "def _consume_pending_answers(" in sw and "mark_consumed(" in sw)
    check("消费点回调主窗口就地翻卡",
          "notify_pending_consumed(ids)" in sw)
    check("消费点以提示词是否带该段为准（流水线节点不吃掉答复）",
          "ANSWERS_SECTION_HEADING not in user_prompt" in sw)
    check("消费点在 run_ai 之后（带会话过滤，与注入同源）",
          sw.index("self._consume_pending_answers(user_prompt, session_filter=answers_session_filter)")
          > sw.index("main_window.run_ai("))
    # 守卫已迁到 _drain_pending_cards → _pending_session_busy：按卡片**所属会话**
    # 判忙（processing 记录 / run 注册表同会话 / 流水线 / loop），空会话回落
    # `_any_run_alive()`——流水线节点间隙里 client 已摘、is_claude_running 为
    # False 但流水线仍在跑，必须算忙（否则与下一个节点撞 CLI 会话锁 = 串会话）
    _hp = sw[sw.index("def handle_pending_answers("):]
    _hp = _hp[:_hp.index("\n    def ")]
    _dr = sw[sw.index("def _drain_pending_cards("):]
    _dr = _dr[:_dr.index("\n    def ")]
    check("排空先按所属会话判忙（_any_run_alive 含节点间隙）",
          "self._pending_session_busy(" in _dr
          and "pq.answer_ready(record)" in _dr)
    _pb = sw[sw.index("def _pending_session_busy("):]
    _pb = _pb[:_pb.index("\n    def ")]
    check("判忙空会话回落 _any_run_alive（勿用 is_claude_running）",
          "return self._any_run_alive()" in _pb
          and "is_claude_running(" not in _pb)
    check("忙时入队不再拒绝（队列连续执行）",
          "_enqueue_pending_cards(qids)" in _hp)
    _lp = sw[sw.index("def _launch_pending_card("):]
    _lp = _lp[:_lp.index("\n    def ")]
    # 答复进入 AI 上下文的唯一通道改型：不再经 answers_session_filter 注入
    # _build_ai_prompt，而是 card_prompt(record) 直接把该卡的答复与执行上下文
    # 组进提示词（render_answers_for_ai(card_only) + execution_context）
    check("_launch_pending_card 提示词 = card_prompt（答复随提示词单卡投递）",
          "card_prompt(record)" in _lp
          and "session_resume_id=''" in _lp
          and "session_sink=run.session" in _lp)
    check("卡片 run 为隔离子会话（card_scope 剥离项目级注入与隐式续接）",
          "card_scope=True" in _lp
          and "if not card_scope:" in sw
          and "self._consume_pending_answers(user_prompt, session_filter=answers_session_filter)" in sw)
    check("_pending_answers_section: None = 不注入（普通 run 不读盘不携带，勿回退）",
          "if session_filter is None:" in sw)
    check("handle_pending_answers 不新增发 run 路径（复用 _run_ai_with_prompt）",
          "self._run_ai_with_prompt(" in sw
          and sw.count("def handle_pending_answers(") == 1)
    check("普通 AI 未选步骤也可运行（自动降级项目级用户请求）",
          "requested_use_task = self.ai_assistant.use_task()" in sw
          and "use_task = bool(requested_use_task and step is not None)" in sw
          and "请先在左侧工作树中选择一个步骤" not in sw)
    check("待确认卡片仍显式声明不要求步骤",
          "no_step_required=True" in sw)

    # 「🔄 复现」链路：main_window 查记录转发、面板 resume 卡片会话复现场景
    check("「复现」委派面板 handle_pending_repro（带会话 id 与复现指令）",
          "panel.handle_pending_repro(" in mw)
    check("main_window 有 _on_pending_repro 槽", "def _on_pending_repro(" in mw)
    check("start_work 有 handle_pending_repro",
          "def handle_pending_repro(" in sw)
    _hr = sw[sw.index("def handle_pending_repro("):]
    _hr = _hr[:_hr.index("\n    def ")]
    # 剥 docstring（说明文字会提到参数名，断言只看代码本体）
    if '"""' in _hr:
        _ds_end = _hr.index('"""', _hr.index('"""') + 3) + 3
        _hr = _hr[:_hr.index('"""')] + _hr[_ds_end:]
    check("handle_pending_repro 先查本项目是否在跑（同 ▶ 的守卫语义）",
          "if self._any_run_alive():" in _hr
          and "is_claude_running(" not in _hr)
    check("handle_pending_repro 按卡片会话恢复（session_resume_id）",
          "session_resume_id=session_id" in _hr)
    # 安全关键锁：复现 run 绝不注入/消费答复（用户拍板防串台）——
    # 函数体内出现 answers_session_filter 即回退
    check("handle_pending_repro 不带 answers_session_filter（复现≠处理答复）",
          "answers_session_filter" not in _hr)
    check("复现提示词含复现指令段", "【复现指令】" in _hr)


def main() -> None:
    test_schema()
    test_make_payload()
    test_modes()
    test_description_and_handler()
    test_host_wiring()
    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
