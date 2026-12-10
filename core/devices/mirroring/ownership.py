"""Device-side uitest daemons: who owns them, who blocks mirroring, and how to stop them.

HarmonyOS 上同一时间只能有一方使用 uitest：AI 测试（hypium）、DevEco 的投屏 / Profiler、
WorkNode 自己的投屏桥接都要在设备上起 ``uitest start-daemon``，所以投屏只在设备上没有
别的 uitest 守护进程时才启动。这些进程不会自己退出——宿主进程关了，设备上的还在
（2026-12-01 真机：hypium 起的守护进程留了一整晚，之后每次投屏都被它拦住）。

结束它们只有一条路：按 PID ``kill -9``。设备上的 uitest 没有 stop-daemon 子命令，
hypium 自己的恢复路径（``frontend_api.kill_device_process``）也是这么做的。
"""
from dataclasses import dataclass
import logging
import re
import subprocess
import time

from .models import MirrorError, UitestOccupiedError

#: WorkNode 投屏桥接的扩展名前缀：``libworknode_cast_<会话 id>.z.so``（见 MirrorSession）
WORKNODE_EXTENSION_PREFIX = 'libworknode_cast_'
#: 占用提示的固定片段；投屏桥接（Java）启动时的复查报的也是这句话
OCCUPIED_MARK = '的 UITest 正被占用：'
_LIST_TIMEOUT = 12
_KILL_TIMEOUT = 8
_RECHECKS = 3
_RECHECK_DELAY = 0.3

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class UitestDaemon:
    pid: str
    command: str

    @property
    def args(self):
        return self.command.split()

    def owned_by(self, extension):
        """是不是这个投屏会话的进程；不带扩展名的基础进程只在干净启动之后才可能出现，也算。"""
        args = self.args
        if len(args) < 3 or args[2] != 'singleness':
            return False
        if '--extension-name' in args:
            index = args.index('--extension-name') + 1
            return index < len(args) and args[index] == extension
        return True

    @property
    def extension(self):
        """``--extension-name`` 的值；空串是不带扩展名的基础进程（hypium、DevEco 投屏都会起）。"""
        args = self.args
        if '--extension-name' in args:
            index = args.index('--extension-name') + 1
            if index < len(args):
                return args[index]
        return ''

    @property
    def description(self):
        args = self.args
        token = args[2] if len(args) > 2 else ''
        if '@' in token:
            return f'应用 {token.split("@", 1)[0]} 的自动化测试（UITest PID {self.pid}）'
        if self.extension:
            return f'UITest 扩展 {self.extension}（PID {self.pid}）'
        return f'DevEco 投屏或 Hypium/uitest 会话（PID {self.pid}）'


@dataclass(frozen=True)
class DaemonStop:
    """一次结束的账目：``stopped`` 是复查时已经不在设备上的，``remaining`` 是还在的。"""
    stopped: tuple = ()
    remaining: tuple = ()

    @property
    def ok(self):
        return not self.remaining


def uitest_daemons(output):
    result = []
    for line in output.splitlines():
        columns = line.strip().split(None, 7)
        if len(columns) != 8 or not columns[1].isdigit():
            continue
        command = columns[7]
        if not re.match(r'^(?:\S*/)?uitest\s+start-daemon(?:\s|$)', command):
            continue
        # Normalize only the executable path. Keep exact arguments so a reused
        # PID with a different command is never treated as an owned process.
        command = re.sub(r'^\S+', 'uitest', command, count=1).strip()
        result.append(UitestDaemon(columns[1], command))
    return tuple(result)


def is_uitest_occupied_message(text):
    """这条报错是不是「设备 UITest 被占用」（投屏桥接自己复查时也用同一句话报）。"""
    return OCCUPIED_MARK in (text or '')


def list_uitest_daemons(service, device, *, timeout=_LIST_TIMEOUT):
    """设备上现有的 uitest 守护进程；读不到进程列表时报错（宁可不启动也不猜）。"""
    try:
        output = service.shell(device, ['ps', '-ef'], timeout=timeout)
    except RuntimeError as exc:
        if isinstance(exc.__cause__, subprocess.TimeoutExpired):
            raise MirrorError('设备 ' + device.serial + ' 的 HDC 命令通道无响应：'
                              f'检查 uitest 占用超时（{timeout} 秒）。设备列表显示已连接不代表命令可用；'
                              '请确认设备已解锁、无线调试仍开启且连接端口未变化。'
                              '若重新连接后仍超时，可在“HDC 恢复…”中手动重启本机 HDC 服务并重连。') from exc
        raise MirrorError('无法检查设备 uitest 占用：' + str(exc)) from exc
    if not output.strip() or '[Fail]' in output or '[Error]' in output:
        raise MirrorError('无法确认设备 uitest 占用状态，投屏未启动')
    return uitest_daemons(output)


def stop_uitest_daemons(service, device, daemons):
    """结束这些设备端守护进程并复查，返回 :class:`DaemonStop`。

    只对 ``list_uitest_daemons`` 刚给出的数字 PID 下 ``kill -9``，不按进程名匹配。
    ``kill`` 自己报错不算失败——个别进程结束不了时其余的可能已经结束，以复查结果为准；
    复查后要杀的还在才报错。``remaining`` 是复查时设备上**全部** uitest 守护进程，
    也就是投屏启动检查会看到的那一份。
    """
    targets = {daemon.pid for daemon in daemons if daemon.pid.isdigit()}
    error = None
    if targets:
        try:
            service.shell(device, ['kill', '-9', *sorted(targets)], timeout=_KILL_TIMEOUT)
        except RuntimeError as exc:
            error = exc
    for attempt in range(_RECHECKS):
        remaining = list_uitest_daemons(service, device)
        if not targets & {daemon.pid for daemon in remaining} or attempt + 1 == _RECHECKS:
            break
        time.sleep(_RECHECK_DELAY)  # 刚收到信号的进程还没来得及退出
    if error is not None and targets & {daemon.pid for daemon in remaining}:
        raise MirrorError('无法结束设备上的 UITest 进程：' + str(error)) from error
    left = {daemon.pid for daemon in remaining}
    return DaemonStop(tuple(daemon for daemon in daemons if daemon.pid not in left), remaining)


def assert_unoccupied(service, device, *, live=()):
    """投屏启动前的占用检查：设备上还有别的 uitest 守护进程就拒绝启动。

    调用方此时已持有该设备的投屏租约（``MirrorManager.start`` 先登记再启动，别的工作
    进程起不了同一台设备的第二个投屏会话），所以设备上 WorkNode 自己的投屏守护进程
    （``live`` 里的除外——本进程还在跑的会话）只能是已经退出的旧会话留下的：顺手清掉，
    不让上一次的崩溃挡住这一次。其它来源（AI 测试、DevEco、应用的自动化测试）不碰，
    由用户决定要不要强制释放。

    ``live`` 是本进程还在跑的投屏会话的扩展名。同一台手机经 USB 和无线两个传输各占一个
    设备条目时，租约按传输标识区分、拦不住「一条传输在投屏、另一条又起一个」，所以
    本进程的活会话靠 ``live`` 认；别的进程里的活会话认不出来，会被当成残留清掉。
    """
    daemons = list_uitest_daemons(service, device)
    stale = [daemon for daemon in daemons
             if daemon.extension.startswith(WORKNODE_EXTENSION_PREFIX) and daemon.extension not in live]
    if stale:
        log.info('Reaping %d mirror daemon(s) left by an earlier WorkNode session on %s: %s',
                 len(stale), device.key, ', '.join(daemon.pid for daemon in stale))
        try:
            daemons = stop_uitest_daemons(service, device, stale).remaining
        except MirrorError:
            pass  # 清不掉就按占用处理：界面会给出强制释放的入口
    if daemons:
        raise UitestOccupiedError(device.serial, daemons)
