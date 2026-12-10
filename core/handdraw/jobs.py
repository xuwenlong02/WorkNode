"""Durable requests, feature context and reported usage; no Qt or rendering dependencies."""
from datetime import datetime
import json
import math
from pathlib import Path
import uuid

from core.documents.working_copy import atomic_write, read_revision
from core.project.schedule_parser import parse_schedule

TOKEN_FIELDS = ('input_tokens', 'output_tokens', 'cache_read_tokens', 'cache_creation_tokens')
PROCESS_SESSION = uuid.uuid4().hex
STATUS_LABELS = {'queued': '排队中', 'running': '制作中', 'completed': '已生成',
                 'failed': '制作失败', 'stopped': '已停止'}


def jobs_dir(project):
    return Path(project) / '.worknode' / 'handdraw-videos'


def save_job(directory, **changes):
    path = Path(directory) / 'request.json'
    raw, revision = read_revision(str(path))
    record = json.loads(raw.decode('utf-8')) if revision != 'missing' else {}
    record.update(changes)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(str(path), (json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'), revision)
    return record


def create_job(project, feature, content, *, seconds=60, landscape=True, voice='system'):
    if not project or not Path(project).is_dir():
        raise ValueError('请先选择有效项目')
    if not str(content).strip() and not str(feature).strip():
        raise ValueError('请填写讲解内容或选择一个功能点')
    if not 10 <= int(seconds) <= 600:
        raise ValueError('目标时长须为 10～600 秒')
    root = jobs_dir(str(Path(project).resolve())) / (datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:8])
    root.mkdir(parents=True)
    save_job(root, id=root.name, project=str(Path(project).resolve()), feature=str(feature).strip(),
             content=str(content).strip(), seconds=int(seconds), landscape=bool(landscape), voice=voice,
             created_at=datetime.now().isoformat(timespec='seconds'), app_session=PROCESS_SESSION, status='queued', error='')
    return root


def list_jobs(project):
    result = []
    if not project:
        return result
    for path in sorted(jobs_dir(project).glob('*/request.json'), reverse=True):
        try:
            record = json.loads(path.read_text(encoding='utf-8'))
            if (isinstance(record, dict) and record.get('id') == path.parent.name
                    and all(isinstance(record.get(key), str) for key in ('feature', 'content', 'status', 'created_at'))):
                result.append((path.parent, record))
        except (OSError, ValueError):
            continue
    return result


def feature_choices(project):
    root = parse_schedule(str(Path(project) / '.worknode' / 'schedule.md')) if project else None
    result = []
    def visit(step, parents):
        for child in step.children:
            titles = (*parents, child.title)
            result.append((' / '.join(titles), '\n'.join(child.content)))
            visit(child, titles)
    if root:
        visit(root, ())
    return result


def append_usage(directory, usage, *, source='coordinator'):
    """Record provider reports, including cancelled/failed work; never invent token counts."""
    record = {key: usage[key] for key in (*TOKEN_FIELDS, 'model', 'provider', 'phase', 'cost_usd',
                                         'cost_basis', 'child_usage_incomplete') if key in usage}
    for key in (*TOKEN_FIELDS, 'cost_usd'):
        if key in record:
            value = record[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                record.pop(key)
            elif key in TOKEN_FIELDS:
                record[key] = int(value)
    record.update(source=source, reported_at=datetime.now().isoformat(timespec='seconds'))
    path = Path(directory) / 'usage.jsonl'
    with path.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + '\n')


def read_usage(directory):
    try:
        lines = (Path(directory) / 'usage.jsonl').read_text(encoding='utf-8').splitlines()
    except FileNotFoundError:
        return []
    records = []
    for line in lines:
        try:
            value = json.loads(line)
            if isinstance(value, dict):
                records.append(value)
        except ValueError:
            continue
    return records


def usage_summary(records):
    def amount(value):
        return max(0, int(value)) if isinstance(value, (int, float)) and math.isfinite(value) else 0
    totals = {key: sum(amount(row.get(key)) for row in records) for key in TOKEN_FIELDS}
    costs = [float(row['cost_usd']) for row in records if isinstance(row.get('cost_usd'), (int, float))
             and math.isfinite(row['cost_usd']) and row['cost_usd'] >= 0]
    totals.update(reports=len(records), total_tokens=sum(totals.values()),
                  cost_usd=sum(costs) if costs else None,
                  cost_complete=bool(records) and len(costs) == len(records),
                  image_reports=sum(row.get('source') == 'image' for row in records))
    return totals
