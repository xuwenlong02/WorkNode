"""Template selection governs all stages, remains frozen, and invalidates old evidence."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from core.ai_module.specification import bound_context_text,bound_items
from core.documents.working_copy import SaveConflict,read_revision
from core.specifications.presets import (PresetCatalog,STAGES,builtin_preset,preset_digest,
                                         stage_instructions,validate_preset)
from core.specifications.store import SpecificationStore
from core.specifications.prompts import build_stage_prompt,build_execution_prompt
from core.specifications.execution import context_is_current,record_execution,task_states
from tests.test_specification_workflow import SPEC,PLAN,TASKS,prepared_feature,receipt


def custom_preset():
    value = PresetCatalog.clone(builtin_preset('standard'))
    value['name'] = '团队开发约定'
    value['policy'] = '团队共同约定：仅报告有证据的结论。'
    for kind,_ in STAGES:
        value['stages'][kind]['instructions'] += '\n团队阶段约定：'+kind
        value['stages'][kind]['outline'] += '\n## 团队产出：'+kind+'\n'
    return value


class TemplateTests(unittest.TestCase):
    def test_builtins_are_real_distinct_template_sets_with_all_six_stages(self):
        lean,standard = builtin_preset(),builtin_preset('standard')
        self.assertNotEqual(preset_digest(lean),preset_digest(standard))
        self.assertEqual(set(standard['stages']),{key for key,_ in STAGES})
        self.assertIn('User Scenarios & Testing',standard['stages']['requirements']['reference'])
        self.assertNotIn('User Scenarios & Testing',lean['stages']['requirements']['reference'])
        self.assertIn('Technical Context',standard['stages']['design']['reference'])
        for key,_ in STAGES:
            self.assertIn(standard['stages'][key]['instructions'],stage_instructions(standard,key))

    def test_catalog_clone_import_export_and_shared_visibility(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = PresetCatalog(Path(folder)/'shared')
            value = custom_preset()
            catalog.save(value)
            other_project_catalog = PresetCatalog(catalog.root)
            self.assertEqual(other_project_catalog.get(value['id']),value)
            exported = Path(folder)/'team.json'
            catalog.export_file(value,exported)
            imported = other_project_catalog.import_file(exported)
            self.assertNotEqual(imported['id'],value['id'])
            self.assertEqual(imported['stages'],value['stages'])
            self.assertEqual(len(catalog.entries()),4)
            with self.assertRaises(ValueError):
                catalog.save(builtin_preset())

    def test_custom_save_conflict_retains_newer_version(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = PresetCatalog(folder)
            value = custom_preset()
            baseline = catalog.save(value)
            newer = deepcopy(value)
            newer['summary'] = '其他窗口保存的新版本'
            catalog.save(newer,expected=baseline)
            value['summary'] = '旧窗口修改'
            with self.assertRaises(SaveConflict):
                catalog.save(value,expected=baseline)
            self.assertEqual(catalog.get(value['id'])['summary'],newer['summary'])

    def test_invalid_or_oversized_import_is_rejected_and_does_not_hide_builtins(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = PresetCatalog(folder)
            path = Path(folder)/'custom-123456abcdef.json'
            value = custom_preset()
            del value['stages']['verification']
            path.write_text(json.dumps(value),encoding='utf-8')
            with self.assertRaises(ValueError):
                catalog.import_file(path)
            self.assertEqual(len(catalog.entries()),2)
            self.assertTrue(catalog.errors)
            path.write_bytes(b' ' * 500_001)
            with self.assertRaises(ValueError):
                catalog.import_file(path)
            with self.assertRaises(ValueError):
                catalog.get('../escape')
            value = custom_preset()
            value['stages']['develop']['instructions'] = '   '
            with self.assertRaises(ValueError):
                validate_preset(value)

    def test_custom_selection_controls_documents_development_verification_and_bound_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            store = SpecificationStore(folder)
            value = custom_preset()
            feature = store.create('按团队模板开发',value)
            for kind,body in (('requirements',SPEC),('design',PLAN),('tasks',TASKS)):
                prompt = build_stage_prompt(store,feature,kind)
                self.assertIn('团队阶段约定：'+kind,prompt)
                self.assertIn('团队产出：'+kind,prompt)
                store.save(feature,kind,body)
                if kind!='tasks':
                    store.approve(feature,kind)
            for verification in (False,True):
                prompt,context,_ = build_execution_prompt(store,feature,['T001'],verification=verification)
                kind = 'verification' if verification else 'develop'
                self.assertIn('团队阶段约定：'+kind,prompt)
                self.assertIn('团队阶段约定：'+kind,bound_context_text(context))
                self.assertIn('团队共同约定',prompt)
            self.assertIn('团队阶段约定：artifacts',build_stage_prompt(store,feature,'artifacts'))

    def test_switch_invalidates_baselines_late_documents_and_inflight_reports(self):
        with prepared_feature() as (store,feature):
            prompt,context,token = build_execution_prompt(store,feature,['T001'])
            record_execution(store,feature,context=context,token=token,result=receipt(context,token))
            self.assertEqual(task_states(store,feature)['T001'],'AI 报告通过')
            snapshot = store.snapshot(feature)
            original = store.read(feature,'requirements')[0]
            store.apply_template(feature,builtin_preset('standard'))
            self.assertEqual(store.read(feature,'requirements')[0],original)
            self.assertFalse(store.current(feature,'requirements'))
            self.assertFalse(store.approved(feature,'requirements'))
            self.assertFalse(store.approved(feature,'design'))
            self.assertFalse(context_is_current(context))
            self.assertEqual(task_states(store,feature),{})
            with self.assertRaises(ValueError):
                bound_items(context)
            with self.assertRaises(SaveConflict):
                store.save(feature,'requirements',SPEC,snapshot=snapshot)
            late = record_execution(store,feature,context=context,token=token,result=receipt(context,token))
            self.assertEqual(late['state'],'incomplete')
            # Selecting the original template still requires deliberate reconfirmation.
            store.apply_template(feature,builtin_preset())
            self.assertFalse(context_is_current(context))
            self.assertFalse(store.current(feature,'requirements'))

    def test_feature_keeps_snapshot_when_shared_custom_template_is_edited(self):
        with tempfile.TemporaryDirectory() as folder:
            catalog = PresetCatalog(Path(folder)/'shared')
            value = custom_preset()
            baseline = catalog.save(value)
            store = SpecificationStore(Path(folder)/'project')
            feature = store.create('固定模板版本',value)
            value['stages']['requirements']['instructions'] += '\n仅用于下一版的内容'
            catalog.save(value,expected=baseline)
            self.assertNotIn('仅用于下一版',build_stage_prompt(store,feature,'requirements'))
            reopened = SpecificationStore(store.project)
            self.assertNotIn('仅用于下一版',build_stage_prompt(reopened,feature,'requirements'))
            store.apply_template(feature,catalog.get(value['id']))
            self.assertIn('仅用于下一版',build_stage_prompt(reopened,feature,'requirements'))

    def test_legacy_lean_documents_remain_current_until_template_switch(self):
        with prepared_feature() as (store,feature):
            store.template_path(feature).unlink()
            meta = store.metadata(feature)
            for generated in meta['generated'].values():
                generated['inputs'].pop('@template',None)
            store._write_json(store.directory(feature)/'feature.json',meta)
            self.assertEqual(store.template(feature)['id'],'lean')
            self.assertTrue(store.approved(feature,'requirements'))
            _,context,_ = build_execution_prompt(store,feature,['T001'])
            self.assertEqual(context['policy_document']['revision'],'missing')
            bound_items(context)
            store.apply_template(feature,builtin_preset('standard'))
            self.assertFalse(context_is_current(context))
            with self.assertRaises(ValueError):
                bound_items(context)

    def test_same_template_does_not_invalidate_confirmed_work(self):
        with prepared_feature() as (store,feature):
            self.assertFalse(store.apply_template(feature,store.template(feature)))
            self.assertTrue(store.approved(feature,'requirements'))
            self.assertTrue(store.approved(feature,'design'))


if __name__=='__main__':
    unittest.main()
