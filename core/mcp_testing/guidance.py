"""Read-only help from the same instructions and definitions exposed to AI."""
import html
import json

from .schema import resolve, control_schema, suggested_arguments, parameter_help


def _text(value):
    return html.escape(str(value)).replace('\n', '<br>')


def instruction_sections(target,operation=None,connection=None):
    """Effective instructions shared by the human help and the AI generator."""
    sections = []
    seen = set()
    for title,value in [
        ('本 MCP 的使用指引（与 AI 使用的生效说明一致）',target.prompts.get(target.name)),
        ('服务提供的使用指引',(connection or {}).get('instructions')),
        ('当前接口的补充指引',(operation or {}).get('instructions')),
    ]:
        if isinstance(value,str) and value.strip() and value.strip() not in seen:
            seen.add(value.strip())
            sections.append((title,value.strip()))
    return sections


def usage_html(target, operation=None, connection=None):
    sections = [
        '<h2>' + _text(target.name) + ' 使用说明</h2>',
        '<p>点击“连接并发现接口” → 左侧选择接口 → 中间填写参数 → '
        '点击“测试当前接口” → 在“测试报告”查看返回结果。</p>',
        '<p>必填参数标有 *；勾选参数左侧复选框后才发送该字段。'
        '“JSON 参数”只填写该接口的参数对象，不需要再包一层 name / arguments。</p>',
    ]
    if operation:
        sections += ['<h3>当前接口：' + _text(operation['name']) + '</h3>',
                     '<p>' + _text(operation.get('description') or '服务未提供接口说明，请结合参数定义使用。') + '</p>']
        kind = operation['kind']
        if kind == 'template':
            sections.append('<p>将资源模板中的变量替换为实际值，在 uri 中填写完整资源地址。</p>')
        elif kind == 'resource':
            sections.append('<p>读取 uri 指定的资源内容；默认地址来自当前资源定义。</p>')
        elif kind == 'prompt':
            sections.append('<p>填写提示词模板的参数，获取服务生成的提示词内容；本窗口不会调用 AI 执行它。</p>')
        schema = operation['inputSchema']
        resolved = resolve(schema)
        properties = resolved.get('properties', {})
        if properties:
            sections.append('<h3>参数含义</h3><table cellpadding="5" cellspacing="0">'
                            '<tr><th align="left">参数</th><th align="left">类型</th><th align="left">说明</th></tr>')
            for name, original in properties.items():
                prop = control_schema(original, schema)
                sections.append('<tr><td>' + _text(name + (' *' if name in resolved.get('required', []) else ''))
                                + '</td><td>' + _text(prop.get('type') or '见接口定义') + '</td><td>'
                                + _text(parameter_help(prop,name in resolved.get('required',[]))) + '</td></tr>')
            sections.append('</table>')
        elif not any(field in resolved for field in ('$ref', 'oneOf', 'anyOf', 'allOf')):
            sections.append('<p>此接口没有列出简单参数字段，请以“接口定义”的约束为准，在“JSON 参数”中填写；无参数接口可填 {}。</p>')
        else:
            sections.append('<p>此接口使用复杂参数结构，请在“接口定义”查看完整约束，并在“JSON 参数”中填写。</p>')
        arguments = suggested_arguments(schema)
        if arguments:
            sections += ['<h3>定义提供的初始参数</h3>',
                         '<pre>' + html.escape(json.dumps(arguments, ensure_ascii=False, indent=2)) + '</pre>',
                         '<p>以上只取服务声明的默认值、固定值或示例；仍需补全实际业务参数。</p>']

    instructions = instruction_sections(target,operation,connection)
    for title,value in instructions:
        sections += ['<h3>'+title+'</h3>','<p>'+_text(value)+'</p>']
    if not instructions:
        sections.append('<p>该服务没有额外的使用指引，请参考接口说明和参数定义。</p>')

    sections += [
        '<h3>测试操作</h3>',
        '<ul><li>“验证所有定义”只检查接口定义；“测试当前接口”和“测试勾选接口”会真实调用接口。</li>'
        '<li>“AI生成测试”根据这里的使用指引和实时接口定义生成多条可编辑用例；可选择 AI 服务、模型和生成范围。'
        '文本、数字用输入框，枚举用下拉框，布尔值用开关；对象和数组可填写 JSON。'
        '缺少实际数据的参数需先补齐。生成完成后，在“AI 测试用例”点击每条“接口测试”才会执行。</li>'
        '<li>在“结果断言”设置预期，例如 <code>{"contains":"预期文字"}</code>；'
        '未配置业务断言时，“通过”只表示调用及协议检查通过。</li>'
        '<li>出现“待补参数”时补齐必填值；超时可调整底部“单项超时”（1～600 秒）。'
        '“停止测试”会取消当前请求，不回滚已经完成的操作。</li>'
        '<li>服务请求答复时，点击“服务交互”填写 JSON 答复；测试交互不登记真实待确认卡片。</li>'
        '<li>“保存用例”保留参数、断言和勾选状态；“导出 Markdown”保存本轮报告。</li></ul>',
        '<p>说明来自当前 AI 配置（含未保存的提示词草稿）和服务实时定义；'
        '接口更新后点击“重新发现”。只有“AI生成测试”调用所选 AI 模型，生成不会自动执行接口。</p>',
    ]
    return '<html><body>' + '\n'.join(sections) + '</body></html>'
