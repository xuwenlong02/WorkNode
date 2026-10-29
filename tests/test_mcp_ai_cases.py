"""AI drafting contracts and actual MCP execution of multiple generated cases."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock

from core.ai_module.ai_config import AIProjectConfig
from core.ai_module.service_profiles import store_service_config
from core.mcp_testing.ai_cases import build_prompt,parse_cases,generation_config
from core.mcp_testing.catalog import Target
from core.mcp_testing.discovery import discover
from core.mcp_testing.report import markdown_report
from core.mcp_testing.runner import execute,TestSession
from core.mcp_testing.schema import assert_result,control_schema,parameter_help
from core.mcp_testing.store import identity,save_cases,load_cases
from core.mcp_testing.transport import connect

ROOT = Path(__file__).resolve().parents[1]
OP = {'kind':'tool','name':'add','description':'Adds two integers.',
      'inputSchema':{'type':'object','properties':{'a':{'type':'integer'},'b':{'type':'integer'}},'required':['a','b']}}


def draft(a=2,b=3,title='正整数相加'):
    return {'kind':'tool','operation':'add','title':title,'arguments':{'a':a,'b':b},
        'expected':f'返回两数之和 {a+b}',
        'expect':{'isError':False,'json':[{'pointer':'/structuredContent/sum','equals':a+b}]},
        'parameter_notes':{'a':'输入整数，可为负数','b':'输入整数'},'needs_input':[]}


def parsed(*cases):
    return parse_cases(json.dumps({'cases':list(cases)},ensure_ascii=False),[OP],max(1,len(cases)))


class DraftContractTests(unittest.TestCase):
    def test_context_uses_effective_instructions_and_keeps_secret_parameter_schema(self):
        op = deepcopy(OP)
        op['inputSchema']['properties']['token'] = {'type':'string','default':'schema-credential','writeOnly':True}
        target = Target('fixture',{'headers':{'Authorization':'Bearer private-key'}},'unused',
                        env={'API_KEY':'env-credential'},prompts={'fixture':'未保存指引 Bearer private-key'})
        prompt = build_prompt(target,[op],{'instructions':'服务指引 env-credential'})
        self.assertIn('未保存指引',prompt)
        self.assertIn('服务指引',prompt)
        self.assertNotIn('private-key',prompt)
        self.assertNotIn('env-credential',prompt)
        self.assertNotIn('schema-credential',prompt)
        context = json.loads(prompt.split('以下为参考资料：\n',1)[1])
        self.assertEqual(context['operations'][0]['inputSchema']['properties']['token']['type'],'string')

    def test_fenced_json_unique_ids_and_no_real_ids_invented(self):
        case = draft()
        case['needs_input'] = ['a']
        case['arguments']['a'] = 12345
        text = '```json\n'+json.dumps({'cases':[case]})+'\n```'
        result = parse_cases(text,[OP])[0]
        self.assertNotIn('a',result['arguments'])
        self.assertTrue(result['validation_errors'])
        self.assertNotEqual(result['id'],parsed(draft())[0]['id'])

    def test_unknown_interface_invalid_assertions_partial_json_and_count_rejected(self):
        mutations = [dict(operation='made_up'),dict(expect={'script':'unsafe'}),dict(arguments=[]),
                     dict(expected=''),dict(needs_input=['unknown']),dict(kind=['tool'])]
        for changes in mutations:
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                parsed({**draft(),**changes})
        for text in ('{"cases":[','prose '+json.dumps({'cases':[draft()]}),'{"cases":[]}',
                     json.dumps({'cases':[draft(),draft()]})):
            with self.subTest(text=text[:40]),self.assertRaises(ValueError):
                parse_cases(text,[OP],1)
        with self.assertRaises(ValueError):
            parse_cases(json.dumps({'cases':[draft()]}),[OP,{**OP,'name':'other'}])

    def test_context_limits_fail_before_model_invocation(self):
        target = Target('fixture',{},'unused')
        with self.assertRaises(ValueError):
            build_prompt(target,[OP]*21,per_operation=3)
        with self.assertRaises(ValueError):
            build_prompt(target,[{**OP,'description':'a'*140000}])

    def test_profiles_preserved_and_generation_has_no_test_mcp_registration(self):
        config = AIProjectConfig(model='claude-model',env_vars=[{'key':'VENDOR','value':'claude-env'}])
        chat = deepcopy(config)
        chat.model = 'codex-model'
        chat.env_vars = [{'key':'VENDOR','value':'codex-env'}]
        chat.codex_cli_path = 'C:/test/codex.exe'
        config = store_service_config(config,chat,'chatgpt')
        for provider,model,env in [('claude','claude-model','claude-env'),('chatgpt','codex-model','codex-env')]:
            with self.subTest(provider=provider):
                generated = generation_config('unused',config,provider,model)
                self.assertEqual(generated.model,model)
                self.assertEqual(generated.env_vars[0]['value'],env)
                self.assertEqual(generated.permission_mode,'plan')
                self.assertEqual(generated.mcp_servers,[])
                self.assertFalse(generated.enable_session_store)
                self.assertFalse(any(getattr(generated,field) for field in
                    ('enable_actions','enable_hypium','enable_user_tool','enable_ask_user','enable_history','enable_harmony_docs','enable_code_analysis')))
        self.assertEqual(config.model,'claude-model')

    def test_multiple_cases_persist_with_manual_case_and_corrupt_drafts_are_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            generated = parsed(draft(),draft(-3,3,'边界：和为零'))
            cases = {identity('fixture',OP):{'arguments':{'a':1,'b':1},'expect':{},'generated':generated}}
            path = save_cases(folder,cases)
            self.assertEqual(load_cases(folder),cases)
            original = path.read_bytes()
            cases[next(iter(cases))]['generated'][1]['id'] = generated[0]['id']
            with self.assertRaises(ValueError):
                save_cases(folder,cases)
            self.assertEqual(path.read_bytes(),original)

    def test_nullable_ref_allof_help_keeps_requirements(self):
        prop = control_schema({'anyOf':[{'type':'integer','minimum':1},{'type':'null'}],'description':'数量'})
        self.assertEqual(prop['type'],'integer')
        self.assertTrue(prop['_nullable'])
        self.assertIn('最小值（含）：1',parameter_help(prop,True))
        self.assertIn('允许 null',parameter_help(prop,True))
        self.assertEqual(control_schema({'allOf':[{'type':'string','minLength':3}]})['minLength'],3)

    def test_automatic_assertions_distinguish_json_boolean_from_number_and_validate_pointer(self):
        for actual,expected in [(False,0),({'value':True},{'value':1}),([0],[False])]:
            self.assertTrue(assert_result({'structuredContent':actual},
                {'json':[{'pointer':'/structuredContent','equals':expected}]}))
        with self.assertRaises(ValueError):
            parsed({**draft(),'expect':{'json':[{'pointer':'invalid','equals':1}]}})


class GeneratedExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_actual_parameter_never_calls_mcp(self):
        session = AsyncMock()
        case = parsed({**draft(),'needs_input':['a']})[0]
        record = await execute(session,OP,case)
        self.assertEqual(record['status'],'待补参数')
        self.assertEqual(record['case_id'],case['id'])
        session.call_tool.assert_not_awaited()

    async def test_real_stdio_multiple_drafts_and_independent_assertion_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Target('fixture',dict(type='stdio',command=sys.executable,
                args=['-X','utf8',str(ROOT/'tests/fixtures/mcp_testing_server.py')]),folder)
            async with connect(target) as (session,gateway):
                operations = await discover(session,await session.initialize(),gateway)
                operation = next(op for op in operations if op['name']=='add')
                cases = parsed(draft(),draft(-5,5,'正负抵消'),draft(0,0,'零值'))
                cases[2]['expect']['json'][0]['equals'] = 100
                records = [await execute(session,operation,case) for case in cases]
                self.assertEqual([record['status'] for record in records],['通过','通过','失败'])
                self.assertEqual([record['case_id'] for record in records],[case['id'] for case in cases])
                report = markdown_report('fixture',[operation],records)
                for case in cases:
                    self.assertIn(case['title'],report)
                    self.assertIn(case['expected'],report)

    async def test_denied_and_cancelled_cases_keep_identity(self):
        target = Target('fixture',{},'unused',denied=['add'])
        events = []
        worker = TestSession(target,events.append)
        cases = parsed(draft(),draft(0,0,'零值'))
        await worker._batch(AsyncMock(),False,{'cases':[(OP,case) for case in cases]})
        results = [event['record'] for event in events if event['kind']=='result']
        self.assertEqual([record['status'] for record in results],['已禁止','已禁止'])
        self.assertEqual([record['case_id'] for record in results],[case['id'] for case in cases])
        events.clear()
        worker._cancel_batch.set()
        await worker._batch(AsyncMock(),False,{'cases':[(OP,cases[0])]})
        self.assertEqual(events[0]['record']['case_id'],cases[0]['id'])
        self.assertEqual(events[0]['record']['status'],'已取消')
