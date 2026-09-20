# -*- coding: utf-8 -*-
"""⏹️ 停止按钮验证（ui/components/ai_assistant.py）—— **非阻塞停止**。

用户报的 bug（「流水线跑起来无法停止」）的根因不在停止链路本身
（run_stopped → notify_stop 是通的），而在 **UI 线程同步 join 冻结**：
旧实现 `_on_ai_button_clicked` 在 UI 线程里直接调 ``stop_claude``，而
``ClaudeAIClient.stop()`` 是 interrupt → join(5) → 强断 → join(5)，最坏
~10 秒冻住整个窗口。

修后的契约（勿回退）：
  ① ``run_stopped`` **同步**发出（点击的同一调用栈里）——串行执行器当下
     就中止、按钮立即恢复常态，用户看到的停止是「立刻」的；
  ② ``stop_claude`` 在**后台 daemon 线程**里执行（绝不阻塞 UI 线程）；
  ③ ``_stopping`` 防抖：一次停止在途时连点不叠加线程；
  ④ ``add_run`` 复位防抖（停止期间用户又起新 run，那个 run 必须还能停）；
  ⑤ 结果经 ``_stop_done(ok)`` 信号回报（跨线程自动排队），UI 线程槽里
     解除防抖 + 输出一行结果。

💀 强制停止按钮已按用户要求删除（「没必要」——温和 ``stop_claude`` 内部
join 超时后本就升级 ``_force_disconnect`` 强断，无需单独入口）；client 层
``force_kill_claude`` 注册表函数保留（``scripts_verify_multi_client.py`` 覆盖）。

环境注意：offscreen QtWidgets（AIAssistant 无 WebEngine；FloatingAIWindow
惰性 import 且本脚本不触碰）；**绝不调 processEvents**（离屏沙箱会崩），
跨线程结果用 ``Qt.DirectConnection`` 直连记录（不经事件循环）。
"""
import os
import sys
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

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


def wait_until(cond, timeout=5.0, interval=0.02):
    import time
    deadline = time.time() + timeout
    while time.time() < deadline:
        if cond():
            return True
        time.sleep(interval)
    return cond()


def main() -> int:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    assert app is not None

    import core.ai_module as aim
    from ui.components.ai_assistant import AIAssistant

    # —— 假件：记录调用与所在线程；stop 用每调用独立 Event 挂住「停止在途」 ——
    calls = []      # [(key, 是否主线程)]
    gates = []      # 每次 stop 一个 Event（结束时统一放行）

    def fake_stop(key=None):
        ev = threading.Event()
        gates.append(ev)
        calls.append((key, threading.current_thread() is threading.main_thread()))
        ev.wait(timeout=5)
        return True

    orig_stop = aim.stop_claude
    aim.stop_claude = fake_stop
    try:
        w = AIAssistant()
        w.set_client_key("wsA::run1")
        stopped = []          # run_stopped 次数
        out = []              # ai_output_signal 行
        done = []             # _stop_done(ok)（DirectConnection 直收）
        w.run_stopped.connect(lambda: stopped.append(1))
        w.ai_output_signal.connect(out.append)
        w._stop_done.connect(lambda ok: done.append(ok),
                             Qt.ConnectionType.DirectConnection)

        w.add_run("run1")
        w.add_run("run2")
        check("1a 计数制登记后运行中、按钮变「停止」",
              w.is_running() and w.ai_float_btn.text() == "⏹️ 停止 AI")

        # —— 2. 点 ⏹️：run_stopped 同步发、按钮立刻恢复、真停走后台线程 ——
        w._on_ai_button_clicked()
        check("2a run_stopped 在点击的同一调用栈里同步发出",
              stopped == [1], f"stopped={stopped}")
        check("2b 登记当场清空（按钮立即恢复常态）",
              not w.is_running() and w.ai_float_btn.text() == "🤖 AI 协助")
        check("2c 防抖置位（停止在途）", w._stopping is True)
        check("2d 提示行可见（⏹️ 正在停止）", any("正在停止" in t for t in out))
        check("2e stop_claude 在后台线程被调（不冻 UI）",
              wait_until(lambda: len(calls) == 1) and calls[0][1] is False,
              f"calls={calls}")

        # —— 3. 防抖：停止在途时连点不叠加线程、不重复发信号 ——
        w._on_ai_button_clicked()
        w._on_ai_button_clicked()
        check("3a 防抖：在途时连点不新增调用",
              len(calls) == 1 and stopped == [1],
              f"calls={len(calls)} stopped={len(stopped)}")

        # —— 4. 后台线程收尾 → 结果经 _stop_done 回报（ok=True）——
        gates[0].set()
        check("4a _stop_done 收到 ok=True",
              wait_until(lambda: done == [True]), f"done={done}")
        w._on_stop_done(True)   # 队列投递到 UI 线程后的槽语义（直调等价）
        check("4b 槽解除防抖 + 输出结果行",
              w._stopping is False and any("停止成功" in t for t in out))
        w._on_stop_done(False)
        check("4c 失败回报不再指向已删除的 💀 按钮",
              w._stopping is False and any("停止失败" in t for t in out))

        # —— 5. add_run 复位防抖：停止期间又起新 run → 那个 run 必须还能停 ——
        w.add_run("run3")
        check("5a 新 run 登记后防抖已复位", w._stopping is False and w.is_running())
        w._on_ai_button_clicked()             # 第二次停止（calls[1]，挂在自己的门上）
        check("5b 第二次停止照常发起",
              len(stopped) == 2 and w._stopping is True,
              f"stopped={len(stopped)}")
        w.add_run("run9")                     # 停止在途时又登记新 run
        check("5c add_run 复位「停止中」状态", w._stopping is False)
        w._on_ai_button_clicked()             # run9 也得能停（第三次）
        check("5d 复位后新 run 可再停（第三次停止发起）",
              len(stopped) == 3 and wait_until(lambda: len(calls) == 3),
              f"stopped={len(stopped)} calls={len(calls)}")
        check("5e 三次停止全在后台线程", all(c[1] is False for c in calls), f"{calls}")

        # —— 6. set_client_key(None)：未绑定时停全部（兜底语义） ——
        for ev in gates:
            ev.set()
        w._on_stop_done(True)
        w.set_client_key(None)
        w.add_run("runZ")
        calls.clear()
        w._on_ai_button_clicked()
        check("6a 未绑定 key → stop_claude(None)（兜底停全部）",
              wait_until(lambda: calls and calls[0][0] is None)
              and calls[0][1] is False,
              f"calls={calls}")

        # —— 7. 💀 强制停止按钮已删除（UI 单一停止入口；client 层强断保留） ——
        check("7a 没有 force_stop_btn 属性（按钮整体移除）",
              not hasattr(w, "force_stop_btn"))
        check("7b _on_force_stop_clicked 处理器已删除",
              not hasattr(AIAssistant, "_on_force_stop_clicked"))
        check("7c 布局里没有 💀 按钮（只剩切换位·会话管理·AI 协助）",
              [w.layout().itemAt(i).widget().text()
               for i in range(w.layout().count()) if w.layout().itemAt(i).widget()]
              == ["📋 会话管理", "🤖 AI 协助"])

        # —— 8. insert_leading_widget：外部控件插到「会话管理」左侧 ——
        from PyQt6.QtWidgets import QPushButton
        lead = QPushButton("⇄ 测试")
        w.insert_leading_widget(lead)
        texts = [w.layout().itemAt(i).widget().text()
                 for i in range(w.layout().count()) if w.layout().itemAt(i).widget()]
        check("8a 外部控件插到最前（会话管理左侧）", texts[0] == "⇄ 测试", f"{texts}")
        check("8b 其余按钮顺序不变", texts[1:] == ["📋 会话管理", "🤖 AI 协助"])

        # 源码守卫：强杀 import/按钮残留不再出现（client 层 force_kill 不在 UI 引）
        src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "ui", "components", "ai_assistant.py"),
                   encoding="utf-8").read()
        check("7d 源码无 force_kill_claude / force_stop 残留（client 层强断在 stop 内）",
              "force_kill_claude" not in src and "force_stop" not in src)

        for ev in gates:
            ev.set()
    finally:
        for ev in gates:
            ev.set()
        aim.stop_claude = orig_stop

    print(f"\n=== stop_button: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
