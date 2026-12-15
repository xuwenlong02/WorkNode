"""Exercise the bundled Mermaid library in the real MarkdownPreview/WebEngine.

Uses a native Qt event loop and QApplication(sys.argv). No AI calls or project
writes; optional evidence (SVGs, JSON and a screenshot) goes to --output-dir.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.widgets.markdown_preview import MarkdownPreview  # WebEngine before QApplication.
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication
from ui.widgets.theme import apply_theme
from utils.qt_shutdown import dispose_windows


SAMPLE = """# Mermaid rendering regression

```mermaid
flowchart LR
    A[Input] --> B[Output]
```

```mermaid
sequenceDiagram
    Alice->>Bob: Hello
    Bob-->>Alice: Done
```

```mermaid
erDiagram
    USER ||--o{ DOCUMENT : owns
```

```mermaid
stateDiagram-v2
    [*] --> Ready
    Ready --> Done
```
"""

STATE_JS = """(function() {
    var blocks = Array.from(document.querySelectorAll('pre code.language-mermaid'));
    if (typeof wbHighlightBlock === 'function') {
        blocks.forEach(function(code) { wbHighlightBlock(code); });
    }
    return {
        library: typeof window.mermaid,
        total: blocks.length,
        done: document.querySelectorAll('pre[data-wb-mermaid="done"]').length,
        failed: document.querySelectorAll('pre[data-wb-mermaid="failed"]').length,
        diagrams: Array.from(document.querySelectorAll('.wb-mermaid')).map(function(box) {
            return {svg: box.innerHTML, editable: box.getAttribute('data-wb-edit')};
        }),
        errors: Array.from(document.querySelectorAll('.mermaid-error')).map(function(el) {
            return el.title || el.textContent;
        })
    };
})()"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documents-dir', type=Path)
    parser.add_argument('--project', type=Path)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    files = sorted(args.documents_dir.glob('*.md')) if args.documents_dir else []
    text = '\n\n'.join(path.read_text(encoding='utf-8') for path in files) if files else SAMPLE
    expected = len(re.findall(r'^```mermaid\s*$', text, re.MULTILINE))
    if not expected:
        raise SystemExit('No Mermaid diagrams found')
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app, 'light', persist=False)
    preview = MarkdownPreview()
    preview.enable_inline_edit()
    if args.project:
        preview.set_project_path(str(args.project))
    preview.resize(1200, 850)
    preview.set_markdown(text)
    preview.show()
    result = {}
    finished = False

    def finish(state, timeout=False):
        nonlocal finished
        if finished:
            return
        finished = True
        result.update(state or {})
        result['expected'] = expected
        result['timeout'] = timeout
        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            for i, diagram in enumerate(result.get('diagrams', []), 1):
                (args.output_dir / f'diagram-{i:02}.svg').write_text(diagram['svg'], encoding='utf-8')
            (args.output_dir / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            preview.web.page().runJavaScript("document.querySelector('.wb-mermaid')?.scrollIntoView()")
            QTimer.singleShot(250, lambda: preview.grab().save(str(args.output_dir / 'preview.png')))
        print(json.dumps({key: value for key, value in result.items() if key != 'diagrams'}, ensure_ascii=True), flush=True)
        QTimer.singleShot(400, app.quit)

    def receive(state):
        if finished:
            return
        if state and state['total'] == expected:
            result.update(state)
            if state['done'] + state['failed'] == expected:
                finish(state)
                return
        QTimer.singleShot(200, poll)

    def poll():
        preview.web.page().runJavaScript(STATE_JS, receive)

    QTimer.singleShot(500, poll)
    QTimer.singleShot(30000, lambda: finish(result, timeout=True))
    app.exec()
    dispose_windows(app)
    assert not result.get('timeout') and result.get('done') == expected and not result.get('failed'), result
    assert len(result['diagrams']) == expected, 'Each source diagram must render exactly once'
    assert all('<svg' in diagram['svg'] and diagram['editable'] is not None for diagram in result['diagrams'])
    print(f'PASS {expected} diagrams rendered and retain inline editing', flush=True)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
