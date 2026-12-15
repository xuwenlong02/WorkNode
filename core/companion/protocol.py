"""Version 1 request schemas with a bounded set of AI run choices."""
import json
from uuid import UUID
from .ai_settings import checked_options

MAX_BODY = 24_576
MAX_PROMPT = 4_000


def parse_object(body: bytes, limit=MAX_BODY) -> dict:
    if not isinstance(body, bytes) or len(body) > limit:
        raise ValueError('请求内容过长')
    try:
        value = json.loads(body)
    except (ValueError, RecursionError):
        raise ValueError('请求内容不正确') from None
    if not isinstance(value, dict):
        raise ValueError('请求内容不正确')
    return value


def parse_submission(value: dict) -> tuple:
    if set(value) - {'task_ids', 'run_options', 'kind'} != {'id', 'project_id', 'prompt'}:
        raise ValueError('任务字段不正确')
    key, project, prompt = (value[name] for name in ('id', 'project_id', 'prompt'))
    if not all(isinstance(item, str) for item in (key, project, prompt)):
        raise ValueError('任务字段必须是文本')
    if len(key) != 36 or str(UUID(key)) != key or not 0 < len(project) <= 64:
        raise ValueError('任务或项目编号无效')
    prompt = prompt.strip()
    if not prompt or len(prompt) > MAX_PROMPT or '\x00' in prompt:
        raise ValueError('任务内容须为 1–4000 字')
    prompt.encode('utf-8', errors='strict')
    tasks = value.get('task_ids', [])
    if (not isinstance(tasks, list) or len(tasks) > 1
            or any(not isinstance(task, str) or len(task) != 32
                   or any(c not in '0123456789abcdef' for c in task) for task in tasks)
            or len(set(tasks)) != len(tasks)):
        raise ValueError('只能选择一个任务，任务编号须有效')
    options = checked_options(value.get('run_options', {}))
    kind = value.get('kind', 'task')
    if kind not in ('task', 'ai_config') or (kind == 'ai_config' and (not options or tasks)):
        raise ValueError('AI 配置请求不正确')
    return key, project, prompt, tuple(sorted(tasks)), options, kind


def parse_credentials(value: dict, *, with_note=False) -> tuple[str, str, str]:
    """Username, password and the optional note shown to whoever approves the application."""
    names = set(value) - {'note'} if with_note else set(value)
    if names != {'username', 'password'} or not all(isinstance(value[name], str) for name in value):
        raise ValueError('账号信息不正确')
    return value['username'], value['password'], value.get('note', '')
