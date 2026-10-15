"""Recognize explicit task cancellation in an answer, not instructions about an app."""
import re


_STOP = {
    '退出不要再动了', '退出不要再动', '停止执行', '停止任务', '停止这个任务',
    '取消任务', '取消这个任务', '不要再执行', '不要再动了', '停止ai',
    'stop this task', 'cancel this task', 'stop executing', 'stop now',
}


def is_stop_answer(answer):
    if not isinstance(answer, dict) or answer.get('answered') is False:
        return False
    if answer.get('stop_requested') is True:
        return True
    values = []
    responses = answer.get('responses')
    for response in responses if isinstance(responses, list) else []:
        if isinstance(response, dict):
            items = response.get('answers', [])
            values.extend(items if isinstance(items, list) else [items])
    for key in ('answer', 'text'):
        if isinstance(answer.get(key), str):
            values.append(answer[key])
    for value in values:
        if not isinstance(value, str):
            continue
        text = value.strip().strip('。！!，,；;“”"\'').lower()
        text = re.sub(r'\s+', ' ', text)
        compact = re.sub(r'[\s，,。！!；;]', '', text)
        if text in _STOP or compact in _STOP:
            return True
    return False
