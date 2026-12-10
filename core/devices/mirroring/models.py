"""UI-independent events and bounded RGB frames for device mirroring."""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import struct
import zlib


class MirrorError(RuntimeError):
    pass


#: ``MirrorEvent.reason``：投屏没起来是因为设备上的 UITest 被别的会话占着
REASON_UITEST_OCCUPIED = 'uitest_occupied'


class UitestOccupiedError(MirrorError):
    """设备上的 UITest 被别的会话占着，投屏起不来；``daemons`` 是占着它的设备端进程。"""
    reason = REASON_UITEST_OCCUPIED

    def __init__(self, serial, daemons):
        self.daemons = tuple(daemons)
        owner = '；'.join(daemon.description for daemon in self.daemons[:3])
        super().__init__(f'设备 {serial} 的 UITest 正被占用：{owner}。'
                         '请等待或先停止对应测试/投屏，再启动 WorkNode 投屏；'
                         '确认没有测试在跑，可用「强制释放设备」结束它。')


@dataclass(frozen=True)
class MirrorOptions:
    deveco_home: str = ''
    java_path: str = ''
    scrcpy_path: str = ''
    android_embedded: bool = False
    hdc_host: str = '127.0.0.1'
    hdc_port: int = 8710
    frame_rate: int = 15
    bit_rate_mbps: int = 8
    max_size: int = 1080
    connect_timeout: float = 60

    def __post_init__(self):
        if not isinstance(self.android_embedded, bool):
            raise ValueError('android_embedded 必须是布尔值')
        for name, low, high in [('hdc_port', 1, 65535), ('frame_rate', 1, 120),
                                ('bit_rate_mbps', 1, 100), ('max_size', 128, 8192)]:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise ValueError(f'{name} 必须在 {low}～{high} 之间')
        if not math.isfinite(self.connect_timeout) or not 5 <= self.connect_timeout <= 300:
            raise ValueError('connect_timeout 必须在 5～300 秒之间')
        if not self.hdc_host or any(c in self.hdc_host for c in '\x00\r\n []'):
            raise ValueError('hdc_host 无效')

    @classmethod
    def parse(cls, options=None):
        return options if isinstance(options, cls) else cls(**(options or {}))


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    stride: int
    rgb: bytes

    def __post_init__(self):
        if not 0 < self.width <= 8192 or not 0 < self.height <= 8192:
            raise MirrorError('投屏帧尺寸无效')
        if not self.width * 3 <= self.stride <= self.width * 3 + 256:
            raise MirrorError('投屏帧步长无效')
        if len(self.rgb) != self.stride * self.height or len(self.rgb) > 64 * 1024 * 1024:
            raise MirrorError('投屏帧数据长度无效')

    def save_png(self, destination):
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)

        def chunk(kind, data):
            return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

        rows = b''.join(b'\0' + self.rgb[y * self.stride:y * self.stride + self.width * 3]
                        for y in range(self.height))
        data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.width,
                self.height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))
        path.write_bytes(data)
        return str(path)


@dataclass(frozen=True)
class MirrorEvent:
    kind: str
    session_id: str
    device_key: str
    state: str = ''
    message: str = ''
    frame: Frame | None = None
    #: 失败原因的稳定标识（``REASON_*``），界面据此给出对应的处理入口；空串 = 没有
    reason: str = ''


MAX_PACKET = 64 * 1024 * 1024 + 12


def read_exact(stream, count):
    parts = bytearray()
    while len(parts) < count:
        data = stream.read(count - len(parts))
        if not data:
            if not parts:
                raise EOFError
            raise MirrorError('投屏桥接数据被截断')
        parts.extend(data)
    return bytes(parts)


def read_packet(stream):
    header = read_exact(stream, 9)
    if header[:4] != b'WBMR':
        raise MirrorError('投屏桥接协议无效（stdout 被非协议输出污染）')
    kind = header[4]
    size, = struct.unpack('>I', header[5:])
    if kind not in (1, 2, 3, 4) or size > MAX_PACKET or (kind in (1,3) and size > 65536) or (kind == 4 and size > 2*1024*1024):
        raise MirrorError('投屏桥接包长度或类型无效')
    payload = read_exact(stream, size) if size else b''
    if kind == 2:
        if len(payload) < 12:
            raise MirrorError('投屏帧头被截断')
        width, height, stride = struct.unpack('>III', payload[:12])
        return kind, Frame(width, height, stride, payload[12:])
    import json
    try:
        result = json.loads(payload.decode('utf-8'))
        if not isinstance(result, dict):
            raise ValueError('expected object')
    except (ValueError, UnicodeError) as exc:
        raise MirrorError('投屏状态消息无效') from exc
    return kind, result
