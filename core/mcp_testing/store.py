"""Project-local, explicit test case persistence; reports are exported separately."""
import json
import os
from pathlib import Path
import tempfile

from .ai_cases import validate_case,MAX_CASES


def identity(server,operation):
    return json.dumps([server,operation['kind'],operation['name']],ensure_ascii=False)


def load_cases(project):
    path = Path(project)/'.worknode/mcp-tests/cases.json'
    if not path.exists():
        return {}
    if path.stat().st_size>2*1024*1024:
        raise ValueError('MCP 测试用例文件超过 2 MiB')
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('cases'),dict):
        raise ValueError('MCP 测试用例文件格式不正确')
    _validate_cases(data['cases'])
    return data['cases']


def _validate_cases(cases):
    for key,case in cases.items():
        if not isinstance(key,str) or not isinstance(case,dict) or not isinstance(case.get('arguments'),dict) or not isinstance(case.get('expect',{}),dict):
            raise ValueError('MCP 测试用例参数或断言格式不正确')
        generated = case.get('generated',[])
        if not isinstance(generated,list) or len(generated)>MAX_CASES:
            raise ValueError('单个接口的 AI 测试用例超过 60 条或格式不正确')
        seen = set()
        for draft in generated:
            validate_case(draft)
            if draft['id'] in seen:
                raise ValueError('AI 测试用例 ID 重复')
            seen.add(draft['id'])


def save_cases(project,cases):
    path = Path(project)/'.worknode/mcp-tests/cases.json'
    _validate_cases(cases)
    text = json.dumps({'version':1,'cases':cases},ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if len(text.encode('utf-8'))>2*1024*1024:
        raise ValueError('MCP 测试用例超过 2 MiB')
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name = tempfile.mkstemp(dir=path.parent,prefix='.cases-',suffix='.tmp')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)
    return path
