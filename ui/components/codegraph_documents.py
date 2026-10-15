"""Readable Markdown presentations of graph facts; raw records stay separate."""
import json
from pathlib import Path
import re
from PyQt6.QtCore import QUrl


def literal(value):
    return re.sub(r'([\\`*_{}\[\]()#+.!|<>])', r'\\\1', str(value))


def code(value, language=''):
    value = str(value)
    fence = '`' * max(3, max((len(run) + 1 for run in re.findall(r'`+', value)), default=0))
    return fence + language + '\n' + value + '\n' + fence


def source_link(path, base=None):
    text = str(path)
    local = Path(path)
    if base and not local.is_absolute():
        local = Path(base) / local
    url = text if text.startswith(('https://', 'http://')) else QUrl.fromLocalFile(str(local.resolve())).toString(QUrl.ComponentFormattingOption.FullyEncoded)
    return '[' + literal(text) + '](<' + url + '>)'


def _api(api):
    parts = ['### ' + literal(api.get('qualified_name') or api.get('name') or '公开接口')]
    parts.append(literal(str(api.get('file') or api.get('file_path') or '') + ':' + str(api.get('line') or api.get('start_line') or '')))
    if api.get('signature'):
        parts.append(code(api['signature']))
    for key, label in (('parameters', '参数'), ('returns', '返回类型')):
        if api.get(key):
            parts.append('**' + label + '**\n\n' + code(api[key]))
    if isinstance(api.get('documentation'), str) and api['documentation']:
        parts.append('**接口说明**\n\n' + api['documentation'])
    if api.get('usage'):
        parts.append('**调用形式**\n\n' + code(api['usage']) + '\n\n> 由声明生成，尚未运行验证。')
    return '\n\n'.join(parts)


def evidence_markdown(evidence):
    parts = ['> ' + literal(evidence.get('status', ''))]
    raw = evidence.get('details')
    if raw is None:
        if evidence.get('source'):
            parts.append(code(evidence['source']))
        return '\n\n'.join(parts)
    if raw.get('signature'):
        parts.append(_api(raw))
        return '\n\n'.join(parts)
    parts.append('## 黑盒接口与用法')
    if raw.get('usage_contract'):
        parts.append(raw['usage_contract'].split('\n文档说明：', 1)[0].replace('\n', '\n\n'))
    states = dict(identified='已识别公开声明', partial='部分识别', unknown='尚未确认公开接口')
    if raw.get('interface_status'):
        parts.append('**识别状态：** ' + states.get(raw['interface_status'], literal(raw['interface_status'])))
    if raw.get('interface_basis'):
        parts.append('**依据：** ' + ('入口文件与再导出' if raw['interface_basis'] == 'entrypoints_and_reexports' else '公开声明候选，尚无明确入口'))
    for api in raw.get('interfaces', []):
        parts.append(_api(api))
    if raw.get('usage_sites'):
        parts.append('## 候选用法')
        for site in raw['usage_sites']:
            parts.append('**' + literal(site['file'] + ':' + str(site['line'])) + '**\n\n' + code(site['expression']) + '\n\n' + literal(site['note']))
    if raw.get('interface_files'):
        parts.append('## 分析范围\n\n| 声明文件 | 状态 | 说明 |\n| --- | --- | --- |\n' + '\n'.join(
            '| ' + literal(item['file']) + ' | ' + literal(item['status']) + ' | ' + literal(item['reason']) + ' |' for item in raw['interface_files']))
    if raw.get('interface_truncated'):
        parts.append('> **部分结果已截断。** 可将相关目录加入重点范围后深入解析。')
    if raw.get('legacy_notes'):
        parts.append('## 历史备注\n\n' + raw['legacy_notes'])
    documents = raw.get('documentation')
    for document in documents if isinstance(documents, list) else []:
        parts.append('## 资料：' + literal(document['file']))
        suffix = Path(document['file']).suffix.lower()
        parts.append(document['text'] if suffix in ('.md', '.rst') else code(document['text'], suffix.lstrip('.')))
    return '\n\n'.join(parts)


def dependency_markdown(row, project=None):
    parts = ['## ' + literal(row['target']), '> ' + literal(row['reason']),
             '**使用位置：** ' + literal(row['file'] + ':' + str(row['line']))]
    for item in row.get('evidence', []):
        label = {'project': '项目源码', 'project_interface': '黑盒公开接口', 'skill_document': '技能接口说明',
                 'configured_source': 'SDK / 产物来源',
                 'skill_query': '已验证的技能查询', 'standard': '公开标准接口'}.get(item['kind'], '接口依据')
        parts.append('### ' + label)
        if item.get('skill'):
            parts.append('**技能：** ' + literal(item['skill']))
        parts.append('**资料来源：** ' + source_link(item['source'], project))
        if item.get('note'):
            parts.append(item['note'])
        if item.get('excerpt'):
            parts.append(item['excerpt'])
        if item.get('checked_at'):
            from datetime import datetime
            stamp = datetime.fromisoformat(item['checked_at']).astimezone().strftime('%Y-%m-%d %H:%M:%S')
            parts.append('**核对时间：** ' + stamp)
        if item.get('partial') or item.get('truncated'):
            parts.append('> 此资料为部分识别或读取已截断，具体接口需按证据核对。')
    if row.get('query_candidates') or row.get('query_notes'):
        parts.append('### 待验证与限制')
        for item in row.get('query_candidates', []):
            parts.append('- ' + literal(item['skill']) + '：' + source_link(item['query']))
        parts.extend('- ' + literal(note) for note in row.get('query_notes', []))
    return '\n\n'.join(parts)


def result_markdown(title, value):
    parts = ['## ' + literal(title)]
    budget = [100]
    def render(item, depth=0):
        if budget[0] <= 0:
            return
        budget[0] -= 1
        if isinstance(item, str):
            parts.append(item)
        elif isinstance(item, dict) and depth < 3:
            for key, child in list(item.items())[:30]:
                if budget[0] <= 0:
                    break
                parts.append('#' * min(6, depth + 3) + ' ' + literal(key))
                if key in ('source', 'code', 'sql', 'signature') and isinstance(child, str):
                    parts.append(code(child))
                else:
                    render(child, depth + 1)
        elif isinstance(item, list) and all(isinstance(child, (str, int, float, bool)) for child in item):
            parts.append('\n'.join('- ' + literal(child) for child in item[:30]) or '（空）')
        else:
            parts.append(code(json.dumps(item, ensure_ascii=False, indent=2, default=str)[:8000], 'json'))
    render(value)
    parts.append('---\n完整数据可在“协议记录”中查看。')
    return '\n\n'.join(parts)
