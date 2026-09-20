"""Create an independent transcript before launching a forked run."""
import asyncio
import os
from dataclasses import replace

from claude_agent_sdk import fork_session, fork_session_via_store

from .session_store import build_session_store


async def prepare_fork(config):
    if not config.fork_session:
        return config
    if not config.session_id:
        raise ValueError("请选择要分叉的源会话")
    directory = config.cwd or os.getcwd()
    try:
        result = await asyncio.to_thread(fork_session, config.session_id, directory=directory)
    except FileNotFoundError:
        if not config.enable_session_store:
            raise
        result = await fork_session_via_store(
            build_session_store(directory), config.session_id, directory=directory,
        )
    # Resume the newly materialized copy, never hold/resume the source's lock.
    return replace(config, session_id=result.session_id, resume=True, fork_session=False)
