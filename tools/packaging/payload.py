"""Explicit release inventory. Developer state, personal libraries and keys never enter a release."""
import hashlib
import os
from pathlib import Path
import shutil

TREES = ('core', 'models', 'ui', 'utils', 'assets', 'docs', 'externals/mcp', 'externals/plugins/file-editors', 'externals/plugins/workbench', 'tools/device_bridge')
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
                 'ui/terminal', 'ui/i18n', 'utils', 'assets', 'tools/device_bridge')
        result.discard(Path('main.py'))
        result.update(Path(path) for path in ('core/__init__.py', 'ui/__init__.py', 'ui/mirror_window.py',
            'ui/mirror_process.py', 'ui/app_identity.py', 'ui/settings_store.py', 'ui/window_placement.py',
            'ui/theme.py', 'ui/terminal_widget.py', 'ui/remote_terminal.py',
            'ui/widgets/__init__.py', 'ui/widgets/qt.py', 'ui/widgets/theme.py', 'ui/widgets/combo_box.py',
            'ui/widgets/menu_icons.py', 'ui/widgets/popup_menu_style.py', 'ui/widgets/file_menu.py',
            'ui/widgets/elided_label.py', 'ui/widgets/collapsible_section.py', 'ui/widgets/scroll_wrap.py',
            'ui/widgets/count_badge.py', 'ui/widgets/described_item_delegate.py'))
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


def unshipped_dependencies(root, entry, shipped, locked):
    """What the entry point can reach but the release does not carry; empty when self-contained.

    Follows imports at every depth — the ones inside functions too: they run the moment the user
    opens that feature. Project modules must be in ``shipped`` (the staged inventory) and
    third-party modules in ``locked`` (the runtime lock's distributions). The mirror ships a
    curated subset of the tree, so one careless import is enough to make an installed copy fail:
    on 2026-12-05 an installer was built whose app stopped at its first import
    (config/settings.py had started importing core.ai_module at module level).
    """
    import ast
    import re
    import sys
    from importlib.metadata import packages_distributions

    root, shipped, locked = Path(root).resolve(), set(shipped), {name.lower() for name in locked}

    def module_file(dotted):
        base = root.joinpath(*dotted.split('.'))
        if base.with_suffix('.py').is_file():
            return base.with_suffix('.py')
        return base/'__init__.py' if (base/'__init__.py').is_file() else None

    def references(dotted, path):
        """(project modules, third-party top-level names) referenced anywhere in the file.

        An import written inside a ``try`` that catches the missing-module error is optional by
        its own declaration (the independent mirror reads settings that look for the AI module
        this way); it is not counted, and the install-time ``check_runtime.py`` import check
    covers the case where such a guard is written wrong.
        """
        tree = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
        package = list(path.relative_to(root).parts[:-1])
        found = []
        optional = [0]

        def catches(handler):
            names = [] if handler.type is None else [node.id for node in ast.walk(handler.type) if isinstance(node, ast.Name)]
            return not names or any(name in ('ModuleNotFoundError', 'ImportError', 'Exception') for name in names)

        class Walker(ast.NodeVisitor):
            def visit_Try(self, node):
                guarded = any(catches(handler) for handler in node.handlers)
                optional[0] += guarded
                for child in node.body:
                    self.visit(child)
                optional[0] -= guarded
                for child in (*node.handlers, *node.orelse, *node.finalbody):
                    self.visit(child)

            def record(self, project, third):
                if not optional[0]:
                    found.append((project, third))

            def visit_Import(self, node):
                project, third = set(), set()
                for alias in node.names:
                    top = alias.name.split('.')[0]
                    if module_file(top):
                        project.add(alias.name if module_file(alias.name) else top)
                    else:
                        third.add(top)
                self.record(project, third)

            def visit_ImportFrom(self, node):
                if node.level == 0:
                    base = node.module or ''
                else:
                    base = '.'.join(package[:len(package) - (node.level - 1)] + ([node.module] if node.module else []))
                top = base.split('.')[0] if base else ''
                project, third = set(), set()
                if top and module_file(top):
                    if module_file(base):
                        project.add(base)
                    for alias in node.names:
                        if module_file(base + '.' + alias.name):
                            project.add(base + '.' + alias.name)
                elif top:
                    third.add(top)
                self.record(project, third)

        Walker().visit(tree)
        return ({name for project, _ in found for name in project}, {name for _, third in found for name in third})

    providers = {module.lower(): [name.lower() for name in names]
                 for module, names in packages_distributions().items()}
    stdlib = set(sys.stdlib_module_names)
    seen, parent, users, queue = {entry}, {}, {}, [entry]
    while queue:
        current = queue.pop(0)
        path = module_file(current)
        if path is None:   # named in the inventory's required list but absent: inventory() reports that
            continue
        project, third = references(current, path)
        for name in third:
            users.setdefault(name, current)
        for name in project:
            if name not in seen:
                seen.add(name)
                parent[name] = current
                queue.append(name)

    def imported_by(name):
        """The importer first and the entry point last: ``A ← B ← C`` reads A is imported by B, B by C."""
        out = []
        while name in parent:
            name = parent[name]
            out.append(name)
        return ' ← '.join(out)

    gaps = [f'{name}  ← {imported_by(name)}' for name in sorted(seen)
            if module_file(name) is not None and module_file(name).relative_to(root).as_posix() not in shipped]
    for name in sorted(users):
        distributions = providers.get(name.lower())
        trail = ' ← ' + imported_by(users[name]) if users[name] in parent else ''
        if distributions is None:
            if name.lower() not in stdlib:
                gaps.append(f'{name}（构建环境里也没有这个第三方库）  ← {users[name]}' + trail)
        elif not any(distribution in locked for distribution in distributions):
            gaps.append(f'{name}（{"、".join(distributions)}）  ← {users[name]}' + trail)
    return gaps


def split_requirements(text):
    base, knowledge = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(('#', '--')):
            continue
        target = knowledge if line.lower().startswith(('chromadb', 'sentence_transformers', 'sentence-transformers')) else base
        target.append(line)
    return '\n'.join(base)+'\n', '\n'.join(knowledge)+'\n'
