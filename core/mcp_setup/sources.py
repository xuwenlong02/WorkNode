"""Turn setup snippets into reviewable MCP configuration, without executing them."""
from copy import deepcopy
import json
import re
import shlex
from urllib.parse import urlsplit

from core.ai_module.external_mcp import normalize_servers

BUILTIN_NAMES = {'hypium', 'harmony_docs', 'user', 'worknode', 'actions', 'ai_actions',
                 'code_analysis', 'codegraph-mcp', 'context_history', 'agentmemory'}


def split_command(text):
    # Preserve unquoted Windows paths while retaining normal escaped-quote support.
    text = re.sub(r'''(?<![\w"'])((?:[A-Za-z]:\\|\\\\)[^\s"']+)''', lambda match: "'"+match[1]+"'", text.strip())
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split, lexer.commenters = True, ''
    try:
        words = list(lexer)
    except ValueError:
        raise ValueError('命令中的引号未闭合；复杂参数也可以使用 JSON 配置导入') from None
    if not words or any(word in ('&&', '||', ';', '|', '>', '>>') for word in words):
        raise ValueError('请粘贴一条 MCP 启动命令，或项目提供的 MCP JSON 配置')
    return words


def suggested_name(command, args=()):
    command = command if isinstance(command, str) else 'my-mcp'
    args = [arg for arg in args if isinstance(arg, str)] if isinstance(args, (list,tuple)) else []
    executable = re.split(r'[/\\]', command)[-1].removesuffix('.exe')
    if executable in ('npx', 'uvx'):
        package = next((arg for arg in args if not arg.startswith('-')), executable)
        name = package.rsplit('/', 1)[-1].split('@', 1)[0]
    elif executable in ('python', 'python3') and '-m' in args and args.index('-m')+1 < len(args):
        name = args[args.index('-m')+1]
    elif executable in ('node', 'python', 'python3') and args:
        name = re.split(r'[/\\]', args[0])[-1].rsplit('.', 1)[0]
    else:
        name = executable
    return re.sub(r'[^A-Za-z0-9_-]+', '-', name).strip('-') or 'my-mcp'


def validated_entries(entries):
    result = [dict(config, name=name) for name, config in normalize_servers(entries).items()]
    conflict = {entry['name'] for entry in result} & BUILTIN_NAMES
    if conflict:
        raise ValueError('名称与内建 MCP 冲突：' + '、'.join(sorted(conflict)))
    if not result:
        raise ValueError('没有识别到 MCP 配置')
    return result


def merge_entries(current, additions):
    """Validate the whole addition before changing the configuration draft."""
    additions = validated_entries(additions)
    duplicate = {entry.get('name') for entry in current} & {entry['name'] for entry in additions}
    if duplicate:
        raise ValueError('已有同名 MCP，请修改名称：' + '、'.join(sorted(duplicate)))
    return deepcopy(current) + additions


def github_repository(text):
    parsed = urlsplit(text.strip())
    if parsed.scheme != 'https' or parsed.hostname != 'github.com' or parsed.username or parsed.port:
        raise ValueError('请输入 GitHub 项目地址，例如 https://github.com/owner/repository')
    parts = parsed.path.strip('/').split('/')
    if len(parts) != 2:
        raise ValueError('请使用 GitHub 项目首页地址，不是文件或目录地址')
    owner, repository = parts[0], parts[1].removesuffix('.git')
    if not all(re.fullmatch(r'[A-Za-z0-9_.-]+', value) and value not in ('.', '..') for value in (owner, repository)):
        raise ValueError('GitHub 项目地址格式不正确')
    return owner, repository


def _cli_add(words):
    name, target, kind, env, headers = '', [], 'stdio', {}, {}
    index = 3
    while index < len(words):
        word = words[index]
        if word == '--':
            target.extend(words[index+1:])
            break
        if word in ('--transport', '-t', '--scope', '-s', '--env', '-e', '--header', '-H', '--url'):
            if index+1 >= len(words):
                raise ValueError('安装命令中的选项缺少值：' + word)
            value = words[index+1]
            if word in ('--transport', '-t'):
                kind = value
            elif word in ('--env', '-e'):
                key, separator, content = value.partition('=')
                if not key or not separator:
                    raise ValueError('环境变量应为 KEY=value')
                env[key] = content
            elif word in ('--header', '-H'):
                key, separator, content = value.partition(':')
                if not key or not separator:
                    raise ValueError('请求头应为 Header: value')
                headers[key.strip()] = content.strip()
            elif word == '--url':
                kind, target = 'http', [value]
            index += 2
            continue
        if word.startswith('-'):
            raise ValueError('暂不能识别此选项，请使用项目提供的 JSON 配置：' + word)
        if not name:
            name = word
        else:
            target.append(word)
        index += 1
    if not name or not target:
        raise ValueError('命令缺少 MCP 名称或启动命令/服务器地址')
    if target[0].startswith(('https://', 'http://')) and kind == 'stdio':
        kind = 'http'
    entry = dict(name=name, type=kind)
    if kind == 'stdio':
        entry.update(command=target[0], args=target[1:])
        if env:
            entry['env'] = env
    else:
        if len(target) != 1 or env:
            raise ValueError('远程 MCP 需要一个服务器地址；认证信息请填写请求头')
        entry['url'] = target[0]
        if headers:
            entry['headers'] = headers
    if headers and kind == 'stdio':
        raise ValueError('本地命令不支持 HTTP 请求头')
    return entry


def setup_text(text):
    """Unwrap a pasted code block for both connection and installation readers."""
    text = text.strip()
    fence = re.fullmatch(r'```(?:json|jsonc|bash|sh|powershell)?\s*\n([\s\S]*?)\n```', text)
    return fence[1].strip() if fence else text


def parse_setup_input(text):
    text = setup_text(text)
    if not text:
        raise ValueError('请粘贴 MCP 地址、启动命令或 JSON 配置')
    if text.startswith(('{', '[')):
        try:
            value = json.loads(text)
        except ValueError as exc:
            raise ValueError('JSON 格式错误：' + str(exc)) from None
        if isinstance(value, dict) and ('command' in value or 'url' in value):
            value = [dict(value, name=value.get('name') or (suggested_name(value['command'], value.get('args', []))
                         if 'command' in value else suggested_name(urlsplit(value['url'] if isinstance(value['url'],str) else '').hostname or 'remote')))]
        return validated_entries(value)
    if text.startswith(('https://', 'http://')):
        parsed = urlsplit(text)
        if parsed.hostname == 'github.com':
            raise ValueError('这是 GitHub 项目地址，请读取项目安装信息')
        if not parsed.hostname or any(char.isspace() for char in text):
            raise ValueError('服务器地址格式不正确')
        return validated_entries([dict(name=suggested_name(parsed.hostname), type='http', url=text)])
    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*://', text):
        raise ValueError('远程 MCP 地址需要使用 http:// 或 https://')
    words = split_command(text)
    if len(words) >= 3 and words[0] in ('claude', 'codex') and words[1:3] == ['mcp', 'add']:
        return validated_entries([_cli_add(words)])
    if re.split(r'[/\\]', words[0])[-1].lower().removesuffix('.exe').removesuffix('.cmd') in ('npm', 'pip', 'pip3', 'git', 'curl', 'wget'):
        raise ValueError('安装命令不能作为 MCP 启动命令。npm 全局安装请在添加向导中识别，再配置安装后提供的启动程序；也可粘贴 MCP JSON 配置。')
    return validated_entries([dict(name=suggested_name(words[0], words[1:]), type='stdio', command=words[0], args=words[1:])])
