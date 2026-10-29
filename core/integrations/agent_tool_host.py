"""Narrow host services for optional agent tool packages; no UI or vendor runtime."""
import asyncio
from collections import deque
from pathlib import Path
from uuid import uuid4

from core.execution.tasks import TaskRun, TaskSpec


async def execute(project, argv, *, label, env=None, timeout=600):
    project = str(Path(project).resolve())
    events = deque(maxlen=40)
    run = TaskRun(project, [TaskSpec(uuid4().hex, label, tuple(argv), project, env or {})], events.append)
    run.start()
    try:
        async with asyncio.timeout(timeout):
            while not run.done.is_set():
                await asyncio.sleep(.05)
    except BaseException:
        # Cancel cannot block the event loop or leave a child writing after release.
        async def cleanup():
            await asyncio.to_thread(run.cancel)
            while not run.done.is_set():
                await asyncio.sleep(.05)
        closing = asyncio.create_task(cleanup())
        while not closing.done():
            try:
                await asyncio.shield(closing)
            except asyncio.CancelledError:
                pass  # Repeated Stop must wait for the same owned cleanup.
        closing.result()
        raise
    finished = next((row for row in reversed(events) if row['kind'] == 'task_finished'), {})
    output = next((row for row in reversed(events) if row['kind'] == 'output'), {})
    return {'state': run.state, 'exit_code': run.exit_code, 'log_path': finished.get('log_path', ''),
            'output': output.get('tail', '')[-12000:]}


def device_lease(serial, owner, purpose='DevEco 工具'):
    from core.devices import DeviceRef, get_device_service
    service = get_device_service()
    return service, service.acquire(DeviceRef('harmony', serial), owner, purpose)


def managed_tools_directory(name):
    from config.runtime_paths import state_dir
    return state_dir() / 'tools' / name


def service_config(config, provider):
    """Resolve the requested service's saved profile, never the caller's model/credentials."""
    from copy import deepcopy
    from dataclasses import fields
    from core.ai_module.ai_config import load_config
    from core.ai_module.config import AIConfig
    from core.ai_module.service_profiles import config_for_service, profile_fields
    profile = config_for_service(load_config(config.cwd), provider)
    supported = {field.name for field in fields(AIConfig)}
    values = {key: deepcopy(getattr(profile, key)) for key in profile_fields(provider) if key in supported}
    return AIConfig(provider=provider, cwd=config.cwd, add_dirs=deepcopy(config.add_dirs),
                    strict=config.strict, extensions=deepcopy(config.extensions), **values)


def record_service_usage(config, usage, step):
    from core.ai_module.ai_config import load_config
    from core.ai_module.ai_usage import append_usage, make_record
    from core.ai_module.pricing import usage_cost
    cost, basis = usage_cost(usage, load_config(config.cwd))
    append_usage(config.cwd, make_record(usage, step=step, cost_usd=cost, cost_basis=basis))


def require_device_serial(serial):
    from core.devices import get_device_service
    if serial == '*':
        raise ValueError('请指定完整设备序列号，不能使用通配符或设备别名')
    if not any(device.serial == serial for device in get_device_service().discover('harmony')):
        raise ValueError('未发现该设备；请使用设备管理页列出的完整序列号，不使用名称或子串')
