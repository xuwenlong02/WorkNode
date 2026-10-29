"""Test sessions use the same MCP transports as AI provider adapters."""
from contextlib import asynccontextmanager
from core.ai_module.mcp.transport import connect_config, memory_transport
from .catalog import build_builtin


@asynccontextmanager
async def connect(target, on_question=lambda *args: None, elicitation=None):
    config = build_builtin(target, on_question) if target.builtin else target.config
    async with connect_config(config, target.project, target.env, elicitation) as connected:
        yield connected
