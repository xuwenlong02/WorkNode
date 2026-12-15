"""Export the actual preview's transient stream operations for a browser test."""
import ast
import html
import json
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / 'ui/widgets/markdown_preview.py').read_text(encoding='utf-8')
tree = ast.parse(source)
widget = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'MarkdownPreview')
widget.bases = []
widget.decorator_list = []
widget.body = [node for node in widget.body if isinstance(node, ast.FunctionDef)
               and node.name in ('update_stream', 'remove_transient', '_inject_transient')]
namespace = {'json': json, '_html': html}
exec(compile(ast.Module(body=[widget], type_ignores=[]), str(ROOT / 'ui/widgets/markdown_preview.py'), 'exec'), namespace)  # noqa: S102 - Execute only selected repository test methods.
preview = namespace['MarkdownPreview']()
scripts = []
preview.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=scripts.append))
preview._active_run_id = 'a'
preview.update_stream('a:stream:part', '<script>window.injected=true</script>\n中文流式内容')
preview.update_stream('a:stream:part', 'Updated stream')
preview._active_run_id = 'b'
preview.update_stream('b:stream:part', 'Independent stream')
preview.remove_transient('a:stream:part')
path = ROOT / '.worknode/tmp/opencode-stream-scripts.json'
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(scripts, ensure_ascii=False), encoding='utf-8')
print(path)
