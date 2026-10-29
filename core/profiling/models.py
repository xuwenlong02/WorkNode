"""Small data contracts shared by profiler workers and native widgets."""
from dataclasses import dataclass
import re


class ProfilingError(RuntimeError):
    pass


class OperationCancelled(ProfilingError):
    pass


@dataclass(frozen=True)
class CaptureOptions:
    mode: str = 'system'
    duration: int = 10
    application: str = ''
    pid: int = 0

    def validate(self, platform):
        if self.mode not in ('system', 'native_cpu', 'memory', 'cpu_usage', 'io', 'heap_snapshot', 'native_heap', 'race_log', 'frames'):
            raise ProfilingError('无效的 Profiler 采集方式')
        if type(self.duration) is not int or not 2 <= self.duration <= 300:
            raise ProfilingError('采集时长必须在 2 到 300 秒之间')
        if self.application and not re.fullmatch(r'[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)+', self.application, re.ASCII):
            raise ProfilingError('应用包名格式无效')
        if not isinstance(self.pid, int) or not 0 <= self.pid <= 2**31-1:
            raise ProfilingError('进程 PID 无效')
        if platform not in ('android', 'harmony'):
            raise ProfilingError('不支持的设备平台')
        if self.mode not in ('system', 'frames') and not (self.pid or self.application):
            raise ProfilingError('此采集方式需要运行中的应用包名或 PID')
