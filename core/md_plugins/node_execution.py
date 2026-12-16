"""An explicit executor belongs to the node, never to incidental Markdown examples."""
from dataclasses import dataclass, field
import re

from .node_parameters import split_parameters
from .node_resources import split_resources


@dataclass(frozen=True)
class NodeExecution:
    body: str
    resources: list
    kind: str = 'ai'
    terminal: str = ''
    parameters: dict = field(default_factory=dict)


def node_execution(body):
    text, resources = split_resources(body)
    text, params = split_parameters(text)
    if not text.lstrip().startswith('<!-- worknode:node'):
        return NodeExecution(text, resources, parameters=params)
    header, _, content = text.lstrip().partition('\n')
    if header == '<!-- worknode:node user -->':
        return NodeExecution(content, resources, 'user', parameters=params)
    match = re.fullmatch(r'<!-- worknode:node script (powershell|gitbash|wsl) -->', header)
    if not match:
        raise ValueError('节点类型或脚本终端无效，请检查节点配置')
    # A plain text fence shields shell syntax such as "A -> B" from the graph parser.
    script = re.fullmatch(r'(~{3,})text\n(.*)\n\1', content, re.S)
    if not script:
        raise ValueError('脚本节点需要完整的文本围栏')
    return NodeExecution(script[2], resources, 'script', match[1], params)
