"""Isolated multilspy adapter. This module depends only on stdlib and multilspy."""
import json
import os
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .model import add_file

KINDS = {2:'module',3:'namespace',4:'package',5:'class',6:'method',7:'property',8:'field',9:'constructor',
    10:'enum',11:'interface',12:'function',13:'variable',14:'constant',22:'enum_member',23:'struct',24:'event',25:'operator',26:'type'}
REFERENCE_KINDS = {'class','method','constructor','enum','interface','function','struct','type','field','property','constant'}


def point(value):
    return value['line'], value['character']


def span_contains(span, position):
    return point(span['start'])<=position<point(span['end'])


def progress(message):
    print('WORKNODE_PROGRESS '+message, flush=True)


def create_server(workspace,language):
    from multilspy import SyncLanguageServer
    from multilspy.multilspy_config import MultilspyConfig
    from multilspy.multilspy_logger import MultilspyLogger
    config = MultilspyConfig.from_dict({'code_language': language,'start_independent_lsp_process':False})
    lsp = SyncLanguageServer.create(config,MultilspyLogger(),workspace,timeout=45)
    if os.name=='nt' and language=='typescript':
        # multilspy 0.1.1 returns npm's POSIX shim on Windows; launch the official JS entry via Node.
        launch = lsp.language_server.server.process_launch_info
        entry = Path(launch.cmd[0]).parent.parent/'typescript-language-server'/'lib'/'cli.mjs'
        if not entry.is_file() or not shutil.which('node'):
            raise ValueError('未找到 TypeScript Language Server 的 Node 入口，请安装 Node.js 后重试。')
        launch.cmd = [shutil.which('node'),str(entry),'--stdio']
    return lsp


def analyze(job):
    project, roots = job['project'], [Path(root) for root in job['roots']]
    files = job['files']
    nodes = {'project':{'id': 'project','label': Path(project).name,'kind': 'project'}}
    file_ids = {os.path.normcase(file):add_file(nodes,file,project,roots) for file in files}
    for file,info in files.items():
        nodes[file_ids[os.path.normcase(file)]]['language'] = info['language']
    groups = defaultdict(list)
    for file, info in files.items():
        groups[(info['workspace'],info['language'])].append(file)
    diagnostics, counts, edges, total_symbols, coverage = [], Counter(), Counter(), 0, []
    for (workspace, language), paths in sorted(groups.items()):
        if language=='arkts':
            continue  # ArkAnalyzer runs in its own Node process; the host merges its facts.
        progress('启动 '+language+' 语言服务（首次可能下载语言服务及其运行时）…')
        selected, by_file = [], defaultdict(list)
        report = {'language': language,'workspace': workspace,'files': len(paths),'indexed_files': 0,
                      'symbols': 0,'failed_queries': 0,'status': 'indexed','error': ''}
        coverage.append(report)
        try:
            lsp = create_server(workspace,language)
            with lsp.start_server():
                for index, file in enumerate(paths):
                    progress(f'{language}：读取符号 {index+1}/{len(paths)} · {Path(file).name}')
                    relative = str(Path(file).relative_to(workspace))
                    try:
                        symbols, _ = lsp.request_document_symbols(relative)
                    except Exception as exc:  # noqa: BLE001 -- A failed server request is an explicit coverage gap.
                        if isinstance(exc,AssertionError) and str(exc).endswith(': None'):
                            # LSP permits null for files with no symbols; multilspy asserts on it.
                            symbols = []
                        else:
                            report['failed_queries'] += 1
                            diagnostics.append(file+'：符号查询失败 '+str(exc)[:240])
                            continue
                    report['indexed_files'] += 1
                    for symbol in symbols:
                        location = symbol.get('selectionRange') or symbol.get('range') or symbol.get('location',{}).get('range')
                        if not location:
                            continue
                        start = location['start']
                        key = 'symbol:'+file+':'+str(start['line'])+':'+str(start['character'])+':'+symbol['name']
                        node = {'id': key,'label': symbol['name'],'kind': KINDS.get(int(symbol['kind']),'symbol'),
                            'file': file,'line': start['line']+1,'column': start['character'],'parent': file_ids[os.path.normcase(file)],
                            'detail': symbol.get('detail',''),'position': start,'language':language}
                        if 'range' in symbol:
                            node['range'] = symbol['range']
                        nodes[key] = node
                        by_file[os.path.normcase(file)].append(node)
                        selected.append(node)
                # DocumentSymbol ranges are real containment; SymbolInformation location ranges are not.
                for file, members in by_file.items():
                    containers = [node for node in members if node.get('range')]
                    for node in members:
                        ancestors = [other for other in containers if other['id']!=node['id'] and
                            span_contains(other['range'],point(node['position'])) and
                            (not node.get('range') or other['range']!=node['range'])]
                        if ancestors:
                            parent = min(ancestors,key=lambda item:(item['range']['end']['line']-item['range']['start']['line'],
                                item['range']['end']['character']-item['range']['start']['character']))
                            node['parent'] = parent['id']
                query_nodes = [node for node in selected if node['kind'] in REFERENCE_KINDS or
                    (node['kind']=='variable' and nodes[node['parent']]['kind'] in ('file','class','struct','module','namespace'))]
                if len(query_nodes)>5000:
                    report['failed_queries'] += len(query_nodes)-5000
                    diagnostics.append(language+'：引用查询仅覆盖前 5000 个符号，请缩小关注目录；符号节点仍完整展示。')
                for index, node in enumerate(query_nodes[:5000]):
                    progress(f'{language}：查询引用 {index+1}/{min(5000,len(query_nodes))} · {node["label"]}')
                    try:
                        references = lsp.request_references(str(Path(node['file']).relative_to(workspace)),node['position']['line'],node['position']['character'])
                        for reference in references:
                            path = reference.get('absolutePath')
                            if not path:
                                path = unquote(urlsplit(reference['uri']).path).lstrip('/') if os.name=='nt' else unquote(urlsplit(reference['uri']).path)
                            path = str(Path(path).resolve())
                            file_key = file_ids.get(os.path.normcase(path))
                            if not file_key:
                                continue
                            position = point(reference['range']['start'])
                            owners = [item for item in by_file.get(os.path.normcase(path),[]) if item.get('range') and span_contains(item['range'],position)]
                            owner = min(owners,key=lambda item:(item['range']['end']['line']-item['range']['start']['line'],
                                item['range']['end']['character']-item['range']['start']['character']))['id'] if owners else file_key
                            if owner!=node['id']:
                                edges[(owner,node['id'],'引用')] += 1
                    except Exception as exc:  # noqa: BLE001 -- Preserve other symbols when one server request fails.
                        report['failed_queries'] += 1
                        diagnostics.append(node['label']+'：引用查询失败 '+str(exc)[:200])
        except Exception as exc:  # noqa: BLE001 -- One language failure must not discard other languages' results.
            report['error'] = str(exc)[:600]
            report['status'] = 'partial' if report['indexed_files'] else 'failed'
            diagnostics.append(language+' 语言服务失败：'+report['error'])
        finally:
            report['symbols'] = len(selected)
            if report['status']=='indexed' and report['failed_queries']:
                report['status'] = 'partial'
            counts[language] += len(selected)
            total_symbols += len(selected)
    return {'version': 2,'engine': 'Microsoft multilspy 0.1.1 / LSP','project': project,'roots': job['roots'],
        'created_at': datetime.now(timezone.utc).isoformat(),'nodes': list(nodes.values()),
        'edges': [{'src': a,'dst': b,'kind': kind,'count': count} for (a,b,kind),count in sorted(edges.items())],
        'files': len(files),'symbols': total_symbols,'languages': counts,'coverage':coverage,'diagnostics': diagnostics,'unsupported': job['unsupported']}


if __name__=='__main__':
    job = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    result = analyze(job)
    Path(job['output']).write_text(json.dumps(result,ensure_ascii=False), encoding='utf-8')
