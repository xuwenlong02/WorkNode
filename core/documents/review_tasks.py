"""Unresolved-only review batches and validated feedback; human acceptance is separate."""
import json
from pathlib import Path
import re

from core.md_plugins.task_status import STATUS_PENDING, STATUS_AI_DONE, STATUS_BLOCKED
from .reviews import DocumentReviewStore, file_review_comments, unresolved_comments, review_fingerprint
from .working_copy import document_uri


def pending_reviews(project, files=None):
    store = DocumentReviewStore(project)
    files = store.documents() if files is None else files
    result = {}
    for document in dict.fromkeys(str(Path(path).resolve()) for path in files):
        notes = unresolved_comments(file_review_comments(store, document))
        if notes:
            result[document] = notes
    return result


def feedback_contract(batch):
    targets = [dict(document=document, id=note['id']) for document, notes in batch.items() for note in notes]
    return ('## 评审逐项回填（由宿主保存，不要直接改评审元数据文件）\n'
            '只处理本次提供的未解决/进行中意见，不读取或提交已完成、AI完成待验收、阻塞的其他意见。\n'
            '修正并实际核对过的意见返回 ai_done；需要人工决定或外部条件的返回 blocked 并说明阻塞原因；'
            '未处理或未解决的返回 pending 并说明原因。AI 不得设置 done，人工才有权验收。\n'
            '回填只针对实际处理的目标；用户明确要求的文件范围优先于评审参考，未处理的参考不得声称已解决。\n'
            '最终答复必须包含一个 JSON 围栏，字段为 review_results 数组；每项包含 document（原绝对路径）、'
            'id（原意见 ID）、status（ai_done/blocked/pending）、conclusion（具体修改、验证或未解决原因）。'
            '不能省略结论，不能改 ID；无需重复意见正文。其他总结放在围栏外。\n'
            '本次允许回填的目标：\n' + json.dumps(targets, ensure_ascii=False, indent=2))


def build_review_task_prompt(project, batch, instruction=''):
    if not batch:
        raise ValueError('没有未解决或进行中的评审；AI完成待验收、已完成和阻塞项不重复提交')
    from .file_tasks import build_file_task_prompt
    return build_file_task_prompt(project, instruction or '逐条解决本次未解决的评审问题，并回填实际结论。', tuple(batch), reviews=batch) + '\n\n' + feedback_contract(batch)


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('AI 评审回填存在重复字段')
        result[key] = value
    return result


def parse_feedback(text, batch):
    if not isinstance(text, str) or len(text) > 2_000_000:
        raise ValueError('AI 评审回填为空或过大')
    candidates = [text.strip()] if text.lstrip().startswith('{') else []
    candidates += re.findall(r'```(?:json)?\s*\n([\s\S]*?)\n```', text)
    documents = []
    for value in dict.fromkeys(candidates):
        try:
            data = json.loads(value, object_pairs_hook=_unique_fields)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and 'review_results' in data:
            documents.append(data['review_results'])
    if len(documents) != 1 or not isinstance(documents[0], list):
        raise ValueError('AI 未返回唯一有效的 review_results；评审保持原状态，请核对 AI 输出')
    allowed = {(document_uri(document), note['id']): note for document, notes in batch.items() for note in notes}
    result, seen = {}, set()
    for row in documents[0]:
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) for key in ('document', 'id', 'status', 'conclusion')):
            raise ValueError('AI 评审回填字段不完整')
        key = document_uri(row['document']), row['id']
        if key not in allowed or key in seen:
            raise ValueError('AI 回填了未提交或重复的评审 ID')
        if row['status'] not in (STATUS_PENDING, STATUS_AI_DONE, STATUS_BLOCKED) or not row['conclusion'].strip() or len(row['conclusion']) > 50_000:
            raise ValueError('AI 回填状态或结论无效；已完成只能由人工确认')
        seen.add(key)
        note = allowed[key]
        result[key] = dict(expected=review_fingerprint(note), status=row['status'], conclusion=row['conclusion'])
    return result


def apply_feedback(project, batch, text):
    results = parse_feedback(text, batch)
    store, applied = DocumentReviewStore(project), 0
    for document, notes in batch.items():
        updates = {note['id']: results[(document_uri(document), note['id'])] for note in notes
                   if (document_uri(document), note['id']) in results}
        if updates:
            applied += len(store.apply_feedback(document, updates))
    total = sum(map(len, batch.values()))
    return applied, total - applied
