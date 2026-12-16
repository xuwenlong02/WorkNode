"""Bounded reads of the shared project's existing AI journals; no new output store."""
from pathlib import Path

from core.ai_module.ai_output import list_session_outputs
from core.session_results import result_path

from .projects import contains
from .requests import CONCLUSION_LIMIT, LOG_LIMIT


def _tail(path: Path, limit: int) -> tuple[str, bool]:
    try:
        with path.open('rb') as stream:
            start = max(0, stream.seek(0, 2) - limit * 4)
            stream.seek(start)
            text = stream.read(limit * 4).decode('utf-8', errors='ignore').replace('\r\n', '\n')
        return text[-limit:], start > 0 or len(text) > limit
    except FileNotFoundError:
        return '', False


def latest_output(project: Path) -> dict:
    detail = dict(prompt='项目 AI 输出', logs='', conclusion='',
                  logs_truncated=False, conclusion_truncated=False)
    if not contains(project, '.worknode/ai_out'):
        return detail
    for entry in list_session_outputs(str(project)):
        log = Path(entry.path)
        if not contains(project, str(log)) or not log.is_file():
            continue
        detail['logs'], detail['logs_truncated'] = _tail(log, LOG_LIMIT)
        detail['session_key'] = entry.key
        conclusion = result_path(project, entry.key)
        if contains(project, str(conclusion)):
            detail['conclusion'], detail['conclusion_truncated'] = _tail(conclusion, CONCLUSION_LIMIT)
        label = {'main': '通用', 'legacy': '历史'}.get(entry.kind, '会话 ' + entry.key[:8])
        detail['prompt'] = '最近项目 AI 输出 · ' + label
        break
    return detail
