"""Wake a mirrored phone and dismiss its lock screen: state parsing, gesture, reporting."""
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from core.devices.models import DeviceRef
from core.devices.mirroring import MirrorSession
from core.devices.mirroring.models import MirrorError, MirrorOptions
from core.devices.screen_lock import (
    LOCK_STATE, POWER_STATE, SWIPE_STEP_SECONDS, SWIPE_STEPS,
    display_on, screen_locked, wake_unlock,
)


class Clock:
    """The module's time source: waits and pacing advance instantly instead of sleeping."""

    def __init__(self):
        self.now = 0.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds
        return False


#: Verbatim from a HarmonyOS NEXT phone (PLR-AL30): the header prints a literal ``\t``.
LOCK_DUMP = (' Screenlock system state\\tValue\\t\\tDescription\r\n'
             ' * screenState  \t\ttrue\t\tscreen on / off status\r\n'
             ' * deviceLocked  \t\tfalse\t\t100\r\n'
             ' * screenLocked  \t\t%s\t\t100\r\n'
             ' * strongAuth  \t\t100\t\t0\t\t0')
SIZE = (502, 1080)


class Phone:
    """What the feature may ask a HarmonyOS phone through hdc."""

    def __init__(self, *, awake=False, unlockable=True, devicetype='phone'):
        self.awake, self.unlockable, self.devicetype = awake, unlockable, devicetype
        self.locked = True
        self.commands = []

    def shell(self, device, args, timeout=20):
        self.commands.append(list(args))
        if args == POWER_STATE:
            return 'POWER STATE DUMP:\nCurrent State: ' + ('AWAKE' if self.awake else 'SLEEP') + '  Reason: 1'
        if args == LOCK_STATE:
            return LOCK_DUMP % ('false' if not self.locked else 'true')
        if args == ['power-shell', 'wakeup']:
            self.awake = True
            return ''
        if args == ['param', 'get', 'const.product.devicetype']:
            return self.devicetype
        raise AssertionError('unexpected shell command: %r' % (args,))

    def lifted(self, y):
        """A flick ending in the upper third of the screen unlocks a phone without a password."""
        if y < SIZE[1] * .5 and self.unlockable:
            self.locked = False


class Session:
    def __init__(self, phone, *, platform='harmony'):
        self.phone = phone
        self.device = DeviceRef(platform, 'phone')
        self.service = SimpleNamespace(shell=phone.shell)
        self.options = MirrorOptions.parse(None)
        self.mode = 'embedded'
        self.latest_frame = SimpleNamespace(width=SIZE[0], height=SIZE[1])
        self.clock = Clock()
        # Never cancelled; every wait only advances the test's clock.
        self._cancelled = SimpleNamespace(is_set=lambda: False, wait=self.clock.sleep)
        self.inputs = []

    def send_input(self, kind, **payload):
        self.inputs.append((kind, payload))
        if kind == 'touch_up':
            self.phone.lifted(payload['y'])


class Instant(unittest.TestCase):
    def wake(self, session):
        """Run the action with the session's clock as the module's time source."""
        with patch('core.devices.screen_lock.time', session.clock):
            return wake_unlock(session)


class StateParsingTests(unittest.TestCase):
    def test_power_and_lock_dumps_are_read_from_the_real_output_shape(self):
        self.assertTrue(display_on('POWER STATE DUMP:\nCurrent State: AWAKE  Reason: 0'))
        self.assertFalse(display_on('POWER STATE DUMP:\nCurrent State: SLEEP  Reason: 1'))
        self.assertFalse(display_on(''))
        self.assertIs(screen_locked(LOCK_DUMP % 'true'), True)
        self.assertIs(screen_locked(LOCK_DUMP % 'false'), False)

    def test_a_dump_that_does_not_say_is_not_a_verdict(self):
        self.assertIsNone(screen_locked(''))
        self.assertIsNone(screen_locked('ScreenlockService\n * screenLocked  \t\tunknown'))
        self.assertIsNone(screen_locked(' * deviceLocked  \t\tfalse'))


class HarmonyWakeUnlockTests(Instant):
    def test_sleeping_locked_phone_is_woken_then_unlocked(self):
        phone = Phone()
        session = Session(phone)
        self.assertEqual(self.wake(session), '屏幕已唤醒并解锁')
        self.assertIn(['power-shell', 'wakeup'], phone.commands)
        self.assertEqual([kind for kind, _ in session.inputs][:1], ['touch_down'])
        self.assertEqual([kind for kind, _ in session.inputs][-1], 'touch_up')

    def test_the_flick_starts_at_the_bottom_edge_and_ends_in_the_upper_third(self):
        session = Session(Phone())
        self.wake(session)
        path = [payload for kind, payload in session.inputs if kind.startswith('touch')]
        self.assertEqual(len(path), SWIPE_STEPS + 2)
        self.assertEqual(path[0]['y'], round(SIZE[1] * .99), 'begins at the bottom edge like a real unlock flick')
        self.assertLess(path[-1]['y'], SIZE[1] * .35)
        self.assertEqual({point['x'] for point in path}, {SIZE[0] // 2})
        self.assertTrue(all(a['y'] > b['y'] for a, b in zip(path[:-2], path[1:-1])), 'moves strictly upward')
        self.assertEqual(path[-1]['y'], path[-2]['y'], 'the finger lifts where the last move ended')
        self.assertGreater(SWIPE_STEP_SECONDS * SWIPE_STEPS, .1, 'paced like a finger, not a jump')

    def test_a_lit_unlocked_phone_is_left_alone(self):
        phone = Phone(awake=True)
        phone.locked = False
        session = Session(phone)
        self.assertEqual(self.wake(session), '屏幕已亮，设备没有锁屏')
        self.assertNotIn(['power-shell', 'wakeup'], phone.commands)
        self.assertEqual(session.inputs, [])

    def test_a_lock_screen_on_a_lit_screen_gets_no_wake_command(self):
        phone = Phone(awake=True)
        session = Session(phone)
        self.assertEqual(self.wake(session), '屏幕已唤醒并解锁')
        self.assertNotIn(['power-shell', 'wakeup'], phone.commands)
        self.assertTrue(session.inputs)

    def test_a_phone_with_a_password_is_reported_and_every_touch_is_released(self):
        phone = Phone(unlockable=False)
        session = Session(phone)
        self.assertIn('密码', self.wake(session))
        kinds = [kind for kind, _ in session.inputs]
        self.assertEqual((kinds.count('touch_down'), kinds.count('touch_up')), (2, 2), 'two attempts, no finger left down')
        self.assertTrue(phone.awake)

    def test_a_phone_that_stays_asleep_is_not_swiped(self):
        phone = Phone()
        shell = phone.shell
        def stubborn(device, args, timeout=20):
            return '' if args == ['power-shell', 'wakeup'] else shell(device, args, timeout)
        session = Session(phone)
        session.service.shell = stubborn
        with self.assertRaisesRegex(ValueError, '没有唤醒'):
            self.wake(session)
        self.assertEqual(session.inputs, [])

    def test_desktop_devices_press_enter_instead_of_flicking(self):
        session = Session(Phone(devicetype='2in1'))
        self.assertIn('仍在锁屏', self.wake(session))
        self.assertEqual(session.inputs, [('key', {'key': 'enter'})])

    def test_a_stopped_mirror_stops_the_action(self):
        phone = Phone()
        session = Session(phone)
        session._cancelled = SimpleNamespace(is_set=lambda: True, wait=lambda seconds: True)
        with self.assertRaisesRegex(RuntimeError, '投屏已停止'):
            self.wake(session)
        self.assertEqual(phone.commands, [])


class SessionAndAndroidTests(Instant):
    def test_the_session_refuses_before_the_first_frame_and_reports_the_result_after(self):
        real = MirrorSession(SimpleNamespace(service=None), DeviceRef('harmony', 'one'), 'tester',
                             MirrorOptions.parse(None), None)
        self.assertEqual(real.state, 'starting')
        with self.assertRaisesRegex(MirrorError, '尚未就绪'):
            real.wake_unlock()
        phone = Phone(awake=True)
        phone.locked = False
        clock = Clock()
        real.state, real.service = 'streaming', SimpleNamespace(shell=phone.shell)
        real._cancelled = SimpleNamespace(is_set=lambda: False, wait=clock.sleep)
        with patch('core.devices.screen_lock.time', clock):
            self.assertEqual(real.wake_unlock(), '屏幕已亮，设备没有锁屏')

    def test_android_wakes_with_a_key_and_asks_the_keyguard_to_leave(self):
        commands = []
        def shell(device, args, timeout=20):
            commands.append(list(args))
            return 'mWakefulness=Awake' if args == ['dumpsys', 'power'] else ''
        session = Session(Phone(awake=True), platform='android')
        session.service.shell = shell
        self.assertEqual(self.wake(session), '屏幕已唤醒，已请求解除锁屏；设备设置了密码时请在设备上输入')
        self.assertEqual(commands[0], ['input', 'keyevent', 'KEYCODE_WAKEUP'])
        self.assertEqual(commands[-1], ['wm', 'dismiss-keyguard'])
        self.assertTrue(any(kind == 'touch_up' for kind, _ in session.inputs))

    def test_android_in_its_own_window_cannot_swipe_through_the_mirror(self):
        commands = []
        def shell(device, args, timeout=20):
            commands.append(list(args))
            return 'mWakefulness=Awake' if args == ['dumpsys', 'power'] else ''
        session = Session(Phone(), platform='android')
        session.mode, session.service.shell = 'external_window', shell
        self.wake(session)
        self.assertEqual(session.inputs, [])
        self.assertEqual(commands[-1], ['wm', 'dismiss-keyguard'])


if __name__ == '__main__':
    unittest.main()
