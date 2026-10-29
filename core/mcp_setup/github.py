"""Discover documented MCP connection recipes from public GitHub files only."""
from concurrent.futures import ThreadPoolExecutor
import base64
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .sources import github_repository, parse_setup_input
from .npm import global_install, package_commands, package_runtime

MAX_FILE_BYTES = 1_000_000


def _read_file(owner, repository, filename):
    path = 'readme' if filename == 'README.md' else 'contents/' + quote(filename, safe='/')
    url = f'https://api.github.com/repos/{owner}/{repository}/{path}'
    request = Request(url, headers={'Accept':'application/vnd.github.raw+json', 'User-Agent':'WorkNode-MCP-Setup'})
    with urlopen(request, timeout=10) as response:
        raw = response.read(MAX_FILE_BYTES+1)
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError('项目配置文件过大，请从文档中复制需要的 MCP 配置')
    text = raw.decode('utf-8-sig')
    try:
        value = json.loads(text)
    except ValueError:
        return text
    if isinstance(value, dict) and value.get('encoding') == 'base64' and isinstance(value.get('content'), str):
        return base64.b64decode(value['content']).decode('utf-8-sig')
    return text


def discover_recipes(files, repository_url):
    """A recipe must come from a documented MCP config/registration command."""
    candidates, seen = [], set()
    package = {}
    try:
        package = json.loads(files.get('package.json', '{}'))
    except ValueError:
        pass
    if not isinstance(package, dict):
        package = {}
    runtime = package_runtime(package)

    def add(text, source):
        try:
            entries = parse_setup_input(text)
        except (ValueError, TypeError, KeyError):
            return
        for entry in entries:
            target = entry.get('command') or entry.get('url') or ''
            args = entry.get('args', [])
            # Plugin-relative launchers need their host plugin, not an MCP entry.
            if any('${' in value for value in [target, *args]):
                continue
            if target in ('node', 'python', 'python3') and args and not args[0].startswith(('-', '/', 'http')) and not re.match(r'^[A-Za-z]:', args[0]):
                continue
            key = json.dumps({key:value for key,value in entry.items()
                              if key not in ('args','env','headers') or value}, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            candidates.append(dict(entry=entry, source=source, runtime=runtime))

    readme = files.get('README.md', '')
    for line in readme.splitlines():
        command = re.match(r'^\s*(?:\$\s*)?((?:claude|codex)\s+mcp\s+add\s+.+?)\s*$', line)
        if command:
            add(command[1], 'README 中的 MCP 添加命令')
    for block in re.findall(r'```(?:json|jsonc)?[^\n]*\n([\s\S]*?)\n\s*```', readme):
        try:
            value = json.loads(block)
        except ValueError:
            continue
        if isinstance(value, dict) and any(key in value for key in ('mcpServers', 'servers')):
            add(json.dumps({key:value[key] for key in ('mcpServers','servers') if key in value}), 'README 中的 MCP JSON')
    if files.get('.mcp.json'):
        add(files['.mcp.json'], '项目 .mcp.json')
    # Only attach documented installation steps to an already documented MCP entry.
    # A repository/package name alone never proves it is a published MCP server.
    for line in readme.splitlines():
        try:
            plan = global_install(re.sub(r'^\s*\$\s*', '', line.strip()))
        except ValueError:
            continue
        if plan and plan['name'] == package.get('name'):
            for candidate in candidates:
                if candidate['entry'].get('command') in package_commands(package):
                    candidate.setdefault('install_command', plan['command'])
    if not candidates:
        raise ValueError('未找到可直接使用的 MCP 连接配置。请复制项目文档里的启动命令或 MCP JSON；仅有源码的项目需要先按文档构建。')
    # Prefer a documented package runner over a global executable not yet installed.
    candidates.sort(key=lambda candidate: candidate['entry'].get('command') not in ('npx','uvx'))
    return dict(url=repository_url.removesuffix('.git'), candidates=candidates,
                note='这里只添加 MCP 连接；项目中的 hooks、规则和插件功能需按文档另行配置。')


def resolve_github(text, reader=None):
    owner, repository = github_repository(text)
    reader = reader or _read_file
    files, errors = {}, []
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name:pool.submit(reader,owner,repository,name) for name in ('README.md','.mcp.json','package.json')}
        for name, job in jobs.items():
            try:
                files[name] = job.result()
            except (HTTPError, URLError, OSError, ValueError) as exc:
                errors.append(str(exc))
    if not files:
        raise ValueError('无法读取 GitHub 项目。请检查网络或仓库地址，也可直接粘贴 MCP JSON/启动命令。' + ('\n'+errors[0] if errors else ''))
    return discover_recipes(files, f'https://github.com/{owner}/{repository}')
