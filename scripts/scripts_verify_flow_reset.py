"""Browser regression: popover edits retain flow ownership and reset the run plan."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.md_plugins.flowchart_ai import (
    find_flowchart_by_name, find_flow_state, apply_flow_state, update_flow_state_in_text,
)
from ui.pipeline_runner import build_node_plan

browser = next((p for p in (
    Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
    Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),
) if p.exists()), None)
assert browser, 'Browser required for this regression'
source = (ROOT / 'ui/widgets/markdown_preview.py').read_text(encoding='utf-8')
owner_js = source[source.index('function flowOwner('):source.index('// 输出归属：')]
popover_js = source[source.index('var flowPopover = null;'):source.index('function onFlowNodeLeave(')]
page = '''<!doctype html><div class="flow-block" data-flow-name="review" data-flow-task="task-B">
<div class="flow-node" data-node-id="inspect"><div class="flow-node-content" hidden>
<select data-node-id="inspect"><option value="ai_done">done</option><option value="pending">pending</option></select>
</div></div></div><script>
var received=[]; var bridge={onFlowToggle:function(){received.push(Array.from(arguments));}};
''' + owner_js + popover_js + '''
onFlowNodeEnter(document.querySelector('.flow-node'));
var select=document.querySelector('.flow-popover select');
select.value='pending'; onFlowStatusChange(select);
document.title=JSON.stringify(received);
</script>'''
with tempfile.TemporaryDirectory() as temp:
    path = Path(temp) / 'test.html'
    path.write_text(page, encoding='utf-8')
    result = subprocess.run([str(browser), '--headless', '--disable-gpu', '--no-first-run',
        '--user-data-dir=' + str(Path(temp) / 'profile'), '--dump-dom', path.as_uri()],
        capture_output=True, encoding='utf-8', errors='replace', timeout=30,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    title = re.search(r'<title>(.*?)</title>', result.stdout)
    assert title, result.stderr[-500:]
    received = json.loads(html.unescape(title[1]))
assert received == [['review', 'task-B', 'inspect', 'pending']], received
text = '''```flowchart {name: "review"}
[] inspect: Inspect code
[] verify: Verify result
inspect --> verify
```
```flow_status {name: "review", task: "task-A"}
- [x] inspect
- [x] verify
```
```flow_status {name: "review", task: "task-B"}
- [x] inspect
- [x] verify
```
'''
name, task, node, status = received[0]
text = text.replace('[x]', '[' + chr(0x1F916) + ']')
updated = update_flow_state_in_text(text, name, task, node, status, exact=True)
chart = find_flowchart_by_name(updated, name)
plans, _ = build_node_plan(apply_flow_state(chart, find_flow_state(updated, name, task, exact=True)))
assert [p.id for p in plans] == ['inspect']
other, _ = build_node_plan(apply_flow_state(chart, find_flow_state(updated, name, 'task-A', exact=True)))
assert not other
print('PASS: real popover reset reaches correct task; reset node scheduled; other task unchanged')
