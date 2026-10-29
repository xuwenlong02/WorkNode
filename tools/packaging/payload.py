"""Explicit release inventory. Developer state, personal libraries and keys never enter a release."""
import hashlib
import os
from pathlib import Path
import shutil

TREES = ('core', 'models', 'ui', 'utils', 'assets', 'docs', 'external/mcp', 'tools/device_bridge')
SKIP_DIRS = {'.git', '.worknode', '.claude', '__pycache__', 'node_modules', '.venv', 'tests', 'validation'}
SUFFIXES = {'.py', '.json', '.yaml', '.yml', '.toml', '.md', '.txt', '.html', '.css', '.js', '.mjs', '.cjs',
            '.ico', '.png', '.svg', '.jpg', '.jpeg', '.gif', '.webp', '.woff', '.woff2', '.ttf', '.wasm',
            '.licenses', '.java', '.ets', '.cpp', '.h', '.xml', '.json5', '.map'}
NOTICES = {'LICENSE', 'LICENSE-MIT', 'LICENSE-APACHE', 'COPYING', 'NOTICE', 'AUTHORS'}


def inventory(root):
    root = Path(root).resolve()
    result = {Path('main.py'), Path('LICENSE'), Path('README.md')}
    result.update(path.relative_to(root) for path in (root/'config').glob('*.py'))
    result.add(Path('config/mcp_prompt_defaults.yaml'))
    result.update(path.relative_to(root) for path in (root/'docs').glob('*.md'))
    for tree in TREES:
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
                if (path.suffix.lower() not in SUFFIXES and name.upper() not in NOTICES) or name.startswith('.') or name in ('settings.json', 'project_dirs.json', 'terminal_profiles.json'):
                    continue
                result.add(path.relative_to(root))
    required = ['core/ai_module/__init__.py', 'ui/flowchart_assets/editor.js', 'ui/markdown_assets/flow_routing.js',
                'ui/markdown_assets/flow-routing.wasm', 'ui/flowchart_assets/third-party.licenses']
    for name in required:
        if Path(name) not in result or not (root/name).is_file():
            raise ValueError('缺少发布资源（请初始化子模块并构建界面）：'+name)
    return sorted(result, key=lambda path: path.as_posix())


def stage(root, destination):
    rows = []
    for relative in inventory(root):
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
