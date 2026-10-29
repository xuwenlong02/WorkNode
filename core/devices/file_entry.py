"""Remote file metadata shared by shell, navigation and media adapters."""
from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceFile:
    name: str
    path: str
    kind: str
    size: int | None
    modified: int | None
    permissions: str = ''
    virtual: bool = False
    read_only: bool = False
