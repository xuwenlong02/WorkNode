"""Wake a sleeping display and dismiss its lock screen from the mirror page.

The Home key is ignored while a phone shows its lock screen, so a mirrored phone
that dozed off could not be brought back to the launcher from WorkNode.
"""
import time

WAKE_TIMEOUT = 8          # seconds to wait for the power state after the wake command
LOCK_SCREEN_READY = 1.0   # the lock screen drops a flick that arrives while it is still appearing
SWIPE_STEPS = 14          # one move every 20 ms: a deliberate drag, not a jump
SWIPE_STEP_SECONDS = .02
UNLOCK_TIMEOUT = 2        # seconds to wait for the lock state after each flick
SWIPE_ATTEMPTS = 2
DESKTOP_TYPES = ('2in1', 'pc')   # these dismiss the lock screen with ENTER, not a flick (hypium)

POWER_STATE = ['hidumper', '-s', 'PowerManagerService', '-a', '-a']
LOCK_STATE = ['hidumper', '-s', 'ScreenlockService', '-a', '-all']


def display_on(power_dump):
    """``hidumper -s PowerManagerService -a -a`` prints ``Current State: AWAKE`` while lit."""
    return 'Current State: AWAKE' in (power_dump or '')


def screen_locked(screenlock_dump):
    """Parse ``* screenLocked <true|false>`` from ``hidumper -s ScreenlockService -a -all``.

    The value is the next whitespace token; some releases print the columns with a
    literal ``\\t``. None = the dump does not say.
    """
    tokens = (screenlock_dump or '').replace('\\t', ' ').split()
    for index, token in enumerate(tokens[:-1]):
        if token == 'screenLocked':
            value = tokens[index + 1].lower()
            return value != 'false' if value in ('true', 'false') else None
    return None


def wake_unlock(session):
    """Worker-only. Wake the display, dismiss a lock screen without a password, report."""
    return _harmony(session) if session.device.platform == 'harmony' else _android(session)


def _shell(session, args, timeout=8):
    if session._cancelled.is_set():
        raise RuntimeError('投屏已停止')
    return session.service.shell(session.device, args, timeout=timeout)


def _settles(session, probe, timeout):
    """True once ``probe()`` holds within ``timeout``; gives up when the mirror stops."""
    deadline = time.monotonic() + timeout
    while not probe():
        if session._cancelled.wait(.3) or time.monotonic() >= deadline:
            return False
    return True


def _wake(session):
    power = lambda: display_on(_shell(session, POWER_STATE, 6))
    if not power():
        # Unlike the power key, this only wakes: it can never switch the screen off.
        _shell(session, ['power-shell', 'wakeup'], 6)
        if not _settles(session, power, WAKE_TIMEOUT):
            raise ValueError('屏幕没有唤醒，请在手机上按电源键')


def _harmony(session):
    _wake(session)
    locked = lambda: screen_locked(_shell(session, LOCK_STATE, 6))
    if locked() is False:
        return '屏幕已亮，设备没有锁屏'
    # A dump that does not say is treated as locked: one extra flick up on an
    # unlocked screen only acts as the Home gesture.
    session._cancelled.wait(LOCK_SCREEN_READY)
    if _shell(session, ['param', 'get', 'const.product.devicetype'], 6).strip().lower() in DESKTOP_TYPES:
        session.send_input('key', key='enter')
        unlocked = _settles(session, lambda: locked() is False, UNLOCK_TIMEOUT * SWIPE_ATTEMPTS)
    else:
        unlocked = False
        for _ in range(SWIPE_ATTEMPTS):
            _flick_up(session)
            if _settles(session, lambda: locked() is False, UNLOCK_TIMEOUT):
                unlocked = True
                break
    return '屏幕已唤醒并解锁' if unlocked else '屏幕已唤醒，但仍在锁屏：设备可能设置了密码，请在手机上解锁'


def _flick_up(session):
    """Swipe up from the bottom edge through the mirror's own touch channel.

    UiTest's ``Driver.swipe`` is dropped by the lock screen; the touches injected by
    the mirroring bridge are not (checked on a HarmonyOS NEXT phone).
    """
    frame = session.latest_frame
    if frame is None:
        raise ValueError('尚未收到投屏画面，请稍后重试')
    x, top, bottom = frame.width // 2, round(frame.height * .3), round(frame.height * .99)
    session.send_input('touch_down', x=x, y=bottom)
    try:
        for step in range(1, SWIPE_STEPS + 1):
            time.sleep(SWIPE_STEP_SECONDS)
            session.send_input('touch_move', x=x, y=round(bottom + (top - bottom) * step / SWIPE_STEPS))
    finally:
        session.send_input('touch_up', x=x, y=top)


def _android(session):
    """No power-shell on Android: wake with a key event and ask the keyguard to dismiss."""
    _shell(session, ['input', 'keyevent', 'KEYCODE_WAKEUP'], 6)
    if not _settles(session, lambda: 'mWakefulness=Awake' in _shell(session, ['dumpsys', 'power'], 8),
                    WAKE_TIMEOUT):
        return '屏幕没有唤醒，请在设备上按电源键'
    session._cancelled.wait(LOCK_SCREEN_READY)
    if session.mode == 'embedded':
        _flick_up(session)
    _shell(session, ['wm', 'dismiss-keyguard'], 6)
    return '屏幕已唤醒，已请求解除锁屏；设备设置了密码时请在设备上输入'
