"""Static discovery, lazy imports and reversible package removal for four extension slots.

The existing MCP and lesson formats remain authoritative. Discovery never imports
plugin code. UI factories and local scripts are trusted code, not a sandbox.
"""
from dataclasses import dataclass, field
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from uuid import uuid4

from config.settings import plugins_directory, mcp_directory, lessons_directory

KINDS = {'project_action': '工作台项目栏', 'navigation': '左侧菜单',
         'ai_tool': 'AI 配置扩展工具', 'lesson': '笔记中的 Lesson'}
ID = re.compile(r'[a-z][a-z0-9_-]{0,63}')


@dataclass(frozen=True)
class PluginSpec:
    id: str
    name: str
    kind: str
    directory: Path
    entry: str = ''
    description: str = ''
    icon: str = '🧩'
    order: int = 100
    enabled: bool = True
    metadata: dict = field(default_factory=dict, compare=False)

    @property
    def marker(self):
        return self.directory / '.disabled' if self.directory.is_dir() else self.directory.with_suffix('.disabled')

    def fingerprint(self):
        if self.metadata.get('adapter') == 'mcp':
            files = [self.directory / 'manifest.json', self.marker]
        elif self.metadata.get('adapter') == 'lesson':
            files = [self.directory / self.entry if self.directory.is_dir() else self.directory, self.marker]
        else:
            files = self.directory.rglob('*') if self.directory.is_dir() else [self.directory]
        result = []
        try:
            for path in files:
                try:
                    if (not path.is_file() or path.is_symlink() or '__pycache__' in path.parts or
                            path.suffix not in ('.py', '.json', '.md', '.html', '.js', '.css') and
                            path.name not in ('.disabled', '.enabled')):
                        continue
                    stat = path.stat()
                    result.append((str(path), stat.st_mtime_ns, stat.st_size))
                except OSError:
                    continue  # Files can disappear midway through an external uninstall.
        except OSError:
            pass
        return tuple(sorted(result))


class PluginRegistry:
    def __init__(self, root=None, mcp_root=None, lesson_root=None):
        self.root = Path(root) if root is not None else plugins_directory() / 'workbench'
        self.mcp_root = Path(mcp_root) if mcp_root is not None else mcp_directory()
        self.lesson_root = Path(lesson_root) if lesson_root is not None else lessons_directory()
        self.errors = []

    @staticmethod
    def manifest(folder):
        folder = Path(folder).resolve()
        value = json.loads((folder / 'plugin.json').read_text(encoding='utf-8'))
        if not isinstance(value, dict) or value.get('api_version') != 1:
            raise ValueError('插件清单需要 api_version: 1')
        if not isinstance(value.get('id'), str) or not ID.fullmatch(value['id']):
            raise ValueError('插件 id 需要小写字母开头，可含数字、短横线和下划线')
        if value.get('kind') not in KINDS or not isinstance(value.get('name'), str) or not value['name'].strip():
            raise ValueError('插件缺少有效名称或挂载位置 kind')
        if type(value.get('order', 100)) is not int or type(value.get('default_enabled', True)) is not bool:
            raise ValueError('order 必须是整数，default_enabled 必须是布尔值')
        entry = value.get('entry', '')
        if not isinstance(entry, str):
            raise ValueError('插件入口必须是文本')
        file, sep, symbol = entry.partition(':')
        if value['kind'] == 'lesson':
            if sep or not file.endswith('.md'):
                raise ValueError('lesson 入口必须是 Markdown 文件')
        elif not sep or not re.fullmatch(r'[A-Za-z_]\w*', symbol) or not file.endswith('.py'):
            raise ValueError('界面插件入口格式为 plugin.py:create')
        path = folder / file
        if (Path(file).is_absolute() or not path.resolve().is_relative_to(folder) or
                any(p.is_symlink() for p in [path, *path.parents] if p != folder.parent) or not path.is_file()):
            raise ValueError('插件入口缺失或超出包目录')
        enabled = not (folder / '.disabled').exists() and ((folder / '.enabled').exists() or value.get('default_enabled', True))
        if value.get('mcp_servers') is not None:
            from core.ai_module.external_mcp import normalize_servers
            normalize_servers(value['mcp_servers'])
        return PluginSpec(value['id'], value['name'], value['kind'], folder, entry,
                          str(value.get('description', '')), str(value.get('icon', '🧩')),
                          value.get('order', 100), enabled, value)

    def discover(self, *, include_disabled=True):
        self.errors = []
        result = {}
        if self.root.is_dir():
            for folder in sorted(self.root.iterdir()):
                if not folder.is_dir() or folder.is_symlink() or folder.name.startswith('.'):
                    continue
                try:
                    item = self.manifest(folder)
                    if item.id in result:
                        raise ValueError('插件 id 重复：' + item.id)
                    result[item.id] = item
                except (OSError, ValueError, TypeError) as error:
                    self.errors.append(f'{folder.name}: {error}')
        # MCP packages keep their existing schema and independent AI module API.
        if self.mcp_root.is_dir():
            for folder in sorted(self.mcp_root.iterdir()):
                if not folder.is_dir() or folder.is_symlink() or folder.name.startswith('.'):
                    continue
                try:
                    value = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
                    from core.ai_module.extensions import _valid_manifest
                    package = value.get('python_package', '')
                    if value.get('host_api') != 1 or not re.fullmatch(r'[a-z][a-z0-9_]*', value.get('id', '')):
                        raise ValueError('MCP 插件标识或 host_api 无效')
                    if not isinstance(package, str) or not re.fullmatch(r'[A-Za-z_]\w*', package) or not _valid_manifest(value, package):
                        raise ValueError('MCP 插件清单无效')
                    if not (folder / package / '__init__.py').is_file():
                        raise ValueError('MCP 插件入口缺失')
                    key = 'mcp:' + value['id']
                    result[key] = PluginSpec(key, value.get('label', value['id']), 'ai_tool', folder,
                        description=value.get('description', ''), enabled=not (folder / '.disabled').exists(),
                        metadata={'adapter': 'mcp', **value})
                except FileNotFoundError:
                    continue
                except (OSError, ValueError, TypeError, AttributeError) as error:
                    self.errors.append(f'{folder.name}: {error}')
        if self.lesson_root.is_dir():
            for path in sorted(self.lesson_root.iterdir()):
                if path.is_symlink() or path.name.startswith(('.', '_')):
                    continue
                entry = path / (path.name + '.md') if path.is_dir() else path
                if entry.suffix != '.md' or not entry.is_file() or entry.is_symlink():
                    continue
                name = entry.stem
                key = 'lesson:' + name
                item = PluginSpec(key, name, 'lesson', path, entry.name,
                    description='在笔记中插入并执行这条经验', metadata={'adapter': 'lesson', 'lesson_name': name})
                result[key] = PluginSpec(**{**item.__dict__, 'enabled': not item.marker.exists()})
        return sorted((item for item in result.values() if include_disabled or item.enabled), key=lambda item: (item.order, item.name))

    def find(self, plugin_id):
        return next((item for item in self.discover() if item.id == plugin_id), None)

    def create(self, item, context):
        if item.kind == 'lesson' or item.metadata.get('adapter') == 'mcp':
            raise ValueError('此插件由笔记或 AI 扩展配置适配器加载')
        path, _, symbol = item.entry.partition(':')
        prefix = '_worknode_plugin_' + sha256(str(item.directory).encode()).hexdigest()[:12] + '_' + uuid4().hex
        # A separate namespace per mount prevents mutable globals crossing project tabs.
        spec = importlib.util.spec_from_file_location(prefix, item.directory / path,
                    submodule_search_locations=[str(item.directory)])
        module = importlib.util.module_from_spec(spec)
        sys.modules[prefix] = module
        def forget(*_):
            for key in list(sys.modules):
                if key == prefix or key.startswith(prefix + '.'):
                    sys.modules.pop(key, None)
        try:
            exec(compile((item.directory / path).read_bytes(), str(item.directory / path), 'exec'), module.__dict__)
            widget = getattr(module, symbol)(context)
            if hasattr(widget, 'destroyed'):
                widget.destroyed.connect(forget)
            return widget
        except BaseException:
            forget()
            raise

    def enable(self, plugin_id, enabled):
        item = self.find(plugin_id)
        if item is None:
            raise ValueError('插件不存在')
        if enabled:
            item.marker.unlink(missing_ok=True)
            if not item.metadata.get('adapter'):
                (item.directory / '.enabled').touch()
        else:
            item.marker.touch()

    def remove(self, plugin_id):
        item = self.find(plugin_id)
        if item is None:
            raise ValueError('插件不存在')
        source = item.directory.resolve()
        if item.directory.is_symlink() or source.parent not in {p.resolve() for p in (self.root, self.mcp_root, self.lesson_root)}:
            raise ValueError('只能卸载扩展根目录下的插件')
        archive = self.root / '.uninstalled' / (source.name + '-' + uuid4().hex[:8])
        if not archive.resolve().is_relative_to(self.root.resolve()):
            raise ValueError('卸载归档目录超出插件根目录')
        archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(archive))
        if item.marker.is_file():
            item.marker.unlink()  # Flat lesson marker only; directory markers moved with the package.
        return archive

    def install(self, source):
        if Path(source).is_symlink():
            raise ValueError('插件包不能是符号链接')
        source = Path(source).resolve(strict=True)
        paths = list(source.rglob('*'))
        if (any(path.is_symlink() or not path.resolve().is_relative_to(source) for path in paths)
                or sum(p.stat().st_size for p in paths if p.is_file()) > 50 * 1024 * 1024):
            raise ValueError('插件包不能包含符号链接，且大小不能超过 50 MB')
        if (source / 'plugin.json').is_file():
            item = self.manifest(source)
            root = self.lesson_root if item.kind == 'lesson' else self.root
            name = item.id
            if item.kind == 'lesson' and item.entry != name + '.md':
                raise ValueError('lesson 入口需与 id 同名，例如 my-lesson.md')
        elif (source / 'manifest.json').is_file():
            # Validate through discovery without importing code.
            temporary = PluginRegistry(root=source / '.absent', mcp_root=source.parent, lesson_root=source / '.absent')
            item = next((p for p in temporary.discover() if p.directory == source), None)
            if item is None:
                raise ValueError('MCP 插件清单无效')
            root, name = self.mcp_root, item.metadata['id']
        else:
            raise ValueError('插件包需要 plugin.json 或 MCP manifest.json')
        root.mkdir(parents=True, exist_ok=True)
        target = root / name
        if target.exists() or target.is_symlink():
            raise ValueError('插件已安装，请先卸载或更换 id；原插件不会被覆盖')
        with tempfile.TemporaryDirectory(prefix='.install-', dir=root) as temporary:
            stage = Path(temporary) / name
            shutil.copytree(source, stage, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.disabled', '.enabled', '.git'))
            stage.rename(target)
        return target

    def watch_paths(self):
        paths = [self.root, self.mcp_root, self.lesson_root]
        paths.extend(item.directory for item in self.discover() if item.directory.is_dir())
        return [str(path) for path in paths if path.is_dir()]


def configured_tool_servers(config):
    """Project opt-in tools from UI plugins, using the existing MCP transport."""
    from core.ai_module.external_mcp import normalize_servers
    result = {}
    for spec in PluginRegistry().discover(include_disabled=False):
        if spec.kind != 'ai_tool' or spec.metadata.get('adapter'):
            continue
        values = (getattr(config, 'extensions', None) or {}).get(spec.id, {})
        if not isinstance(values, dict) or values.get('enabled') is not True:
            continue
        entries = spec.metadata.get('mcp_servers', [])
        serialized = json.dumps(entries).replace('{{plugin_dir}}', str(spec.directory).replace('\\', '/'))
        serialized = serialized.replace('{{python}}', sys.executable.replace('\\', '/'))
        for key, server in normalize_servers(json.loads(serialized)).items():
            if key in result:
                raise ValueError('扩展工具名称冲突：' + key)
            result[key] = server
    return result
