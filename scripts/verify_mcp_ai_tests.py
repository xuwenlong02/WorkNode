"""Exercise drafting -> typed cards -> real MCP -> persistence; optional native AI."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtWidgets import QApplication,QTextBrowser
QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtGui import QFont,QFontDatabase
from core.ai_module.ai_config import AIProjectConfig
from core.mcp_testing.store import load_cases,identity
from ui.components.mcp_test_generator import McpTestGenerator
from ui.mcp_test_dialog import McpTestDialog
from ui.widgets.theme import apply_theme


class Preview(QTextBrowser):
    def set_markdown(self,text):
        import markdown
        self.setHtml(markdown.markdown(text,extensions=['tables','fenced_code']))


class OfflineCatalog:
    def __init__(self,*args,**kwargs): pass
    def set_context(self,*args): pass
    def refresh(self,*args,**kwargs): pass


def wait(app,condition,timeout=30):
    end = time.monotonic()+timeout
    while not condition():
        if time.monotonic()>end:
            raise TimeoutError('Verification did not complete in time')
        app.processEvents()
        time.sleep(.01)
    app.processEvents()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--live-ai',action='store_true')
    args = parser.parse_args()
    output = ROOT/'.worknode/reviews/mcp-ai-tests-20261020'
    output.mkdir(parents=True,exist_ok=True)
    app = QApplication([])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.exists():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    with tempfile.TemporaryDirectory(prefix='mcp-ai-qa-') as folder:
        config = AIProjectConfig(mcp_servers=[dict(name='fixture',type='stdio',command=sys.executable,
            args=['-X','utf8',str(ROOT/'tests/fixtures/mcp_testing_server.py')])])
        for field in ('enable_hypium','enable_harmony_docs','enable_user_tool','enable_ask_user',
                      'enable_actions','enable_history','enable_code_analysis','enable_agent_memory'):
            setattr(config,field,False)
        tool_events = []
        generators = []
        def generator_factory(*pos,**kwargs):
            if not args.live_ai:
                from tests.test_mcp_ai_cases import draft
                def fake_run(prompt,config,**callbacks):
                    text = json.dumps({'cases':[draft(),draft(-5,5,'正负抵消'),draft(0,0,'零值')]},ensure_ascii=False)
                    callbacks['on_output'](text,'assistant')
                    callbacks['on_finished'](0)
                kwargs.update(run_factory=fake_run,catalog_factory=OfflineCatalog)
            else:
                from core.ai_module import run_ai
                def observed_run(prompt,config,**callbacks):
                    emit = callbacks['on_output']
                    def output_event(text,subtype):
                        if subtype.startswith('tool_use'):
                            tool_events.append(text)
                        emit(text,subtype)
                    callbacks['on_output'] = output_event
                    return run_ai(prompt,config,**callbacks)
                kwargs['run_factory'] = observed_run
            generator = McpTestGenerator(*pos,**kwargs)
            generators.append(generator)
            generator.requirements.setPlainText('仅测试 add：正数相加、正负抵消、零值。根据加法计算期望结果，并验证 structuredContent.sum。')
            for theme in ('light','dark'):
                apply_theme(app,theme,persist=False)
                generator.show()
                app.processEvents()
                assert generator.grab().save(str(output/('generator-'+theme+'.png')))
            # The real modal dialog runs its normal event loop and normal AI callbacks.
            QTimer.singleShot(0,generator.start)
            watchdog = QTimer(generator)
            watchdog.setSingleShot(True)
            watchdog.timeout.connect(generator.reject)
            watchdog.start(90000)
            return generator
        dialog = McpTestDialog(folder,config,preview_factory=Preview,ai_provider='chatgpt',generator_factory=generator_factory)
        try:
            dialog.show()
            dialog.toggle_connection()
            wait(app,lambda:dialog._connected)
            for index,op in enumerate(dialog.operations):
                if op['name']=='add':
                    dialog.interfaces.setCurrentItem(dialog.interfaces.topLevelItem(index))
                    break
            dialog.generate_tests()
            assert len(dialog.generated_cases.cards)==3, generators[-1].status.text()
            assert not dialog.records, 'AI drafting must not execute MCP tests'
            assert not tool_events,tool_events
            dialog.run_generated()
            wait(app,lambda:not dialog._busy)
            assert len(dialog.records)==3,dialog.records
            assert all(record['status']=='通过' for record in dialog.records),dialog.records
            dialog.save()
            saved = load_cases(folder)[identity('fixture',dialog._selected)]
            assert len(saved['generated'])==3
            dialog.render_report()
            (output/('live-cases.json' if args.live_ai else 'offline-cases.json')).write_text(
                json.dumps(saved['generated'],ensure_ascii=False,indent=2),encoding='utf-8')
            (output/('live-report.md' if args.live_ai else 'offline-report.md')).write_text(dialog.markdown,encoding='utf-8')
            dialog.case_tabs.setCurrentWidget(dialog.generated_cases)
            dialog.result_tabs.setCurrentWidget(dialog.preview)
            for theme in ('light','dark'):
                apply_theme(app,theme,persist=False)
                dialog.resize(1440,1000)
                app.processEvents()
                assert dialog.grab().save(str(output/('cases-'+theme+'.png')))
            # A separate draft demonstrates every top-level control and visible help.
            typed = {'name':'configure','kind':'tool','description':'控件展示：字符串、数字、枚举和布尔开关。',
                'inputSchema':{'type':'object','properties':{
                    'name':{'type':'string','description':'填写测试任务名称','minLength':2,'examples':['中文测试']},
                    'count':{'type':'integer','description':'每次请求返回条数','minimum':1,'maximum':20},
                    'mode':{'type':'string','description':'选择测试模式','enum':['fast','full']},
                    'enabled':{'type':'boolean','description':'开启或关闭功能'}},'required':['name']}}
            typed_case = {'id':'typed-ui-only','title':'基础参数与开关','arguments':{'name':'中文测试','count':5,'mode':'fast','enabled':True},
                'expect':{'isError':False},'expected':'返回与输入一致的配置。此卡片仅用于界面布局检查，不执行。',
                'parameter_notes':{'name':'输入至少两个字符；不要填占位符'},'needs_input':[]}
            dialog.generated_cases.set_cases(typed,[typed_case])
            dialog.description.setText(typed['description'])
            dialog.result_tabs.setCurrentWidget(dialog.usage)
            for theme in ('light','dark'):
                apply_theme(app,theme,persist=False)
                app.processEvents()
                assert dialog.grab().save(str(output/('typed-'+theme+'.png')))
            result = dict(status='passed',liveAI=args.live_ai,provider='chatgpt' if args.live_ai else 'offline-fixture',
                actualStdio=True,cases=3,passed=3,aiToolCalls=len(tool_events),savedCases=len(saved['generated']))
            (output/('live-runtime.json' if args.live_ai else 'offline-runtime.json')).write_text(
                json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps(result,ensure_ascii=False),flush=True)
        finally:
            dialog.done(0)
            wait(app,lambda:dialog.session.done.is_set())
            dialog.deleteLater()
            app.processEvents()


if __name__=='__main__':
    main()
