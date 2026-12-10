"""设备 UITest 占用：查占用、结束占用、投屏启动前的占用检查（假设备命令，零 hdc）。

背景（2026-12-01/02 真机）：hypium 起的 ``uitest start-daemon`` 在 WorkNode 关掉之后还留在
手机上，之后每次投屏都被「UITest 正被占用」拦住，界面上没有任何办法结束它。
"""
import subprocess
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from core.devices import DeviceRef
from core.devices.mirroring import MirrorManager, MirrorSession
from core.devices.mirroring.models import (
    REASON_UITEST_OCCUPIED, MirrorError, MirrorOptions, UitestOccupiedError,
)
from core.devices.mirroring.ownership import (
    WORKNODE_EXTENSION_PREFIX, DaemonStop, assert_unoccupied, is_uitest_occupied_message,
    list_uitest_daemons, stop_uitest_daemons, uitest_daemons,
)

HEADER = 'UID PID PPID C STIME TTY TIME CMD\nroot 1 0 00:00 ? 0:00 /init\n'
SHARED = 'uitest start-daemon singleness'
OWN_EXTENSION = WORKNODE_EXTENSION_PREFIX + '00112233445566aa.z.so'
OWN = SHARED + ' --extension-name ' + OWN_EXTENSION
FOREIGN = SHARED + ' --extension-name perfmonitor_260608.so'
APP_TEST = 'uitest start-daemon com.hxa.flutter.patrol@28925@20020357@1'
DEVICE = DeviceRef('harmony', 'X')


def snapshot(**daemons):
    """``ps -ef`` 输出：PID → 命令行（照真机的列布局）。"""
    return HEADER + ''.join(f'shell {pid} 1 0 19:24:31 ? 00:00:03 {command}\n'
                            for pid, command in daemons.items())


def refuse(args):
    """设备拒绝执行 kill。"""
    raise RuntimeError('设备端命令失败（1）：Operation not permitted')


class _Scope:
    """``service.operation(owner)`` 的替身：给一个永不通知的取消事件。"""

    def __enter__(self):
        return threading.Event()

    def __exit__(self, *exc):
        return False


class Phone:
    """能查、能杀的设备桩。

    ``on_kill`` 决定 ``kill`` 的效果（默认什么都不发生）；:meth:`kill_removes` 是正常设备的
    行为——被杀的进程从进程列表里消失。
    """

    def __init__(self, output):
        self.output = output
        self.calls = []
        self.leases = []
        self.on_kill = lambda args: None
        self._dying = []  # [(还要拖几次复查, 之后的进程列表)]

    def shell(self, device, args, timeout=20):
        self.calls.append((tuple(args), timeout))
        if args[0] == 'ps':
            if self._dying:
                if self._dying[0][0]:
                    self._dying[0][0] -= 1
                else:
                    self.output = self._dying.pop(0)[1]
            return self.output
        assert args[0] == 'kill', args
        self.on_kill(tuple(args))
        return ''

    def operation(self, owner):
        return _Scope()

    def acquire(self, device, owner, purpose):
        self.leases.append(purpose)
        return purpose

    def release(self, lease):
        self.leases.remove(lease)

    @staticmethod
    def tool(kind):
        return kind + '.exe'

    @property
    def kills(self):
        return [args for args, _ in self.calls if args[0] == 'kill']

    def kill_removes(self, args, linger=0):
        """让 ``kill -9 a b`` 把 a、b 从进程列表里去掉（``linger`` 次复查之内它们还在）。"""
        pids = set(args[2:])
        self._dying.append([linger, ''.join(line + '\n' for line in self.output.splitlines()
                                            if len(line.split()) < 2 or line.split()[1] not in pids)])


def phone_with(**daemons):
    phone = Phone(snapshot(**daemons))
    phone.on_kill = phone.kill_removes
    return phone


class ListingTests(unittest.TestCase):
    def test_daemons_on_the_device_are_listed_with_the_real_process_table_shape(self):
        phone = phone_with(**{'30': SHARED, '31': FOREIGN})
        daemons = list_uitest_daemons(phone, DEVICE)
        self.assertEqual([(d.pid, d.extension) for d in daemons], [('30', ''), ('31', 'perfmonitor_260608.so')])
        self.assertEqual(daemons[0].description, 'DevEco 投屏或 Hypium/uitest 会话（PID 30）')
        self.assertEqual(phone.calls, [(('ps', '-ef'), 12)])

    def test_unreadable_process_table_is_an_error_not_an_empty_list(self):
        for output in ('', '[Fail]Connect server failed', '[Error]no device'):
            with self.subTest(output=output), self.assertRaisesRegex(MirrorError, '无法确认'):
                list_uitest_daemons(Phone(output), DEVICE)

    def test_command_channel_time_out_keeps_the_recovery_hint(self):
        class Slow(Phone):
            def shell(self, device, args, timeout=20):
                raise RuntimeError('设备命令超时') from subprocess.TimeoutExpired(['hdc'], timeout)

        with self.assertRaises(MirrorError) as caught:
            list_uitest_daemons(Slow(''), DEVICE, timeout=5)
        self.assertIn('检查 uitest 占用超时（5 秒）', str(caught.exception))
        self.assertIn('HDC 恢复', str(caught.exception))

    def test_other_command_failures_name_the_cause(self):
        class Down(Phone):
            def shell(self, device, args, timeout=20):
                raise RuntimeError('设备命令失败（-9）')

        with self.assertRaisesRegex(MirrorError, '无法检查设备 uitest 占用：设备命令失败'):
            list_uitest_daemons(Down(''), DEVICE)

    def test_occupied_messages_from_python_and_from_the_bridge_are_recognised(self):
        message = str(UitestOccupiedError('10.20.199.131:42099', uitest_daemons(snapshot(**{'30': SHARED}))))
        self.assertTrue(is_uitest_occupied_message(message))
        # 投屏桥接（Java）启动时自己还会复查一次，报的是同一句话
        self.assertTrue(is_uitest_occupied_message(
            '设备 X 的 UITest 正被占用：DevEco 投屏或 Hypium/uitest 会话（PID 1）。'
            '请等待或先停止对应测试/投屏，再启动 WorkNode 投屏。'))
        self.assertFalse(is_uitest_occupied_message('HarmonyOS 投屏桥接提前退出'))
        self.assertFalse(is_uitest_occupied_message(''))


class StopTests(unittest.TestCase):
    def setUp(self):
        # 复查之间不真的等待；只确认等的是固定的那一小段
        self.sleep = self.enterContext(mock.patch('core.devices.mirroring.ownership.time.sleep'))

    def test_only_the_given_pids_are_killed_and_the_rest_are_reported(self):
        phone = phone_with(**{'30': SHARED, '31': FOREIGN})
        shared = uitest_daemons(phone.output)[0]
        result = stop_uitest_daemons(phone, DEVICE, [shared])
        self.assertEqual(phone.kills, [('kill', '-9', '30')], '只对给出的数字 PID 下 kill')
        self.assertEqual(result.stopped, (shared,))
        self.assertEqual([d.pid for d in result.remaining], ['31'])
        self.assertFalse(result.ok, '别的投屏会话还开着：投屏还是起不来')

    def test_stopping_everything_leaves_a_free_device(self):
        phone = phone_with(**{'30': SHARED, '31': FOREIGN, '32': APP_TEST})
        result = stop_uitest_daemons(phone, DEVICE, uitest_daemons(phone.output))
        self.assertEqual(phone.kills, [('kill', '-9', '30', '31', '32')])
        self.assertEqual((result.ok, len(result.stopped), result.remaining), (True, 3, ()))
        self.sleep.assert_not_called()

    def test_a_process_that_takes_a_moment_to_disappear_is_not_a_failure(self):
        phone = phone_with(**{'30': SHARED})
        phone.on_kill = lambda args: phone.kill_removes(args, linger=1)  # 第一次复查时还在
        result = stop_uitest_daemons(phone, DEVICE, uitest_daemons(phone.output))
        self.assertEqual(phone.kills, [('kill', '-9', '30')], '只杀一次，靠复查确认')
        self.assertTrue(result.ok)
        self.sleep.assert_called_once_with(0.3)

    def test_a_process_that_never_disappears_is_reported_as_remaining(self):
        phone = phone_with(**{'30': SHARED})
        phone.on_kill = lambda args: phone.kill_removes(args, linger=99)  # 杀不掉，或占用方立刻又起了一个
        result = stop_uitest_daemons(phone, DEVICE, uitest_daemons(phone.output))
        self.assertEqual(phone.kills, [('kill', '-9', '30')])
        self.assertEqual((result.stopped, [d.pid for d in result.remaining], result.ok), ((), ['30'], False))
        self.assertEqual(self.sleep.call_count, 2, '复查有上限，不会一直等')

    def test_kill_error_is_raised_when_the_target_survived_it(self):
        phone = phone_with(**{'30': SHARED})
        phone.on_kill = refuse
        with self.assertRaisesRegex(MirrorError, '无法结束设备上的 UITest 进程：.*Operation not permitted'):
            stop_uitest_daemons(phone, DEVICE, uitest_daemons(phone.output))

    def test_kill_error_is_ignored_when_everything_is_gone_anyway(self):
        phone = phone_with(**{'30': SHARED})

        def half_broken(args):  # 设备报了错，但进程其实已经结束
            phone.kill_removes(args)
            raise RuntimeError('设备端命令失败（1）：No such process')

        phone.on_kill = half_broken
        result = stop_uitest_daemons(phone, DEVICE, uitest_daemons(phone.output))
        self.assertEqual((result.ok, [d.pid for d in result.stopped]), (True, ['30']))

    def test_nothing_to_stop_still_reports_what_is_on_the_device(self):
        phone = phone_with(**{'31': FOREIGN})
        result = stop_uitest_daemons(phone, DEVICE, ())
        self.assertEqual((phone.kills, result), ([], DaemonStop((), uitest_daemons(phone.output))))


class OccupiedErrorTests(unittest.TestCase):
    def test_error_names_the_occupants_and_how_to_get_rid_of_them(self):
        daemons = uitest_daemons(snapshot(**{'30': SHARED, '32': APP_TEST}))
        error = UitestOccupiedError('10.20.199.131:42099', daemons)
        self.assertIsInstance(error, MirrorError)
        self.assertEqual(error.daemons, daemons)
        self.assertEqual(error.reason, REASON_UITEST_OCCUPIED)
        for text in ('10.20.199.131:42099', 'DevEco 投屏或 Hypium/uitest 会话（PID 30）',
                     'com.hxa.flutter.patrol', '停止对应测试', '强制释放设备'):
            self.assertIn(text, str(error))


class StartupCheckTests(unittest.TestCase):
    """assert_unoccupied：投屏启动前的占用检查（调用方已持有该设备的投屏租约）。"""

    def check(self, **daemons):
        phone = phone_with(**daemons)
        return phone, assert_unoccupied(phone, DEVICE)

    def test_foreign_sessions_block_and_are_left_alone(self):
        with self.assertRaises(UitestOccupiedError) as caught:
            self.check(**{'30': SHARED, '31': FOREIGN, '32': APP_TEST})
        self.assertEqual([d.pid for d in caught.exception.daemons], ['30', '31', '32'])

    def test_mirror_daemons_left_by_a_dead_worknode_session_are_reaped(self):
        # 别的进程不可能同时持有这台设备的投屏租约，所以 WorkNode 自己的投屏进程一定是旧会话留下的
        phone = phone_with(**{'30': SHARED, '31': OWN})
        with self.assertRaises(UitestOccupiedError) as caught:
            assert_unoccupied(phone, DEVICE)
        self.assertEqual(phone.kills, [('kill', '-9', '31')])
        self.assertEqual([d.pid for d in caught.exception.daemons], ['30'])

    def test_only_leftovers_means_the_device_is_free(self):
        phone, _ = self.check(**{'31': OWN})
        self.assertEqual(phone.kills, [('kill', '-9', '31')])
        self.assertEqual(uitest_daemons(phone.output), ())

    def test_a_mirror_session_still_running_in_this_process_is_not_a_leftover(self):
        # 同一台手机经 USB 和无线各占一个设备条目时，另一条传输的投屏还活着：不能当残留清掉
        phone = phone_with(**{'30': SHARED, '31': OWN})
        with self.assertRaises(UitestOccupiedError) as caught:
            assert_unoccupied(phone, DEVICE, live=[OWN_EXTENSION])
        self.assertEqual(phone.kills, [])
        self.assertEqual([d.pid for d in caught.exception.daemons], ['30', '31'])

    def test_a_leftover_that_cannot_be_killed_is_reported_as_occupied(self):
        phone = phone_with(**{'31': OWN})
        phone.on_kill = refuse
        with self.assertRaises(UitestOccupiedError) as caught:
            assert_unoccupied(phone, DEVICE)
        self.assertEqual([d.pid for d in caught.exception.daemons], ['31'])

    def test_an_empty_device_passes_with_a_single_command(self):
        phone, _ = self.check()
        self.assertEqual([args for args, _ in phone.calls], [('ps', '-ef')])


class SessionFailureTests(unittest.TestCase):
    def test_a_session_blocked_by_an_occupant_tells_the_ui_why(self):
        events = []
        phone = Phone(snapshot(**{'30': SHARED}))
        manager = MirrorManager(service=phone, on_event=events.append)
        session = manager.start(DEVICE, 'tester')
        self.assertTrue(session.wait(5))
        self.assertEqual((session.state, session.reason), ('failed', REASON_UITEST_OCCUPIED))
        self.assertEqual(phone.kills, [])
        self.assertEqual(phone.leases, [], '失败的会话不占着租约')
        # 失败先随 state 事件送到（error 事件到达时界面已经摘掉会话），两个都带原因
        failed = [event for event in events if event.state == 'failed']
        self.assertEqual([event.kind for event in failed], ['state', 'error'])
        self.assertTrue(all(event.reason == REASON_UITEST_OCCUPIED for event in failed))
        self.assertTrue(is_uitest_occupied_message(failed[0].message))

    def test_a_running_session_in_the_same_manager_shields_its_own_daemon(self):
        # 同一台手机的另一条传输正在投屏（守护进程扩展名是它的）：新起的这一个不能把它当残留清掉
        extension = 'libworknode_cast_00112233445566aa.z.so'
        phone = phone_with(**{'30': SHARED, '31': SHARED + ' --extension-name ' + extension})
        manager = MirrorManager(service=phone)
        running = MirrorSession(manager, DeviceRef('harmony', 'other-transport'), 'someone',
                                MirrorOptions.parse(None), 'lease')
        running.state, running._extension = 'streaming', extension
        manager._sessions[running.device.key] = running
        session = manager.start(DEVICE, 'tester')
        try:
            self.assertTrue(session.wait(5))
            self.assertEqual(session.reason, REASON_UITEST_OCCUPIED)
            self.assertEqual(phone.kills, [], '活会话的守护进程不是残留')
            self.assertIn('PID 30', session.error)
            self.assertIn(extension, session.error)
        finally:
            manager._sessions.clear()

    def test_failures_without_a_special_reason_carry_an_empty_one(self):
        manager = SimpleNamespace(service=Phone(HEADER), _notify=lambda event: None)
        session = MirrorSession(manager, DEVICE, 'tester', MirrorOptions.parse(None), None)
        session._fail(MirrorError('HarmonyOS 投屏桥接提前退出'))
        self.assertEqual((session.reason, session._event('error').reason), ('', ''))


if __name__ == '__main__':
    unittest.main(verbosity=2)
