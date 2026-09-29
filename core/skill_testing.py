"""测试用例归一、评审解析与测试报告落盘。

纯逻辑零 Qt：normalize/validate 守住用例入口，parse_judge 绝不抛异常，
报告增量重写（崩了也有半份）。目录布局：
``.worknode/skill-test-runs/<name>/<ts>-<id8>/{report.json, cases/<id>/{exec.txt,judge.txt,sandbox/}}``
"""
from datetime import datetime
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from core.skill_authoring import CATEGORIES

VERDICTS = ('pass', 'fail', 'error', 'inconclusive')
VERDICT_BADGES = {'pass': '✅', 'fail': '❌', 'error': '⚠️', 'inconclusive': '❓', 'running': '▶'}


def validate_case(case):
    """用例四字段齐全且 category 合法 → True（不修改入参）。"""
    if not isinstance(case, dict):
        return False
    for key in ('id', 'category', 'input', 'expected'):
        value = case.get(key)
        if not isinstance(value, str) or not value.strip():
            return False
    return case['category'].strip() in CATEGORIES


def normalize_cases(raw):
    """容错归一：坏条目丢弃、id 去重（保首个）、字段取 strip 后的四个键。"""
    cases, seen = [], set()
    for item in raw if isinstance(raw, list) else []:
        if not validate_case(item):
            continue
        case = {key: item[key].strip() for key in ('id', 'category', 'input', 'expected')}
        if case['id'] in seen:
            continue
        seen.add(case['id'])
        cases.append(case)
    return cases


def parse_judge(text):
    """解析 AI 评审输出；任何畸形都返回 inconclusive，绝不抛异常。"""
    raw = (text if isinstance(text, str) else '').strip()
    if raw.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n([\s\S]*?)\n```', raw)
        if match:
            raw = match[1]
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if isinstance(data, dict) and data.get('verdict') in ('pass', 'fail', 'inconclusive'):
        return {'verdict': data['verdict'],
                'reason': str(data.get('reason', '') or '')[:2000],
                'evidence': str(data.get('evidence', '') or '')[:2000]}
    return {'verdict': 'inconclusive',
            'reason': '评审输出无法解析：' + (text if isinstance(text, str) else '')[:300],
            'evidence': ''}


# ---------------------------------------------------------------- 目录与报告

_CASE_ID_RE = re.compile(r'[^\w-]')


def _sanitize_case_id(case_id):
    """用例 id → 安全目录段：非法字符换 _、限长 64、空回退 case。"""
    safe = _CASE_ID_RE.sub('_', str(case_id or '')).strip('_')[:64]
    return safe or 'case'


def report_root(worknode_dir, name):
    return Path(worknode_dir) / 'skill-test-runs' / name


def new_run_dir(worknode_dir, name):
    run_dir = report_root(worknode_dir, name) / (datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8])
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def case_dir(run_dir, case_id):
    path = Path(run_dir) / 'cases' / _sanitize_case_id(case_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


def sandbox_dir(run_dir, case_id):
    path = case_dir(run_dir, case_id) / 'sandbox'
    path.mkdir(parents=True, exist_ok=True)
    return path


def new_report(name, cases):
    """新建测试报告骨架：每用例一行，verdict 空串 = 未跑。"""
    return dict(version=1, name=name,
                created_at=datetime.now().isoformat(timespec='seconds'),
                finished=False, stopped=False,
                cases=[dict(id=c['id'], category=c['category'], input=c['input'],
                            expected=c['expected'], verdict='', reason='',
                            judge_evidence='', summary='') for c in cases])


def set_case_result(report, case_id, **fields):
    """就地更新某用例的结果字段，返回是否命中。"""
    for entry in report.get('cases') or []:
        if entry.get('id') == case_id:
            entry.update(fields)
            return True
    return False


def save_report(run_dir, payload):
    """report.json 原子落盘（tmp + os.replace）。"""
    path = Path(run_dir) / 'report.json'
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)
    return path


def load_report(run_dir):
    try:
        data = json.loads((Path(run_dir) / 'report.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get('cases'), list) else None


def list_reports(worknode_dir, name):
    """历史报告 run 目录，新→旧；无报告的空壳目录不列。"""
    root = report_root(worknode_dir, name)
    if not root.is_dir():
        return []
    return sorted((d for d in root.iterdir() if d.is_dir() and (d / 'report.json').is_file()),
                  key=lambda d: d.name, reverse=True)


def summary_counts(report):
    """报告/进行中状态的判定计数：total/pass/fail/error/inconclusive/pending。"""
    counts = {'total': 0, 'pass': 0, 'fail': 0, 'error': 0, 'inconclusive': 0, 'pending': 0}
    for entry in report.get('cases') or []:
        counts['total'] += 1
        verdict = entry.get('verdict') or 'pending'
        if verdict == 'running':
            counts['pending'] += 1
        elif verdict in counts:
            counts[verdict] += 1
        else:
            counts['pending'] += 1
    return counts
