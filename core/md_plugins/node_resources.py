"""Lossless resource metadata at the beginning of a node's Markdown body."""
import json
import re

from core.execution.resources import normalize_requests

PREFIX = '<!-- worknode:resources '


def split_metadata(body, key, label):
    prefix = '<!-- worknode:' + key
    if not body.lstrip().startswith(prefix):
        return body, None
    match = re.match(r'^\s*' + prefix + r' ([^\r\n]+?) -->[ \t]*(?:\r?\n|$)', body)
    if not match:
        raise ValueError(f'节点{label}配置损坏，请在节点“{label}”区域重新配置')
    try:
        data = json.loads(match[1])
        if data is None:
            raise ValueError('内容为空')
    except (ValueError, RecursionError) as exc:
        raise ValueError(f'节点{label}配置错误：{exc}') from exc
    remaining = body[match.end():]
    if remaining.lstrip().startswith(prefix):
        raise ValueError(f'同一节点只能有一组{label}配置')
    return remaining, data


def split_resources(body):
    text, data = split_metadata(body, 'resources', '资源')
    try:
        return text, normalize_requests(data) if data is not None else []
    except (ValueError, TypeError) as exc:
        raise ValueError('节点资源配置错误：' + str(exc)) from exc
