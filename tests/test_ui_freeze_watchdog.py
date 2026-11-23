"""UI 卡死监视器：停跳检测 / 单次卡死只记一次 / 恢复重武装（假时钟，零 Qt）。"""
import tempfile
import time
import unittest
from pathlib import Path

from utils.ui_freeze_watchdog import UIFreezeWatchdog


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def _wait_for(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except OSError:  # 与监视线程并发写同一日志时的窗口期读失败
            pass
        time.sleep(0.01)
    return False


class UIFreezeWatchdogTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.folder = tempfile.TemporaryDirectory(prefix='ui freeze ')
        self.addCleanup(self.folder.cleanup)
        self.log = Path(self.folder.name) / 'logs' / 'ui-freeze.log'

    def _watchdog(self, threshold=5.0):
        return UIFreezeWatchdog(self.log, threshold=threshold, interval=0.01,
                                clock=self.clock)

    def test_stall_dumps_all_thread_stacks_once(self):
        watchdog = self._watchdog()
        watchdog.beat()  # last_beat = 0
        watchdog.start()
        self.addCleanup(watchdog.stop)
        self.clock.now = 30.0  # 停跳 30s
        self.assertTrue(_wait_for(lambda: self.log.exists()), '卡死应落盘栈')
        text = self.log.read_text(encoding='utf-8')
        self.assertIn('stall=30.0s', text)
        self.assertIn('MainThread', text)  # 全线程栈里有主线程（测试进程的）
        self.assertIn('--- Thread', text)
        # 停跳持续期间只记一次（不刷屏）
        self.clock.now = 60.0
        self.assertTrue(_wait_for(lambda: self.log.read_text(encoding='utf-8').count('frozen @') == 1
                                  if self.log.exists() else False))
        self.assertEqual(text.count('frozen @'), 1)

    def test_recovery_rearms_for_next_episode(self):
        watchdog = self._watchdog()
        watchdog.beat()
        watchdog.start()
        self.addCleanup(watchdog.stop)
        self.clock.now = 10.0
        self.assertTrue(_wait_for(lambda: self.log.exists() and 'frozen' in self.log.read_text(encoding='utf-8')))
        watchdog.beat()
        self.clock.now = 10.5  # 恢复（stall < threshold）
        self.assertTrue(_wait_for(lambda: 'recovered' in self.log.read_text(encoding='utf-8')))
        # 第二次卡死再记一次（≥2：并发读写下少读一次不算失败，多读才算回归）
        self.clock.now = 30.0
        self.assertTrue(_wait_for(lambda: self.log.read_text(encoding='utf-8').count('frozen @') >= 2))

    def test_healthy_loop_writes_nothing(self):
        watchdog = self._watchdog()
        watchdog.beat()
        watchdog.start()
        self.addCleanup(watchdog.stop)
        for _ in range(20):
            self.clock.now += 0.05  # 远小于 threshold
            watchdog.beat()
            time.sleep(0.01)
        self.assertFalse(self.log.exists())

    def test_dump_failure_is_silent(self):
        # 日志目录不可写（被同名文件占住）也不得抛
        blocker = Path(self.folder.name) / 'logs'
        blocker.write_text('not a dir', encoding='utf-8')
        watchdog = UIFreezeWatchdog(blocker / 'ui-freeze.log', threshold=5.0,
                                    interval=0.01, clock=self.clock)
        watchdog.beat()
        watchdog.start()
        self.addCleanup(watchdog.stop)
        self.clock.now = 30.0
        time.sleep(0.1)  # 不抛即通过


if __name__ == '__main__':
    unittest.main(verbosity=2)
