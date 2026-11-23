"""Explicit release inventory. Developer state, personal libraries and keys never enter a release."""
import hashlib
import os
from pathlib import Path
import shutil

TREES = ('core', 'models', 'ui', 'utils', 'assets', 'docs', 'externals/mcp', 'externals/plugins/file-editors', 'tools/device_bridge')
SKIP_DIRS = {'.git', '.worknode', '.claude', '__pycache__', 'node_modules', '.venv', 'tests', 'validation'}
SUFFIXES = {'.py', '.json', '.yaml', '.yml', '.toml', '.md', '.txt', '.html', '.css', '.js', '.mjs', '.cjs',
            '.ico', '.png', '.svg', '.jpg', '.jpeg', '.gif', '.webp', '.woff', '.woff2', '.ttf', '.wasm',
            '.licenses', '.java', '.ets', '.cpp', '.h', '.hpp', '.xml', '.json5', '.map'}
NOTICES = {'LICENSE', 'LICENSE-MIT', 'LICENSE-APACHE', 'COPYING', 'NOTICE', 'AUTHORS'}


def inventory(root, app='worknode'):
    root = Path(root).resolve()
    result = {Path('main.py'), Path('mirror_main.py'), Path('LICENSE'), Path('README.md')}
    result.update(path.relative_to(root) for path in (root/'config').glob('*.py'))
    result.add(Path('config/mcp_prompt_defaults.yaml'))
    if app == 'worknode' and (root / 'tools/handdraw_video.py').is_file():
        result.add(Path('tools/handdraw_video.py'))
    result.update(path.relative_to(root) for path in (root/'docs').glob('*.md'))
    trees = TREES
    if app == 'mirror':
        trees = ('core/devices', 'core/execution', 'core/terminal', 'models', 'ui/components',
                 'ui/terminal', 'utils', 'assets', 'tools/device_bridge')
        result.discard(Path('main.py'))
        result.update(Path(path) for path in ('core/__init__.py', 'ui/__init__.py', 'ui/mirror_window.py',
            'ui/mirror_process.py', 'ui/app_identity.py', 'ui/settings_store.py', 'ui/window_placement.py',
            'ui/theme.py', 'ui/terminal_widget.py', 'ui/remote_terminal.py'))
    for tree in trees:
        for directory, dirs, filenames in os.walk(root/tree, followlinks=False):
            parent = Path(directory)
            dirs[:] = [name for name in dirs if name not in SKIP_DIRS and not name.startswith('.')
                       and not (parent == root/'ui' and name == 'flowchart_editor_web')
                       and not (parent == root/'docs' and name == 'research')]
            for name in [*dirs, *filenames]:
                if (parent/name).is_symlink():
                    raise ValueError('发布目录不能包含符号链接：'+str((parent/name).relative_to(root)))
            for name in filenames:
                path = parent/name
                native_host = path.relative_to(root).as_posix() == 'externals/plugins/file-editors/onlyoffice-desktop/bin/win-x64/worknode-office-host.exe'
                if (path.suffix.lower() not in SUFFIXES and name.upper() not in NOTICES and not native_host) or name.startswith('.') or name in ('settings.json', 'project_dirs.json', 'terminal_profiles.json'):
                    continue
                result.add(path.relative_to(root))
    required = ['core/ai_module/__init__.py', 'ui/flowchart_assets/editor.js', 'ui/markdown_assets/flow_routing.js',
                'ui/markdown_assets/flow-routing.wasm', 'ui/flowchart_assets/third-party.licenses']
    if app == 'mirror':
        required = ['mirror_main.py', 'ui/mirror_window.py', 'ui/components/device_mirror_panel.py',
                    'ui/terminal/xterm.html', 'tools/device_bridge/HarmonyMirrorBridge.java']
    for name in required:
        if Path(name) not in result or not (root/name).is_file():
            raise ValueError('缺少发布资源（请初始化子模块并构建界面）：'+name)
    return sorted(result, key=lambda path: path.as_posix())


def stage(root, destination, app='worknode'):
    rows = []
    for relative in inventory(root, app):
        source, target = Path(root)/relative, Path(destination)/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        rows.append(dict(path=relative.as_posix(), size=target.stat().st_size,
                         sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    return rows


def split_requirements(text):
    base, knowledge = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(('#', '--')):
            continue
        target = knowledge if line.lower().startswith(('chromadb', 'sentence_transformers', 'sentence-transformers')) else base
        target.append(line)
    return '\n'.join(base)+'\n', '\n'.join(knowledge)+'\n'
