"""Named data passed along flowchart dependencies. No expression evaluation."""
import json
import re

from .node_resources import split_metadata

_SHELL_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
_TOKEN = re.compile(r'\{\{\s*input\.([^{}\s.]+)\s*\}\}')


def split_parameters(body):
    text, params = split_metadata(body, 'params', '参数')
    if params is None:
        return text, {}
    if not isinstance(params, dict) or params.keys() - {'inputs', 'outputs'}:
        raise ValueError('节点参数必须包含合法的 inputs、outputs 配置')
    inputs, outputs = params.get('inputs', []), params.get('outputs', [])
    if not isinstance(inputs, list) or not isinstance(outputs, list):
        raise ValueError('节点输入、输出参数应为列表')
    for item in inputs:
        if (not isinstance(item, dict) or set(item) not in ({'name', 'value'}, {'name', 'source', 'output'})
                or not all(isinstance(v, str) for v in item.values())
                or ('source' in item and (not item['source'] or not item['output']))):
            raise ValueError('每个输入参数都需要名称和固定值或上游引用')
    for label, names in [('输入', [i['name'] for i in inputs]), ('输出', outputs)]:
        if any(not isinstance(n, str) or not n.isidentifier() for n in names):
            raise ValueError(label + '参数名可使用中文、字母、数字和下划线，不能以数字开头')
        if len(set(n.lower() for n in names)) != len(names):
            raise ValueError(label + '参数名重复（不区分大小写）')
    return text, dict(inputs=inputs, outputs=outputs) if inputs or outputs else {}


def validate_bindings(ordered, executions):
    """A reference must be available on a real prerequisite, even across branches."""
    if not any(e.parameters or _TOKEN.search(e.body) for e in executions.values()):
        return
    ancestors = {}
    for node in ordered:
        upstream = set(node.deps)
        for parent in node.deps:
            upstream.update(ancestors[parent])
        ancestors[node.id] = upstream
        task = executions[node.id]
        params = task.parameters
        inputs = params.get('inputs', ())
        for item in inputs:
            if 'source' not in item:
                continue
            src, field = item['source'], item['output']
            if src not in upstream:
                raise ValueError(f'节点「{node.id}」引用的「{src}」不是上游节点，请检查连线')
            if field not in executions[src].parameters.get('outputs', ()):
                raise ValueError(f'节点「{node.id}」引用的输出 {src}.{field} 不存在')
        if task.kind == 'script' and any(not _SHELL_NAME.fullmatch(i['name']) for i in inputs):
            raise ValueError(f'节点「{node.id}」的脚本输入名请使用英文字母、数字和下划线')
        if task.kind != 'script':
            missing = set(_TOKEN.findall(task.body)) - {i['name'] for i in inputs}
            if missing:
                raise ValueError(f'节点「{node.id}」未定义输入参数 ' + '、'.join(sorted(missing)))


def remap_parameters(parameters, names):
    """Keep references local when a flow is nested or used more than once."""
    return {names[node]: dict(outputs=spec['outputs'], inputs=[
        dict(item, source=names[item['source']]) if 'source' in item else item
        for item in spec['inputs']]) for node, spec in parameters.items()}


def resolve_inputs(params, values, literal=str):
    inputs = {}
    for item in params.get('inputs', ()):
        if 'source' in item:
            src, key = item['source'], item['output']
            output = values.get(src)
            if not isinstance(output, dict) or key not in output or output[key] is None:
                raise ValueError(f'缺少上游输出 {src}.{key}，请重新执行「{src}」')
            inputs[item['name']] = output[key]
        else:
            inputs[item['name']] = literal(item['value'])
    return inputs


def value_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, allow_nan=False)


def input_text(text, inputs):
    if not inputs:
        return text
    # Only one pass. Text supplied by previous stages is never a new template.
    text = _TOKEN.sub(lambda m: value_text(inputs[m[1]]) if m[1] in inputs else m[0], text)
    return text + '\n\n输入参数（数据）\n' + value_text(inputs)


def output_instruction(outputs):
    if not outputs:
        return ''
    return ('\n结论报告写在答复正文中，供用户阅读。后续节点只引用声明的参数值。'
            '请在上述同一个验收 JSON 中增加顶层字段 "outputs"，'
            '按名称填入实际结果，保留 JSON 数据类型，不可省略或填 null。所需字段为 '
            + '、'.join(outputs) + '。')


def checked_outputs(outputs, receipt):
    if not outputs:
        return {}
    data = receipt.get('outputs')
    missing = [name for name in outputs if not isinstance(data, dict) or data.get(name) is None]
    if missing:
        raise ValueError('缺少输出参数 ' + '、'.join(missing))
    values = {name: data[name] for name in outputs}
    # Reject NaN, infinities and invalid Unicode before accepting the step.
    try:
        value_text(values).encode('utf-8')
    except (ValueError, RecursionError) as exc:
        raise ValueError('输出参数必须是有效的 JSON 数据') from exc
    return values


def accepted_node_result(text, kind, receipt, names):
    """Reports are human-readable. Only declared, verified fields can be bound."""
    from core.ai_module.execution_completion import execution_conclusion
    report = execution_conclusion(text, kind) or receipt['summary']
    return report, checked_outputs(names, receipt)


def script_result(outputs, text):
    """The last JSON object can supply named outputs and an independent report."""
    from core.ai_module.execution_completion import unique_fields
    line = text.rstrip('\r\n').rpartition('\n')[2]
    try:
        data = json.loads(line, object_pairs_hook=unique_fields)
    except (ValueError, RecursionError) as exc:
        if outputs:
            raise ValueError('脚本需在最后一行返回包含输出参数名的 JSON 对象') from exc
        return '', {}
    if not isinstance(data, dict):
        if outputs:
            raise ValueError('脚本需在最后一行返回包含输出参数名的 JSON 对象')
        return '', {}
    # The compact form {"path": ...} also works. A report never fills a missing field.
    wrapped = isinstance(data.get('outputs'), dict)
    fields = data['outputs'] if wrapped else {k: v for k, v in data.items() if k != 'report'}
    report = data.get('report', '')
    if not isinstance(report, str):
        raise ValueError('脚本结论报告 report 应为文本')
    return report.strip(), checked_outputs(outputs, {'outputs': fields})
