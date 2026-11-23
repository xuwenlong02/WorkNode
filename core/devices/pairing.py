"""Android wireless pairing through ADB's TLS and mDNS implementation.

Protocol: https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/docs/dev/adb_wifi.md
The host only creates the QR credentials; ADB owns discovery and authentication.
"""
from dataclasses import dataclass, field
from ipaddress import ip_address
import re
import secrets
import time
from urllib.parse import urlsplit

from .connection import connect_verified
from .models import DeviceRef


@dataclass(frozen=True)
class QrCredentials:
    name: str = field(default_factory=lambda: 'studio-' + secrets.token_hex(5))
    password: str = field(default_factory=lambda: secrets.token_hex(8), repr=False)

    @property
    def payload(self):
        return f'WIFI:T:ADB;S:{self.name};P:{self.password};;'


@dataclass(frozen=True)
class PairingResult:
    endpoint: str
    device: DeviceRef | None = None
    message: str = ''


def pairing_code(value):
    value = value.strip()
    if not re.fullmatch(r'[0-9]{6}', value):
        raise ValueError('请输入设备显示的 6 位数字验证码')
    return value


def _host(endpoint):
    host = urlsplit('//' + endpoint).hostname
    try:
        return ip_address(host)
    except ValueError:
        return host.casefold()


def connection_address(service, paired_endpoint, endpoint):
    """Pairing and debugging use different ports on the same device."""
    endpoint = service.endpoint(endpoint)
    if _host(paired_endpoint) != _host(endpoint):
        raise ValueError('连接地址必须与配对地址属于同一台设备（IP 相同）')
    if urlsplit('//' + paired_endpoint).port == urlsplit('//' + endpoint).port:
        raise ValueError('配对端口不能用于连接；请填写无线调试主页的连接端口')
    return endpoint


def mdns_services(service):
    text = service.run([service.tool('android'), 'mdns', 'services'], timeout=5)
    if re.search(r'unknown|unsupported|not supported|error|failed', text, re.I):
        raise RuntimeError('ADB 无法发现无线设备，请更新 Android SDK Platform-Tools 并检查局域网 / mDNS')
    result = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        name, kind, endpoint = parts
        kind = kind.rstrip('.')
        if kind not in ('_adb-tls-pairing._tcp', '_adb-tls-connect._tcp'):
            continue
        try:
            endpoint = service.endpoint(endpoint)
        except ValueError:
            continue
        # Some ADB versions include the service type in the instance name.
        name = name.removesuffix('.').removesuffix('.local').removesuffix('.' + kind)
        result.append((name, kind, endpoint))
    return result


def _check_cancelled(cancelled):
    if cancelled.is_set():
        raise RuntimeError('设备配对已取消')


def connect_paired(service, endpoint, cancelled, progress, connect_endpoint='', timeout=12):
    """A paired key alone must never be reported as a connected device."""
    endpoint = service.endpoint(endpoint)
    if connect_endpoint:
        connect_endpoint = connection_address(service, endpoint, connect_endpoint)
    deadline = time.monotonic() + timeout
    try:
        while True:
            _check_cancelled(cancelled)
            address = connect_endpoint
            if not address:
                addresses = {address for _, kind, address in mdns_services(service)
                             if kind == '_adb-tls-connect._tcp' and _host(address) == _host(endpoint)
                             and address != endpoint}
                if len(addresses) > 1:
                    raise RuntimeError('发现多个连接端口，请填写设备无线调试主页的连接地址')
                address = next(iter(addresses), '')
            if address:
                _check_cancelled(cancelled)
                device = connect_verified(service, 'android', address, progress)
                _check_cancelled(cancelled)
                return PairingResult(endpoint, device)
            if time.monotonic() >= deadline:
                break
            cancelled.wait(.8)
    except RuntimeError as exc:
        _check_cancelled(cancelled)
        return PairingResult(endpoint, message='配对已成功，尚未连接：' + str(exc))
    return PairingResult(endpoint, message='配对已成功，未发现连接端口。请填写设备无线调试主页的连接地址，再点击“连接已配对设备”。')


def pair_device(service, endpoint, password, cancelled, progress, connect_endpoint=''):
    endpoint = service.endpoint(endpoint)
    if connect_endpoint:
        connection_address(service, endpoint, connect_endpoint)
    _check_cancelled(cancelled)
    progress('正在配对：' + endpoint)
    try:
        output = service.run([service.tool('android'), 'pair', endpoint, password], timeout=30)
    except RuntimeError as exc:
        raise RuntimeError('配对失败：' + str(exc).replace(password, '******')) from None
    _check_cancelled(cancelled)
    if not re.search(r'\bSuccessfully paired to\b', output, re.I):
        raise RuntimeError('配对失败，请核对验证码、配对端口和有效期：' + output.replace(password, '******')[-1000:])
    progress('配对成功，正在查找并验证设备连接…')
    return connect_paired(service, endpoint, cancelled, progress, connect_endpoint)


def pair_qr(service, credentials, cancelled, progress, timeout=90, connect_endpoint=''):
    progress('等待手机扫码：开发者选项 → 无线调试 → 使用二维码配对设备')
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        _check_cancelled(cancelled)
        for name, kind, endpoint in mdns_services(service):
            if kind == '_adb-tls-pairing._tcp' and name == credentials.name:
                _check_cancelled(cancelled)
                return pair_device(service, endpoint, credentials.password, cancelled, progress, connect_endpoint)
        cancelled.wait(.8)
    raise RuntimeError('等待扫码已超时，请重新生成二维码。请确认手机与电脑处于同一局域网，且 mDNS 未被防火墙或 VPN 阻断。')
