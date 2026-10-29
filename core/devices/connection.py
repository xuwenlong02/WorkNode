"""Wireless connection confirmation and explicit HDC recovery."""
import uuid

from .models import DeviceRef


def connect_verified(service, platform, endpoint, progress=lambda message: None):
    """A transport listing or a successful tconn alone does not prove shell health."""
    endpoint = service.endpoint(endpoint)
    device = DeviceRef(platform, endpoint, endpoint)
    progress('正在连接：' + endpoint)
    try:
        service.connect(platform, endpoint)
    except RuntimeError as exc:
        hint = ('；请核对无线调试地址并重试。若持续超时，可使用下方“重启 HDC 并重连”'
                if platform == 'harmony' else '；请核对无线调试地址、配对和授权')
        raise RuntimeError('连接失败：' + str(exc) + hint) from exc
    progress(('HDC' if platform == 'harmony' else 'ADB') + ' 连接已建立，正在验证设备命令通道…')
    marker = 'worknode-connection-' + uuid.uuid4().hex
    try:
        output = service.shell(device, ['echo', marker], timeout=8)
        if output.strip() != marker:
            raise RuntimeError('设备没有返回预期的验证响应')
    except RuntimeError as exc:
        hint = ('HDC 服务或设备命令通道可能卡住，请先重试；持续失败可使用下方“重启 HDC 并重连”。'
                if platform == 'harmony' else '请确认设备解锁、无线调试和授权有效，然后重试。')
        raise RuntimeError('连接尚未确认：设备命令验证失败。' + str(exc) + '。' + hint) from exc
    return device


def recover_hdc_connection(service, endpoint, owner, progress=lambda message: None):
    endpoint = service.endpoint(endpoint)  # Never restart a server for an invalid address.
    progress('正在重启本机 HDC 服务…')
    service.restart_hdc(owner)
    progress('本机 HDC 服务已重启，正在重新连接设备…')
    try:
        return connect_verified(service, 'harmony', endpoint, progress)
    except RuntimeError as exc:
        raise RuntimeError('HDC 服务已重启，但设备重连未成功：' + str(exc)) from exc
