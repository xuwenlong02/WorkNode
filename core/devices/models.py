"""Transport identity is distinct from a provisioning UDID or Flutter device ID."""
from dataclasses import dataclass, field


class DeviceBusyError(RuntimeError):
    pass


@dataclass(frozen=True)
class DeviceRef:
    platform: str
    serial: str
    name: str = ''
    state: str = 'device'
    properties: dict = field(default_factory=dict, compare=False, hash=False)

    def __post_init__(self):
        if self.platform not in ('android', 'harmony'):
            raise ValueError('Unknown device platform: ' + self.platform)
        if not self.serial or any(c in self.serial for c in '\x00\r\n') or self.serial.startswith('-'):
            raise ValueError('Invalid device transport serial')

    @property
    def key(self):
        return self.platform + ':' + self.serial


@dataclass(frozen=True)
class DeviceLease:
    id: str
    device: DeviceRef
    owner: str
    purpose: str
