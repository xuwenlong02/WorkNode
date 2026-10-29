"""Parse the small, editable Markdown contracts used by the WorkNode preset."""
from dataclasses import dataclass
import re

REQUIREMENT_ID = r'(?:FR|NFR)-\d{3,}'


@dataclass(frozen=True)
class Requirement:
    id: str
    requirement: str
    acceptance: str
    source: str = ''


@dataclass(frozen=True)
class SpecTask:
    id: str
    title: str
    requirements: tuple[str, ...]
    dependencies: tuple[str, ...] = ()
    checked: bool = False


def _field(body, name):
    match = re.search(r'(?m)^\s*(?:[-*]\s+)?(?:\*\*)?' + name
        + r'(?:\*\*)?\s*[：:]\s*(.*(?:\n(?!\s*(?:[-*]\s+)?(?:\*\*)?(?:要求|验收|来源|优先级)(?:\*\*)?\s*[：:]|#{1,6}\s).*)*)', body)
    return match[1].strip() if match else ''


def parse_requirements(text):
    pattern = re.compile(r'(?m)^###\s+(' + REQUIREMENT_ID + r')\s+(.+?)\s*$')
    headings = list(pattern.finditer(text))
    result = []
    for index, heading in enumerate(headings):
        body = text[heading.end():headings[index+1].start() if index+1 < len(headings) else len(text)]
        acceptance = _field(body, '验收')
        requirement = _field(body, '要求') or heading[2].strip()
        if not acceptance or len(requirement) > 4000 or len(acceptance) > 8000:
            raise ValueError(f'{heading[1]} 需要明确、完整的要求与验收条件')
        result.append(Requirement(heading[1], requirement, acceptance, _field(body, '来源')))
    if not result or len(result) > 200 or len({item.id for item in result}) != len(result):
        raise ValueError('需求须有 1–200 条唯一编号的条目，例如「### FR-001 标题」，并填写「验收：」')
    return result


def parse_tasks(text, requirements):
    valid = {item.id for item in requirements}
    rows = []
    for match in re.finditer(r'(?m)^\s*-\s+\[([ xX])\]\s+(T\d{3,})\s+(.+)$', text):
        title = match[3].strip()
        refs = tuple(dict.fromkeys(re.findall(REQUIREMENT_ID, title)))
        if not refs or set(refs) - valid:
            raise ValueError(f'{match[2]} 须引用有效的 FR/NFR 需求编号')
        dependency = re.search(r'依赖\s*[：:]\s*([^；;]+)',title)
        deps = tuple(re.findall(r'T\d{3,}',dependency[1])) if dependency else ()
        rows.append(SpecTask(match[2],title,refs,deps,match[1].lower()=='x'))
    ids = {row.id for row in rows}
    if not rows or len(rows)>500 or len(ids)!=len(rows):
        raise ValueError('任务须使用唯一编号，例如「- [ ] T001 [FR-001] 实现要求；位置：src/example.py；依赖：无」')
    visiting, done = set(), set()
    mapping = {row.id:row for row in rows}
    def visit(key):
        if key not in ids:
            raise ValueError('任务引用了不存在的依赖：'+key)
        if key in visiting:
            raise ValueError('任务依赖存在循环：'+key)
        if key in done:
            return
        visiting.add(key)
        for dep in mapping[key].dependencies:
            visit(dep)
        visiting.remove(key)
        done.add(key)
    for key in ids:
        visit(key)
    missing = valid-{ref for row in rows for ref in row.requirements}
    if missing:
        raise ValueError('任务尚未覆盖需求：'+', '.join(sorted(missing)))
    return rows


def clean_markdown(text):
    text = str(text or '').strip()
    wrapped = re.fullmatch(r'```(?:markdown|md)?\s*\n(.*)\n```',text,re.DOTALL)
    if wrapped:
        text = wrapped[1].strip()
    if not text.startswith('# ') or len(text)>600_000:
        raise ValueError('请返回以一级标题开头的完整 Markdown 文档')
    return text+'\n'
