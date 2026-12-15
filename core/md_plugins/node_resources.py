"""Lossless resource metadata at the beginning of a node's Markdown body."""
import json
import re

from core.execution.resources import normalize_requests

PREFIX = '<!-- worknode:resources '


def split_resources(body):
    if not body.lstrip().startswith('<!-- worknode:resources'):
        return body, []
    match = re.match(r'^\s*<!-- worknode:resources ([^\r\n]+?) -->[ \t]*(?:\r?\n|$)', body)
    if not match:
        raise ValueError('节点资源配置损坏，请在节点“资源”区域重新配置')
    try:
        resources = normalize_requests(json.loads(match[1]))
    except (ValueError, TypeError) as exc:
        raise ValueError('节点资源配置错误：' + str(exc)) from exc
    remaining = body[match.end():]
    if remaining.lstrip().startswith('<!-- worknode:resources'):
        raise ValueError('同一节点只能有一组资源配置')
    return remaining, resources
