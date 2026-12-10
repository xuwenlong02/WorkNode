"""Edit a single tasklist source block by row, not by potentially duplicate title."""
import re

from core.md_plugins.fences import FenceState as _FenceState
from core.md_plugins.task_list import (
    STATUS_AI_DONE, STATUS_IN_PROGRESS, extract_tasklist_fences, match_task_item,
    parse_task_sections, parse_tasklist_fences, replace_task_mark, split_task_sections,
)

_AI_CONCLUSION_RE = re.compile(
    r'^[ \t]*<!-- wb-ai-conclusion:start -->\r?\n.*?'
    r'^[ \t]*<!-- wb-ai-conclusion:end -->[ \t]*(?:\r?\n)?',
    re.MULTILINE | re.DOTALL,
)

# 追问引用块的首行标记（用户在卡片 💬 输入框保存的补充要求，随任务正文进入
# 提示词；AI 回填结论后由宿主清除——内容已并入结论，残留会重复提问）
FOLLOWUP_MARK = '💬 追问：'
_FOLLOWUP_LINE = re.compile(r'^> ' + re.escape(_FOLLOWUP_PREFIX := '💬 追问：'))


def strip_task_followup_runs(text: str) -> str:
    """移除正文中所有「💬 追问」引用块（回填结论后调用：内容已并入结论）。"""
    lines = text.splitlines(keepends=True)
    kept, i, n = [], 0, len(lines)
    while i < n:
        if lines[i].lstrip().startswith('> ' + _FOLLOWUP_PREFIX):
            i += 1
            while i < n and lines[i].lstrip().startswith('>'):
                i += 1
            continue
        kept.append(lines[i])
        i += 1
    out = ''.join(kept)
    return re.sub(r'\n{3,}$', '\n\n', out) if out.endswith('\n') else out


def split_task_followup(body: str) -> tuple[str, str]:
    """body → (去除追问块后的正文, 追问文本)。无追问时追问文本为空串。"""
    lines = body.splitlines(keepends=True)
    kept, followup, i, n = [], [], 0, len(lines)
    while i < n:
        stripped = lines[i].lstrip()
        if stripped.startswith('> ' + _FOLLOWUP_PREFIX):
            followup.append(stripped.removeprefix('> ').removeprefix(_FOLLOWUP_PREFIX).rstrip('\r\n'))
            i += 1
            while i < n and lines[i].lstrip().startswith('>'):
                followup.append(lines[i].lstrip().removeprefix('> ').rstrip('\r\n'))
                i += 1
            continue
        kept.append(lines[i])
        i += 1
    return ''.join(kept), '\n'.join(followup).strip()


def followup_blockquote(followup: str, newline: str = '\n') -> str:
    """追问文本 → 引用块（首行带 💬 追问： 标记，供 strip/split 识别）。"""
    lines = followup.replace('\r\n', '\n').split('\n')
    quoted = ['> ' + _FOLLOWUP_PREFIX + (lines[0] if lines else '')]
    quoted.extend('> ' + line for line in lines[1:])
    return '\n'.join(quoted)


def write_task_followup(text: str, title: str, followup: str) -> str:
    """把追问写入指定任务正文末尾（替换已有追问），任务置为进行中。

    追问以引用块保存在正文里，随任务列表进入提示词；AI 回填结论时清除。
    定位失败（任务不存在/多个同名）原样返回——调用方负责提示。
    """
    followup = (followup or '').strip()
    norm_title = title.strip()
    matches = [t for t in parse_task_sections(text) + parse_tasklist_fences(text)
               if t.title == norm_title]
    if len(matches) != 1:
        return text
    kept = text.splitlines(keepends=True)
    plain = text.splitlines()
    ranges = list(split_task_sections(text))
    ranges.extend((opener + 1, closer) for opener, closer in extract_tasklist_fences(text))
    target = -1
    target_end = -1
    for start, end in ranges:
        fence = _FenceState()
        for i in range(start, end):
            if not fence.in_fence:
                item = match_task_item(plain[i])
                if item is not None and item.group('title').strip() == norm_title:
                    target = i
                    inner = _FenceState()
                    target_end = end
                    for j in range(i + 1, end):
                        if not inner.in_fence and match_task_item(plain[j]) is not None:
                            target_end = j
                            break
                        inner.update(plain[j])
                    break
            fence.update(plain[i])
        if target < 0:
            continue
        break
    if target < 0:
        return text

    newline = '\r\n' if '\r\n' in text else '\n'
    body = ''.join(kept[target + 1:target_end])
    body = split_task_followup(body)[0].rstrip('\r\n')
    block = followup_blockquote(followup, newline) + newline
    replacement = (body + newline + newline if body else '') + block
    kept[target + 1:target_end] = replacement.splitlines(keepends=True)
    line = kept[target]
    kept[target] = replace_task_mark(line.rstrip('\r\n'), STATUS_IN_PROGRESS) + \
        line[len(line.rstrip('\r\n')):]
    return ''.join(kept)


def task_change_reason(text: str, expected) -> str:
    """Explain why an asynchronous result must not overwrite a task."""
    matches = [t for t in parse_task_sections(text) + parse_tasklist_fences(text)
               if t.title == expected.title]
    if not matches:
        return '任务已删除或改名'
    if len(matches) != 1:
        return '存在多个同名任务，无法唯一定位'
    current = matches[0]
    if current.body != expected.body:
        return '任务内容在运行期间已修改'
    if current.status != expected.status:
        return '任务状态在运行期间已修改'
    if current.local != expected.local:
        return '任务执行方式在运行期间已修改'
    return ''


def task_unchanged(text: str, expected) -> bool:
    """Check a task snapshot before applying an asynchronous status update."""
    return not task_change_reason(text, expected)


def write_task_ai_result(text: str, expected, conclusion: str) -> str:
    """Atomically mark one unchanged task AI-done and replace its conclusion block.

    追问（``> 💬 追问：`` 引用块）随回填一并清除——其内容应已并入新结论；
    未回填（blocked/pending）时保留，等下次分析。
    """
    conclusion = (conclusion or '').strip()
    if not conclusion or not task_unchanged(text, expected):
        return text
    kept = text.splitlines(keepends=True)
    plain = text.splitlines()
    ranges = list(split_task_sections(text))
    ranges.extend((opener + 1, closer) for opener, closer in extract_tasklist_fences(text))
    target = -1
    target_end = -1
    for start, end in ranges:
        fence = _FenceState()
        for i in range(start, end):
            if not fence.in_fence:
                item = match_task_item(plain[i])
                if item is not None and item.group('title').strip() == expected.title:
                    target = i
                    inner = _FenceState()
                    target_end = end
                    for j in range(i + 1, end):
                        if not inner.in_fence and match_task_item(plain[j]) is not None:
                            target_end = j
                            break
                        inner.update(plain[j])
                    break
            fence.update(plain[i])
        if target >= 0:
            break
    if target < 0:
        return text

    line = plain[target]
    ending = kept[target][len(line):]
    kept[target] = replace_task_mark(line, STATUS_AI_DONE) + ending
    body = ''.join(kept[target + 1:target_end])
    body = _AI_CONCLUSION_RE.sub('', body).rstrip('\r\n')
    body = strip_task_followup_runs(body).rstrip('\r\n')
    newline = '\r\n' if '\r\n' in text else '\n'
    quoted = newline.join('>' if not line else f'> {line}' for line in conclusion.splitlines())
    block = newline.join((
        '<!-- wb-ai-conclusion:start -->',
        '> **🤖 AI 结论**',
        '>',
        quoted,
        '<!-- wb-ai-conclusion:end -->',
    )) + newline
    replacement = (body + newline + newline if body else '') + block
    kept[target + 1:target_end] = replacement.splitlines(keepends=True)
    return ''.join(kept)


def tasklist_rows(raw):
    lines = raw.splitlines(keepends=True)
    spans = extract_tasklist_fences(raw)
    if not spans or spans[0] != (0, len(lines) - 1):
        raise ValueError("请选择完整的 tasklist 插件")
    end = spans[0][1]
    starts = []
    fence = _FenceState()
    for i in range(1, end):
        if not fence.update(lines[i]) and not fence.in_fence and match_task_item(lines[i]):
            starts.append(i)
    return lines, end, starts


def tasklist_item_text(raw, row):
    lines, end, starts = tasklist_rows(raw)
    if row < 0 or row >= len(starts):
        raise ValueError('任务已变化，请重新打开')
    item = match_task_item(lines[starts[row]])
    return item.group('title').strip(), ''.join(lines[starts[row] + 1:starts[row + 1] if row + 1 < len(starts) else end])


def split_task_conclusion(body):
    match = _AI_CONCLUSION_RE.search(body)
    if not match:
        return body, '', ''
    lines = match[0].splitlines()[1:-1]
    if lines and lines[0].startswith('> **🤖 AI 结论**'):
        lines = lines[1:]
    text = '\n'.join(re.sub(r'^> ?', '', line) for line in lines).strip('\n')
    return body[:match.start()] + body[match.end():], text, match[0]


def edit_tasklist(raw: str, action: str, row: int = -1, title: str = "", *, local: bool = False) -> str:
    lines, end, starts = tasklist_rows(raw)
    if row < -1 or row >= len(starts):
        raise ValueError("任务已变化，请重新打开菜单")
    if action == "delete":
        if row < 0:
            raise ValueError("请在要删除的任务上打开菜单")
        del lines[starts[row]:starts[row + 1] if row + 1 < len(starts) else end]
    elif action in ("add", "edit"):
        if action == 'edit' and row < 0:
            raise ValueError('请选择要修改的任务')
        title = title.replace('\r\n', '\n').replace('\r', '\n').strip()
        if not title:
            raise ValueError("请输入任务内容")
        at = starts[row + 1] if row >= 0 and row + 1 < len(starts) else end
        newline = '\r\n' if '\r\n' in raw else '\n'
        # 粘贴的 Markdown 代码块不能提前闭合 tasklist 的载体围栏。
        inner_marks = re.findall(r'^\s*(`{3,})', title, re.MULTILINE)
        outer = re.match(r'\s*(`{3,})', lines[0])
        if inner_marks and outer:
            mark = outer.group(1)
            needed = max(map(len, inner_marks)) + 1
            if needed > len(mark):
                wider = '`' * needed
                lines[0] = lines[0].replace(mark, wider, 1)
                lines[end] = lines[end].replace(mark, wider, 1)
        if action == 'edit':
            item = match_task_item(lines[starts[row]])
            mark = lines[starts[row]][:item.start('title')]
            lines[starts[row]:at] = [mark + title.replace('\n', newline) + newline]
        else:
            mark = '- () ' if local else '- [] '
            lines.insert(at, mark + title.replace('\n', newline) + newline)
    else:
        raise ValueError("未知任务操作")
    return ''.join(lines)
