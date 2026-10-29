"""A fake model's explicit acceptance, bound to its received pipeline prompt."""
import json
import re


def accepted_pipeline_result(prompt, summary='已完成并验证当前节点。', **overrides):
    samples = re.findall(r'^```pipeline_result\s*\n(.*?)^```\s*$', prompt, re.M | re.S)
    receipt_id = json.loads(samples[-1])['id']
    data = dict(id=receipt_id, status='completed', summary=summary, remaining=[],
                checks=[dict(requirement='当前节点必需项', status='passed', evidence='假件已实际核验')])
    data.update(overrides)
    return summary + '\n\n```pipeline_result\n' + json.dumps(data, ensure_ascii=False) + '\n```'
