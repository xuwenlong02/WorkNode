"""Validate a clean installation without loading saved projects or launching AI/device tasks."""
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1] / 'app'
sys.path.insert(0, str(ROOT))


def main():
    manifest = json.loads(Path(__file__).with_name('release.json').read_text(encoding='utf-8-sig'))
    mirror = manifest.get('app') == 'mirror'
    # Independent mirroring ships only part of the source: every module its entry point imports
    # before the first window must load here, or the installed app cannot start at all
    # (2026-12-05: config.settings had begun importing the AI module, which is not shipped).
    modules = ('PyQt6.QtWebEngineWidgets','av','winpty','PIL.Image','qrcode','filelock',
               'config.settings','config.terminal_profiles','utils.startup_diagnostics','utils.env_manager',
               'ui.app_identity','ui.mirror_process','ui.widgets.theme','utils.windows_taskbar_icon','utils.qt_shutdown',
               'ui.mirror_window','ui.components.device_terminal_widget') if mirror else (
               'PyQt6.QtWebEngineWidgets','qtmonaco','av','winpty','mammoth','markdown_it','PIL.Image','qrcode',
               'tree_sitter_python','core.ai_module','ui.main_window')
    for name in modules:
        importlib.import_module(name)
        print('OK: '+name, flush=True)
    if not mirror and manifest.get('format') == 'msix':
        from docx import Document
        Document()  # Check the packaged default template without writing a file.
    resources = ('assets/icon.ico','ui/terminal/xterm.html','tools/device_bridge/HarmonyMirrorBridge.java') if mirror else (
                 'assets/icon.ico','ui/flowchart_assets/index.html','ui/flowchart_assets/editor.js',
                 'ui/flowchart_assets/editor.wasm','ui/markdown_assets/flow_routing.js','ui/markdown_assets/flow-routing.wasm',
                 'ui/markdown_assets/mermaid.min.js','ui/terminal/xterm.html')
    for name in resources:
        if not (ROOT/name).is_file():
            raise RuntimeError('Missing resource: '+name)
    print(str(manifest.get('product') or 'WorkNode') + ' runtime check passed', flush=True)


if __name__ == '__main__':
    main()
