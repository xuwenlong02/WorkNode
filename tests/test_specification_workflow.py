"""Actual DOCX conversion and the feature lifecycle; no model or user project is touched."""
from contextlib import contextmanager
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock,Mock,patch
from zipfile import ZipFile

from core.ai_module import AIConfig
from core.ai_module.specification import bound_items,prepare_execution
from core.documents.importing import read_import
from core.documents.working_copy import SaveConflict
from core.project.product_documents import list_product_documents
from core.specifications.model import parse_requirements,parse_tasks
from core.specifications.store import SpecificationStore,step_key
from core.specifications.prompts import build_stage_prompt,build_execution_prompt,parse_run_result
from core.specifications.execution import accept_verification,record_execution,task_states

SPEC = '''# 共享连接

## 目标与范围
添加一次，各项目独立启用。

### FR-001 全局可见
要求：所有项目可见已添加的连接。
验收：项目 A 添加后，打开项目 B 能看到连接。
来源：需求说明.docx

### FR-002 独立启用
要求：项目 B 默认不勾选，项目 A 勾选不影响 B。
验收：切换两个项目，检查各自的勾选状态。
来源：需求说明.docx
'''
PLAN = '# 开发设计\n\n## 设计依据\nFR-001、FR-002\n\n## 职责\n共享连接定义，分项目保存启用状态。\n'
TASKS = '''# 开发任务

- [ ] T001 [FR-001] 实现全局目录；位置：src/catalog.py；验收：在另一个项目可见；依赖：无
- [ ] T002 [FR-002] 独立启用状态；位置：src/selection.py；验收：两个项目互不影响；依赖：T001
'''


def make_docx(path, *, image=False):
    """Minimal standards-based DOCX fixture consumed by the actual Mammoth package."""
    paragraph = '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>外部需求</w:t></w:r></w:p>'
    paragraph += '<w:p><w:r><w:t>连接应全局可见，按项目启用。</w:t></w:r></w:p>'
    paragraph += '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>需求</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>验收</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:p><w:r><w:t>跨项目可见</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>打开项目 B</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
    if image:
        paragraph += '<w:p><w:r><w:drawing><wp:inline><a:graphic><a:graphicData><pic:pic><pic:blipFill><a:blip r:embed="image1"/></pic:blipFill></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
    with ZipFile(path,'w') as doc:
        doc.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        doc.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        doc.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><w:body>'+paragraph+'</w:body></w:document>')
        doc.writestr('word/styles.xml','<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="Heading 1"/></w:style></w:styles>')
        rels = '<Relationship Id="styles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        if image:
            import base64
            doc.writestr('word/media/image.png',base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jxZkAAAAASUVORK5CYII='))
            rels += '<Relationship Id="image1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image.png"/>'
        doc.writestr('word/_rels/document.xml.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+rels+'</Relationships>')


@contextmanager
def prepared_feature():
    with tempfile.TemporaryDirectory() as folder:
        store = SpecificationStore(folder)
        feature = store.create('共享连接')
        store.save(feature,'requirements',SPEC,generated=True)
        store.approve(feature,'requirements')
        store.save(feature,'design',PLAN,generated=True)
        store.approve(feature,'design')
        store.save(feature,'tasks',TASKS,generated=True)
        yield store,feature


def receipt(context,token,status='passed',evidence=None):
    return '<!-- WB_SPEC_RESULT\n'+json.dumps(dict(run_token=token,tasks=[dict(id=key,status=status,
        conclusion='实际结论',evidence=evidence or []) for key in context['task_ids']]),ensure_ascii=False)+'\n-->'


class ImportTests(unittest.TestCase):
    def test_actual_docx_keeps_chinese_headings_table_images_and_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'别人给的需求.docx'
            make_docx(path,image=True)
            original = path.read_bytes()
            result = read_import(path)
            self.assertIn('# 外部需求',result.markdown)
            self.assertIn('| 需求 | 验收 |',result.markdown)
            self.assertIn('跨项目可见',result.markdown)
            self.assertIn('assets/image-1.png',result.markdown)
            self.assertEqual(len(result.assets),1)
            self.assertTrue(result.warnings)
            self.assertEqual(path.read_bytes(),original)
            store = SpecificationStore(folder)
            feature = store.create('导入')
            self.assertTrue(store.import_document(feature,result))
            self.assertFalse(store.import_document(feature,result))
            source = store.metadata(feature)['sources'][0]
            self.assertEqual((store.directory(feature)/source['original']).read_bytes(),original)
            self.assertTrue((store.directory(feature)/source['markdown']).is_file())

    def test_markdown_encoding_duplicates_and_empty_corrupt_files(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'需求.MD'
            path.write_bytes('# 中文需求\n\n保留正文。'.encode('gb18030'))
            self.assertIn('中文需求',read_import(path).markdown)
            path.write_bytes(b'')
            with self.assertRaises(ValueError):
                read_import(path)
            path = Path(folder)/'broken.docx'
            path.write_bytes(b'not a docx')
            with self.assertRaises(ValueError):
                read_import(path)

    def test_legacy_word_without_converter_has_actionable_message(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'old.doc'
            path.write_bytes(b'fixture')
            with patch('core.documents.importing.shutil.which',return_value=None),patch.object(Path,'is_file',return_value=False):
                with self.assertRaisesRegex(ValueError,'另存为 .docx'):
                    read_import(path)


class WorkflowTests(unittest.TestCase):
    def test_documents_share_product_paths_and_steps_are_project_isolated(self):
        with prepared_feature() as (store,feature),tempfile.TemporaryDirectory() as other:
            step = SimpleNamespace(level=2,title='实现连接',source_path=(1,2))
            store.bind(feature,step_key(step))
            self.assertEqual(store.bound(step_key(step)),feature)
            self.assertEqual(SpecificationStore(other).bound(step_key(step)),'')
            entries = list_product_documents(str(store.project),'requirements', directories=[str(store.directory(feature))])
            self.assertIn(str(store.path(feature,'requirements')), {entry.path for entry in entries})
            self.assertEqual(len(entries),len({entry.path for entry in entries}))
            context = store.execution_context(feature,['T001'])
            self.assertEqual([item['id'] for item in context['items']],['FR-001'])

    def test_changed_requirements_sources_and_design_invalidate_downstream(self):
        with prepared_feature() as (store,feature):
            context = store.execution_context(feature)
            store.save(feature,'requirements',SPEC.replace('独立启用','分开启用'))
            self.assertFalse(store.approved(feature,'requirements'))
            with self.assertRaises(ValueError):
                store.execution_context(feature)
            with self.assertRaises(ValueError):
                bound_items(context)
        with prepared_feature() as (store,feature):
            path = store.project/'新增需求.md'
            path.write_text('# 新增资料\n\n补充要求',encoding='utf-8')
            store.import_document(feature,read_import(path))
            self.assertFalse(store.approved(feature,'requirements'))
            with self.assertRaises(ValueError):
                store.execution_context(feature)

    def test_background_result_cannot_overwrite_a_new_document_version(self):
        with prepared_feature() as (store,feature):
            snapshot = store.snapshot(feature)
            store.save(feature,'requirements',SPEC.replace('全局可见','全局展示'))
            with self.assertRaises(SaveConflict):
                store.save(feature,'requirements',SPEC,snapshot=snapshot,generated=True)
            self.assertIn('全局展示',store.read(feature,'requirements')[0])

    def test_task_coverage_dependencies_and_unknown_requirements_are_checked(self):
        requirements = parse_requirements(SPEC)
        for text in (TASKS.replace('FR-002','FR-999'),TASKS.splitlines()[0]+'\n'+TASKS.splitlines()[2],
                     TASKS.replace('依赖：无','依赖：T002')):
            with self.subTest(text=text),self.assertRaises(ValueError):
                parse_tasks(text,requirements)

    def test_missing_prerequisite_is_not_silently_executed(self):
        with prepared_feature() as (store,feature):
            with self.assertRaisesRegex(ValueError,'依赖'):
                build_execution_prompt(store,feature,['T002'])

    def test_stop_missing_receipt_foreign_receipt_and_empty_success_never_complete_tasks(self):
        with prepared_feature() as (store,feature):
            context = store.execution_context(feature,['T001'])
            for result,cancelled in [('',False),(receipt(context,'other'),False),(receipt(context,'token'),True)]:
                record = record_execution(store,feature,context=context,token='token',result=result,cancelled=cancelled)
                self.assertEqual(record['state'],'incomplete')
            self.assertNotIn('已验收',task_states(store,feature).values())

    def test_reported_pass_requires_explicit_acceptance_and_current_evidence(self):
        with prepared_feature() as (store,feature):
            evidence = store.project/'test.log'
            evidence.write_text('test passed',encoding='utf-8')
            context = store.execution_context(feature,['T001'])
            record_execution(store,feature,context=context,token='token',verification=True,
                result=receipt(context,'token',evidence=['test.log']))
            self.assertEqual(task_states(store,feature)['T001'],'AI 报告通过')
            accept_verification(store,feature,['T001'],'人工核对通过')
            self.assertEqual(task_states(store,feature)['T001'],'已验收')
            evidence.write_text('changed',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'证据已变化'):
                accept_verification(store,feature,['T001'],'再次确认')

    def test_new_cancelled_verification_invalidates_previous_pass_for_acceptance(self):
        with prepared_feature() as (store,feature):
            context = store.execution_context(feature,['T001'])
            record_execution(store,feature,context=context,token='a',verification=True,result=receipt(context,'a'))
            record_execution(store,feature,context=context,token='b',verification=True,result='',cancelled=True)
            with self.assertRaises(ValueError):
                accept_verification(store,feature,['T001'],'不能使用旧结果')

    def test_changed_implementation_invalidates_verified_report(self):
        with prepared_feature() as (store,feature):
            target = store.project/'src/catalog.py'
            target.parent.mkdir()
            target.write_text('version=1',encoding='utf-8')
            context = store.execution_context(feature,['T001'])
            record_execution(store,feature,context=context,token='a',verification=True,result=receipt(context,'a'))
            target.write_text('version=2',encoding='utf-8')
            with self.assertRaises(ValueError):
                accept_verification(store,feature,['T001'],'不能使用旧代码的验证')

    def test_upstream_lean_prompts_are_used_and_imports_are_attached(self):
        with prepared_feature() as (store,feature):
            path = store.project/'原始需求.md'
            path.write_text('# 原始需求\n必须逐项目启用',encoding='utf-8')
            store.import_document(feature,read_import(path))
            prompt = build_stage_prompt(store,feature,'requirements')
            self.assertIn('Create a specification',prompt)
            self.assertIn('必须逐项目启用',prompt)
            self.assertIn('FR-001',prompt)


class BoundSpecificationTests(unittest.IsolatedAsyncioTestCase):
    async def test_bound_review_reuses_stable_ids_without_an_extra_model_call(self):
        with prepared_feature() as (store,feature):
            context = store.execution_context(feature,['T001'])
            bridge = SimpleNamespace(configure=Mock(),review=AsyncMock(return_value={'items':[dict(id='FR-001',action='accept')]}))
            client = SimpleNamespace(_cancelled=False,_request_user_stop=Mock(),_run_with_sdk=AsyncMock())
            config = AIConfig(spec_review_enabled=True,specification_context=context,max_turns=10,max_budget_usd=1)
            prompt,resolved = await prepare_execution(client,'implement',config,lambda *_:None,lambda *_:None,bridge,None)
            client._run_with_sdk.assert_not_awaited()
            self.assertIn('FR-001',prompt)
            self.assertEqual(resolved.max_turns,10)
            self.assertEqual(resolved.max_budget_usd,1)

    async def test_document_changed_during_review_prevents_execution(self):
        with prepared_feature() as (store,feature):
            context = store.execution_context(feature,['T001'])
            async def review(*_):
                store.path(feature,'design').write_text(PLAN+'\nchanged',encoding='utf-8')
                return {'items':[dict(id='FR-001',action='accept')]}
            bridge = SimpleNamespace(configure=Mock(),review=review)
            client = SimpleNamespace(_cancelled=False,_request_user_stop=Mock(),_run_with_sdk=AsyncMock())
            with self.assertRaisesRegex(ValueError,'已变化'):
                await prepare_execution(client,'implement',AIConfig(specification_context=context),lambda *_:None,None,bridge,None)


if __name__=='__main__':
    unittest.main()
