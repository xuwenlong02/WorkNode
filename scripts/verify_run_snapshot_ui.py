"""Verify real WebEngine file expansion, report ordering, and history reload."""
import json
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

from PyQt6.QtCore import QCoreApplication, Qt
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication
from core.ai_module.ai_run_group import build_run_marker, build_run_end_marker
from core.ai_module.project_context import build_project_context
from core.ai_module.run_snapshots import RunSnapshots
from core.output_phases import phase_marker
from ui.widgets.markdown_preview import MarkdownPreview
from ui.widgets.theme import apply_theme
from utils.qt_shutdown import dispose_windows


def evaluate(page, code):
    results = []
    page.runJavaScript(code, results.append)
    deadline = time.monotonic()+4
    while not results and time.monotonic() < deadline:
        QTest.qWait(20)
    assert results, 'JavaScript callback timed out'
    return results[0]


def main():
    app = QApplication(sys.argv)
    output = ROOT/'.worknode/ai_work/code-snapshot-ui'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as folder:
        project = Path(folder)
        (project/'src').mkdir()
        (project/'src/main.py').write_text('def greet():\n    return "旧内容"\n', encoding='utf-8')
        (project/'src/removed.py').write_text('legacy = True\n', encoding='utf-8')
        snapshots = RunSnapshots(build_project_context(project, {'code_roots': ['src']}, ''))
        snapshots.start()
        (project/'src/main.py').write_text('def greet():\n    return "新内容"\n', encoding='utf-8')
        (project/'src/removed.py').unlink()
        (project/'src/new.py').write_text('created = True\n', encoding='utf-8')
        report = snapshots.finish()
        archived = (build_run_marker('snapshot-ui', '代码快照对比', 0)+phase_marker('development')+report
                    +phase_marker('summary')+'\n本轮修改完成，已核对实际文件。\n'+build_run_end_marker())
        preview = MarkdownPreview()
        preview.resize(1080, 860)
        preview.show()
        preview.web.page().setVisible(True)
        evidence = []
        try:
            for theme in ('light', 'dark'):
                apply_theme(app, theme, persist=False)
                preview.set_markdown(archived)
                deadline = time.monotonic()+20
                while time.monotonic() < deadline:
                    ready = evaluate(preview.web.page(), 'document.querySelectorAll(".code-snapshot-report .change-file").length')
                    if ready == 3 and preview._page_ready:
                        break
                    QTest.qWait(50)
                assert ready == 3, 'Snapshot report not rendered'
                # 已结束的任务分组默认折叠：先展开分组，再检查组内报告的可见性
                evaluate(preview.web.page(), 'document.querySelector(".ai-run-group").open = true')
                collapsed = evaluate(preview.web.page(), '''(() => {
                    const report=document.querySelector('.code-snapshot-report');
                    return {closed:[...report.querySelectorAll('.change-file')].every(file=>!file.open),
                      headers:[...report.querySelectorAll('.chg-file-head')].map(row=>row.textContent.trim()),
                      intro:report.querySelectorAll(':scope > p').length};
                })()''')
                assert collapsed == dict(closed=True, headers=['src/main.py+1 -1', 'src/new.py+1 -0', 'src/removed.py+0 -1'], intro=0), collapsed
                QTest.qWait(200)
                assert preview.grab().save(str(output/(theme+'-collapsed.png')))
                state = evaluate(preview.web.page(), '''(() => {
                    const report=document.querySelector('.code-snapshot-report');
                    const summary=document.querySelector('.ai-phase-summary');
                    const file=report.querySelector('.change-file');
                    const collapsed=!file.open;
                    file.querySelector('summary').click();
                    return {files:report.querySelectorAll('.change-file').length,collapsed,
                      expanded:file.open,visible:file.querySelector('.chg-diff').getBoundingClientRect().height>0,
                      before:!!(report.compareDocumentPosition(summary)&Node.DOCUMENT_POSITION_FOLLOWING),
                      colors:report.querySelectorAll('.chg-diff span[style]').length};
                })()''')
                assert state['collapsed'] and state['expanded'] and state['visible'] and state['before'], state
                assert state['colors'] > 0, state
                QTest.qWait(250)
                assert preview.grab().save(str(output/(theme+'.png')))
                evidence.append(dict(theme=theme, **state))
            (output/'verified.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(dict(status='passed', nativeWebEngine=True, modelCalled=False, checks=evidence)))
        finally:
            dispose_windows(app)


if __name__ == '__main__':
    main()
