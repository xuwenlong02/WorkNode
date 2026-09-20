# -*- coding: utf-8 -*-
"""run_cpu（QThreadPool CPU worker）验证 —— 确认 CPU 绑定函数跑在后台线程（不阻塞 UI）。

覆盖：
  1. ``run_cpu``：函数在**后台线程**执行（不依赖信号交付，用普通线程标志确认）。
  2. ``_CpuRunnable.run`` 同步验证信号：成功发 ``finished``、异常发 ``failed``。
  3. 无 Qt 平台失败时跳过，不误报；断言全走同步属性/标志，不调 processEvents。
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    main_thread = ("MainThread",)

    # ———— 1. run_cpu：函数在后台线程执行（事件循环不驱动信号，只确认函数真的跑起来） ————
    ran = {"v": None, "thread_ok": None}

    def fn() -> int:
        ran["thread_ok"] = __import__("threading").current_thread().name != main_thread[0]
        v = 73
        ran["v"] = v
        return v

    try:
        from utils.async_worker import run_cpu
        run_cpu(fn, lambda v: None)
        for _ in range(100):
            if ran["v"] == 73:
                break
            time.sleep(0.02)
        check("run_cpu 函数执行并返回 (后台线程)", ran["v"] == 73 and ran["thread_ok"] is True,
              f"v={ran['v']} thread_ok={ran['thread_ok']}")
    except Exception as e:  # noqa: BLE001
        check("run_cpu 函数执行", False, f"raised={e!r}")

    # ———— 2. _CpuRunnable.run 同步信号验证（同线程直连，不需事件循环） ————
    try:
        from utils.async_worker import _CpuRunnable, _CpuSignals
        sig = _CpuSignals()
        got = []
        sig.finished.connect(lambda v: got.append(v))
        sig.failed.connect(lambda e: got.append("ERR:" + str(e)))
        _CpuRunnable(lambda: 99, (), {}, sig).run()
        check("成功: run() 发 finished", got == [99], f"got={got}")

        sig2 = _CpuSignals()
        got2 = []

        def boom():
            raise ValueError("boom")

        sig2.finished.connect(lambda v: got2.append(("ok", v)))
        sig2.failed.connect(lambda e: got2.append(("err", str(e))))
        _CpuRunnable(boom, (), {}, sig2).run()
        check("失败: run() 发 failed(含异常名)",
              len(got2) == 1 and got2[0][0] == "err" and "ValueError" in got2[0][1],
              f"got2={got2}")
    except Exception as e:  # noqa: BLE001
        check("_CpuRunnable 信号验证", False, f"raised={e!r}")

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} "
          f"({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
