"""结构化技能审查问题、锚点补丁与健康徽章。

纯逻辑零 Qt：解析 AI 审查输出、按锚点定位原文、git 冲突式应用补丁、
审查 run 与健康状态落盘，全部可离线单测。
"""
from bisect import bisect_left, bisect_right
from dataclasses import asdict, dataclass, field
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from core.skill_authoring import Draft, attachment_findings, validate_draft

SEVERITY_LABELS = {'high': '严重', 'medium': '警告', 'low': '建议'}
SEVERITY_RANK = {'high': 0, 'medium': 1, 'low': 2}
SEVERITY_BADGES = {'high': '🔴', 'medium': '🟠', 'low': '🔵'}

MAX_ISSUES = 12          # parse_review_issues 的硬上限，超出丢弃并记入 note
ANCHOR_MIN_CHARS = 8     # 锚点长度边界：过短必歧义、过长多半被 AI 改写过
ANCHOR_MAX_CHARS = 600


@dataclass
class Suggestion:
    """一条修复建议：new_text 是完整替换锚点区间的最终文本。"""
    label: str
    new_text: str
    note: str = ''


@dataclass
class Issue:
    issue_id: str                 # ISS-001…
    severity: str                 # high | medium | low
    section: str                  # '##' 小节标题，可为空
    anchor: str                   # 原文逐字片段；静态/外部问题为空
    span: tuple | None            # (start, end) 相对当前 skill_md；None = 锚点未命中
    problem: str
    evidence: str = ''
    suggestions: list = field(default_factory=list)   # list[Suggestion]
    source: str = 'ai'            # ai | static | external:<tool>
    file: str = ''
    line: int = 0


def _next_issue_id(count):
    return f'ISS-{count + 1:03d}'


# ---------------------------------------------------------------- 锚点定位

_HEADING_RE = re.compile(r'^#{1,2}(?!#)')


def _section_bounds(skill_md, section):
    """返回 '## <section>' 小节正文（不含标题行）的字符区间；找不到返回 None。"""
    lines = skill_md.splitlines(keepends=True)
    start = None
    offset = 0
    for line in lines:
        stripped = line.rstrip('\r\n')
        if _HEADING_RE.match(stripped):
            title = stripped.lstrip('#').strip()
            if start is not None:
                return start, offset
            if title == (section or '').strip():
                start = offset + len(line)
        offset += len(line)
    return (start, offset) if start is not None else None


def locate_anchor(skill_md, anchor, section=''):
    """在原文中定位锚点，返回 (start, end)；未命中或歧义返回 None。

    ① 精确 find 唯一命中；② 多命中且有 section 时限定小节重试；
    ③ 0 命中时空白归一化回退（兜 AI 缩进漂移），仍要求唯一。
    """
    if not isinstance(anchor, str) or not isinstance(skill_md, str):
        return None
    if not (ANCHOR_MIN_CHARS <= len(anchor) <= ANCHOR_MAX_CHARS):
        return None
    first = skill_md.find(anchor)
    if first >= 0:
        second = skill_md.find(anchor, first + 1)
        if second < 0:
            return first, first + len(anchor)
        if section:
            bounds = _section_bounds(skill_md, section)
            if bounds:
                lo, hi = bounds
                hit = skill_md.find(anchor, lo, hi)
                if hit >= 0 and skill_md.find(anchor, hit + 1, hi) < 0:
                    return hit, hit + len(anchor)
        return None
    return _whitespace_span(skill_md, anchor)


def _whitespace_span(skill_md, anchor):
    """空白归一化（\\s+ → 单空格）后匹配，并把归一化偏移映射回原文偏移。"""
    norm_chars, mapping = [], []
    for ch in skill_md:
        if ch.isspace():
            if norm_chars and norm_chars[-1] == ' ':
                mapping.append(mapping[-1])
                continue
            norm_chars.append(' ')
        else:
            norm_chars.append(ch)
        mapping.append(len(norm_chars) - 1)
    norm_text = ''.join(norm_chars)
    norm_anchor = ' '.join(anchor.split())
    if not (ANCHOR_MIN_CHARS <= len(norm_anchor) <= ANCHOR_MAX_CHARS):
        return None
    pos = norm_text.find(norm_anchor)
    if pos < 0 or norm_text.find(norm_anchor, pos + 1) >= 0:
        return None
    start = bisect_left(mapping, pos)
    end = bisect_right(mapping, pos + len(norm_anchor) - 1)
    return start, end


# ---------------------------------------------------------------- AI 审查输出解析

SEVERITY_MAP = {'严重': 'high', 'high': 'high', '警告': 'medium', 'medium': 'medium',
                '建议': 'low', 'low': 'low'}


def _strip_json_fence(text):
    text = text.strip()
    if text.startswith('```'):
        match = re.fullmatch(r'```(?:json)?\s*\n([\s\S]*?)\n```', text)
        if match:
            text = match[1]
    return text


def parse_review_issues(text, skill_md, source_path='SKILL.md'):
    """解析 AI 审查 JSON，返回 (issues, note)；坏条目丢弃并记入 note，绝不抛异常。"""
    raw = _strip_json_fence(text if isinstance(text, str) else '')
    try:
        data = json.loads(raw)
    except ValueError:
        return [], 'AI 审查输出无法解析为 JSON'
    if not isinstance(data, dict) or not isinstance(data.get('issues'), list):
        return [], '审查输出缺少 issues 数组'
    note = data.get('note') if isinstance(data.get('note'), str) else ''
    issues, seen, dropped = [], set(), 0
    for item in data['issues']:
        if len(issues) >= MAX_ISSUES:
            dropped += 1
            continue
        if not isinstance(item, dict):
            dropped += 1
            continue
        severity = SEVERITY_MAP.get(str(item.get('severity', '')).strip())
        anchor = item.get('anchor')
        problem = item.get('problem')
        if (severity is None or not isinstance(anchor, str) or not anchor.strip()
                or not isinstance(problem, str) or not problem.strip()):
            dropped += 1
            continue
        section = item.get('section') if isinstance(item.get('section'), str) else ''
        file = item.get('file', 'SKILL.md')
        if file not in ('SKILL.md', source_path):
            dropped += 1
            continue
        suggestions = []
        for sug in item.get('suggestions') or []:
            if isinstance(sug, dict) and isinstance(sug.get('new_text'), str):
                suggestions.append(Suggestion(str(sug.get('label', '建议') or '建议'),
                                              sug['new_text'], str(sug.get('note', '') or '')))
        key = (anchor.strip(), problem.strip())
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        span = locate_anchor(skill_md, anchor, section)
        issues.append(Issue('', severity, section, anchor, span,
                            problem.strip(), str(item.get('evidence', '') or ''), suggestions, 'ai',
                            source_path, skill_md.count('\n', 0, span[0]) + 1 if span else 0))
    issues.sort(key=lambda i: SEVERITY_RANK.get(i.severity, 1))
    for index, issue in enumerate(issues):
        issue.issue_id = _next_issue_id(index)
    if dropped:
        dropped_note = f'已丢弃 {dropped} 条无法识别或重复的问题。'
        note = (note + '\n' + dropped_note).strip() if note else dropped_note
    return issues, note


# ---------------------------------------------------------------- 静态 / 外部发现 → Issue

def static_issues_with_checked(name, folder, draft=None):
    """validate_draft + 附件语法检查的结构化版本，返回 (issues, checked)。

    folder=None（草稿：盘上还没有技能目录）时跳过附件检查——
    validate_draft 收 None 也不校验附件存在性，草稿不会满屏「引用附件不存在」。
    """
    if folder is None:
        errors, warnings = validate_draft(draft or Draft(name, '', []), None)
        checked, findings, walk_warnings = [], [], []
    else:
        folder = Path(folder)
        if draft is None:
            cases_path = folder / 'skill-tests.json'
            cases = json.loads(cases_path.read_text(encoding='utf-8')) if cases_path.exists() else []
            draft = Draft(name, (folder / 'SKILL.md').read_text(encoding='utf-8'), cases)
        errors, warnings = validate_draft(draft, folder)
        checked, findings, walk_warnings = attachment_findings(folder)
    issues = []
    for text in errors:
        issues.append(Issue(_next_issue_id(len(issues)), 'high', '', '', None, text, '', [], 'static'))
    for finding in findings:
        issues.append(Issue(_next_issue_id(len(issues)), 'high', '', '', None,
                            f'{finding.rel}：{finding.message}', '', [], 'static', finding.rel, finding.line))
    for text in [*warnings, *walk_warnings]:
        issues.append(Issue(_next_issue_id(len(issues)), 'low', '', '', None, text, '', [], 'static'))
    return issues, checked


def static_issues(name, folder, draft=None):
    return static_issues_with_checked(name, folder, draft)[0]


def render_static_report(issues, checked):
    errors = [i.problem for i in issues if i.severity == 'high']
    warnings = [i.problem for i in issues if i.severity != 'high']
    return '# 本地静态校验\n\n' + ('发现阻断问题。' if errors else '已检查项目未发现阻断问题。') + '\n\n' + \
        '\n'.join(['## 错误', *['- ' + e for e in errors], '## 建议', *['- ' + w for w in warnings],
                   '## 已检查附件', *['- ' + p for p in checked]]) + \
        '\n\n仅检查格式、结构、引用和附件语法；没有运行技能、附件代码或模型测试用例，不能证明逻辑正确。'


_HIGH_CODE_RE = re.compile(r'^(F8|F9|E9|F0|syntax|fatal|undefined|parse)', re.I)
_LOW_CODE_RE = re.compile(r'^[CR]|style|convention|refactor|info', re.I)
_MED_CODE_RE = re.compile(r'^[EW]', re.I)


def code_severity(code):
    """外部工具 code → 严重度：F8xx/E9xx/语法类 high，E/W medium，C/R/style low。"""
    code = str(code or '').strip()
    if not code:
        return 'medium'
    if _HIGH_CODE_RE.match(code):
        return 'high'
    if _LOW_CODE_RE.match(code):
        return 'low'
    if _MED_CODE_RE.match(code):
        return 'medium'
    return 'medium'


def findings_to_issues(findings, tool):
    """外部工具 findings（{file,line,code,message} dict 列表）→ Issue 列表。"""
    issues = []
    for item in findings or []:
        if not isinstance(item, dict):
            continue
        message = str(item.get('message', '') or '').strip()
        if not message:
            continue
        code = str(item.get('code', '') or '').strip()
        issues.append(Issue(_next_issue_id(len(issues)), code_severity(code), '', '', None,
                            f'{code}: {message}' if code else message,
                            str(item.get('evidence', '') or ''), [], f'external:{tool}',
                            str(item.get('file', '') or ''), int(item.get('line', 0) or 0)))
    return issues


# ---------------------------------------------------------------- 锚点补丁（git 冲突式）

def apply_patches(skill_md, issues, decisions):
    """按用户决策应用锚点补丁，返回 (new_md, applied_ids, conflict_lines)。

    decisions = {issue_id: {'action': 'accept'|'modify', 'suggestion': idx, 'text': str}}。
    每条参与 issue 对当前文本重跑 locate_anchor（用户手改后旧锚点应响亮失败）；
    区间重叠的双双移入冲突清单，绝不部分重叠拼接。
    """
    by_id = {issue.issue_id: issue for issue in issues}
    planned, conflicts = [], []
    for issue_id, decision in (decisions or {}).items():
        issue = by_id.get(issue_id)
        if issue is None or not isinstance(decision, dict):
            continue
        action = decision.get('action')
        if action == 'accept':
            index = decision.get('suggestion')
            suggestion = (issue.suggestions[index]
                          if isinstance(index, int) and 0 <= index < len(issue.suggestions) else None)
            if suggestion is None:
                continue
            new_text = suggestion.new_text
        elif action == 'modify':
            new_text = decision.get('text')
            if not isinstance(new_text, str):
                continue
        else:
            continue
        span = locate_anchor(skill_md, issue.anchor, issue.section)
        if span is None:
            conflicts.append(f'{issue_id}：锚点未在当前原文命中（原文可能已被修改），未应用')
            continue
        planned.append((issue_id, span, new_text))
    planned.sort(key=lambda item: item[1][0])
    dropped = set()
    for i in range(len(planned)):
        for j in range(i + 1, len(planned)):
            idi, (si, ei), _ = planned[i]
            idj, (sj, ej), _ = planned[j]
            if si < ej and sj < ei:
                dropped.update((idi, idj))
    for issue_id, _, _ in planned:
        if issue_id in dropped:
            conflicts.append(f'{issue_id}：与另一条修改的区间重叠，两条都未应用')
    new_md, applied = skill_md, []
    for issue_id, (start, end), text in sorted(planned, key=lambda item: item[1][0], reverse=True):
        if issue_id in dropped:
            continue
        new_md = new_md[:start] + text + new_md[end:]
        applied.append(issue_id)
    return new_md, sorted(applied, key=lambda issue_id: [p[0] for p in planned].index(issue_id)), conflicts


# ---------------------------------------------------------------- 审查 run 落盘

def _issue_to_dict(issue):
    data = asdict(issue)
    data.pop('span', None)   # span 相对某份文本，跨次加载必须重算，不落盘
    return data


def new_review_run(name, skill_md, requirement='', issues=(), note=''):
    return dict(version=2, name=name, source_text=skill_md, created_at=datetime.now().isoformat(timespec='seconds'),
                skill_md_sha256=sha256(skill_md.encode('utf-8')).hexdigest(), requirement=requirement,
                issues=[_issue_to_dict(i) for i in issues], decisions={}, applied=[], note=note)


def review_run_dir(worknode_dir, name):
    return Path(worknode_dir) / 'skill-reviews' / name


def save_review_run(worknode_dir, name, payload):
    path = review_run_dir(worknode_dir, name) / (datetime.now().strftime('%Y%m%d-%H%M%S-') + uuid4().hex[:8] + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)
    return path


def load_latest_review_run(worknode_dir, name):
    """读取最近一次可解析的审查 run，返回 (payload, path)；没有返回 (None, None)。"""
    folder = review_run_dir(worknode_dir, name)
    for path in reversed(sorted(folder.glob('*.json'))) if folder.is_dir() else []:
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(payload, dict):
            return payload, path
    return None, None


def issues_from_payload(payload, skill_md=''):
    """从 run payload 重建 Issue 列表；给 skill_md 时对当前文本重算 span。"""
    issues = []
    for item in payload.get('issues') or []:
        if not isinstance(item, dict):
            continue
        anchor = str(item.get('anchor', '') or '')
        section = str(item.get('section', '') or '')
        span = locate_anchor(skill_md, anchor, section) if skill_md else None
        suggestions = [Suggestion(str(s.get('label', '建议') or '建议'), s.get('new_text', ''),
                                  str(s.get('note', '') or ''))
                       for s in item.get('suggestions') or []
                       if isinstance(s, dict) and isinstance(s.get('new_text'), str)]
        issues.append(Issue(str(item.get('issue_id', '')), str(item.get('severity', 'medium')),
                            section, anchor, span, str(item.get('problem', '') or ''),
                            str(item.get('evidence', '') or ''), suggestions,
                            str(item.get('source', 'ai')), str(item.get('file', '') or ''),
                            int(item.get('line', 0) or 0)))
    return issues


# ---------------------------------------------------------------- 健康徽章

def health_path(worknode_dir, name):
    return Path(worknode_dir) / 'skills' / f'{name}-health.json'


def build_health(*, skill_md, static_errors=0, static_warnings=0, review_high=0, review_medium=0,
                 external_high=0, test_total=0, test_failed=0):
    return dict(skill_md_sha256=sha256(skill_md.encode('utf-8')).hexdigest(),
                static_errors=static_errors, static_warnings=static_warnings,
                review_high=review_high, review_medium=review_medium, external_high=external_high,
                test_total=test_total, test_failed=test_failed,
                updated_at=datetime.now().isoformat(timespec='seconds'))


def save_health(worknode_dir, name, data):
    path = health_path(worknode_dir, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)
    return path


def load_health(worknode_dir, name):
    try:
        data = json.loads(health_path(worknode_dir, name).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def health_badge(health, skill_md):
    """徽章真值表：grey=无数据或 sha256 过期（未检）；red=静态错误∨审查高危∨测试失败；
    orange=警告∨中危∨外部高危；green=其余。"""
    if not isinstance(health, dict):
        return 'grey'
    digest = sha256(skill_md.encode('utf-8')).hexdigest() if isinstance(skill_md, str) else ''
    if not digest or health.get('skill_md_sha256') != digest:
        return 'grey'
    if health.get('static_errors') or health.get('review_high') or health.get('test_failed'):
        return 'red'
    if health.get('static_warnings') or health.get('review_medium') or health.get('external_high'):
        return 'orange'
    return 'green'
