from contextlib import asynccontextmanager
from uuid import uuid4

from core.ai_module.opencode_protocol.runtime import NativeRuntime
from ..launchers import agent_command
from .options import process_environment, validate_options


@asynccontextmanager
async def device_scope(config):
    # Native shell can address arbitrary devices. Hold the Harmony domain for a
    # writable run; plans/models/status do not acquire a device lease.
    if config.permission_mode in ('plan', 'rejectAll'):
        yield
        return
    from core.integrations.agent_tool_host import device_lease
    service, lease = device_lease('*', 'deveco-agent-' + uuid4().hex, 'DevEco 原生设备会话')
    config._deveco_device_lease = (service, lease)
    try:
        yield
    finally:
        del config._deveco_device_lease
        service.release(lease)


async def verify_contract(transport, health):
    from ..contracts import verify
    verify(await transport.request('GET', '/doc', scoped=False), health.get('version'))


RUNTIME = NativeRuntime('deveco', 'DevEco Code', 'DEVECO', ('0.2.4',),
                        agent_command, validate_options, process_environment,
                        verify_contract=verify_contract, scope=device_scope)
