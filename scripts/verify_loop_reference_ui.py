"""Verify named loop cards and their bridge actions in the real MarkdownPreview."""
import json
from itertools import product
import os
from pathlib import Path
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QT_OPENGL', 'software')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import QCoreApplication, QPoint, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from ui.markdown_preview import MarkdownPreview
from ui.theme import apply_theme
from core.ai_module.ai_config import AIProjectConfig, save_config
from core.project.predefined_tasks import project_definition_document
from core.project.workflow_source import new_source


def evaluate(page, script):
    result = []
    page.runJavaScript(script, result.append)
    deadline = time.monotonic() + 4
    while not result and time.monotonic() < deadline:
        QTest.qWait(20)
    if not result:
        raise AssertionError('WebEngine callback timed out')
    return result[0]


def inspect_chrome(page):
    return evaluate(page, '''(() => {
      const block=document.querySelector('.loop-block'),item=block.querySelector('.loop-item');
      const summary=item.querySelector('.loop-item-heading'),title=summary.querySelector('.loop-item-title');
      const button=summary.querySelector('[data-loop-action]'),main=block.querySelector('button[data-loop-action="run"]');
      const box=e=>{const r=e.getBoundingClientRect();return {x:r.x,right:r.right,y:r.y,height:r.height,width:r.width,center:r.y+r.height/2};};
      const appearance=e=>{const s=getComputedStyle(e);return [s.padding,s.fontSize,s.borderRadius];};
      return {display:getComputedStyle(summary).display,before:getComputedStyle(summary,'::before').content,
        marker:getComputedStyle(summary,'::marker').content,after:getComputedStyle(summary,'::after').content,
        arrowColumn:getComputedStyle(summary,'::after').gridColumnStart,arrowRow:getComputedStyle(summary,'::after').gridRowStart,
        summary:box(summary),title:box(title),button:box(button),main:box(main),
        buttonAppearance:appearance(button),mainAppearance:appearance(main),
        icons:[...summary.querySelectorAll('button')].map(b=>b.textContent.trim()),
        limits:[...document.querySelectorAll('[data-loop-concurrency]')].map(e=>({type:e.type,min:e.min,max:e.max,step:e.step}))};
    })()''')


def assert_chrome(state):
    assert state['display'] == 'grid', state
    assert state['before'] in ('none', 'normal'), state
    assert state['marker'] in ('""', "''"), state
    assert '▸' in state['after'] or '▾' in state['after'], state
    assert (state['arrowColumn'], state['arrowRow']) == ('3', '1'), state
    assert abs(state['title']['center'] - state['button']['center']) < 1, state
    assert state['button']['right'] < state['summary']['right'] - 12, state
    assert state['buttonAppearance'] == state['mainAppearance'], state
    assert abs(state['button']['height'] - state['main']['height']) < 1, state
    assert state['button']['width'] < 45 and state['button']['height'] < 27, state
    assert state['icons'] == ['↻', '🔍'], state
    assert all(control == dict(type='range', min='1', max='10', step='1') for control in state['limits']), state


def main():
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication(['loop-reference-verification'])
    app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/loopref'
    output.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='worknode-loopref-preview-') as directory:
        execution = (ROOT / 'tests/fixtures/flowchart-branches.md').read_text(encoding='utf-8').strip()
        source = ('# 工作区 · 预定义循环引用\n'
                  '## 应用兼容性检查\n'
                  '```loopref { name: "批量兼容性验证", id: "应用回归", items: ["example/app-a", "example/app-b"], concurrency: 2 }\n'
                  '验证应用兼容性，记录问题及测试结果。\n```\n\n'
                  '## SDK 回归检查\n'
                  '```loopref { name: "批量兼容性验证", id: "SDK回归", items: ["sdk/core"] }\n'
                  '只检查 SDK 接口变化。\n```')
        for theme, direction in product(('light', 'dark'), ('LR', 'TD', 'TB', 'RL', 'BT')):
            template = new_source('loop', '批量兼容性验证', execution=execution.replace('"LR"', '"'+direction+'"'))
            save_config(directory, AIProjectConfig(predefined_tasks=template))
            apply_theme(app, theme, persist=False)
            preview = MarkdownPreview()
            preview.set_project_path(directory)
            preview.set_document_provider(lambda: project_definition_document(source, directory))
            actions = []
            preview.loop_action_requested.connect(lambda key, action: actions.append((key, action)))
            preview.resize(1120, 1000)
            preview.show()
            preview.set_markdown(source)
            preview.web.page().setVisible(True)
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                state = evaluate(preview.web.page(), '''(() => ({
                  errors:[...document.querySelectorAll('.plugin-syntax-error')].map(e=>e.textContent),
                  keys:[...document.querySelectorAll('.loop-block')].map(e=>e.dataset.loopPreview),
                  rows:[...document.querySelectorAll('.loop-block')].map(e=>e.querySelectorAll('.loop-item').length),
                  buttons:[...document.querySelectorAll('.loop-block')].map(e=>[...e.querySelectorAll(':scope > button[data-loop-action]')].map(b=>b.dataset.loopAction))
                }))()''')
                if state and len(state['keys']) == 2:
                    break
                QTest.qWait(60)
            assert state and len(state['keys']) == len(set(state['keys'])) == 2, state
            assert not state['errors'], state
            assert state['rows'] == [2, 1], state
            assert all(v == ['resume', 'run', 'status'] for v in state['buttons']), state
            chrome = inspect_chrome(preview.web.page())
            assert_chrome(chrome)
            state['chrome'] = chrome
            if theme == 'light' and direction == 'LR':
                preview.resize(420, 1000)
                QTest.qWait(100)
                narrow = inspect_chrome(preview.web.page())
                assert_chrome(narrow)
                assert narrow['title']['width'] > 20, narrow
                preview.resize(1120, 1000)
                QTest.qWait(100)
                track = evaluate(preview.web.page(), '''(() => {
                  const r=document.querySelector('[data-loop-concurrency]').getBoundingClientRect();
                  return {left:r.left+8,right:r.right-8,y:r.top+r.height/2};
                })()''')
                surface = preview.web.focusProxy() or preview.web
                QTest.mousePress(surface, Qt.MouseButton.LeftButton, pos=QPoint(round(track['left']),round(track['y'])))
                QTest.mouseMove(surface, QPoint(round(track['right']),round(track['y'])), 50)
                QTest.qWait(60)
                assert not any(action.startswith('concurrency:') for _,action in actions), actions
                QTest.mouseRelease(surface, Qt.MouseButton.LeftButton, pos=QPoint(round(track['right']),round(track['y'])))
                QTest.qWait(80)
                slider = evaluate(preview.web.page(), '''(() => ({value:document.querySelector('[data-loop-concurrency]').value,
                  shown:document.querySelector('[data-loop-concurrency-value]').value}))()''')
                assert slider == dict(value='10',shown='10'), slider
                assert [action for _,action in actions if action.startswith('concurrency:')] == ['concurrency:10'], actions
                evaluate(preview.web.page(), "document.querySelector('[data-loop-action=\"retry:0\"]').click()")
                QTest.qWait(50)
                assert (state['keys'][0], 'retry:0') in actions, actions
                assert not evaluate(preview.web.page(), "document.querySelector('.loop-item').open")
                state['drag_commits_once_on_release'] = True
                state['compact_narrow_header'] = True
            # Each item starts collapsed. Hidden graphs must wait for real DOM
            # dimensions, then route when the queue item is opened.
            QTest.qWait(800)
            routing = evaluate(preview.web.page(), '''(() => ({
              states:[...document.querySelectorAll('.flow-canvas')].map(e=>e.dataset.flowRouting),
              errors:[...document.querySelectorAll('.flow-route-error')].map(e=>e.textContent)
            }))()''')
            assert not routing['errors'], routing
            assert len(routing['states']) == 3, routing
            evaluate(preview.web.page(), '''(() => {
              document.querySelectorAll('.loop-item').forEach(e=>e.open=true);return true;
            })()''')
            deadline = time.monotonic() + 12
            while time.monotonic() < deadline:
                routing = evaluate(preview.web.page(), '''(() => ({
                  states:[...document.querySelectorAll('.flow-canvas')].map(e=>e.dataset.flowRouting),
                  errors:[...document.querySelectorAll('.flow-route-error')].map(e=>e.textContent),
                  edges:[...document.querySelectorAll('.flow-canvas')].map(e=>[...e.querySelectorAll('.flow-edge')].filter(p=>p.getAttribute('d')).length)
                }))()''')
                if routing['states'] == ['ready'] * 3:
                    break
                QTest.qWait(60)
            assert routing['states'] == ['ready'] * 3 and routing['edges'] == [5] * 3, routing
            assert not routing['errors'], routing
            state['routing'] = routing
            from scripts.verify_flow_routing_ui import INSPECT
            paths = evaluate(preview.web.page(), INSPECT)
            assert not paths['collisions'] and all(paths['curves']), paths
            directions = evaluate(preview.web.page(), '''[...document.querySelectorAll('.flow-canvas')].map(e=>e.dataset.flowDirection)''')
            assert directions == [direction] * 3, directions
            if theme == 'light' and direction == 'LR':
                # Hidden nested workflows can reuse node IDs. They must neither
                # contaminate their parent's scene nor report zero-size errors.
                evaluate(preview.web.page(), '''(() => {
                  const block=document.querySelector('.loop-item .flow-block');
                  const nested=block.cloneNode(true);
                  nested.classList.add('nested-routing-fixture');
                  block.querySelector('.flow-node-content').append(nested);
                  return true;
                })()''')
                QTest.qWait(200)
                assert evaluate(preview.web.page(), "document.querySelectorAll('.flow-route-error').length") == 0
                evaluate(preview.web.page(), "document.querySelector('.loop-item .flow-node').click()")
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    nested = evaluate(preview.web.page(), '''(() => {
                      const canvas=document.querySelector('.nested-routing-fixture .flow-canvas');
                      return {visible:canvas.getBoundingClientRect().width>0,state:canvas.dataset.flowRouting,
                        errors:document.querySelectorAll('.flow-route-error').length};
                    })()''')
                    if nested['visible'] and nested['state'] == 'ready':
                        break
                    QTest.qWait(50)
                assert nested == dict(visible=True, state='ready', errors=0), nested
                nested_paths = evaluate(preview.web.page(), INSPECT)
                assert not nested_paths['collisions'] and nested_paths['edges'] == 20, nested_paths
                evaluate(preview.web.page(), "document.querySelector('.loop-item .flow-detail-close').click()")
                state['nested_routing_verified'] = True
            # Closing/reopening without changing the scene must retain arrows.
            evaluate(preview.web.page(), "document.querySelector('.loop-item').open=false")
            QTest.qWait(30)
            evaluate(preview.web.page(), "document.querySelector('.loop-item').open=true")
            evaluate(preview.web.page(), '''(() => {
              let block=document.querySelector('.loop-block');
              block.querySelector('button[data-loop-action="status"]').click();
              let input=block.querySelector('[data-loop-concurrency]');input.value=1;
              input.dispatchEvent(new Event('input',{bubbles:true}));
              input.dispatchEvent(new Event('change',{bubbles:true}));return true;
            })()''')
            QTest.qWait(100)
            assert (state['keys'][0], 'status') in actions, actions
            assert (state['keys'][0], 'concurrency:1') in actions, actions
            capture_deadline = time.monotonic() + 4
            while time.monotonic() < capture_deadline:
                QTest.qWait(100)
                screenshot = preview.grab()
                frame = screenshot.toImage()
                colors = {frame.pixelColor(x, y).rgba()
                          for x in range(15, frame.width(), 30) for y in range(15, frame.height(), 30)}
                if len(colors) > 8:
                    break
            assert len(colors) > 8, 'Native preview captured a blank frame'
            assert screenshot.save(str(output / (theme + '-' + direction + '.png')))
            results.append(dict(theme=theme, direction=direction, **state, bridge_actions_verified=True, paths=paths))
            preview.close()
            preview.deleteLater()
            QTest.qWait(50)
    (output / 'result.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    from utils.qt_shutdown import dispose_windows
    dispose_windows(app)
    print('PASS: light/dark loopref cards in five directions; collapsed/expanded routing, smooth curves without node/label collisions, independent references and bridge actions')


if __name__ == '__main__':
    main()
