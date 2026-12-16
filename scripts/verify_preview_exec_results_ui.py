"""Real PowerShell/Git Bash results plus Chromium navigation/deletion checks."""
import argparse
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import QCoreApplication, Qt
from core.md_plugins import PluginContext, render_markdown
from ui.preview_exec import PreviewCommandRunner
from ui.preview_exec_results import PreviewExecutionResults


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--playwright', default=str(ROOT / '.worknode/tmp/prose-browser/node_modules/playwright-core'))
    parser.add_argument('--chrome', default=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    args = parser.parse_args()
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QCoreApplication.instance() or QCoreApplication([])

    def wait_for(predicate, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            app.processEvents()
            if predicate():
                return
            time.sleep(.01)
        raise AssertionError('Timed out waiting for execution result')

    work = ROOT / '.worknode/ai_work'
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='exec-results-', dir=work) as folder:
        scope = (folder, 'schedule.md', 'step A')
        markdown = ("# Command results\n\n```powershell\nWrite-Output 'powershell start'; "
                    "Start-Sleep -Milliseconds 700; Write-Output 'powershell end'\n```\n\n"
                    "```gitbash\nprintf 'gitbash output\\n'\n```\n")
        blocks = []
        html = render_markdown(markdown, PluginContext(project_path=folder, code_blocks=blocks))
        runner = PreviewCommandRunner(cwd=folder)
        results = PreviewExecutionResults(runner, lambda _: None, lambda _: None)
        runner.job_output.connect(results.output)
        runner.job_finished.connect(results.finish)
        try:
            assert results.run(scope, blocks, 'powershell', blocks[0]['code'], 0)
            assert results.run(scope, blocks, 'powershell', blocks[0]['code'], 0)
            assert runner._seq == 1, 'Duplicate clicks must share a process'
            wait_for(lambda: any(r.output for r in results.results.values()) or not results.jobs)
            assert any('powershell start' in r.output for r in results.results.values()), results.replay(scope, blocks)
            active = results.replay(scope, blocks)
            assert results.replay((folder, 'schedule.md', 'step B'), blocks) == []
            wait_for(lambda: not results.jobs)
            first = results.replay(scope, blocks)
            assert 'powershell end' in first[0][3] and first[0][1] == 'exec-ok'
            assert results.run(scope, blocks, 'powershell', blocks[0]['code'], 0)
            wait_for(lambda: not results.jobs)
            assert len(results.replay(scope, blocks)) == 1
            assert results.replay(scope, blocks)[0][0] == first[0][0]
            assert results.run(scope, blocks, 'gitbash', blocks[1]['code'], 1)
            wait_for(lambda: not results.jobs)
            both = results.replay(scope, blocks)
            assert len(both) == 2 and 'gitbash output' in both[1][3] and both[1][1] == 'exec-ok'
            assert runner._seq == 3
            assert results.delete(first[0][0], scope)
            after_delete = results.replay(scope, blocks)
        finally:
            runner.shutdown()
            wait_for(lambda: not runner.is_busy())

    module = ast.parse((ROOT / 'ui/widgets/markdown_preview.py').read_text(encoding='utf-8'))
    template = next(n.value for n in ast.walk(module)
                    if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and n.value.startswith('<!DOCTYPE html>') and '@@EXEC_RESULTS_JS@@' in n.value)
    css = re.sub(r'@@[A-Z_]+@@', '', '\n'.join(re.findall(r'<style>(.*?)</style>', template, re.DOTALL)))
    script = ("var events={deleted:[],stopped:[]}; var bridge={onExecDelete:id=>events.deleted.push(id),"
              "onExecStop:id=>events.stopped.push(id)}; function wbAppendTarget(){return document.getElementById('content-container');}\n"
              + (ROOT / 'ui/markdown_assets/exec_results.js').read_text(encoding='utf-8'))
    page = ('<!doctype html><meta charset="utf-8"><style>' + css + '</style><main id="content-container">'
            + html + '</main><script>' + script + '</script>')
    fixture = work / 'exec-results-browser.json'
    fixture.write_text(json.dumps(dict(html=page, active=active, both=both, after_delete=after_delete)), encoding='utf-8')
    subprocess.run(['node', str(ROOT / 'tests/preview_exec_results_browser.cjs'), args.playwright,
                    str(fixture), args.chrome, str(work / 'exec-results-before-delete.png')], check=True, cwd=ROOT)
    print('PASS: real PowerShell/Git Bash, duplicate process prevention, background completion and reruns')


if __name__ == '__main__':
    main()
