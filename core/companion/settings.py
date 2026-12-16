"""Desktop relay connection settings and locally selected shared projects."""
from dataclasses import dataclass
from pathlib import Path
import re

from . import store

FILE = store.directory() / 'relay.json'
SHARED_FILE = store.directory() / 'shared-projects.json'
KEY = re.compile(r'[A-Za-z0-9_-]{16,128}')
HOST = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?')
IPV6 = re.compile(r'\[[0-9A-Fa-f:.]+\]')
LOOPBACK = {'localhost', '127.0.0.1', '::1', '[::1]'}


@dataclass(frozen=True)
class RelaySettings:
    address: str
    port: int
    key: str
    secure: bool = True

    @property
    def service_url(self) -> str:
        """What phones fill in: the relay host and this service's port."""
        return f'{"https" if self.secure else "http"}://{self.address}:{self.port}'

    @property
    def control_url(self) -> str:
        return f'{"wss" if self.secure else "ws"}://{self.address}:{self.port}/_relay/agent/control'

    @property
    def data_url(self) -> str:
        return f'{"wss" if self.secure else "ws"}://{self.address}:{self.port}/_relay/agent/data'


def _endpoint(address, port):
    """Validate the public service address independently of the desktop key."""
    if not isinstance(address, str) or not address.strip():
        raise ValueError('请填写中转服务器地址')
    text = address.strip().rstrip('/')
    secure = True
    if '://' in text:
        scheme, text = text.split('://', 1)
        if scheme.lower() == 'http':
            secure = False
        elif scheme.lower() != 'https':
            raise ValueError('服务器地址应以 https:// 开头')
    if not (HOST.fullmatch(text) or IPV6.fullmatch(text)):
        raise ValueError('服务器地址只填域名或 IP，不要带路径或端口')
    if not secure and text not in LOOPBACK:
        raise ValueError('公网中转必须使用 https 地址')
    if isinstance(port, str) and port.strip().isdigit():
        port = int(port)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError('端口应是 1–65535 之间的整数')
    return text, port, secure


def parse(address, port, key) -> RelaySettings:
    host, port, secure = _endpoint(address, port)
    if not isinstance(key, str) or not KEY.fullmatch(key.strip()):
        raise ValueError('key 不正确：请从中转管理页完整复制这个服务的 key')
    return RelaySettings(host, port, key.strip(), secure)


def service_url(address, port) -> str:
    host, port, secure = _endpoint(address, port)
    return RelaySettings(host, port, '', secure).service_url


def load() -> RelaySettings | None:
    """What was filled in last time, or None when nothing usable was saved."""
    data = store.read(FILE, {})
    address = data.get('address', '')
    if data.get('secure') is False:
        address = f'http://{address}'   # parse() only accepts a plain connection through the scheme
    try:
        return parse(address, data.get('port'), data.get('key', ''))
    except ValueError:
        return None


def save(settings: RelaySettings) -> None:
    store.write(FILE, {'address': settings.address, 'port': settings.port, 'key': settings.key,
                       'secure': settings.secure, 'auto_connect': True})


def should_connect() -> bool:
    """Resume configured connections unless the user explicitly disconnected."""
    return load() is not None and store.read(FILE, {}).get('auto_connect', True) is True


def set_auto_connect(enabled: bool) -> None:
    data = store.read(FILE, {})
    data['auto_connect'] = enabled
    store.write(FILE, data)


def load_shared_projects() -> set[Path]:
    """Restore checkmarks only; actual sharing still goes through project discovery."""
    return {path for value in store.read(SHARED_FILE, []) if isinstance(value, str)
            and (path := Path(value)).is_absolute()}


def save_shared_projects(paths: list[Path]) -> None:
    store.write(SHARED_FILE, sorted({str(path) for path in paths}))


def forget() -> None:
    try:
        FILE.unlink()
    except OSError:
        pass
