"""Read-only installed SDK + real standalone MCP smoke; --online also checks official TOCs/content."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


async def stdio_smoke():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    params = StdioServerParameters(command=sys.executable, args=['-X', 'utf8', '-m', 'core.ai_module.mcp.harmony_docs'],
                                   cwd=str(ROOT), env=dict(os.environ))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            response = await session.call_tool('list_sources', {})
            assert not response.isError, response
            result = json.loads(response.content[0].text)
            return dict(tools=[tool.name for tool in tools.tools], sdk_count=len(result['sdk']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--online', action='store_true')
    parser.add_argument('--output')
    args = parser.parse_args()
    from core.ai_module.mcp.harmony_docs.service import HarmonyDocs
    service = HarmonyDocs()
    result = dict(standalone=asyncio.run(stdio_smoke()), sources=service.list_sources()['sdk'])
    print('Standalone MCP handshake and source discovery completed.', flush=True)
    started = time.monotonic()
    hits = service.search('createHttp')['sdk']['matches']
    result['sdk_search'] = dict(matches=len(hits), seconds=round(time.monotonic() - started, 3))
    if hits:
        hit = hits[0]
        source = service.read(hit['uri'], hit['line'], 3)
        result['sdk_search'].update(uri=hit['uri'], line=hit['line'], version=hit['version'],
                                    api_version=hit['api_version'], sha256=source['sha256'], read_lines=len(source['lines']))
    if args.online:
        started = time.monotonic()
        found = service.search('http', source='official')['official']
        matches = [item for item in found['matches'] if item['uri'].endswith('/js-apis-http.md')]
        result['official_search'] = dict(seconds=round(time.monotonic() - started, 3), matches=len(found['matches']),
                                         indexed_documents=found['indexed_documents'], warnings=found['warnings'],
                                         results=[item['uri'] for item in found['matches']])
        if not matches:
            print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
            raise RuntimeError('Official catalogue did not return HTTP API documentation')
        read = service.read(matches[0]['uri'], 1, 20)
        result['official_read'] = dict(uri=read['uri'], version=read['version'], sha256=read['sha256'],
                                       total_lines=read['total_lines'], read_lines=len(read['lines']))
        try:
            service.read('https://developer.huawei.com/consumer/cn/doc/harmonyos-references/js-apis-http')
        except (OSError, ValueError) as exc:
            result['huawei_page_boundary'] = str(exc)
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
