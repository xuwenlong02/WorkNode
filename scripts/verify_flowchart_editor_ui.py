"""Exercise the offline FlowGram/QWebChannel editor without starting any AI calls."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
SAMPLE = ('```flowchart { name: "检查流程", direction: "LR" }\n'
          '[] 分析: 分析问题\n[] 修复: 修复代码\n[] 验证: 验证结果\n分析 --> 修复\n修复 --> 验证\n```')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--playwright')
    parser.add_argument('--browser')
    parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--theme',choices=('light','dark'),default='light')
    parser.add_argument('--branches',action='store_true',help='Use fan-in/out nodes in the native Qt preview')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--loop',action='store_true',help='Verify the shared canvas inside a loop fence')
    mode.add_argument('--catalogue',action='store_true',help='Verify the AI configuration workflow catalogue')
    parser.add_argument('--mixed',action='store_true',help='Include loop templates in the catalogue verification')
    args=parser.parse_args()
    output=args.output_dir or Path(tempfile.mkdtemp(prefix='worknode-flowchart-'))
    output.mkdir(parents=True,exist_ok=True)
    from core.md_plugins.flowchart_edit import canvas_document
    sample = (ROOT/'tests/fixtures/flowchart-branches.md').read_text(encoding='utf-8').strip() if args.branches else SAMPLE
    source = sample
    if args.catalogue:
        source += '\n\n' + SAMPLE.replace('检查流程', '代码审查与质量检查工作流').replace('分析', '审查').replace('修复', '改进').replace('验证', '回归')
        source += '\n\n' + SAMPLE.replace('检查流程', '构建发布').replace('分析', '准备').replace('修复', '构建').replace('验证', '发布')
        if args.mixed:
            from core.project.workflow_source import new_source
            from core.md_plugins.loop_edit import configuration, update_configuration
            loop = new_source('loop', '批量兼容性验证', execution=sample)
            loop = update_configuration(loop, {**configuration(loop), 'items': 'example/app-a\nexample/app-b\nexample/app-c',
                                               'prompt': '检查 {{item}} 的兼容性，完成修改后执行测试并记录结果。', 'concurrency': '2'})
            source += '\n\n' + loop
    if args.loop:
        from core.md_plugins import loop_edit
        source = loop_edit.DEFAULT_SOURCE.replace(loop_edit.canvas_source(loop_edit.DEFAULT_SOURCE), sample)
    document = canvas_document(SAMPLE if args.playwright else sample)
    document['editor_context'] = 'loop' if args.loop else 'workflow'
    fixture=output/'document.json'
    fixture.write_text(json.dumps(document,ensure_ascii=False),encoding='utf-8')
    if args.playwright:
        draft = output/'draft.json'
        branch = output/'branches.json'
        branch_source = (ROOT/'tests/fixtures/flowchart-branches.md').read_text(encoding='utf-8')
        branch.write_text(json.dumps(canvas_document(branch_source),ensure_ascii=False),encoding='utf-8')
        from core.md_plugins.builtins import build_flow_graph_html
        from core.md_plugins.flowchart_ai import parse_flowchart_fences
        from scripts.verify_markdown_document import fixture as document_fixture
        work_page = output/'branches-work-page.html'
        graph_html = build_flow_graph_html(parse_flowchart_fences(branch_source)[0])
        work_page.write_text(document_fixture('', '').replace('<div id="content-container"></div>',
            '<div id="content-container">'+graph_html+'</div>'),encoding='utf-8')
        skip_page=output/'skip-work-page.html'
        skip_source='```flowchart { name: "跨级避障", direction: "LR" }\n[] A: 起点\n[] B: 中间节点\n[] C: 终点\nA --> B\nB --> C\nA --> C\n```'
        skip_html=build_flow_graph_html(parse_flowchart_fences(skip_source)[0]).replace('data-flow-layout="dagre"', 'data-flow-layout="manual"')
        skip_page.write_text(document_fixture('', '').replace('<div id="content-container"></div>',
            '<div id="content-container">'+skip_html+'</div>'),encoding='utf-8')
        balanced_source=(ROOT/'tests/fixtures/flowchart-balanced.md').read_text(encoding='utf-8')
        balanced_document=output/'balanced.json'
        balanced_document.write_text(json.dumps(canvas_document(balanced_source),ensure_ascii=False),encoding='utf-8')
        balanced_page=output/'balanced-work-page.html'
        balanced_html=build_flow_graph_html(parse_flowchart_fences(balanced_source)[0])
        balanced_page.write_text(document_fixture('', '').replace('<div id="content-container"></div>',
            '<div id="content-container">'+balanced_html+'</div>'),encoding='utf-8')
        subprocess.run(['node',str(ROOT/'tests/flowchart_editor_browser.cjs'),args.playwright,args.browser,str(fixture),str(output/'canvas.png'),str(draft),str(branch),str(work_page),str(skip_page),str(balanced_document),str(balanced_page)],check=True)
        if args.loop:
            from core.md_plugins.loop import execution_plan, find_loops
            updated = loop_edit.update_source(source, json.loads(draft.read_text(encoding='utf-8')))
            loop_edit.validate_source(updated)
            before, after = find_loops(source)[0], find_loops(updated)[0]
            assert before.items == after.items and before.prompt == after.prompt
            plan = execution_plan(after, updated)
            assert len(plan['steps']) == 4
            assert any('通过画布修改任务正文' in body for _, body in plan['steps'])
            print('PASS: browser draft writes back to loop execution; container/prompt preserved; executable plan matches')
        return
    os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
    os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS','--disable-gpu')
    from ui.components.flowchart_editor import FlowchartEditorDialog
    from ui.components.loop_editor import LoopEditorDialog
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import QTimer
    app=QApplication(sys.argv)
    from PyQt6.QtGui import QFont, QFontDatabase
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if font_path.is_file():
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            app.setFont(QFont(families[0], 10))
    from ui.widgets.theme import apply_theme
    apply_theme(app,args.theme,persist=False)
    app.setQuitOnLastWindowClosed(False)
    saved=[]
    folder = None
    if args.catalogue:
        from unittest.mock import patch
        from core.ai_module.ai_config import AIProjectConfig, save_config
        from ui.ai_config_dialog import AIConfigDialog
        folder = tempfile.TemporaryDirectory(prefix='worknode-workflow-catalogue-')
        config = AIProjectConfig()
        config.predefined_tasks = source
        save_config(folder.name, config)
        with patch.object(AIConfigDialog, '_ping'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
                patch('ui.components.ai_model_catalog.run_cpu'):
            dialog = AIConfigDialog(folder.name, initial_page='预定义工作流')
        dialog.show()
        dialog.canvas = dialog.workflow_list.preview
        assert dialog.canvas is not None, 'The catalogue must show its selected workflow canvas'
    else:
        dialog=(LoopEditorDialog if args.loop else FlowchartEditorDialog)(raw=source,save_callback=saved.append)
    errors=[]
    dialog.canvas.error.connect(errors.append)
    dialog.show()
    # The offscreen platform has no exposed native window; explicitly enable the
    # page lifecycle so FlowGram's ResizeObserver and animation frames can run.
    dialog.canvas.web.page().setVisible(True)
    result={'ok':False, 'selections':0}
    def check():
        dialog.canvas.web.page().runJavaScript('window.worknodeFlowchart?.snapshot()', received)
    def received(document):
        if not document or not document.get('nodes'):
            return
        try:
            assert len(document['nodes']) in (3,6),document
            assert not errors,errors
            if args.catalogue:
                from core.project.workflow_source import canvas_source
                if document['name'] != canvas_document(canvas_source(dialog.workflow_list._selected()))['name']:
                    return
            result['expected'] = document
            dialog.canvas.web.page().runJavaScript('''({visible:document.visibilityState,
              canvas:document.querySelector('.canvas').getBoundingClientRect().toJSON(),
              canvases:document.querySelectorAll('.canvas').length,
              names:[...document.querySelectorAll('.node-title')].map(e=>e.textContent),
              lines:[...document.querySelectorAll('.gedit-flow-activity-edge')].map(e=>e.querySelector('g>path')?.getAttribute('d')),
              nodes:[...document.querySelectorAll('.task-node')].map(e=>e.getBoundingClientRect().toJSON()),
              theme:{background:getComputedStyle(document.documentElement).getPropertyValue('--background').trim(),
                panel:getComputedStyle(document.querySelector('.flow-node-circle')).backgroundColor},
              layers:[...document.querySelectorAll('div')].filter(e=>String(e.className).includes('gedit')).slice(0,18).map(e=>({class:e.className,rect:e.getBoundingClientRect().toJSON(),transform:getComputedStyle(e).transform}))})''', inspected)
        except Exception as exc:
            print(repr(exc),flush=True)
            app.exit(1)
    def inspected(layout):
        try:
            canvas=layout['canvas'] if layout else {}
            expected = result.get('expected',{})
            if not layout or len(layout['nodes']) != len(expected.get('nodes',[])) or len(layout['lines']) != len(expected.get('edges',[])) or not all(layout['lines']) or not all(
                    n['width'] > 0 and n['height'] > 0 and n['left'] >= canvas['left']-1
                    and n['right'] <= canvas['right']+1 and n['top'] >= canvas['top']-1
                    and n['bottom'] <= canvas['bottom']+1 for n in layout['nodes']):
                result['layout'] = layout
                return  # Native/offscreen animation frames may paint after the bridge is ready.
            assert layout['canvases'] == 1
            if args.catalogue:
                from ui.components.flowchart_editor import FlowchartCanvas
                manager = dialog.workflow_list
                assert len(dialog.findChildren(FlowchartCanvas)) == 1, 'Only one native canvas may exist'
                from core.project.workflow_source import canvas_source
                expected = canvas_document(canvas_source(manager._selected()))
                assert layout['names'] == [node['data']['name'] for node in expected['nodes']], layout
                selections = (1, 3, 0, 3) if args.mixed else (1, 2, 0)
                if result['selections'] < len(selections):
                    manager.set_source_mode(True)
                    assert manager.list.isVisible()
                    manager.list.setCurrentRow(selections[result['selections']])
                    assert manager.selected_source.toPlainText() == manager._selected()
                    manager.set_source_mode(False)
                    dialog.canvas.web.page().setVisible(True)
                    result['selections'] += 1
                    return
            timer.stop()
            from ui.widgets.theme import THEMES
            from PyQt6.QtGui import QColor
            assert layout['theme']['background'] == THEMES[args.theme].window_bg, layout['theme']
            panel = QColor(THEMES[args.theme].panel_bg)
            assert layout['theme']['panel'] == f'rgb({panel.red()}, {panel.green()}, {panel.blue()})', layout['theme']
            print(json.dumps(dict(canvas_theme=layout['theme']), ensure_ascii=False), flush=True)
            if args.catalogue:
                manager = dialog.workflow_list
                assert manager.list.count() == (4 if args.mixed else 3)
                manager.set_source_mode(True)
                assert manager.content_views.currentWidget() is manager.selected_source
                assert manager.selected_source.toPlainText() == manager._selected()
                manager.set_source_mode(False)
                manager.copy_reference()
                if args.mixed:
                    from core.md_plugins.loop import find_loops
                    from core.project.predefined_tasks import project_definition_document
                    assert len(find_loops(project_definition_document(QApplication.clipboard().text(), folder.name))) == 1
                    assert manager.loop_summary.isVisible()
                else:
                    assert 'flowref' in QApplication.clipboard().text()
                assert not dialog._dirty
                saved.append(dialog.predefined_text.toPlainText())
            QTimer.singleShot(250,capture)
        except Exception as exc:
            print(repr(exc),flush=True)
            app.exit(1)
    def capture():
        try:
            dialog.grab().save(str(output/'qt-canvas.png'))
            if args.catalogue:
                manager = dialog.workflow_list
                manager.set_source_mode(True)
                app.processEvents()
                dialog.grab().save(str(output/'qt-source.png'))
                manager.set_source_mode(False)
                manager.search.setText('不存在的工作流')
                app.processEvents()
                dialog.grab().save(str(output/'qt-search-empty.png'))
                manager.search.clear()
                dialog.predefined_text.clear()
                app.processEvents()
                dialog.grab().save(str(output/'qt-empty.png'))
                dialog.predefined_text.setPlainText(source)
                app.processEvents()
                assert not dialog._changes.refresh(), 'Restoring the original draft must leave configuration clean'
            if args.catalogue:
                finish()
            else:
                dialog.save()
                QTimer.singleShot(250, finish)
        except Exception as exc:
            print(repr(exc),flush=True)
            app.exit(1)
    def finish():
        result['ok']=saved==[source]
        print(json.dumps(dict(saved_unchanged=result['ok'],errors=errors),ensure_ascii=False),flush=True)
        dialog.close()
        app.exit(0 if result['ok'] else 1)
    timer=QTimer()
    timer.timeout.connect(check)
    timer.start(500)
    QTimer.singleShot(15000,lambda:app.exit(2))
    code=app.exec()
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    if folder:
        folder.cleanup()
    if not result['ok']:
        print(json.dumps(dict(failed=True,errors=errors,layout=result.get('layout')),ensure_ascii=False),flush=True)
    sys.exit(code)


if __name__=='__main__':
    main()
