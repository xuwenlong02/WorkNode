"""Read device application/process choices without changing application state."""
import re

from .models import ProfilingError

PACKAGE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+')

# Linux TASK_COMM_LEN-1：ps 的 NAME 列是 comm，内核截断到 15 字符，包名超长时只剩前缀。
TASK_COMM_LIMIT = 15


def process_matches(application, name):
    """进程名是否属于该应用：精确、`:子进程` 后缀、以及 comm 截断前缀三种形态。"""
    if not application:
        return True
    return (name == application
            or name.startswith(application + ':')
            or (len(name) >= TASK_COMM_LIMIT and application.startswith(name)))


def list_targets(devices, device):
    warnings = []
    if device.state != 'device':
        raise ProfilingError('设备不在线')
    if device.platform == 'harmony':
        output = devices.shell(device, ['bm', 'dump', '-a'])
        names = {line.strip() for line in output.splitlines() if PACKAGE.fullmatch(line.strip())}
        try:
            debug_output = devices.shell(device, ['bm', 'dump', '-g'])
            debug = {line.strip() for line in debug_output.splitlines() if PACKAGE.fullmatch(line.strip())}
        except RuntimeError as exc:
            debug = set()
            warnings.append('无法判断应用是否可调试：' + str(exc)[:300])
    else:
        output = devices.shell(device, ['pm', 'list', 'packages'])
        names = {line.strip()[8:] for line in output.splitlines()
                 if line.strip().startswith('package:') and PACKAGE.fullmatch(line.strip()[8:])}
        debug = set()
    processes = []
    try:
        output = devices.shell(device, ['ps', '-A', '-o', 'PID,NAME'])
        for line in output.splitlines():
            fields = line.split(None, 1)
            if len(fields) == 2 and fields[0].isdigit() and int(fields[0]) > 0:
                processes.append(dict(pid=int(fields[0]), name=fields[1].strip()))
    except RuntimeError as exc:
        warnings.append('进程列表暂不可用，可填写 PID：' + str(exc)[:300])
    apps = [dict(application=name, debuggable=name in debug,
                 processes=[p for p in processes if process_matches(name, p['name'])])
            for name in sorted(names, key=str.casefold)[:10000]]
    return dict(applications=apps, processes=processes[:10000], warnings=warnings)


def launch_application(devices, device, application):
    if not isinstance(application, str) or not PACKAGE.fullmatch(application):
        raise ProfilingError('请选择有效的应用包名')
    if device.platform == 'harmony':
        # 启动采集对象不要求 debug 构建（DevEco Insight 同语义）：launch_target 只校验归属与入口。
        from core.devices.sandbox_lifecycle import launch_target
        ability, module = launch_target(devices.shell(device, ['bm', 'dump', '-n', application]), application)
        args = ['aa', 'start', '-a', ability, '-b', application]
        if module:
            args += ['-m', module]
    else:
        output = devices.shell(device, ['cmd', 'package', 'resolve-activity', '--brief', application])
        component = next((line.strip() for line in reversed(output.splitlines())
                          if re.fullmatch(re.escape(application) + r'/[A-Za-z0-9_.$]+', line.strip())), None)
        if not component:
            raise ProfilingError('未找到应用启动入口：' + application)
        args = ['am', 'start', '-n', component]
    output = devices.shell(device, args, timeout=20)
    if re.search(r'(?im)^\s*(?:error|\[fail\])', output):
        raise ProfilingError('应用启动失败：' + output[-1000:])
    return output


def resolve_pid(capture, options):
    pid = options.pid
    if not pid:
        pids = capture.pids(options.application)
        if not pids and len(options.application) > TASK_COMM_LIMIT:
            # pidof 对 comm 截断的长包名会落空，按截断前缀再试一次。
            pids = capture.pids(options.application[:TASK_COMM_LIMIT])
        if len(pids) != 1:
            raise ProfilingError('应用没有唯一运行进程，请点击“启动应用”或选择明确的进程 PID')
        pid = pids[0]
    command, start = capture._identity(pid)
    actual = command.split()[0] if command.split() else ''
    if options.application and actual != options.application and not actual.startswith(options.application + ':'):
        raise ProfilingError('PID 已不属于所选应用，请刷新应用/进程后重试')
    return pid, start
