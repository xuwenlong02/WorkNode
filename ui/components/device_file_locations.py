"""Small per-device favorite/history store; reads never write user settings."""
import hashlib
import json

from PyQt6.QtCore import QSettings
from core.devices.files import remote_path
from ui.settings_store import app_settings


class DeviceFileLocations:
    def __init__(self, settings=None):
        self.settings = settings if settings is not None else app_settings('DeviceFiles',factory=QSettings)

    def _key(self, device, scope=''):
        identity = device.key + ('\0sandbox:' + scope if scope else '')
        return 'locations/' + hashlib.sha256(identity.encode('utf-8')).hexdigest()

    def read(self, device, scope=''):
        try:
            raw = self.settings.value(self._key(device, scope), '')
            data = json.loads(raw) if isinstance(raw, str) and len(raw) < 100000 else {}
            result = {}
            for kind in ('favorites', 'history'):
                values = data.get(kind, [])
                result[kind] = list(dict.fromkeys(remote_path(v) for v in values if isinstance(v, str)))[:10] if isinstance(values, list) else []
            return result
        except (ValueError, TypeError, AttributeError):
            return dict(favorites=[], history=[])

    def visit(self, device, path, scope=''):
        self._change(device, 'history', path, scope=scope)

    def toggle_favorite(self, device, path, scope=''):
        return self._change(device, 'favorites', path, toggle=True, scope=scope)

    def _change(self, device, kind, path, toggle=False, scope=''):
        path, data = remote_path(path), self.read(device, scope)
        values = data[kind]
        if toggle and path in values:
            values.remove(path)
        else:
            if toggle and len(values) >= 10:
                raise ValueError('收藏上限为 10，请先取消一个收藏')
            values = [path] + [v for v in values if v != path]
        data[kind] = values[:10]
        if self.read(device, scope) != data:
            self.settings.setValue(self._key(device, scope), json.dumps(data, ensure_ascii=False))
        return data
