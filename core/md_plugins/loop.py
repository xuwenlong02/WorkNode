"""Loop fence syntax and immutable execution plans (no UI or AI calls)."""
from dataclasses import dataclass, replace
from hashlib import sha256
from html import escape
import json
import re

MIN_CONCURRENCY = 1
MAX_CONCURRENCY = 10


def item_directory(root, value, *, work_dir=None):
    """Resolve an item's execution directory consistently for runs and copied checkpoints."""
    from pathlib import Path
    root = Path(root).resolve()
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    cwd = candidate.resolve() if '://' not in value and candidate.is_dir() else Path(work_dir or root)
    return cwd, candidate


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
    instance_id: str = ''

    @property
    def definition(self):
        """Persist call identities while retaining the existing inline schema."""
        result = dict(self.__dict__)
        if not self.instance_id:
            result.pop('instance_id')
        return result

    @property
    def key(self):
        return sha256(json.dumps(self.definition, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]

    @property
    def ordered_items(self):
        return tuple(reversed(self.items)) if self.container == 'stack' else self.items


def loop_section_spans(content):
    """Locate loop sections once, respecting nested/literal fenced content.

    Offsets include each section's original whitespace so editors can splice one
    section without rebuilding the other sections or their nested plugins.
    """
    from .fences import FenceState
    sections, current, offset, fence = {}, None, 0, FenceState()
    for line in content.splitlines(keepends=True):
        boundary = fence.update(line)
        if not boundary and not fence.in_fence and line.strip() in ('## 容器', '## 提示词', '## 执行'):
            if current is not None:
                sections[current][1] = offset
            current = line.strip()[3:]
            if current in sections:
                raise ValueError(f'重复章节：{current}')
            sections[current] = [offset + len(line), len(content)]
        elif current is None and line.strip():
            raise ValueError('正文请使用 ## 容器、## 提示词、## 执行 三个章节')
        offset += len(line)
    if fence.in_fence:
        raise ValueError('执行内容内有未闭合的代码围栏')
    if set(sections) != {'容器', '提示词', '执行'}:
        raise ValueError('需要 ## 容器、## 提示词、## 执行 三个章节')
    return {name: tuple(span) for name, span in sections.items()}


def loop_items(lines):
    """Normalize plain text and Markdown list entries from both loop editors."""
    return tuple(line.strip().removeprefix('- ').strip() for line in lines if line.strip())


def loop_concurrency(value):
    raw = str(value)
    if not re.fullmatch(r'[1-9][0-9]*', raw):
        raise ValueError('concurrency 必须为正整数，默认 1')
    return min(int(raw), MAX_CONCURRENCY)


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
    concurrency = loop_concurrency(args.get('concurrency', 1))
    sections = {name: content[a:b].splitlines() for name, (a, b) in loop_section_spans(content).items()}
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
    return LoopSpec(name, container, concurrency, tuple(items), prompt, executor, target, execution)


def substitute(text, item, index, total):
    values = {'item': item, 'index': str(index), 'total': str(total)}
    return re.sub(r'\{\{\s*(item|index|total)\s*\}\}', lambda m: values[m[1]], text)


def loop_sites(document, definition_document=None):
    """Locate stored execution sites once, sharing discovery and header updates."""
    from .params import parse_info_rest
    from .fences import iter_plugin_fences
    lookup = document if definition_document is None else definition_document
    def visit(text, offset=0, depth=0):
        if depth > 12:
            return
        for match in iter_plugin_fences(text):
            if match['info'] in ('loop', 'loopref'):
                try:
                    args, _ = parse_info_rest(match['args'])
                    if match['info'] == 'loopref':
                        from .loop_reference import resolve_reference
                        spec = resolve_reference(match['body'], args, lookup)
                    else:
                        spec = parse_loop(match['body'], args)
                except ValueError:
                    continue  # Other invalid fences already display their own error block.
                yield offset, match, spec
            else:
                from .plugin import get
                plugin = get(match['info'])
                if plugin and plugin.container:
                    yield from visit(match['body'], offset + match.start('body'), depth + 1)
    return list(visit(document))


def find_loops(document, definition_document=None):
    return [spec for _, _, spec in loop_sites(document, definition_document)]


def loop_for_key(document, key, definition_document=None):
    specs = find_loops(document, definition_document)
    matches = [spec for spec in specs if spec.key == key]
    if len(matches) != 1:
        raise ValueError('循环块已变更或存在完全相同的重复块，请刷新预览并为各循环设置不同名称或引用 id')
    spec = matches[0]
    if spec.instance_id and sum(other.instance_id == spec.instance_id for other in specs) != 1:
        raise ValueError('同一循环有重复引用，请为每个 loopref 设置不同的 id')
    return spec


def change_concurrency(document, key, value, definition_document=None):
    """Replace only a matched loop header, respecting code/container boundaries."""
    from .params import parse_info_rest, format_params
    if type(value) is not int or not MIN_CONCURRENCY <= value <= MAX_CONCURRENCY:
        raise ValueError(f'并发数必须是 {MIN_CONCURRENCY}–{MAX_CONCURRENCY} 的整数')
    hits = []
    for offset, match, spec in loop_sites(document, definition_document):
        if spec.key == key:
            args, _ = parse_info_rest(match['args'])
            args['concurrency'] = value
            hits.append((offset + match.start('info'), offset + match.end('args'),
                         match['info'] + ' { ' + format_params(args) + ' }', replace(spec, concurrency=value)))
    if len(hits) != 1:
        raise ValueError('无法唯一定位循环，请刷新预览')
    start, end, header, spec = hits[0]
    updated = document[:start] + header + document[end:]
    if sum(s.key == spec.key for s in find_loops(updated, definition_document)) != 1:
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


def node_index(plan, ref):
    """计划里某个节点的位置。``ref`` 是序号，或 ``~名称``。

    循环块里每一项的图 / 任务清单上改状态时带的是节点名（不带 ``execution.join`` 给每个
    节点加的块序号前缀「1. 」），按名字找到它在计划里的位置；找不到或不唯一就不改。
    """
    if not isinstance(ref, str) or not ref.startswith('~'):
        return int(ref)
    from urllib.parse import unquote
    name = unquote(ref[1:])   # 页面用 encodeURIComponent 传名称（节点名里可能有冒号、空格）
    matches = [n for n, (node, _) in enumerate(plan['steps']) if node == name or node.endswith('. ' + name)]
    if len(matches) != 1:
        raise ValueError(f'节点「{name}」在执行计划里' + ('找不到' if not matches else '不唯一') + '，请刷新预览后再改')
    return matches[0]


def render_loop(content, ctx, *, spec=None, reference=False):
    spec = spec or parse_loop(content, ctx.args)
    from .loop_preview import render_progress
    plan = execution_plan(spec, ctx.document)
    progress = render_progress(spec, plan, ctx.project_path, ctx)
    labels = {'queue': '队列 · 先进先出', 'stack': '栈 · 后进先出', 'list': '列表 · 按序遍历'}
    notice = ('<p>流程引用已按执行区解析，可删除循环参数中的 executor 和 target。</p>'
              if spec.executor == 'task' and ('executor' in ctx.args or 'target' in ctx.args) else '')
    if reference:
        notice = '<p>按处理列表逐项执行引用的工作流。可在插件设置中调整列表和并发数。</p>'
    buttons = ''.join(f'<button type="button" class="flow-run-btn" data-loop-key="{spec.key}" data-loop-action="{action}" '
                      f'title="{tip}" aria-label="{tip}"{attrs} onclick="event.stopPropagation(); onLoopActionClick(this)">{icon}</button>'
                      for action, icon, tip, attrs in [('resume', '▶', '继续上次运行', ''),
                                                       ('run', '↻', '从头执行全部', ''),
                                                       ('stop', '⏹', '停止此循环', ' hidden'),
                                                       ('status', '📊', '进度 / 历史结果', '')])
    call_id = str(ctx.args.get('id') or '') if reference else ''
    label = ' · ' + escape(call_id) if call_id else ''
    return (f'<div class="flow-block loop-block" data-loop-preview="{spec.key}"><strong>↻ {escape(spec.name)}</strong>{label}'
            f'<p>{labels[spec.container]} · {len(spec.items)} 项 · <label class="loop-concurrency">并发 '
            f'<input type="range" min="{MIN_CONCURRENCY}" max="{MAX_CONCURRENCY}" step="1" value="{spec.concurrency}" '
            f'data-loop-concurrency data-loop-key="{spec.key}" aria-label="循环并发数" title="拖动调整并发数（1–10），松开后保存" '
            f'oninput="this.nextElementSibling.value=this.value" '
            f'onchange="this.dataset.loopAction=\'concurrency:\'+this.value;onLoopActionClick(this)">'
            f'<output data-loop-concurrency-value>{spec.concurrency}</output></label></p>'
            f'{buttons}<p data-loop-feedback role="status"></p>{notice}{progress}'
            f'<details><summary>提示词与执行内容</summary><pre>{escape(spec.prompt)}\n\n{escape(spec.execution)}</pre></details></div>')
