"""UI 线程卡死监视：事件循环停跳超阈值时把全线程 Python 栈落盘。

真机事故（2026-11-18「按模板生成文件」界面卡死）：冻结恢复后没有任何栈可查，
静态排查无法定案。本监视器补上这块诊断盲区：

- UI 线程经 ``beat()``（QTimer 周期调用）刷新心跳时间戳；
- 后台 daemon 线程发现停跳超过 ``threshold`` 秒 → 用 ``sys._current_frames()``
  把**全部线程**的栈追加写入 ``.worknode/logs/ui-freeze.log``（一次卡死只记
  一次，恢复后重新武装，多次卡死各自留档）；
- 零 Qt 依赖（beat 由宿主 QTimer 驱动）、健康时零成本；日志写失败静默。

只能拍到 Python 栈；纯原生/合成器停摆（如 GPU 嵌入窗口死锁）表现为
「MainThread 停在 paint/composite 附近或栈无异常」——这本身就是判定证据。
"""
from __future__ import annotations

import os
import sys
import threading
import time
import traceback
from pathlib import Path


class UIFreezeWatchdog:
    """心跳 + 停跳检测；``start()`` 一步完成线程与定时器接线。"""

    def __init__(self, log_path, *, threshold=5.0, interval=1.0, clock=time.monotonic):
        self._log_path = Path(log_path)
        self._threshold = float(threshold)
        self._interval = float(interval)
        self._clock = clock
        self._last_beat = clock()
        self._frozen = False
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # 宿主接线
    # ------------------------------------------------------------------
    def beat(self) -> None:
        """UI 线程心跳（QTimer 周期调用；只在 UI 线程跑）。"""
        self._last_beat = self._clock()

    def start(self) -> "UIFreezeWatchdog":
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name='UIFreezeWatchdog',
                                            daemon=True)
            self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()

    # ------------------------------------------------------------------
    # 监视线程
    # ------------------------------------------------------------------
    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            stall = self._clock() - self._last_beat
            if stall > self._threshold:
                if not self._frozen:
                    self._frozen = True
                    self._dump(stall)
            elif self._frozen:
                # 恢复：补记一段收尾并重新武装（下一次卡死再记）
                self._frozen = False
                self._append(self._header('recovered', 0.0))

    def _dump(self, stall: float) -> None:
        try:
            lines = [self._header('frozen', stall)]
            for tid, frame in sys._current_frames().items():
                name = None
                for thread in threading.enumerate():
                    if thread.ident == tid:
                        name = thread.name
                        break
                lines.append(f'--- Thread {tid}{" (" + name + ")" if name else ""} ---')
                try:
                    lines.extend(traceback.format_stack(frame))
                except Exception:  # noqa: BLE001 - 单线程栈取不到不影响其余
                    lines.append('    <stack unavailable>')
            self._append(''.join(lines))
        except Exception:  # noqa: BLE001 - 诊断代码绝不影响宿主
            pass

    def _header(self, state: str, stall: float) -> str:
        stamp = time.strftime('%Y-%m-%d %H:%M:%S')
        return (f'\n== UI {state} @ {stamp} pid={os.getpid()} '
                f'stall={stall:.1f}s threshold={self._threshold:.0f}s ==\n')

    def _append(self, text: str) -> None:
        try:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)
            with self._log_path.open('a', encoding='utf-8') as stream:
                stream.write(text)
        except Exception:  # noqa: BLE001 - 日志失败静默
            pass


def start_ui_freeze_watchdog(log_dir, *, threshold=5.0, beat_ms=500):
    """创建监视器并接好 QTimer 心跳；返回 (watchdog, timer) 供宿主持有防 GC。

    必须在 QApplication 创建之后、UI 线程上调用（QTimer 依赖事件循环）。
    """
    from PyQt6.QtCore import QTimer

    watchdog = UIFreezeWatchdog(Path(log_dir) / 'ui-freeze.log', threshold=threshold)
    timer = QTimer()
    timer.setInterval(int(beat_ms))
    timer.timeout.connect(watchdog.beat)
    timer.start()
    watchdog.start()
    return watchdog, timer
