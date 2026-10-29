"""Bounded, inert Markdown evidence and credential redaction."""
import html
import json
import re
from collections import Counter

SECRET = re.compile(r'password|passwd|secret|token|api.?key|authorization|cookie|credential|private.?key',re.I)


class Redactor:
    def __init__(self,config=None):
        self.secrets = set()
        for field in ('env','headers'):
            for value in (config or {}).get(field,{}).values():
                if isinstance(value,str) and value:
                    self.secrets.add(value)
                    if value.lower().startswith('bearer '):
                        self.secrets.add(value[7:])
        from urllib.parse import urlsplit,parse_qsl
        try:
            url = urlsplit((config or {}).get('url',''))
            if url.password:
                self.secrets.add(url.password)
            self.secrets.update(value for key,value in parse_qsl(url.query) if SECRET.search(key) and value)
        except ValueError:
            pass

    def learn(self,value,schema=None,root=None,depth=0):
        from .schema import resolve
        if depth>30:
            return
        root = schema if root is None else root
        schema = resolve(schema or {},root)
        if isinstance(value,dict):
            for key,item in value.items():
                prop = resolve(schema.get('properties',{}).get(key,{}),root)
                if SECRET.search(key) or prop.get('writeOnly') or prop.get('format')=='password':
                    if isinstance(item,str) and item:
                        self.secrets.add(item)
                self.learn(item,prop,root,depth+1)
        elif isinstance(value,list):
            for item in value:
                self.learn(item,schema.get('items',{}),root,depth+1)

    def clean(self,value,depth=0):
        if depth>30:
            return '[嵌套内容过深]'
        if isinstance(value,dict):
            return {str(k):('[已隐藏]' if SECRET.search(str(k)) else self.clean(v,depth+1)) for k,v in value.items()}
        if isinstance(value,(list,tuple)):
            return [self.clean(v,depth+1) for v in value[:1000]]
        if isinstance(value,str):
            if value.lstrip().startswith(('{','[')):
                try:
                    parsed = json.loads(value)
                    if isinstance(parsed,(dict,list)):
                        return json.dumps(self.clean(parsed,depth+1),ensure_ascii=False)
                except (ValueError,RecursionError):
                    pass
            for secret in sorted(self.secrets,key=len,reverse=True):
                value = value.replace(secret,'[已隐藏]')
            return value
        return value


def compact(value,depth=0):
    if depth>24:
        return '[嵌套内容过深]'
    if isinstance(value,dict):
        result = {}
        for key,item in value.items():
            if key in ('data','blob') and isinstance(item,str) and value.get('type') in ('image','audio'):
                result[key] = f'[二进制内容省略，{len(item)} 个 base64 字符]'
            elif key=='blob' and isinstance(item,str):
                result[key] = f'[二进制内容省略，{len(item)} 个字符]'
            else:
                result[key] = compact(item,depth+1)
        return result
    if isinstance(value,list):
        return [compact(item,depth+1) for item in value[:1000]]
    if isinstance(value,str) and len(value)>16000:
        return value[:16000]+'…[显示已截断]'
    return value


def fenced(value,limit=16000):
    text = json.dumps(compact(value),ensure_ascii=False,indent=2,default=str)
    if len(text)>limit:
        text = json.dumps({'preview':text[:limit],'truncated':True},ensure_ascii=False,indent=2)
    # JSON strings escape newlines, preventing nested executable Markdown fences.
    return '```json\n'+text+'\n```'


def label(value):
    text = html.escape(str(value)).replace('\n',' ').replace('\r',' ')
    return re.sub(r'([\\`*_{}\[\]()#+.!|>~-])',r'\\\1',text)


def markdown_report(server,operations,records,connection=None):
    counts = Counter(record['status'] for record in records)
    lines = ['# MCP 接口测试报告','',f'服务：{label(server)}',
             f'发现接口：{len(operations)}；本轮记录：{len(records)}。',
             '；'.join(label(k)+' '+str(v) for k,v in counts.items()) or '尚未执行测试。','',
             '“通过”表示协议、Schema 和已配置断言通过；未配置业务断言时不代表业务结果已验证。','']
    if records:
        lines += ['## 测试结果','','| 用例 / 接口 | 状态 | 耗时 ms | 说明 |','| --- | --- | ---: | --- |']
        for record in records[-1000:]:
            title = (record['case_title']+' / ' if record.get('case_title') else '')+record['name']
            lines.append('| '+ ' | '.join([label(title),label(record['status']),str(record.get('elapsed_ms',0)),label(record.get('message',''))[:260]])+' |')
        lines += ['','## 最近调用详情','', '最多显示最近 20 条详情，大型结果截断显示；断言使用完整响应。','']
        for record in records[-20:]:
            lines += ['### '+label(record.get('case_title') or record['name'])+' · '+label(record['status']),'',fenced(record),'']
    else:
        lines += ['## 接口目录','','| 类型 | 名称 | 必填参数 |','| --- | --- | --- |']
        for operation in operations:
            lines.append('| '+label(operation['kind'])+' | '+label(operation['name'])+' | '+label(', '.join(operation['inputSchema'].get('required',[])))+' |')
    if connection:
        lines += ['','## 连接信息','',fenced(connection,4000),'']
    return '\n'.join(lines)
