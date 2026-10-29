"""JSON Schema validation and conservative argument suggestions."""
from copy import deepcopy
from jsonschema import validators
from referencing import Registry


def validator(schema):
    cls = validators.validator_for(schema)
    cls.check_schema(schema)
    # External references require an explicitly supplied schema, never a fetch.
    return cls(schema,registry=Registry())


def check_arguments(schema,arguments):
    if not isinstance(arguments,dict):
        return ['参数必须是 JSON 对象']
    try:
        return [('/'+'/'.join(map(str,error.absolute_path))+': '+error.message)
                for error in list(validator(schema).iter_errors(arguments))[:12]]
    except Exception as exc:
        return ['Schema 无法校验：'+str(exc)]


def resolve(schema,root=None,depth=0):
    root = schema if root is None else root
    if not isinstance(schema,dict) or depth>20:
        return {}
    if '$ref' in schema:
        ref = schema['$ref']
        if not isinstance(ref,str) or not ref.startswith('#/'):
            return schema
        value = root
        try:
            for key in ref[2:].split('/'):
                value = value[key.replace('~1','/').replace('~0','~')]
            return {**resolve(value,root,depth+1),**{k:v for k,v in schema.items() if k!='$ref'}}
        except (KeyError,TypeError):
            return schema
    if 'allOf' in schema:
        merged = {k:v for k,v in schema.items() if k!='allOf'}
        for part in schema['allOf']:
            part = resolve(part,root,depth+1)
            for key,value in part.items():
                if key not in ('properties','required'):
                    merged.setdefault(key,value)
            merged['properties'] = {**merged.get('properties',{}),**part.get('properties',{})}
            merged['required'] = list(dict.fromkeys(merged.get('required',[])+part.get('required',[])))
        return merged
    return schema


def control_schema(schema,root=None):
    """Project nullable primitive unions to one control, retaining real validation."""
    prop = dict(resolve(schema,root))
    for keyword in ('anyOf','oneOf'):
        branches = [resolve(item,root) for item in prop.get(keyword,[])]
        real = [item for item in branches if item.get('type')!='null']
        if len(real)==1 and len(branches)==2:
            prop = {**real[0],**{key:value for key,value in prop.items() if key!=keyword}}
            prop['_nullable'] = True
    kind = prop.get('type')
    if isinstance(kind,list) and 'null' in kind and len(kind)==2:
        prop['type'] = next(item for item in kind if item!='null')
        prop['_nullable'] = True
    return prop


def parameter_help(prop,required=False):
    """One presentation of schema requirements for forms and usage guidance."""
    import json
    lines = [str(prop.get('description') or '服务未提供参数说明。')]
    kind = prop.get('type') or ('object' if 'properties' in prop else '见接口定义')
    lines.append(('必填' if required else '可选，未勾选时不发送')+'；类型：'+str(kind))
    if prop.get('_nullable'):
        lines.append('允许 null；勾选 null 表示发送空值，与省略参数不同')
    labels = {'enum':'可选值','const':'固定值','default':'默认值','examples':'示例',
              'minimum':'最小值（含）','maximum':'最大值（含）','exclusiveMinimum':'必须大于',
              'exclusiveMaximum':'必须小于','multipleOf':'数值步长','minLength':'最少字符数',
              'maxLength':'最多字符数','pattern':'匹配表达式','format':'格式',
              'minItems':'最少元素数','maxItems':'最多元素数','uniqueItems':'元素不得重复'}
    for key,label in labels.items():
        if key in prop:
            lines.append(label+'：'+json.dumps(prop[key],ensure_ascii=False))
    if kind=='array' and 'items' in prop:
        lines.append('元素定义：'+json.dumps(prop['items'],ensure_ascii=False))
    return '\n'.join(lines)


_MISSING = object()


def suggested_arguments(schema):
    """Use actual defaults/examples/constants; do not invent paths or identifiers."""
    def sample(part,depth=0):
        if depth>12:
            return _MISSING
        part = resolve(part,schema)
        for key in ('default','const'):
            if key in part:
                return deepcopy(part[key])
        if part.get('examples'):
            return deepcopy(part['examples'][0])
        if part.get('enum'):
            return deepcopy(part['enum'][0])
        if part.get('type')=='object' or 'properties' in part:
            result = {}
            for name,prop in part.get('properties',{}).items():
                value = sample(prop,depth+1)
                if value is not _MISSING:
                    result[name] = value
            return result if result or depth==0 else _MISSING
        return _MISSING
    result = sample(schema)
    return result if isinstance(result,dict) else {}


def validate_definition(operation):
    validator(operation['inputSchema'])
    if operation.get('outputSchema') is not None:
        validator(operation['outputSchema'])


def pointer(value,path):
    if path=='':
        return value
    if not isinstance(path,str) or not path.startswith('/'):
        raise ValueError('JSON Pointer 应为空或以 / 开头')
    for key in path[1:].split('/'):
        key = key.replace('~1','/').replace('~0','~')
        value = value[int(key)] if isinstance(value,list) else value[key]
    return value


def _json_equal(left,right):
    """JSON booleans differ from numbers, including inside objects and arrays."""
    if isinstance(left,bool) or isinstance(right,bool):
        return type(left) is type(right) and left==right
    if isinstance(left,dict) and isinstance(right,dict):
        return left.keys()==right.keys() and all(_json_equal(left[key],right[key]) for key in left)
    if isinstance(left,list) and isinstance(right,list):
        return len(left)==len(right) and all(_json_equal(a,b) for a,b in zip(left,right))
    return left==right


def assert_result(result,expect):
    if not isinstance(expect,dict) or set(expect)-{'isError','contains','json'}:
        raise ValueError('断言支持 isError、contains、json')
    expected_error = expect.get('isError',False)
    if not isinstance(expected_error,bool):
        raise ValueError('isError 必须为布尔值')
    failures = []
    if bool(result.get('isError',False)) != expected_error:
        failures.append('isError 与预期不一致')
    contains = expect.get('contains',[])
    if isinstance(contains,str):
        contains = [contains]
    if not isinstance(contains,list) or any(not isinstance(t,str) for t in contains):
        raise ValueError('contains 必须为字符串或字符串数组')
    import json
    text = json.dumps(result,ensure_ascii=False)
    for word in contains:
        if word not in text:
            failures.append('返回值未包含指定文本')
    checks = expect.get('json',[])
    if not isinstance(checks,list):
        raise ValueError('json 必须为断言数组')
    for check in checks:
        if (not isinstance(check,dict) or not {'pointer','equals'}<=set(check)
                or set(check)-{'pointer','equals','source','index'}):
            raise ValueError('每条 json 断言需要 pointer 和 equals')
        source = check.get('source','raw')
        index = check.get('index',0)
        path = check['pointer']
        if not isinstance(path,str) or (path and not path.startswith('/')):
            raise ValueError('JSON Pointer 应为空或以 / 开头的字符串')
        if source not in ('raw','text') or isinstance(index,bool) or not isinstance(index,int) or index<0:
            raise ValueError('json 断言 source 应为 raw/text，index 应为非负整数')
        try:
            value = result
            if source=='text':
                item = result['content'][index]
                if item.get('type')!='text':
                    raise ValueError('该内容块不是文本')
                value = json.loads(item['text'])
            if not _json_equal(pointer(value,check['pointer']),check['equals']):
                failures.append('JSON Pointer 值与预期不一致：'+check['pointer'])
        except (KeyError,IndexError,TypeError,ValueError):
            failures.append('JSON Pointer 不存在或格式错误：'+str(check.get('pointer')))
    return failures
