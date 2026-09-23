"""Fail-closed completion declarations for host-controlled loop nodes."""
import json
import re

INSTRUCTION = '''【结果格式】
最终答复附且仅附一个 loop_result JSON 围栏（不是普通 json 围栏）：
```loop_result
{"status":"completed","summary":"任务完成情况","remaining":[],"checks":[{"requirement":"必需步骤或交付物","status":"passed","evidence":"实际命令结果、SHA、报告位置等证据"}]}
```
status 只能为 completed/blocked/failed；checks 必须覆盖全部必需项，每项 status 为 passed/failed/unverified；未完成项列入 remaining。completed 只允许 remaining 为空且所有 checks 为 passed。工具调用正常结束不代表任务完成。'''


def task_conclusion(text):
    """Exclude the host completion envelope when reusing task evidence."""
    return re.sub(r'^```loop_result\s*\n.*?^```\s*$', '', text, flags=re.M | re.S).strip()


def parse_completion(text):
    blocks = re.findall(r'^```loop_result\s*\n(.*?)^```\s*$', text, re.M | re.S)
    if len(blocks) != 1:
        raise ValueError('缺少唯一 loop_result 完成声明，未推进节点；请核对结果后重试')
    try:
        data = json.loads(blocks[0])
    except ValueError as exc:
        raise ValueError('loop_result 不是有效 JSON') from exc
    if not isinstance(data, dict) or data.get('status') not in ('completed', 'blocked', 'failed'):
        raise ValueError('loop_result 状态无效')
    if not isinstance(data.get('summary'), str) or not data['summary'].strip():
        raise ValueError('完成声明缺少 summary')
    remaining, checks = data.get('remaining'), data.get('checks')
    if not isinstance(remaining, list) or any(not isinstance(v, str) for v in remaining):
        raise ValueError('remaining 必须为字符串列表')
    if not isinstance(checks, list) or not checks:
        raise ValueError('完成声明缺少逐项验收证据')
    for check in checks:
        if not isinstance(check, dict) or check.get('status') not in ('passed', 'failed', 'unverified'):
            raise ValueError('验收项状态无效')
        if any(not isinstance(check.get(k), str) or not check[k].strip() for k in ('requirement', 'evidence')):
            raise ValueError('验收项缺少要求或证据')
    if data['status'] != 'completed' or remaining or any(c['status'] != 'passed' for c in checks):
        raise ValueError('节点未通过验收：' + data['summary'] + ('；未完成：' + '；'.join(remaining) if remaining else ''))
    return data
