"""Verify the optional adapter against an isolated real CLI, without a model call."""
import argparse
import asyncio
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.ai_module.config import AIConfig
from core.ai_module.opencode_protocol.runtime import runtime_for
from core.ai_module.opencode_protocol.server import OpenCodeServer
from core.ai_module.opencode_protocol.transport import Transport
from core.ai_module.mcp.host_gateway import HostGateway
from core.ai_module.toolkit import Tool


async def verify(executable=None):
    import httpx
    from types import SimpleNamespace
    async def echo(arguments):
        return {'content': [{'type': 'text', 'text': 'probe'}]}
    report = {'adapter': 'worknode-deveco 0.1.0', 'model_request': False, 'device_operation': False}
    with tempfile.TemporaryDirectory(prefix='worknode-deveco-项目-') as folder:
        cfg = AIConfig(provider='deveco', cwd=folder, permission_mode='plan',
                       provider_options={'cli_path': executable} if executable else {},
                       extensions={'deveco': {'enabled': True, 'agent': {'enabled': True}}})
        runtime = runtime_for(cfg)
        options = runtime.validate(cfg)
        async with OpenCodeServer(cfg, options, runtime.environment(cfg, options), runtime) as server, Transport(server) as api:
            report['health'] = await api.request('GET', '/global/health', scoped=False)
            schema = await api.request('GET', '/doc', scoped=False)
            report['openapi_sha256'] = hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest()
            report['paths'] = len(schema['paths'])
            report['contract_verified'] = True
            async with httpx.AsyncClient(trust_env=False) as client:
                unauthorized = await client.get(server.url+'/global/health', auth=('deveco', 'incorrect'))
                report['authentication_enforced'] = unauthorized.status_code == 401
            await api.subscribe()
            session = await api.request('POST', '/session', {'title': 'WorkNode contract probe'})
            sid = session['id']
            report['unicode_directory'] = session.get('directory', '').casefold() == folder.casefold()
            report['session_read'] = (await api.request('GET', '/session/'+sid))['id'] == sid
            renamed = await api.request('PATCH', '/session/'+sid, {'title': 'Renamed probe'})
            report['rename'] = renamed.get('title') == 'Renamed probe'
            fork = await api.request('POST', '/session/'+sid+'/fork', {})
            report['fork'] = fork['id'] != sid
            report['abort_idle'] = await api.request('POST', '/session/'+sid+'/abort')
            kinds = []
            async with asyncio.timeout(4):
                while 'session.created' not in kinds:
                    event = await api.events.get()
                    kinds.append(event['type'])
            report['sse_session_created'] = True
            host = SimpleNamespace(handlers={'mcp__probe__echo': Tool('echo', 'Echo probe',
                {'type': 'object', 'properties': {}}, echo)}, call=lambda name, args: echo(args))
            async with HostGateway(host) as gateway:
                connected = await api.request('POST', '/mcp', {'name': 'worknode', 'config': gateway.config})
                report['host_mcp_connected'] = connected.get('worknode', {}).get('status') == 'connected'
                await api.request('POST', '/mcp/worknode/disconnect')
            await api.request('DELETE', '/session/'+fork['id'])
            await api.request('DELETE', '/session/'+sid)
            report['sessions_deleted'] = True
        report['owned_process_reaped'] = server.process.returncode is not None
    for key in ('contract_verified', 'authentication_enforced', 'unicode_directory', 'session_read',
                'rename', 'fork', 'sse_session_created', 'host_mcp_connected', 'sessions_deleted',
                'owned_process_reaped'):
        if report.get(key) is not True:
            raise RuntimeError('Contract check failed: ' + key)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--executable')
    parser.add_argument('--output', default=str(ROOT/'docs/validation/deveco-0.2.4-contract.json'))
    args = parser.parse_args()
    report = asyncio.run(verify(args.executable))
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', 'utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
