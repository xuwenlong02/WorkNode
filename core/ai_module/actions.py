"""动作注册表 — 把宿主 Python 函数暴露为 agent 可调用的工具（actions 扩展）。

action = 宿主程序注册的可调用对象，经进程内 MCP 服务器（create_sdk_mcp_server）
发布给 Claude agent，agent 用 ``mcp__ai_actions__<name>`` 调用，函数返回值
（dict/list/str）序列化为 JSON 文本回传。

用法::

    from ai_module.actions import get_action_registry

    reg = get_action_registry()

    @reg.register("query_kline", description="查询股票日K线",
                  parameters={"type": "object",
                              "properties": {"code": {"type": "string"}},
                              "required": ["code"]})
    def query_kline(code: str) -> dict:
        return {"code": code, "closes": [...]}

client.py 在 ClaudeConfig.enable_actions（默认开）且注册表非空时自动挂载，
宿主无需改调用代码。仅依赖 claude_agent_sdk 与本包 logger。
"""

from __future__ import annotations

import asyncio
import inspect
import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from claude_agent_sdk import create_sdk_mcp_server, tool

from .logger import logger

# MCP 服务器与工具命名（SDK 完整调用名：mcp__ai_actions__<name>）
ACTIONS_SERVER_NAME = "ai_actions"
ACTIONS_TOOL_PREFIX = f"mcp__{ACTIONS_SERVER_NAME}__"

# 单个 action 的最长执行时间（秒）；超时按失败返回，避免 agent 永久挂起
ACTION_TIMEOUT_SEC = 300

# 函数注解 → JSON Schema 类型
_TYPE_MAP = {str: "string", int: "integer", float: "number",
             bool: "boolean", list: "array", dict: "object"}


@dataclass
class ActionSpec:
    """一个动作：可调用对象 + JSON Schema 参数描述"""

    name: str
    func: Callable
    description: str = ""
    parameters: Dict[str, Any] = None
    is_async: bool = False
    source: str = ""


def _infer_schema(func: Callable) -> Dict[str, Any]:
    """从函数签名推断宽松的 JSON Schema（有默认值的参数为可选）"""
    try:
        sig = inspect.signature(func)
    except (TypeError, ValueError):
        return {"type": "object", "properties": {}}

    properties, required = {}, []
    for param_name, param in sig.parameters.items():
        if param_name in ("self", "cls") or param.kind in (
            inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD,
        ):
            continue
        annotation = param.annotation
        json_type = _TYPE_MAP.get(annotation, "string")
        prop: Dict[str, Any] = {"type": json_type}
        if param.default is not inspect.Parameter.empty:
            prop["default"] = param.default
        else:
            required.append(param_name)
        properties[param_name] = prop

    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


def _describe(func: Callable, fallback: str = "") -> str:
    """取函数 docstring 首段作为工具描述"""
    doc = inspect.getdoc(func)
    if doc:
        return doc.strip().split("\n\n")[0].strip()
    return fallback or f"执行动作"


class ActionRegistry:
    """动作注册表（支持装饰器与直接调用两种注册方式）"""

    def __init__(self) -> None:
        self._actions: Dict[str, ActionSpec] = {}

    # ---------------- 注册 ----------------

    def register(self, name: str = None, description: str = "",
                 parameters: Dict[str, Any] = None, source: str = ""):
        """注册动作。可直接传函数，也可作装饰器用：

        - ``reg.register("name", func)`` → 直接注册
        - ``@reg.register("name")`` / ``@reg.register()``（取函数名）→ 装饰器
        """
        def _wrap(func: Callable) -> Callable:
            action_name = (name or getattr(func, "__name__", "")).strip()
            if not action_name:
                raise ValueError("动作名不能为空")
            self._actions[action_name] = ActionSpec(
                name=action_name,
                func=func,
                description=(description or _describe(func)).strip(),
                parameters=parameters or _infer_schema(func),
                is_async=asyncio.iscoroutinefunction(func),
                source=source,
            )
            return func

        return _wrap

    def unregister(self, name: str) -> None:
        self._actions.pop(name, None)

    # ---------------- 查询 ----------------

    def get(self, name: str) -> Optional[ActionSpec]:
        return self._actions.get(name)

    def list_actions(self) -> List[Dict[str, Any]]:
        return [
            {"name": a.name, "description": a.description,
             "parameters": a.parameters, "async": a.is_async, "source": a.source}
            for a in self._actions.values()
        ]

    def __len__(self) -> int:
        return len(self._actions)


def _serialize_result(result: Any) -> str:
    """动作返回值 → MCP 工具结果文本（dict/list 走 JSON，其余 str()）"""
    if isinstance(result, (dict, list)):
        return json.dumps(result, ensure_ascii=False, default=str)
    if result is None:
        return "null"
    return str(result)


def _build_handler(spec: ActionSpec):
    """为单个动作生成 MCP 工具 handler（同步函数放线程池，避免阻塞 SDK 事件循环）"""
    @tool(spec.name, spec.description, spec.parameters)
    async def _handler(args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            if spec.is_async:
                result = await asyncio.wait_for(spec.func(**args), timeout=ACTION_TIMEOUT_SEC)
            else:
                result = await asyncio.wait_for(
                    asyncio.to_thread(spec.func, **args), timeout=ACTION_TIMEOUT_SEC,
                )
            text = _serialize_result(result)
            logger.debug("action %s 完成: %s...", spec.name, text[:120])
        except asyncio.TimeoutError:
            text = json.dumps(
                {"success": False, "error": f"动作 {spec.name} 执行超时(>{ACTION_TIMEOUT_SEC}s)"},
                ensure_ascii=False,
            )
            logger.warning("action %s 超时", spec.name)
        except Exception as e:
            # 动作失败以文本形式回传，agent 可据此调整策略而不是整轮中断
            text = json.dumps(
                {"success": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False,
            )
            logger.warning("action %s 执行失败: %s", spec.name, e)
        return {"content": [{"type": "text", "text": text}]}

    return _handler


def build_actions_mcp_server(registry: ActionRegistry = None):
    """构建动作集的进程内 MCP 服务器配置（注册表为空时返回 None）"""
    reg = registry or get_action_registry()
    if not len(reg):
        return None
    handlers = [_build_handler(spec) for spec in reg._actions.values()]
    return create_sdk_mcp_server(
        name=ACTIONS_SERVER_NAME,
        version="1.0.0",
        tools=handlers,
    )


# 全局单例
_registry = ActionRegistry()


def get_action_registry() -> ActionRegistry:
    """获取全局动作注册表单例"""
    return _registry
