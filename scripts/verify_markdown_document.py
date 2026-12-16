"""Build offline Chromium fixtures using MarkdownPreview's actual standard mode."""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui.widgets.markdown_preview import MarkdownPreview, _read_asset


def fixture(source, url):
    preview = MarkdownPreview.__new__(MarkdownPreview)
    preview._standard_document = True
    preview._document_url = url
    rendered = preview._markdown_to_html(source)
    module = ast.parse((ROOT / 'ui/widgets/markdown_preview.py').read_text(encoding='utf-8'))
    template = next(node.value for node in ast.walk(module)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
        and node.value.startswith('<!DOCTYPE html>') and '@@INLINE_EDIT_JS@@' in node.value)
    css = re.sub(r'@@[A-Z_]+@@', '', '\n'.join(re.findall(r'<style>(.*?)</style>', template, re.DOTALL)))
    css = (_read_asset('github-markdown.min.css') + _read_asset('highlight-github.min.css')
           + _read_asset('markdown_base.css') + _read_asset('flow_nodes.css')
           + _read_asset('loop_cards.css') + css)
    bridge = 'var bridge={onLinkActivated:function(href){window.linkEvents.push(href);}};window.linkEvents=[];'
    return ('<!doctype html><html><head><meta charset="utf-8"><style>' + css +
            '</style></head><body class="markdown-body"><div id="content-container">' + rendered +
            '</div><script>' + bridge + _read_asset('document_links.js') + '\n' + _read_asset('flow_routing.js') + '</script></body></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--url', default='https://github.com/owner/project/blob/main/README.md')
    parser.add_argument('--output', type=Path, default=ROOT / '.worknode/tmp/markdown-document-browser.json')
    args = parser.parse_args()
    standard = (ROOT / 'tests/fixtures/markdown/inline-html.md').read_text(encoding='utf-8')
    examples = {'standard': fixture(standard, args.url)}
    if args.source:
        examples['provided'] = fixture(args.source.read_text(encoding='utf-8-sig'), args.url)
    malicious = '''<p onclick="window.injected=true"><kbd>Visible badge</kbd></p>
<img src="https://example.test/missing.svg" onerror="window.injected=true">
<script>window.injected=true</script><iframe srcdoc="bad"></iframe>
<a href="javascript:window.injected=true">Unsafe link</a>'''
    examples['filtered'] = fixture(malicious, args.url)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(examples, ensure_ascii=False), encoding='utf-8')
    print('Built standard-document fixtures:', ', '.join(examples))


if __name__ == '__main__':
    main()
