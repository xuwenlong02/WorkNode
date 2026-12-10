"""Reusable template sets; feature snapshots insulate running work from catalog edits."""
from copy import deepcopy
import json
from pathlib import Path
import re
import uuid

from filelock import FileLock
from jsonschema import Draft202012Validator

from core.documents.working_copy import atomic_write, read_revision, revision
from .contracts import COMMON_POLICY, RULES
from config.runtime_paths import state_dir

STAGES = [('requirements','需求'),('design','设计'),('tasks','任务'),
          ('develop','开发'),('verification','验证'),('artifacts','产出')]
UPSTREAM = Path(__file__).with_name('upstream')
MAX_BYTES = 500_000
TEXT = {'type':'string','minLength':1,'maxLength':20_000}
STAGE_SCHEMA = {'type':'object','additionalProperties':False,
    'required':['summary','output','instructions','outline','reference'],
    'properties':{key:TEXT for key in ('summary','output','instructions','outline')}
                 | {'reference':{'type':'string','maxLength':70_000}}}
SCHEMA = {'type':'object','additionalProperties':False,
    'required':['schema_version','id','name','version','summary','suitable','traits','policy','stages'],
    'properties':{
        'schema_version':{'const':1},'id':{'type':'string','pattern':r'^(lean|standard|custom-[a-f0-9]{12})$'},
        'name':{'type':'string','minLength':1,'maxLength':80},
        'version':{'type':'string','minLength':1,'maxLength':40},
        'summary':{'type':'string','minLength':1,'maxLength':800},
        'suitable':{'type':'string','minLength':1,'maxLength':800},
        'traits':{'type':'array','minItems':1,'maxItems':8,
                  'items':{'type':'string','minLength':1,'maxLength':80}},
        'policy':TEXT,
        'stages':{'type':'object','additionalProperties':False,
                  'required':[key for key,_ in STAGES],
                  'properties':{key:STAGE_SCHEMA for key,_ in STAGES}}}}
VALIDATOR = Draft202012Validator(SCHEMA)


def validate_preset(value):
    errors = sorted(VALIDATOR.iter_errors(value),key=lambda e:str(list(e.path)))
    if errors:
        error = errors[0]
        raise ValueError('模板格式不正确（'+'.'.join(map(str,error.path))+'）：'+error.message)
    if any(not value[key].strip() for key in ('name','version','summary','suitable','policy')) or any(
            not stage[key].strip() for stage in value['stages'].values()
            for key in ('summary','output','instructions','outline')):
        raise ValueError('模板名称、特点和各阶段要求不能只包含空白')
    if len(json.dumps(value,ensure_ascii=False).encode('utf-8'))>MAX_BYTES:
        raise ValueError('模板不能超过 500 KB')
    return deepcopy(value)


def preset_digest(value):
    return revision(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8'))


def builtin_preset(key='lean'):
    path = Path(__file__).with_name('templates')/(key+'.json')
    if key not in ('lean','standard'):
        raise ValueError('未知的内置模板')
    value = json.loads(path.read_text(encoding='utf-8'))
    commands = {'requirements':'specify','design':'plan','tasks':'tasks','develop':'implement', 'verification':'converge'}
    core = {'requirements':'spec','design':'plan','tasks':'tasks'}
    for kind,stage in value['stages'].items():
        references = []
        if kind in commands:
            references.append((UPSTREAM/(commands[kind]+'.md')).read_text(encoding='utf-8'))
        if key=='standard' and kind in core:
            references.append((UPSTREAM/'standard'/(core[kind]+'-template.md')).read_text(encoding='utf-8'))
        stage['reference'] = '\n\n'.join(references)
    return validate_preset(value)


class PresetCatalog:
    """Application-wide custom templates, using the same shared root as AI presets."""
    def __init__(self,root=None):
        self.root = Path(root) if root is not None else state_dir() / 'specification_templates'

    def entries(self):
        entries = [builtin_preset(key) for key in ('lean','standard')]
        # A broken custom file must not hide the two built-ins or other templates.
        self.errors = []
        for path in sorted(self.root.glob('custom-*.json')):
            try:
                value = self.read_file(path)
                if value['id']!=path.stem:
                    raise ValueError('模板编号与文件不一致')
                entries.append(value)
            except (OSError,ValueError) as exc:
                self.errors.append(path.name+'：'+str(exc))
        return entries

    @staticmethod
    def read_file(path):
        path = Path(path)
        if path.stat().st_size>MAX_BYTES:
            raise ValueError('模板不能超过 500 KB')
        return validate_preset(json.loads(path.read_text(encoding='utf-8-sig')))

    def get(self,key):
        if key in ('lean','standard'):
            return builtin_preset(key)
        if not isinstance(key,str) or not re.fullmatch(r'custom-[a-f0-9]{12}',key):
            raise ValueError('无效的模板编号')
        return self.read_file(self.root/(key+'.json'))

    @staticmethod
    def clone(value):
        result = validate_preset(value)
        result.update(id='custom-'+uuid.uuid4().hex[:12],name=value['name'][:75]+' · 副本',version='1')
        return result

    def save(self,value,*,expected='missing'):
        value = validate_preset(value)
        if not value['id'].startswith('custom-'):
            raise ValueError('内置模板只读，请先复制为自定义模板')
        self.root.mkdir(parents=True,exist_ok=True)
        with FileLock(str(self.root/'.catalog.lock'),timeout=5):
            path = self.root/(value['id']+'.json')
            return atomic_write(str(path),(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8'),expected)

    def import_file(self,path):
        value = self.clone(self.read_file(path))
        value['name'] = value['name'].removesuffix(' · 副本')
        self.save(value)
        return value

    @staticmethod
    def export_file(value,path):
        value = validate_preset(value)
        return atomic_write(str(path),(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode('utf-8'),read_revision(str(path))[1])


def stage_instructions(preset,kind,*,reference=True):
    """The preview and both document/development runners share this exact resolver."""
    stage = preset['stages'][kind]
    parts = [f"流程模板：{preset['name']} · {preset['version']}",COMMON_POLICY,
             '整套流程规则：\n'+preset['policy'],stage['instructions'],
             '本阶段产出结构（示例占位内容须替换为实际内容）：\n'+stage['outline']]
    if reference and stage['reference']:
        parts += ['上游模板/命令仅供流程和内容参考；目录、稳定编号、单文档保存与进度回执以宿主约束为准：\n'+stage['reference']]
    if kind == 'verification':
        parts += ['Converge 宿主适配：只借用意图清单、代码证据和缺口分类方法；'
                  '使用宿主提供的规格、设计和所选任务，不运行上游定位脚本、扩展 hook 或交接命令。'
                  '不追加、重排或勾选 tasks.md，不直接补代码；缺口写入所选任务回执的结论，'
                  '后续待办由用户通过规格开发流程确认。实际验证与证据要求以本次宿主任务为准。']
    if kind in RULES:
        parts += ['宿主必需的文档格式：\n'+RULES[kind]]
    return '\n\n'.join(parts)
