"""Separate AI reports from explicit user acceptance and preserve evidence versions."""
from pathlib import Path
from core.documents.working_copy import read_revision
from .prompts import parse_run_result


def context_is_current(context):
    documents = list(context['documents'])
    policy = context.get('policy_document')
    if policy:
        documents.append(policy)
    elif documents and (Path(documents[0]['path']).parent/'template.json').exists():
        return False  # Older reports did not capture the selected workflow.
    return all(read_revision(item['path'])[1]==item['revision'] for item in documents)


def record_is_current(record):
    return context_is_current(record['context']) and all(
        read_revision(path)[1]==digest for path,digest in record.get('source_revisions',{}).items())


def record_execution(store, feature, *, context, token, result, verification=False, error='', cancelled=False):
    record = dict(kind='verification' if verification else 'development',context=context,
                  state='incomplete',tasks=[],conclusion=result[:100_000],error=error,
                  source_revisions={path:read_revision(path)[1] for path in context.get('source_paths',[])})
    if cancelled:
        record['error'] = '本次已停止，未据此更新任务状态'
    elif not context_is_current(context):
        record['error'] = '需求、设计或任务已变化；结果仅保留为历史记录'
    elif not error:
        try:
            rows = parse_run_result(result,token,context['task_ids'])
            for row in rows:
                evidence = []
                for value in row.get('evidence',[]):
                    path = (store.project/value).resolve()
                    if not path.is_relative_to(store.project) or not path.is_file():
                        raise ValueError('证据文件不存在或超出当前项目：'+value)
                    evidence.append(dict(path=path.relative_to(store.project).as_posix(),revision=read_revision(str(path))[1]))
                row['evidence'] = evidence
            record.update(state='ai_reported',tasks=rows)
        except (ValueError,TypeError,KeyError) as exc:
            record['error'] = str(exc)
    store.record_run(feature,record)
    return record


def task_states(store, feature):
    states = {}
    for record in store.runs(feature):
        if not record_is_current(record):
            continue
        for key in record['context']['task_ids']:
            states[key] = '验证未完成' if record['kind']=='verification' else '开发未完成'
        for row in record['tasks']:
            states[row['id']] = ('已验收' if record['state']=='accepted' else
                {'passed':'AI 报告通过','implemented':'AI 已实现','failed':'验证失败',
                 'blocked':'阻塞','not_run':'未执行'}[row['status']])
    return states


def accept_verification(store, feature, task_ids, note):
    if not str(note).strip():
        raise ValueError('请填写实际验收结论')
    context = store.execution_context(feature,task_ids)
    latest = {}
    for record in store.runs(feature):
        if record['kind']!='verification' or not record_is_current(record):
            continue
        # An interrupted newer verification invalidates an older passing report.
        for key in record['context']['task_ids']:
            latest[key] = None
        if record['state']=='ai_reported':
            for row in record['tasks']:
                latest[row['id']] = row
    rows = []
    for key in context['task_ids']:
        row = latest.get(key)
        if not row or row['status']!='passed':
            raise ValueError(key+' 尚无当前版本的验证通过报告')
        for evidence in row.get('evidence',[]):
            path = (store.project/evidence['path']).resolve()
            if not path.is_relative_to(store.project) or read_revision(str(path))[1]!=evidence['revision']:
                raise ValueError(key+' 的证据已变化，请重新验证')
        rows.append(dict(id=key,status='passed',conclusion=str(note).strip(),evidence=row.get('evidence',[])))
    store.record_run(feature,dict(kind='acceptance',state='accepted',context=context,tasks=rows,
        conclusion=str(note).strip(),error='',
        source_revisions={path:read_revision(path)[1] for path in context.get('source_paths',[])}))


def verification_document(store, feature):
    lines = ['# 验证与验收记录','', '> “AI 报告通过”表示模型报告的结果；“已验收”表示用户明确确认。','']
    for record in store.runs(feature):
        lines += ['## '+record['recorded_at'], '',
                  f"- 阶段：{record['kind']} · 状态：{record['state']}",
                  f"- 规格版本：{record['context']['revision'][:12]}",
                  '- 当前版本：'+('是' if record_is_current(record) else '否（历史记录）'),'']
        if record.get('error'):
            lines += ['提示：'+record['error'],'']
        for row in record['tasks']:
            lines += [f"### {row['id']} · {row['status']}",'',row['conclusion'],'']
            for evidence in row.get('evidence',[]):
                # verification.md lives two directories below the project root.
                lines.append(f"- [证据：{Path(evidence['path']).name}](../../{evidence['path']})")
        if record.get('conclusion'):
            lines += ['<details><summary>本轮原始结论</summary>','',record['conclusion'],'','</details>','']
    return '\n'.join(lines)+'\n'
