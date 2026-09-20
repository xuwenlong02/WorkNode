"""Per-run completion receipts for ordinary AI task analysis."""
import re
import uuid
from collections import Counter

from core.md_plugins.task_list import (
    STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_BLOCKED,
    parse_task_sections, parse_tasklist_fences,
)


def completion_request(text: str, prompt: str):
    """Only offer unique, fully included AI tasks; keep originals for stale checks."""
    from core.ai_module.task_prompt import tasks_for_ai
    originals = parse_task_sections(text) + parse_tasklist_fences(text)
    counts = Counter(t.title for t in originals)
    eligible = {t.title for t in tasks_for_ai(text)
                if f'\n### {t.title}\n@STATUS ' in prompt
                and (not t.body or t.body in prompt)}
    tasks = [t for t in originals if counts[t.title] == 1 and not t.local
             and t.title in eligible
             and t.status in (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_BLOCKED)]
    if not tasks:
        return {}, ''
    nonce = uuid.uuid4().hex
    receipts = {f'WB_TASK_DONE:{nonce}:{i}': task for i, task in enumerate(tasks, 1)}
    instructions = [
        '\n## 任务完成回填',
        '请逐项核对本次实际完成的任务。只有已完成分析或执行、可以交给用户验收的任务，'
        '才在最终答复末尾输出对应的完成标记和结论块。结论用 1-3 句话说明完成了什么、'
        '关键结果或验证情况，不能只写“已完成”。部分完成、失败、阻塞或仍需用户提供信息/'
        '确认后才能继续的任务不得输出。不要仅因本轮对话结束就报告完成。',
    ]
    instructions.extend(
        f'- {task.title}：\n<!-- {key} -->\n'
        f'<!-- WB_TASK_CONCLUSION:{key}\n这里写该任务的简短结论\n-->'
        for key, task in receipts.items()
    )
    return receipts, '\n'.join(instructions)


def completed_tasks(result: str, receipts: dict):
    keys = set(re.findall(r'^\s*<!-- (WB_TASK_DONE:[a-f0-9]+:\d+) -->\s*$',
                          result, re.MULTILINE))
    completed = []
    for key, task in receipts.items():
        if key not in keys:
            continue
        match = re.search(
            r'<!--\s*WB_TASK_CONCLUSION:' + re.escape(key)
            + r'\s*\r?\n(?P<text>.*?)\r?\n\s*-->',
            result,
            re.DOTALL,
        )
        conclusion = match.group('text').strip() if match else ''
        if conclusion:
            completed.append((task, conclusion[:4000]))
    return completed


