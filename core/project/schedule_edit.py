"""Edit heading subtrees without rewriting unrelated Markdown."""
from core.md_plugins.fences import FenceState
from core.project.schedule_parser import match_heading, normalize_title


def heading_spans(text: str) -> dict[tuple[int, ...], tuple[int, int, int]]:
    """Map tree paths to (start line, end line, heading level), ignoring fences."""
    lines = text.splitlines(keepends=True)
    spans = {}
    stack = [((), 0, 0)]
    counts = {(): 0}
    fence = FenceState()
    for i, line in enumerate(lines):
        if fence.update(line) or fence.in_fence:
            continue
        match = match_heading(line)
        if not match:
            continue
        level = len(match[1])
        while stack[-1][1] >= level:
            path, old_level, start = stack.pop()
            spans[path] = (start, i, old_level)
        parent = stack[-1][0]
        path = parent + (counts[parent],)
        counts[parent] += 1
        counts[path] = 0
        stack.append((path, level, i))
    for path, level, start in stack:
        spans[path] = (start, len(lines), level)
    return spans


def schedule_sections(text):
    """Return the preamble and intact top-level sections, including nested tasks."""
    lines = text.splitlines(keepends=True)
    sections = []
    preamble = text
    for start, end, level in heading_spans(text).values():
        if level != 1:
            continue
        if not sections:
            preamble = ''.join(lines[:start])
        title = normalize_title(match_heading(lines[start])['title'])
        sections.append((title, ''.join(lines[start:end])))
    return preamble, sections


def rename_section(section, title):
    """Keep the heading's status, whitespace, line ending and complete body."""
    start, end = match_heading(section.partition('\n')[0]).span('title')
    return section[:start] + title + section[end:]


def edit_schedule(text: str, path: tuple[int, ...], action: str,
                  title: str = '') -> tuple[str, tuple[int, ...]]:
    """Return edited source and the tree path to select after the edit."""
    spans = heading_spans(text)
    if path not in spans:
        raise ValueError('任务已变化，请重新打开菜单')
    start, end, level = spans[path]
    lines = text.splitlines(keepends=True)
    if action == 'delete':
        if not path:
            raise ValueError('不能删除项目根节点')
        del lines[start:end]
        return ''.join(lines), path[:-1]
    if action not in ('add', 'insert'):
        raise ValueError('未知任务操作')
    if action == 'insert' and not path:
        raise ValueError('项目根节点不能插入同级任务')
    title = title.strip()
    if not title or '\n' in title or '\r' in title:
        raise ValueError('请输入单行任务标题')
    if action == 'add':
        level += 1
        if level > 3:
            raise ValueError('任务最多支持三级标题，请使用插入任务添加同级任务')
        at = end
        selected = path + (sum(p[:-1] == path for p in spans if p),)
    else:
        at = start
        selected = path
    newline = '\r\n' if '\r\n' in text else '\n'
    prefix = newline if at and not lines[at - 1].endswith(('\n', '\r')) else ''
    lines.insert(at, f'{prefix}{"#" * level} {title} [未开始]{newline}{newline}')
    return ''.join(lines), selected
