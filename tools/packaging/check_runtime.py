"""Validate a clean installation without loading saved projects or launching AI/device tasks."""
import importlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1] / 'app'
sys.path.insert(0, str(ROOT))


def main():
    for name in ('PyQt6.QtWebEngineWidgets','qtmonaco','av','winpty','mammoth','markdown_it','PIL.Image',
                 'tree_sitter_python','core.ai_module','ui.main_window'):
        importlib.import_module(name)
        print('OK: '+name, flush=True)
    for name in ('assets/icon.ico','ui/flowchart_assets/index.html','ui/flowchart_assets/editor.js',
                 'ui/flowchart_assets/editor.wasm','ui/markdown_assets/flow_routing.js','ui/markdown_assets/flow-routing.wasm',
                 'ui/markdown_assets/mermaid.min.js','ui/terminal/xterm.html'):
        if not (ROOT/name).is_file():
            raise RuntimeError('Missing resource: '+name)
    print('WorkNode runtime check passed', flush=True)


if __name__ == '__main__':
    main()
