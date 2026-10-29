"""Reproduce the pinned REA static study; never launch the analyzed application."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

SOURCES = (
    'package.json', 'product.json', 'out/main.js', 'out/bootstrap-fork.js',
    'out/vs/workbench/api/node/extensionHostProcess.js',
    'out/vs/platform/terminal/node/ptyHostMain.js',
)


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def run(command, output, error):
    started = time.monotonic()
    with output.open('wb') as stdout, error.open('wb') as stderr:
        result = subprocess.run(command, stdout=stdout, stderr=stderr, check=False)
    return dict(returncode=result.returncode, elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--rea-cli', type=Path, help='Explicit rea-agents/scripts/rea.mjs path')
    parser.add_argument('--trace', action='store_true', help='Reuse evidence to trace the PTY module')
    args = parser.parse_args()
    target, output = args.application.resolve(), args.output.resolve()
    if output.exists():
        parser.error('Choose a new output directory to preserve previous evidence.')
    if any(not (target / path).is_file() for path in SOURCES):
        parser.error('Application must contain all six selected resources/app files; see SOURCES.')
    node = shutil.which('node')
    rea_command = shutil.which('rea.cmd') or shutil.which('rea')
    cli = args.rea_cli or (Path(rea_command).parent / 'node_modules/rea-agents/scripts/rea.mjs'
                           if rea_command else None)
    if not node or not cli or not cli.is_file():
        parser.error('Install the official rea-agents package globally, or supply --rea-cli.')
    version = subprocess.run([node, str(cli), '--version'], capture_output=True,
                             text=True, encoding='utf-8', check=True).stdout.strip()
    if version != '6.5.0':
        parser.error(f'This recipe pins REA 6.5.0; found {version}. Review its schemas before adapting.')
    output.mkdir(parents=True)
    command = [node, str(cli), 'analyze-javascript-application', str(target), '--format', 'json',
               '--max-semantic-nodes', '20000', '--max-semantic-nodes-per-file', '5000',
               '--max-heap-mb', '1024', '--analysis-timeout-ms', '90000']
    for path in SOURCES:
        command += ['--source-path', path]
    hashes = {path: hashlib.sha256((target / path).read_bytes()).hexdigest() for path in SOURCES}
    evidence_file = output / 'application-evidence.json'
    result = run(command, evidence_file, output / 'application-stderr.log')
    save_json(output / 'analysis-run.json', dict(result, command=command, selected_sources=SOURCES,
                                               source_hashes=hashes, rea_version=version))
    if result['returncode']:
        raise SystemExit(f'REA failed; retain partial evidence and stderr under {output}')
    if args.trace:
        # Preserve the original Evidence unchanged, including its authenticated identity.
        evidence = json.loads(evidence_file.read_text(encoding='utf-8-sig'))
        nodes = evidence['normalized_result']['graph']['nodes']
        matches = [node['node_id'] for node in nodes if node['kind'] == 'javascript-module'
                   and node.get('identity', {}).get('namespace') == 'source-module'
                   and any(observation.get('label') == SOURCES[-1]
                           for observation in node.get('observations', []))]
        if len(matches) != 1:
            raise SystemExit('PTY source module is absent or ambiguous; inspect the saved evidence.')
        parameters = dict(seed=dict(kind='node-id', value=matches[0]), direction='outgoing')
        del nodes, evidence
        trace_input = output / 'trace-input.json'
        with trace_input.open('wb') as stream, evidence_file.open('rb') as source:
            stream.write(b'{"application":')
            shutil.copyfileobj(source, stream)
            stream.write(b',')
            stream.write(json.dumps(parameters)[1:].encode('utf-8'))
        trace_result = run([node, '--max-old-space-size=3072', str(cli),
                            'trace-application-feature', str(trace_input), '--format', 'json'],
                           output / 'pty-trace.json', output / 'pty-trace-stderr.log')
        save_json(output / 'trace-run.json', dict(trace_result, parameters=parameters))
        if trace_result['returncode']:
            raise SystemExit(f'Trace failed; preserve its stderr under {output}')
    print(f'Evidence saved to {output}')


if __name__ == '__main__':
    main()
