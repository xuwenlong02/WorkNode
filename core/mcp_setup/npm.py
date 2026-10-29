"""Read npm global-install recipes and published executables; never run npm."""
import json
import re
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .sources import setup_text, split_command, suggested_name, validated_entries

_PACKAGE = re.compile(r'(?P<name>(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*)(?:@(?P<version>[A-Za-z0-9][A-Za-z0-9._+-]*))?')


def global_install(text):
    """Return a single public npm package plan, or None for other source types."""
    text = setup_text(text)
    if not re.match(r'^(?:"[^"\n]*[/\\])?npm(?:\.cmd|\.exe)?(?:"|\s|$)', text, re.I):
        return None
    words = split_command(text)
    if len(words) < 3 or words[1] not in ('install', 'i', 'add'):
        raise ValueError('请使用 npm install -g 包名，或粘贴 MCP 的启动命令。')
    options = words[2:]
    if not any(word in ('-g', '--global', '--location=global') for word in options):
        raise ValueError('这里支持 npm 全局安装，请使用 npm install -g 包名；本地源码项目请按文档构建后填写启动程序。')
    packages = [word for word in options if word not in ('-g', '--global', '--location=global', '--')]
    match = _PACKAGE.fullmatch(packages[0]) if len(packages) == 1 else None
    if not match:
        raise ValueError('请每次粘贴一个公开 npm 包的全局安装命令，可附具体版本或标签，如 npm install -g @scope/server@1.2.3。私有源或其他安装选项请先按文档安装，再手动填写启动程序。')
    return dict(name=match['name'], version=match['version'] or 'latest', spec=packages[0],
                command='npm install -g ' + packages[0])


def package_commands(package):
    """npm's bin keys are executable names; the package name can be different."""
    if not isinstance(package, dict):
        return []
    bins = package.get('bin')
    if isinstance(bins, str) and bins:
        bins = {str(package.get('name', '')).rsplit('/', 1)[-1]: bins}
    if not isinstance(bins, dict):
        return []
    return [name for name, path in bins.items() if isinstance(name, str)
            and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', name)
            and isinstance(path, str) and path]


def package_runtime(package):
    engines = package.get('engines') if isinstance(package.get('engines'), dict) else {}
    return 'Node.js ' + str(engines['node']) if engines.get('node') else ''


def _read_package(name, version):
    url = f'https://registry.npmjs.org/{quote(name, safe="@")}/{quote(version, safe="")}'
    request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'WorkNode-MCP-Setup'})
    with urlopen(request, timeout=10) as response:
        raw = response.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError('npm 包信息过大')
    return json.loads(raw.decode('utf-8-sig'))


def resolve_npm_install(text, reader=None):
    plan = global_install(text)
    if plan is None:
        raise ValueError('请粘贴 npm install -g 包名')
    try:
        package = (reader or _read_package)(plan['name'], plan['version'])
    except (URLError, OSError, ValueError) as exc:
        raise ValueError('无法读取 npm 包信息。可先在终端安装，再通过「手动填写」配置文档中的启动程序。\n' + str(exc)) from None
    if not isinstance(package, dict) or package.get('name') != plan['name']:
        raise ValueError('npm 返回的包信息不匹配，请按项目文档手动配置。')
    commands = package_commands(package)
    if not commands:
        raise ValueError('该包没有声明可执行程序（bin），无法生成启动配置。请查看项目文档中的 MCP 启动方式。')
    name = suggested_name(plan['name'])
    candidates = [dict(entry=validated_entries([dict(name=name, type='stdio', command=command, args=[])])[0],
                       source='npm 包声明的启动程序', runtime=package_runtime(package), install_command=plan['command'])
                  for command in commands]
    return dict(candidates=candidates, url=f'https://www.npmjs.com/package/{plan["name"]}',
                note='已读取 npm 包信息。先复制安装命令到终端执行，再确认启动程序及参数；若有多个程序，请按项目文档选择 MCP 入口。')
