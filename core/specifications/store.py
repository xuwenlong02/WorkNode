"""Versioned feature artifacts; disk Markdown is the single document authority."""
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import uuid

from filelock import FileLock
from core.documents.working_copy import atomic_write, read_revision, SaveConflict
from core.ai_module.path_utils import resolved_path
from .model import clean_markdown, parse_requirements, parse_tasks
from .presets import builtin_preset, validate_preset, preset_digest, stage_instructions

DOCUMENTS = {'requirements':'spec.md','design':'plan.md','tasks':'tasks.md',
             'verification':'verification.md','artifacts':'delivery.md'}


def step_key(step):
    return json.dumps([step.level,step.title,list(step.source_path or ())],ensure_ascii=False)


class SpecificationStore:
    def __init__(self, project_dir):
        self.project = resolved_path(project_dir)
        self.registry = self.project/'.worknode/specifications/index.json'

    def _index(self):
        if not self.registry.exists():
            return {'version':1,'features':[],'bindings':{}}
        data = json.loads(self.registry.read_text(encoding='utf-8'))
        if data.get('version')!=1 or not isinstance(data.get('features'),list) or not isinstance(data.get('bindings'),dict):
            raise ValueError('规格索引格式不正确')
        return data

    @contextmanager
    def locked(self):
        self.registry.parent.mkdir(parents=True,exist_ok=True)
        with FileLock(str(self.registry)+'.lock',timeout=5):
            yield

    @staticmethod
    def _write_json(path, data):
        path.parent.mkdir(parents=True,exist_ok=True)
        atomic_write(str(path),(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode('utf-8'),read_revision(str(path))[1])

    def directory(self, feature):
        if not re.fullmatch(r'wn-[a-f0-9]{12}',str(feature)):
            raise ValueError('无效的功能编号')
        folder = resolved_path(self.project/'specs'/feature)
        if not folder.is_relative_to(self.project) or folder.parent != resolved_path(self.project/'specs') or folder.name!=feature:
            raise ValueError('功能目录超出当前项目')
        return folder

    def path(self, feature, kind):
        path = resolved_path(self.directory(feature)/DOCUMENTS[kind])
        if not path.is_relative_to(self.directory(feature)):
            raise ValueError('规格文档路径超出当前功能')
        return path

    def features(self):
        return [dict(item) for item in self._index()['features']]

    def create(self, title, preset=None):
        title = str(title).strip()
        if not title or len(title)>160:
            raise ValueError('请填写 1–160 字的功能名称')
        feature = 'wn-'+uuid.uuid4().hex[:12]
        with self.locked():
            folder = self.directory(feature)
            folder.mkdir(parents=True)
            self._write_json(folder/'template.json',dict(preset=validate_preset(preset or builtin_preset()),selection=uuid.uuid4().hex))
            self._write_json(folder/'feature.json',dict(id=feature,title=title,sources=[],approved={},generated={}))
            index = self._index()
            index['features'].append(dict(id=feature,title=title))
            self._write_json(self.registry,index)
        return feature

    def template_path(self, feature):
        path = resolved_path(self.directory(feature)/'template.json')
        if not path.is_relative_to(self.directory(feature)):
            raise ValueError('流程模板路径超出当前功能')
        return path

    def template(self, feature):
        path = self.template_path(feature)
        if not path.exists():  # Features created before template selection used Lean.
            return builtin_preset()
        return validate_preset(json.loads(path.read_text(encoding='utf-8'))['preset'])

    def apply_template(self, feature, preset):
        preset = validate_preset(preset)
        with self.locked():
            if preset_digest(self.template(feature))==preset_digest(preset):
                return False
            self._write_json(self.template_path(feature),dict(preset=preset,selection=uuid.uuid4().hex))
            meta = self.metadata(feature)
            meta['approved'] = {}
            self._write_json(self.directory(feature)/'feature.json',meta)
        return True

    def metadata(self, feature):
        path = resolved_path(self.directory(feature)/'feature.json')
        if not path.is_relative_to(self.directory(feature)):
            raise ValueError('功能元数据路径超出当前功能')
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('id')!=feature:
            raise ValueError('功能元数据与目录不一致')
        return data

    def read(self, feature, kind):
        data, digest = read_revision(str(self.path(feature,kind)))
        return data.decode('utf-8-sig'), digest

    def snapshot(self, feature):
        folder = self.directory(feature)
        paths = [folder/'feature.json', self.template_path(feature), *(self.path(feature,kind) for kind in DOCUMENTS)]
        for source in self.metadata(feature)['sources']:
            path = resolved_path(folder/source['markdown'])
            if not path.is_relative_to(folder):
                raise ValueError('参考资料路径超出当前功能')
            paths.append(path)
        return {str(path):read_revision(str(path))[1] for path in paths}

    @staticmethod
    def assert_snapshot(snapshot):
        if any(read_revision(path)[1]!=digest for path,digest in snapshot.items()):
            raise SaveConflict('需求、设计或资料已变化，本次结果未覆盖新版本。请刷新后重新执行。')

    def save(self, feature, kind, text, *, expected=None, snapshot=None, generated=False):
        text = clean_markdown(text)
        if kind=='requirements':
            parse_requirements(text)
        if kind=='tasks':
            parse_tasks(text,parse_requirements(self.read(feature,'requirements')[0]))
        with self.locked():
            if snapshot is not None:
                self.assert_snapshot(snapshot)
            path = self.path(feature,kind)
            baseline = expected if expected is not None else read_revision(str(path))[1]
            digest = atomic_write(str(path),text.encode('utf-8'),baseline)
            meta = self.metadata(feature)
            meta['generated'][kind] = {'inputs':self.input_revisions(feature,kind),'output':digest,'ai':generated}
            self._write_json(self.directory(feature)/'feature.json',meta)
        return digest

    def input_revisions(self, feature, kind):
        inputs = {'requirements':(), 'design':('requirements',), 'tasks':('requirements','design'),
                  'verification':('requirements','design','tasks'), 'artifacts':('requirements','design','tasks','verification')}
        result = {key:self.read(feature,key)[1] for key in inputs[kind]}
        if kind=='requirements':
            result = {source['markdown']:read_revision(str(self.directory(feature)/source['markdown']))[1]
                      for source in self.metadata(feature)['sources']}
        template_revision = read_revision(str(self.template_path(feature)))[1]
        if template_revision!='missing':
            result['@template'] = template_revision
        return result

    def current(self, feature, kind):
        text, digest = self.read(feature,kind)
        if not text:
            return False
        generated = self.metadata(feature)['generated'].get(kind)
        return bool(generated and generated['inputs']==self.input_revisions(feature,kind))

    def approve(self, feature, kind):
        if kind not in ('requirements','design'):
            raise ValueError('仅需求和设计需要确认基线')
        with self.locked():
            text,digest = self.read(feature,kind)
            if not text:
                raise ValueError('请先生成或保存文档')
            if kind=='requirements':
                parse_requirements(text)
                if re.search(r'NEEDS CLARIFICATION|\[待确认\]',text,re.I):
                    raise ValueError('请先处理标记为「[待确认]」的问题，再确认需求')
            elif not self.approved(feature,'requirements') or not self.current(feature,'design'):
                raise ValueError('需求已变化，请先确认需求并更新设计')
            meta = self.metadata(feature)
            meta['approved'][kind] = digest
            self._write_json(self.directory(feature)/'feature.json',meta)

    def approved(self, feature, kind):
        digest = self.read(feature,kind)[1]
        return (digest!='missing' and self.current(feature,kind)
                and self.metadata(feature)['approved'].get(kind)==digest)

    def import_document(self, feature, imported):
        with self.locked():
            meta = self.metadata(feature)
            if any(source['digest']==imported.digest for source in meta['sources']):
                return False
            folder = self.directory(feature)/'sources'/imported.digest[:16]
            if not resolved_path(folder).is_relative_to(self.directory(feature)):
                raise ValueError('参考资料目录超出当前功能')
            folder.mkdir(parents=True,exist_ok=True)
            # Source names are retained in metadata; fixed destinations prevent traversal.
            suffix = Path(imported.name).suffix.lower()
            atomic_write(str(folder/('original'+suffix)),imported.original,read_revision(str(folder/('original'+suffix)))[1])
            atomic_write(str(folder/'source.md'),imported.markdown.encode('utf-8'),read_revision(str(folder/'source.md'))[1])
            for name,content in imported.assets.items():
                target = resolved_path(folder/'assets'/name)
                if not target.is_relative_to(resolved_path(folder)):
                    raise ValueError('无效的资料附件路径')
                target.parent.mkdir(parents=True,exist_ok=True)
                atomic_write(str(target),content,read_revision(str(target))[1])
            meta['sources'].append(dict(name=imported.name,digest=imported.digest,
                markdown=(folder/'source.md').relative_to(self.directory(feature)).as_posix(),
                original=(folder/('original'+suffix)).relative_to(self.directory(feature)).as_posix(),
                warnings=list(imported.warnings)))
            self._write_json(self.directory(feature)/'feature.json',meta)
        return True

    def bind(self, feature, key):
        self.metadata(feature)
        with self.locked():
            index = self._index()
            index['bindings'][key] = feature
            self._write_json(self.registry,index)

    def bound(self, key):
        return self._index()['bindings'].get(key,'')

    def execution_context(self, feature, task_ids=None):
        for kind in ('requirements','design'):
            if not self.approved(feature,kind):
                raise ValueError('请先确认最新的需求和设计')
        if not self.current(feature,'design') or not self.current(feature,'tasks'):
            raise ValueError('需求或设计已变化，请重新生成设计/任务后执行')
        requirements = parse_requirements(self.read(feature,'requirements')[0])
        tasks = parse_tasks(self.read(feature,'tasks')[0],requirements)
        selected = set(task_ids) if task_ids is not None else {task.id for task in tasks}
        if not selected or selected-{task.id for task in tasks}:
            raise ValueError('请至少选择一项有效任务')
        refs = {ref for task in tasks if task.id in selected for ref in task.requirements}
        source_paths = []
        for task in tasks:
            if task.id not in selected:
                continue
            location = re.search(r'位置\s*[：:]\s*([^；;]+)',task.title)
            if location:
                for value in re.split(r'[,，、]',location[1]):
                    path = resolved_path(self.project/value.strip().strip('`'))
                    if path.is_relative_to(self.project) and not path.is_dir():
                        source_paths.append(str(path))
        return dict(feature_id=feature,title=self.metadata(feature)['title'],
            revision=self.read(feature,'requirements')[1],
            items=[asdict(item) for item in requirements if item.id in refs],
            task_ids=[task.id for task in tasks if task.id in selected],
            source_paths=list(dict.fromkeys(source_paths)),
            documents=[dict(path=str(self.path(feature,kind)),revision=self.read(feature,kind)[1])
                       for kind in ('requirements','design','tasks')],
            policy_document=dict(path=str(self.template_path(feature)),revision=read_revision(str(self.template_path(feature)))[1]),
            workflow_policy=stage_instructions(self.template(feature),'develop',reference=False))

    def record_run(self, feature, record):
        with self.locked():
            record = {**record,'recorded_at':datetime.now(timezone.utc).isoformat()}
            path = self.directory(feature)/'runs'/(uuid.uuid4().hex+'.json')
            self._write_json(path,record)
        return path

    def runs(self, feature):
        folder = self.directory(feature)/'runs'
        return sorted((json.loads(path.read_text(encoding='utf-8')) for path in folder.glob('*.json')),
                      key=lambda row:row['recorded_at'])

    def document_entries(self, kind):
        if kind not in DOCUMENTS:
            return []
        return [(item['title'],self.path(item['id'],kind)) for item in self.features()
                if self.path(item['id'],kind).is_file()]

    def feature_for_path(self, path):
        if not path:
            return ''
        target = resolved_path(path)
        for feature in self.features():
            if target.parent==self.directory(feature['id']) and target.name in DOCUMENTS.values():
                return feature['id']
        return ''
