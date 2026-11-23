"""Install trusted local editor packages independently of the application."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from uuid import uuid4

from config.runtime_paths import state_dir
from config.settings import plugins_directory


class EditorRegistry:
    def __init__(self, root=None, bundled=None):
        self.root = Path(root) if root is not None else state_dir() / 'file-editors'
        self._bundled = Path(bundled) if bundled is not None else None
        self.errors = []
        self._modules = {}

    @property
    def bundled(self):
        return self._bundled if self._bundled is not None else plugins_directory() / 'file-editors'

    @staticmethod
    def manifest(folder):
        folder = Path(folder)
        value = json.loads((folder / 'plugin.json').read_text(encoding='utf-8'))
        if not isinstance(value, dict):
            raise ValueError('插件清单必须是 JSON 对象')
        if value.get('api_version') != 1 or not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', value.get('id', '')):
            raise ValueError('插件标识或接口版本无效')
        if not isinstance(value.get('name'), str) or not value['name'].strip():
            raise ValueError('插件缺少名称')
        extensions = value.get('extensions')
        if not isinstance(extensions, list) or not extensions or any(
                not isinstance(ext, str) or not re.fullmatch(r'\.[a-z0-9]+', ext) for ext in extensions):
            raise ValueError('插件文件扩展名无效')
        if not (folder / '__init__.py').is_file():
            raise ValueError('插件缺少 __init__.py 入口')
        if type(value.get('priority', 0)) is not int or not -100 <= value.get('priority', 0) <= 100:
            raise ValueError('插件优先级必须是 -100 到 100 的整数')
        return {**value, 'directory': folder, 'enabled': not (folder / '.disabled').exists()}

    def discover(self, *, bundled=False):
        root = self.bundled if bundled else self.root
        self.errors = []
        result = []
        if root.is_dir():
            for folder in sorted(root.iterdir()):
                if not folder.is_dir() or folder.is_symlink() or folder.name.startswith('.'):
                    continue
                try:
                    item = self.manifest(folder)
                    if not bundled and item['id'] != folder.name:
                        raise ValueError('安装目录与插件标识不匹配')
                    result.append(item)
                except (OSError, ValueError, TypeError) as error:
                    self.errors.append(f'{folder.name}: {error}')
        return result

    def provider(self, path):
        extension = Path(path).suffix.lower()
        return max((item for item in self.discover() if item['enabled'] and extension in item['extensions']),
                   key=lambda item: item.get('priority', 0), default=None)

    def install(self, source):
        source = Path(source).resolve(strict=True)
        item = self.manifest(source)
        if any(path.is_symlink() for path in source.rglob('*')):
            raise ValueError('插件目录不接受符号链接')
        if sum(path.stat().st_size for path in source.rglob('*') if path.is_file()) > 50 * 1024 * 1024:
            raise ValueError('插件包超过 50 MB')
        self.root.mkdir(parents=True, exist_ok=True)
        target = self.root / item['id']
        if target.exists():
            raise ValueError('插件已安装，请先卸载旧版本')
        with tempfile.TemporaryDirectory(prefix='.install-', dir=self.root) as temporary:
            stage = Path(temporary) / item['id']
            shutil.copytree(source, stage, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'settings.json', '.env', '.disabled'))
            stage.rename(target)
        return self.manifest(target)

    def _target(self, plugin_id):
        if not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}', plugin_id):
            raise ValueError('插件标识无效')
        target = self.root / plugin_id
        if target.is_symlink() or target.resolve().parent != self.root.resolve():
            raise ValueError('插件目录超出安装范围')
        return target

    def enable(self, plugin_id, enabled):
        target = self._target(plugin_id)
        self.manifest(target)
        marker = target / '.disabled'
        if enabled:
            marker.unlink(missing_ok=True)
        else:
            marker.touch()

    def remove(self, plugin_id):
        target = self._target(plugin_id)
        self.manifest(target)
        shutil.rmtree(target)
        self.invalidate(plugin_id)

    def invalidate(self, plugin_id):
        module = self._modules.pop(plugin_id, None)
        if module:
            for name in list(sys.modules):
                if name == module.__name__ or name.startswith(module.__name__ + '.'):
                    sys.modules.pop(name, None)

    def load(self, item):
        plugin_id = item['id']
        if plugin_id not in self._modules:
            folder = item['directory']
            name = '_worknode_file_editor_' + plugin_id.replace('-', '_') + '_' + uuid4().hex
            spec = importlib.util.spec_from_file_location(name, folder / '__init__.py', submodule_search_locations=[str(folder)])
            module = importlib.util.module_from_spec(spec)
            sys.modules[name] = module
            try:
                spec.loader.exec_module(module)
            except BaseException:
                for key in list(sys.modules):
                    if key == name or key.startswith(name + '.'):
                        sys.modules.pop(key, None)
                raise
            self._modules[plugin_id] = module
        return self._modules[plugin_id]
