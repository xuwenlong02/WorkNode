"""Loop fence syntax and immutable execution plans (no UI or AI calls)."""
from dataclasses import dataclass, replace
from hashlib import sha256
from html import escape
import json
import re


@dataclass(frozen=True)
class LoopSpec:
    name: str
    container: str
    concurrency: int
    items: tuple[str, ...]
    prompt: str
    executor: str
    target: str
    execution: str

    @property
    def key(self):
        return sha256(json.dumps(self.__dict__, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]

    @property
    def ordered_items(self):
        return tuple(reversed(self.items)) if self.container == 'stack' else self.items


def parse_loop(content, args):
    unknown = set(args) - {'name', 'container', 'concurrency', 'executor', 'target'}
    if unknown:
        raise ValueError('未知循环参数：' + ', '.join(sorted(unknown)))
    name = str(args.get('name') or '').strip()
    container = args.get('container', 'queue')
    executor = args.get('executor', 'task')
    target = str(args.get('target') or '').strip()
    # The execution body owns composition; do not let obsolete outer routing
    # silently override an explicit flowref in it.
    if re.search(r'^\s*`{3,}flowref\b', content, re.M):
        executor, target = 'task', ''
    if not name:
        raise ValueError('loop 必须填写 name')
    if container not in ('queue', 'stack', 'list'):
        raise ValueError('container 必须是 queue、stack 或 list')
    if executor not in ('task', 'skill', 'flowchart'):
        raise ValueError('executor 必须是 task、skill 或 flowchart')
    raw = str(args.get('concurrency', '1'))
    if not re.fullmatch(r'[1-9][0-9]*', raw):
        raise ValueError('concurrency 必须为正整数，默认 1')
    sections, current, fence = {}, None, ''
    for line in content.splitlines():
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if fence:
            if line.strip() == fence:
                fence = ''
        elif marker:
            fence = marker[1]
        elif line.strip() in ('## 容器', '## 提示词', '## 执行'):
            current = line.strip()[3:]
            if current in sections:
                raise ValueError(f'重复章节：{current}')
            sections[current] = []
            continue
        if current is None:
            if line.strip():
                raise ValueError('正文请使用 ## 容器、## 提示词、## 执行 三个章节')
        else:
            sections[current].append(line)
    if fence:
        raise ValueError('执行内容内有未闭合的代码围栏')
    if set(sections) != {'容器', '提示词', '执行'}:
        raise ValueError('需要 ## 容器、## 提示词、## 执行 三个章节')
    items = []
    for line in sections['容器']:
        if not line.strip():
            continue
        if not line.strip().startswith('- '):
            raise ValueError('容器每行一个元素，使用 - 仓库路径或名称')
        value = line.strip()[2:].strip()
        if not value:
            raise ValueError('容器元素不能为空')
        items.append(value)
    if not items:
        raise ValueError('容器至少需要一个元素')
    prompt = '\n'.join(sections['提示词']).strip()
    execution = '\n'.join(sections['执行']).strip()
    if not prompt:
        raise ValueError('提示词不能为空，请填写每个元素的目标或约束')
    if executor == 'task' and not execution:
        raise ValueError('自然语言任务的执行内容不能为空')
    if executor == 'skill' and not target:
        raise ValueError('技能执行器必须指定 target 技能名')
    if executor == 'flowchart' and not target and not execution:
        raise ValueError('流程执行器需要 target 流程名，或在执行章节内嵌 flowchart')
    return LoopSpec(name, container, min(int(raw), len(items)), tuple(items), prompt, executor, target, execution)


def substitute(text, item, index, total):
    values = {'item': item, 'index': str(index), 'total': str(total)}
    return re.sub(r'\{\{\s*(item|index|total)\s*\}\}', lambda m: values[m[1]], text)


def find_loops(document):
    """Scan known rendered containers recursively, never execute loops inside code samples."""
    from .params import parse_info_rest
    def visit(text, depth=0):
        if depth > 12:
            return
        # General fences shield code samples that contain plugin-looking text.
        pattern = re.compile(r'^[ \t]*(?P<mark>`{3,}|~{3,})(?P<info>[^\r\n]*)\r?\n(?P<body>[\s\S]*?)^[ \t]*(?P=mark)[ \t]*$', re.M)
        for match in pattern.finditer(text.replace('\r\n', '\n')):
            info = match['info'].strip()
            head = re.match(r'([A-Za-z0-9_-]+)(.*)', info)
            if not head or not match['mark'].startswith('`'):
                continue
            if head[1] == 'loop':
                try:
                    args, _ = parse_info_rest(head[2])
                    spec = parse_loop(match['body'], args)
                except ValueError:
                    continue  # Other invalid fences already display their own error block.
                yield spec
            else:
                from .plugin import get
                plugin = get(head[1])
                if plugin and plugin.container:
                    yield from visit(match['body'], depth + 1)
    return list(visit(document))


def change_concurrency(document, key, value):
    """Replace only a matched loop header, respecting code/container boundaries."""
    from .params import parse_info_rest, format_params
    from .plugin import get
    if type(value) is not int or value < 1:
        raise ValueError('并发数必须是大于零的整数')
    hits = []
    pattern = re.compile(r'^[ \t]*(?P<mark>`{3,}|~{3,})(?P<info>[^\r\n]*)\r?\n(?P<body>[\s\S]*?)^[ \t]*(?P=mark)[ \t]*\r?$', re.M)
    def visit(text, offset=0, depth=0):
        if depth > 12:
            return
        for match in pattern.finditer(text):
            head = re.match(r'([A-Za-z0-9_-]+)(.*)', match['info'].strip())
            if not head or not match['mark'].startswith('`'):
                continue
            if head[1] == 'loop':
                args, _ = parse_info_rest(head[2])
                spec = parse_loop(match['body'], args)
                if spec.key == key:
                    if value > len(spec.items):
                        raise ValueError(f'并发数不能超过任务数 {len(spec.items)}')
                    args['concurrency'] = value
                    hits.append((offset + match.start('info'), offset + match.end('info'),
                                 'loop { ' + format_params(args) + ' }', replace(spec, concurrency=value)))
            elif get(head[1]) and get(head[1]).container:
                visit(match['body'], offset + match.start('body'), depth + 1)
    visit(document)
    if len(hits) != 1:
        raise ValueError('无法唯一定位循环，请刷新预览')
    start, end, header, spec = hits[0]
    updated = document[:start] + header + document[end:]
    if sum(s.key == spec.key for s in find_loops(updated)) != 1:
        raise ValueError('修改后与其他循环重复，请先为循环设置不同名称')
    return updated, spec


def execution_plan(spec, document):
    from .execution import compile_document, compile_plugin
    from .plugin import PluginContext
    ctx = PluginContext(document=document)
    if spec.executor == 'flowchart':
        if spec.execution.strip().startswith('```'):
            return compile_document(spec.execution, ctx)
        return compile_plugin('flowref', spec.execution, {'name': spec.target}, ctx)
    if spec.executor == 'skill':
        return compile_document(spec.execution or ('按技能「' + spec.target + '」执行'), ctx)
    return execution_body_plan(spec, document)


def execution_body_plan(spec, document):
    from .execution import compile_document
    from .plugin import PluginContext
    plan = compile_document(spec.execution, PluginContext(document=document))
    return plan


def execution_steps(spec, document):
    return execution_plan(spec, document)['steps']


def render_loop(content, ctx):
    spec = parse_loop(content, ctx.args)
    from .loop_preview import render_progress
    plan = execution_plan(spec, ctx.document)
    progress = render_progress(spec, plan, ctx.project_path, ctx)
    labels = {'queue': '队列 · 先进先出', 'stack': '栈 · 后进先出', 'list': '列表 · 按序遍历'}
    notice = ('<p>流程引用已按执行区解析，可删除循环参数中的 executor 和 target。</p>'
              if spec.executor == 'task' and ('executor' in ctx.args or 'target' in ctx.args) else '')
    buttons = ''.join(f'<button class="flow-run-btn" data-loop-key="{spec.key}" data-loop-action="{action}" '
                      f'onclick="event.stopPropagation(); onLoopActionClick(this)">{label}</button>'
                      for action, label in [('resume', '▶ 继续上次运行'), ('run', '↻ 重新执行全部'), ('status', '进度 / 历史结果')])
    return (f'<div class="flow-block loop-block" data-loop-preview="{spec.key}"><strong>↻ {escape(spec.name)}</strong>'
            f'<p>{labels[spec.container]} · {len(spec.items)} 项 · <label>并发 '
            f'<input type="number" min="1" max="{len(spec.items)}" value="{spec.concurrency}" '
            f'data-loop-concurrency data-loop-key="{spec.key}" aria-label="循环并发数" style="width:64px" '
            f'onchange="if(this.checkValidity()){{this.dataset.loopAction=\'concurrency:\'+this.value;onLoopActionClick(this);}}else{{this.reportValidity();}}"></label></p>'
            f'{buttons}<p data-loop-feedback role="status"></p>{notice}{progress}'
            f'<details><summary>提示词与执行内容</summary><pre>{escape(spec.prompt)}\n\n{escape(spec.execution)}</pre></details></div>')
