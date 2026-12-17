"""Project flowcharts are policy; their stages seed ordinary schedule headings."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from core.ai_module.project_workflow import workflow_source
from core.documents.working_copy import atomic_write, read_revision
from core.md_plugins.fences import iter_fences
from core.md_plugins.flowchart_edit import canvas_document, read_chart, update_canvas_source
from core.md_plugins.flowchart_graph import validated_node_order
from core.project.schedule_edit import rename_section, schedule_sections
from core.project.schedule_parser import normalize_title


# The initial specifications describe how to work, without inventing project facts.
INITIAL_SPECS = {
    'requirements': '明确使用场景、目标用户、预期结果和范围，记录待确认事项。以用户提供的需求和依据文件为准。',
    'project_spec': '先核对需求和现有资料，再制定计划。保留用户已有内容，只修改任务相关部分。遇到冲突先确认，交付时说明变更、验证结果和未完成项。',
    'acceptance': '逐项对照需求，核对主要场景、边界情况和产出文件。保留可复查的证据，未验证的项目单独列出。',
    'requirements_design': '描述使用流程、输入、输出和异常处理，将每项需求对应到可验证的结果。',
    'development_design': '结合现有实现和约束，明确模块职责、数据与接口、兼容性、验证方法及风险。',
}
EMPTY_WORKFLOW = '```flowchart {name: "项目流程", direction: "LR"}\n```'
INITIAL_WORKFLOW = """```flowchart { name: "项目流程", direction: "LR" }
[] 需求分析: 对照需求规格和已有资料，明确使用场景、目标、范围和待确认事项。
[] 开发设计: 根据需求分析确定实现方案、接口与约束，完成相应开发并记录变更。
[] 测试验证: 按验收标准验证主要场景与边界情况，记录结果和问题，必要时返回开发设计。
[] 交付: 核对验证结果，整理交付物、使用说明与未完成事项。
需求分析 --> 开发设计 --> 测试验证 --> 交付
测试验证 -.-> 开发设计
```"""


# Only exact shipped templates migrate. A user-defined stage may legitimately
# have the same name as a specification or a previous default stage.
_LEGACY_DIGESTS = {
    '95c277977789740e20fca88d30b67d688f52e625468aa2e1b87c0407562da6df',  # six stages
    '303d38f32c21066ca563a48ae0faca80d7f6b4e1bb0f061c95e55c1066b24cad',  # five stages
}
_LEGACY_TITLES = ('需求内容', '项目AI规格', '验收标准', '需求设计', '开发设计')
_LEGACY_NOTE = '# 我的笔记\n\n写下想法，添加任务，或插入一条可以执行的 Lesson。'


def current_workflow(context):
    source = workflow_source(context)
    if sha256(source.replace('\r\n', '\n').encode()).hexdigest() in _LEGACY_DIGESTS:
        return INITIAL_WORKFLOW
    return source


def upgrade_project_workflow(project, context):
    """Replace only the stock YAML scalar, preserving comments and unrelated settings."""
    source = current_workflow(context)
    if source == workflow_source(context):
        return
    import json
    import yaml
    from core.ai_module.ai_config import project_config_path
    path = project_config_path(project)
    original, revision = read_revision(path)
    text = original.decode('utf-8')
    node = yaml.compose(text, Loader=yaml.SafeLoader)
    for key in ('project_context', 'workflow'):
        if not isinstance(node, yaml.MappingNode):
            return
        node = next((v for k, v in node.value if k.value == key), None)
    if not isinstance(node, yaml.ScalarNode) or node.value.strip() != workflow_source(context):
        return
    start, end = node.start_mark.index, node.end_mark.index
    # Literal block scalars also own their final line break.
    end = start + len(text[start:end].rstrip('\r\n'))
    if text[start] in '&*!':  # Never rewrite a shared anchor, alias, or tagged value.
        return
    updated = text[:start] + json.dumps(source, ensure_ascii=False) + text[end:]
    expected = yaml.safe_load(text)
    expected['project_context']['workflow'] = source
    if yaml.safe_load(updated) != expected:
        return
    atomic_write(path, updated.encode('utf-8'), revision)


def initialize_project_workflow(project):
    """Seed a new project or reuse the existing flow, including an explicit opt-out."""
    from core.ai_module.ai_config import default_config, load_config, project_config_path, save_config
    from core.specifications.project_defaults import merge_defaults
    if Path(project_config_path(project)).exists():
        return current_workflow(load_config(project).project_context)
    config, _, _ = merge_defaults(default_config(), INITIAL_SPECS)
    config.project_context['workflow'] = INITIAL_WORKFLOW
    save_config(project, config)
    return INITIAL_WORKFLOW


def working_directory(project, context=None):
    from core.ai_module.ai_config import load_config
    from core.ai_module.project_context import resolve_path
    if context is None:
        context = load_config(project).project_context
    roots = context.get('code_roots') or ['.']
    directory = resolve_path(project, roots[0])
    if not directory.is_dir():
        raise ValueError('工作目录不存在：' + str(directory))
    return str(directory)


@lru_cache(maxsize=16)
def executable_workflow(source):
    """Expose a project policy to flowref/loop without turning feedback into a cycle."""
    policy_chart(source)
    graph = canvas_document(source, feedback=True)
    graph['edges'] = [edge for edge in graph['edges'] if edge['data']['style'] != '-.->']
    return graph['name'], update_canvas_source(source, graph, feedback=True)


def update_project_source(raw, payload):
    """An empty project canvas means free notes in both editor sizes."""
    if not payload.get('nodes') and not payload.get('edges'):
        return ''
    return update_canvas_source(raw or EMPTY_WORKFLOW, payload, feedback=True)


def policy_chart(raw):
    chart = read_chart(raw, feedback=True)
    if len(chart.nodes) > 40:
        raise ValueError('项目流程最多包含 40 个阶段')
    names = [normalize_title(n.id) for n in chart.nodes]
    if len(set(names)) != len(names) or any(not n for n in names):
        raise ValueError('阶段名称不能在任务树中归一化成同一个标题')
    return chart


def workflow_stages(raw):
    """Map normalized task identities to stage names in dependency order."""
    if not raw or not raw.strip():
        return {}
    nodes = validated_node_order(policy_chart(raw), feedback=True)
    return {normalize_title(n.id): n.id for n in nodes}


def stage_heading(name):
    return f'# {name} [未开始]'


def _blank_schedule(titles, newline):
    return (newline * 2).join(map(stage_heading, titles)) + newline if titles else ''


def _previous_stages(previous, raw, legacy, existing):
    old = {}
    if previous and previous != raw:
        try:
            old = workflow_stages(previous)
        except ValueError:
            # A repaired workflow can still be applied. Keep unidentified tasks.
            pass
    # Older builds appended stages when switching away from the default.
    if legacy and set(_LEGACY_TITLES) <= existing:
        old.update((title, title) for title in (*_LEGACY_TITLES, '开发流程'))
    return old


def project_schedule(text, raw, *, previous='', renames=None):
    """Reorder whole stage subtrees. Handwritten sections keep their own slots."""
    stages = workflow_stages(raw)
    newline = '\r\n' if '\r\n' in text else '\n'
    if not text:
        return _blank_schedule(stages.values(), newline)
    if not stages and not previous and not text.startswith('# 我的笔记'):
        return text
    if not previous and (
        text == _blank_schedule(_LEGACY_TITLES, newline)
        or (raw != INITIAL_WORKFLOW and text == _blank_schedule(workflow_stages(INITIAL_WORKFLOW).values(), newline))
    ):
        return _blank_schedule(stages.values(), newline)
    prefix, sections = schedule_sections(text)
    existing = {title for title, _ in sections}
    legacy = bool(sections and sections[0][1].strip().replace('\r\n', '\n') == _LEGACY_NOTE)
    old = _previous_stages(previous, raw, legacy, existing)
    moves = {normalize_title(k): normalize_title(v) for k, v in (renames or {}).items()}
    blocks = {}
    slots = []
    for index, (title, section) in enumerate(sections):
        target = moves.get(title)
        if title in old and title not in stages and target in stages and target not in existing:
            title = target
            section = rename_section(section, stages[title])
        if title in stages and title not in blocks:
            if section.strip() == stage_heading(stages[title]):
                section = section.rstrip('\r\n') + newline
            blocks[title] = section
            slots.append(None)
        elif index == 0 and legacy and title not in stages:
            continue
        elif title not in stages and title in old and section.strip() == stage_heading(old[title]):
            continue
        else:
            slots.append(section)
    if not moves and list(blocks) == list(stages) and len(slots) == len(sections):
        return text
    if any(not fence.closed for fence in iter_fences(text)):
        raise ValueError('工作计划中有未闭合的围栏，补齐围栏后才能同步阶段')
    ordered = iter(blocks.get(key, stage_heading(name) + newline) for key, name in stages.items())
    result = [prefix] + [next(ordered) if slot is None else slot for slot in slots]
    result.extend(ordered)
    for i, part in enumerate(result[:-1]):
        if part and not part.endswith(newline * 2):
            result[i] += newline if part.endswith(newline) else newline * 2
    return ''.join(result)


def sync_project_schedule(path, context, *, previous='', renames=None):
    """Keep the original BOM, line endings and existing task contents."""
    original, revision = read_revision(str(path))
    encoding = 'utf-8-sig' if original.startswith(b'\xef\xbb\xbf') else 'utf-8'
    text = original.decode(encoding)
    source = current_workflow(context)
    if not previous and source != workflow_source(context):
        previous = workflow_source(context)
    updated = project_schedule(text, source, previous=previous, renames=renames)
    if updated == text:
        return False
    atomic_write(str(path), updated.encode(encoding), revision)
    return True


def project_schedule_path(project):
    return Path(project) / '.worknode' / 'schedule.md'
