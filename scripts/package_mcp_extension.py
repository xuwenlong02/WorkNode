"""Build an unpackable optional-package zip, excluding local build/runtime files."""
import argparse
import json
import re
import sys
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config.settings import mcp_directory


def package(name, destination=None):
    root = mcp_directory()
    directory = (root / name).resolve()
    if directory.parent != root.resolve() or not directory.is_dir():
        raise ValueError('插件必须位于全局设置的 MCP 包目录的直接子目录')
    manifest = json.loads((directory / 'manifest.json').read_text('utf-8'))
    if not re.fullmatch(r'[a-z][a-z0-9_]*', manifest.get('id', '')) or not re.fullmatch(r'[0-9][\w.-]*', manifest.get('version', '')):
        raise ValueError('插件 ID 或版本不能用于分发包文件名')
    destination = Path(destination or ROOT / '.worknode/output/mcp')
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / (manifest['id'] + '-' + manifest['version'] + '.zip')
    excluded = {'__pycache__', 'build', 'dist', 'node_modules', '.git'}
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directory.rglob('*')):
            relative = path.relative_to(directory)
            if any(part in excluded or part.endswith('.egg-info') for part in relative.parts):
                continue
            if path.is_file() and path.suffix not in ('.pyc', '.pyo') and not path.name.startswith('.'):
                if not path.resolve().is_relative_to(directory):
                    raise ValueError('插件文件不能链接到包外：' + str(path))
                archive.write(path, Path(directory.name) / relative)
    return target


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--output')
    args = parser.parse_args()
    print(package(args.name, args.output))


if __name__ == '__main__':
    main()
