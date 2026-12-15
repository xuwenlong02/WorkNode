# -*- coding: utf-8 -*-
"""真机诊断：内置 Mermaid（12.x，ELK 布局）在 MarkdownPreview 惰性注入链路上的渲染冒烟。

**勿在 Bash 沙箱跑**（页面加载会被沙箱中止，理由见 ``diag_help_scenario_smoke.py`` 头注）。
PowerShell 里跑：``.venv\\Scripts\\python.exe scripts\\diag_mermaid_preview.py [文档.md ...]``

核对的是真实链路——``pre[data-wb-mermaid]`` 扫描 → 桥请求宿主 → ``_on_mermaid_requested``
注入本地 ``mermaid.min.js`` + ``initialize`` → ``wbRenderMermaid`` 逐块 ``parse``/``render``：

1. 每个围栏都渲染出 SVG（没有停在 pending / rendering，也没有 ``.mermaid-error``）；
2. 就地编辑标记从源码 pre 迁到了渲染容器（``data-wb-edit``）；
3. 语法错误的图给出带原因的红提示块，其它图不受影响；
4. 换一份文档重渲后同样成立（同一页不重复注入）。

围栏进入视口才渲染，所以把窗口拉得很高让所有块都可见。不传参数时用
``core.markdown.diagram_examples.EXAMPLES`` 的 7 个示例；传了 Markdown 文件就渲染文件里的
```mermaid 围栏（例：用户文档）。只读，不写任何文件。
"""
import json
import re
import sys
import time
import uuid

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401  须先于 QApplication

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

app = QApplication(sys.argv)  # 勿改 QApplication([])：空 argv → setHtml 原生中止

from core.markdown.diagram_examples import examples_document  # noqa: E402
from ui.widgets.markdown_preview import MarkdownPreview  # noqa: E402

BROKEN = "flowchart TB\n    A[开始 --> B(没有闭合的括号"

# 12 的全局对象上没有 version()/getVersion()：版本从内置文件里 Mermaid 传给自己渲染器的
# 那个字面量上读（``X.renderer.draw(r,t,"12.4.1",X)``；文件里还有别的库的 ``version:"0.0.0"``）
import ui.widgets.markdown_preview as _mdp  # noqa: E402

_match = re.search(r'renderer\.draw\(\w+,\w+,"(\d+\.\d+\.\d+)"', _mdp._read_asset("mermaid.min.js") or "")
ASSET_VERSION = _match.group(1) if _match else ""

PROBE = r"""
(function() {
  function text(node) { return node ? node.textContent : ''; }
  var states = {};
  document.querySelectorAll('pre[data-wb-mermaid]').forEach(function(pre) {
    var s = pre.getAttribute('data-wb-mermaid'); states[s] = (states[s] || 0) + 1; });
  // 只数图本身：节点里的图标也是 <svg>，不能算进去
  var svgs = Array.prototype.map.call(document.querySelectorAll('.wb-mermaid > svg'), function(svg) {
    var box = svg.viewBox && svg.viewBox.baseVal;
    return box && box.width ? [Math.round(box.width), Math.round(box.height)] : [0, 0];
  });
  // 12 的全局对象上没有 version()/getVersion()，版本和布局引擎从默认配置里读
  var config = {};
  try { config = window.mermaid && window.mermaid.mermaidAPI ? window.mermaid.mermaidAPI.getConfig() : {}; } catch (e) {}
  return JSON.stringify({
    title: text(document.querySelector('#content-container h1')),
    states: states,
    svgs: svgs,
    errors: Array.prototype.map.call(document.querySelectorAll('.mermaid-error'), function(e) { return e.textContent; }),
    editable: document.querySelectorAll('.wb-mermaid[data-wb-edit]').length,
    mermaidVersion: "@@ASSET_VERSION@@",
    elkBundled: typeof window.mermaid.registerLayoutLoaders === 'function',
    layout: String(config.layout || '')
  });
})()
"""

documents = [('图例示例', examples_document())]
for name in sys.argv[1:]:
    with open(name, encoding='utf-8') as handle:
        documents.append((name.rsplit('\\', 1)[-1].rsplit('/', 1)[-1], handle.read()))
documents.append(('含语法错误', '```mermaid\n' + BROKEN + '\n```\n\n```mermaid\n'
                  + 'flowchart LR\n    A["采集"] --> B["编码"] --> C["发送"]\n```'))

preview = MarkdownPreview()
preview.resize(900, 16000)  # 围栏进视口才渲染：窗口拉高，所有块都可见
preview.enable_inline_edit()
preview.show()
failures = []
state = {'index': -1, 'title': '', 'started': 0.0, 'last': {}}
timer = QTimer()
timer.setInterval(300)


def check(label, fenced, data):
    broken = label == '含语法错误'
    expected_errors = 1 if broken else 0
    if not ASSET_VERSION.startswith('12.') or not data.get('elkBundled') or data.get('layout') != 'elk':
        failures.append(f'{label}: 页面里跑的不是自带 ELK 的 Mermaid 12'
                        f'（文件版本 {ASSET_VERSION!r}，registerLayoutLoaders={data.get("elkBundled")}，'
                        f'默认布局 {data.get("layout")!r}）')
    if len(data.get('svgs', [])) != fenced - expected_errors or len(data.get('errors', [])) != expected_errors:
        failures.append(f'{label}: 渲染数量不对（svg {len(data.get("svgs", []))} / 错误 '
                        f'{len(data.get("errors", []))} / 围栏 {fenced}）')
    if broken and data.get('errors') and '渲染失败' not in data['errors'][0]:
        failures.append(f'{label}: 错误提示不带原因：{data["errors"][0]}')
    if data.get('editable', 0) != len(data.get('svgs', [])):
        failures.append(f'{label}: 就地编辑标记没有迁到渲染容器'
                        f'（{data.get("editable")} / {len(data.get("svgs", []))}）')
    if any(width == 0 for width, _ in data.get('svgs', [])):
        failures.append(f'{label}: 有图宽度为 0')


def tick():
    index = state['index']
    if index >= 0:
        last = state['last']
        fenced = state['fenced']
        states = last['states']
        finished = (states.get('done', 0) + states.get('failed', 0) == fenced
                    and last.get('title') == state['title'])
        elapsed = time.monotonic() - state['started']
        if finished:
            label = documents[index][0]
            print(f'--- {label}: {fenced} 个 mermaid 围栏，{elapsed:.1f}s', flush=True)
            print('   ', last, flush=True)
            check(label, fenced, last)
        elif elapsed <= 90:
            return  # 这一份还没好，继续等
        else:
            failures.append(f'{documents[index][0]}: 90 秒内没渲染完 {last.get("states")}，页面标题 {last.get("title")!r}')
            print(f'--- {documents[index][0]}: TIMEOUT {last}', flush=True)
    if index + 1 >= len(documents):
        timer.stop()
        finish()
        return
    state['index'] = index + 1
    label, document = documents[state['index']]
    # 标题放在最前：探针靠它确认页面上已经是这份新文档
    state['title'] = '探针-' + uuid.uuid4().hex[:8]
    state['fenced'] = len(re.findall(r'^```mermaid', document, re.M))
    state['started'] = time.monotonic()
    state['last'] = {'done': 0, 'failed': 0, 'title': '', 'states': {}, 'svgs': [], 'errors': [], 'editable': 0}
    preview.set_markdown('# ' + state['title'] + '\n\n' + document)


def finish():
    """收尾卫生：先停两个定时器再销毁预览，最后退出。

    定时器若还活着，预览 deleteLater 之后的下一拍探针会在槽里碰到已删除的对象——
    PyQt6 对槽内未处理异常直接 qFatal，检查全过也会以 0xC0000409 收场。
    """
    timer.stop()
    poll_timer.stop()
    preview.hide()
    preview.clear()
    preview.deleteLater()
    if failures:
        print('SMOKE FAILED:', *failures, sep='\n  ', flush=True)
        code = 1
    else:
        print('SMOKE OK: Mermaid 12（ELK）惰性注入链路渲染正常', flush=True)
        code = 0
    QTimer.singleShot(800, lambda: (app.quit(), setattr(app, '_exit_code', code)))


timer.timeout.connect(tick)
timer.start()


def poll():
    """每拍探一次页面（探针结果存起来，tick 里读）；键缺的补上，免得 tick 里到处 get。"""
    if state['index'] >= 0:
        def store(value):
            data = json.loads(value or '{}')
            for key, default in (('states', {}), ('svgs', []), ('errors', [])):
                data.setdefault(key, default)
            state['last'] = data
        preview.web.page().runJavaScript(PROBE.replace('@@ASSET_VERSION@@', ASSET_VERSION), store)


poll_timer = QTimer()
poll_timer.setInterval(250)
poll_timer.timeout.connect(poll)
poll_timer.start()
code = app.exec()
del preview
sys.exit(getattr(app, '_exit_code', 1))