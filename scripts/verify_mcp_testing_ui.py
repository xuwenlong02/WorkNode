"""Actual stdio fixture evidence and native layout QA; never create WebEngine."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import threading

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ui.main_window import MainWindow  # Import WebEngine modules before QApplication, never construct them.
import markdown
from PyQt6.QtWidgets import QApplication,QTextBrowser
from PyQt6.QtGui import QFontDatabase,QFont
from core.ai_module.ai_config import AIProjectConfig
from core.mcp_testing.catalog import Target
from core.mcp_testing.transport import connect
from core.mcp_testing.discovery import discover,as_dict
from core.mcp_testing.runner import execute
from core.mcp_testing.report import Redactor,markdown_report
from core.mcp_testing.store import identity
from ui.mcp_test_dialog import McpTestDialog
from ui.widgets.theme import apply_theme


class NativePreview(QTextBrowser):
    def set_markdown(self,text):
        self.setOpenExternalLinks(False)
        self.setHtml(markdown.markdown(text,extensions=['tables','fenced_code']))


class IdleSession:
    def __init__(self,target,notify):
        self.done = threading.Event()
    def start(self): pass
    def stop(self): self.done.set()


async def evidence(folder,entry):
    async with connect(Target('QA_fixture',entry,folder)) as (session,gateway):
        initialized = await session.initialize()
        operations = await discover(session,initialized,gateway)
        plan = {'echo':{'arguments':{'message':'接口测试中文'}},
            'add':{'arguments':{'a':5,'b':7},'expect':{'json':[{'pointer':'/structuredContent/sum','equals':12}]}},
            'failure':{'arguments':{},'expect':{'isError':True}},
            'fixture://status':{'arguments':{'uri':'fixture://status'},'expect':{'contains':'ready'}},
            'greeting':{'arguments':{'name':'WorkNode'},'expect':{'contains':'WorkNode'}}}
        records = [await execute(session,operation,plan[operation['name']]) for operation in operations if operation['name'] in plan]
        assert len(records)==5 and all(record['status']=='通过' for record in records),records
        return operations,records,as_dict(initialized),plan


def main():
    entry = dict(type='stdio',command=sys.executable,args=['-X','utf8',str(ROOT/'tests/fixtures/mcp_testing_server.py')])
    with tempfile.TemporaryDirectory(prefix='worknode-mcp-ui-') as folder:
        operations,records,connection,plan = asyncio.run(evidence(folder,entry))
        app = QApplication(sys.argv)
        font = Path('C:/Windows/Fonts/msyh.ttc')
        if font.is_file():
            QFontDatabase.addApplicationFont(str(font))
            app.setFont(QFont('Microsoft YaHei',10))
        cfg = AIProjectConfig(mcp_servers=[dict(name='QA_fixture',**entry)])
        for name in ('enable_hypium','enable_harmony_docs','enable_user_tool','enable_ask_user','enable_history','enable_actions','enable_code_analysis','enable_agent_memory'):
            setattr(cfg,name,False)
        dialog = McpTestDialog(folder,cfg,preview_factory=NativePreview,session_factory=IdleSession)
        for operation in operations:
            if operation['name'] in plan:
                dialog.cases[identity('QA_fixture',operation)] = {**plan[operation['name']],'enabled':True}
        dialog.toggle_connection()
        dialog._event((dialog._generation,dict(kind='catalog',operations=operations,connection=connection)))
        dialog.records = records
        for index,operation in enumerate(operations):
            if operation['name']=='add':
                dialog.interfaces.setCurrentItem(dialog.interfaces.topLevelItem(index))
        output = ROOT/'docs/validation/mcp-testing'
        output.mkdir(parents=True,exist_ok=True)
        for theme in ('light','dark'):
            apply_theme(app,theme,persist=False)
            dialog.resize(1400,860)
            dialog.show()
            dialog.ensurePolished()
            dialog.layout().activate()
            dialog.render_report()
            dialog.result_tabs.setCurrentWidget(dialog.preview)
            assert dialog.grab().save(str(output/(theme+'.png')))
            dialog.result_tabs.setCurrentWidget(dialog.usage)
            assert dialog.grab().save(str(output/('usage-'+theme+'.png')))
            assert 'add' in dialog.usage.toPlainText()
            assert dialog.result_tabs.rect().contains(dialog.usage.geometry())
        (output/'report.md').write_text(dialog.markdown,encoding='utf-8')
        dialog.session.stop()
        dialog.done(0)
        dialog.deleteLater()
        builtin_config = AIProjectConfig()
        builtin = McpTestDialog(folder,builtin_config,selected='harmony_docs',
                                preview_factory=NativePreview,session_factory=IdleSession)
        assert builtin.session is None
        assert 'list_sources' in builtin.usage.toPlainText()
        for theme in ('light','dark'):
            apply_theme(app,theme,persist=False)
            builtin.resize(1400,860)
            builtin.show()
            builtin.layout().activate()
            assert builtin.grab().save(str(output/('usage-harmony-docs-'+theme+'.png')))
        builtin.done(0)
        builtin.deleteLater()
        result = dict(status='passed',actualStdio=True,interfaces=len(operations),calls=len(records),
            kinds=sorted({operation['kind'] for operation in operations}),
            nativeWidgetsOnly=True,webEngineInstancesCreated=0,
            preview='QTextBrowser layout substitute; production uses MarkdownPreview',
            usage='Native QTextBrowser; live interface help and shared AI instructions',
            modelCalls=0,externalUserServicesCalled=False)
        (output/'runtime.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
