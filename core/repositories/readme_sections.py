"""Extract documented features, usage and scenarios without inventing missing claims."""
import re

_HEADINGS = {
    'features': r'features?|highlights?|capabilities|功能|特性|特点|亮点',
    'usage': r'usage|installation|install|getting started|quick\s*start|how to use|用法|使用方法|快速开始|快速上手|安装|入门',
    'scenarios': r'use cases?|usage scenarios?|applications?|when to use|适用场景|使用场景|应用场景',
}


def _sections(markdown):
    lines = markdown.splitlines()
    headings = []
    fence = ''
    for i, line in enumerate(lines):
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if marker:
            value = marker[1]
            if not fence:
                fence = value
            elif value[0] == fence[0] and len(value) >= len(fence):
                fence = ''
            continue
        if fence:
            continue
        heading = re.match(r'^\s{0,3}(#{1,6})\s+(.+?)\s*#*$', line)
        if heading:
            headings.append((i, i + 1, len(heading[1]), heading[2]))
        elif i + 1 < len(lines) and line.strip() and re.fullmatch(r'\s{0,3}(=+|-+)\s*', lines[i + 1]):
            headings.append((i, i + 2, 1 if '=' in lines[i + 1] else 2, line.strip()))
        else:
            html = re.fullmatch(r'\s*<h([1-6])[^>]*>(.*?)</h\1>\s*', line, re.IGNORECASE)
            if html:
                headings.append((i, i + 1, int(html[1]), re.sub(r'<[^>]+>', '', html[2])))
    result = []
    for index, (start, body, level, title) in enumerate(headings):
        end = next((item[0] for item in headings[index + 1:] if item[2] <= level), len(lines))
        clean = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', title)
        result.append((start, end, re.sub(r'[^\w\s]', ' ', clean).strip().lower(),
                       '\n'.join(lines[body:end]).strip()))
    return result


def _excerpt(text, limit=4500):
    if len(text) <= limit:
        return text
    result = text[:limit].rsplit('\n', 1)[0]
    fence = ''
    for line in result.splitlines():
        marker = re.match(r'^\s{0,3}(`{3,}|~{3,})', line)
        if marker:
            value = marker[1]
            if not fence:
                fence = value
            elif value[0] == fence[0] and len(value) >= len(fence):
                fence = ''
    return result + ('\n' + fence if fence else '') + '\n\n……更多内容请查看 README 原文。'


def extract_sections(markdown, description=''):
    sections = _sections(markdown)
    result = {}
    for category, pattern in _HEADINGS.items():
        selected, ranges = [], []
        for start, end, title, body in sections:
            if body and re.search(pattern, title, re.IGNORECASE) and not any(a <= start < b for a, b in ranges):
                selected.append(body)
                ranges.append((start, end))
            if len(selected) == 3:
                break
        result[category] = _excerpt('\n\n'.join(selected)) if selected else ''
    if not result['features']:
        result['features'] = description.strip()
    return result
