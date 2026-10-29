"""Compatibility import for shared capability-driven MCP discovery."""
from importlib import import_module
import sys
sys.modules[__name__] = import_module("core.ai_module.mcp.discovery")
