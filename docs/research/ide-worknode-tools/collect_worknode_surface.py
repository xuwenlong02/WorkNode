"""Hash the actual dirty-worktree sources used for the adaptation design."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[3]
files = (
    'ui/main_window.py', 'ui/project_workspace.py', 'ui/components/developer_console.py',
    'ui/editor/editor_widget.py', 'ui/editor/editor_panel.py',
    'core/execution/tasks.py', 'core/execution/events.py', 'core/execution/environment.py',
    'core/remote/client.py', 'core/remote/agent.py', 'core/documents/working_copy.py',
    'core/diagnostics/problems.py', 'core/ai_module/client.py', 'core/ai_module/permission_tool.py',
    'core/ai_module/code_changes.py', 'core/ai_module/shell_changes.py',
    'core/ai_module/context_budget.py', 'core/ai_module/context_preflight.py',
    'core/ai_module/mcp/hypium_tool/devices.py', 'core/ai_module/mcp/hypium_tool/driver_manager.py',
    'core/ai_module/mcp/hypium_tool/server.py', 'core/ai_module/lazy_mcp.py',
    'core/ai_module/mcp/code_analysis/client.py', 'core/context_mirror/codegraph.py',
    'utils/async_worker.py', 'requirements.txt',
)
records = []
for relative in files:
    path = root / relative
    data = path.read_bytes()
    symbols = []
    if path.suffix == '.py':
        tree = ast.parse(data.decode('utf-8-sig'))
        for item in tree.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols.append({'name': item.name, 'line': item.lineno})
                if isinstance(item, ast.ClassDef):
                    symbols.extend({'name': item.name + '.' + child.name, 'line': child.lineno}
                                   for child in item.body
                                   if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)))
    records.append({'path': relative, 'sha256': hashlib.sha256(data).hexdigest(),
                    'bytes': len(data), 'symbols': symbols})
revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=root))
out = {'gitCommit': revision, 'dirtyWorktree': dirty, 'files': records,
       'scope': 'Proposal references actual working-tree files; proposed devices/profiling/assistant-artifact modules do not yet exist.'}
Path(__file__).with_name('worknode-baseline.json').write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'gitCommit': revision, 'dirtyWorktree': dirty, 'sourceFiles': len(records)}))
