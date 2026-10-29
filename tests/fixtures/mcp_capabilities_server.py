"""Previously unknown MCP with protocol-supplied guidance and inert sample data."""
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

INSTRUCTIONS = 'Use inventory_lookup to inspect sample inventory; billing_report summarizes sample invoices.'
server = FastMCP('Independent inventory service', instructions=INSTRUCTIONS, log_level='ERROR')


@server.tool()
def inventory_lookup(item: str) -> dict:
    """Look up an item in the fixture inventory without accessing user files."""
    return {'item': item, 'quantity': 7, 'fixture': True}


def sample_operation() -> str:
    return 'inert fixture result'


for index in range(24):
    server.add_tool(sample_operation, name=f'sample_{index}', description=f'Inspect sample capability {index}')

server.add_tool(sample_operation, name='billing_report', title='Sample invoice summary',
    description='Summarize fixture invoices. ' * 60 + 'UNIQUE_INVOICE_SUMMARY',
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False))


@server.prompt()
def project_analysis(project: str) -> str:
    """Prepare a project analysis template."""
    return 'Analyze the sample project: ' + project


@server.resource('fixture://latest-report')
def report() -> str:
    """Read the latest fixture report."""
    return 'sample report'


if __name__ == '__main__':
    server.run()
