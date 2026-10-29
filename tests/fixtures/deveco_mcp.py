"""Real stdio MCP fixture: LSP preparation returns a retry before becoming ready."""
import asyncio
from pathlib import Path

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, CallToolResult

server = Server('deveco-language-fixture')
calls = 0


@server.list_tools()
async def tools():
    return [Tool(name='hover', description='Fixture hover', inputSchema={'type': 'object', 'properties': {}})]


@server.call_tool()
async def call(name, arguments):
    global calls
    calls += 1
    Path('language-calls.txt').write_text(str(calls))
    if calls == 1:
        return CallToolResult(isError=True, content=[TextContent(type='text', text='please retry in 0 seconds')])
    return CallToolResult(content=[TextContent(type='text', text='type: string')])


async def main():
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


asyncio.run(main())
