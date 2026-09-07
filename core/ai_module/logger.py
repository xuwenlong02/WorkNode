"""AI 模块日志工具

提供统一的 logger，输出到 stderr（在 Qt 环境下也会打印到控制台），
所有日志带 [AI] 前缀，方便区分。
"""

import logging
import os
import sys

# 创建专用 logger
logger = logging.getLogger("ai_module")
# 默认打 INFO（SDK 连接/query 发送/流结束/权限·AskUser 触发、技能注入等关键决策点可见）。
# DEBUG 的逐条消息日志（SystemMessage/thinking_tokens/tool_use 分发）会在终端翻滚，
# 需要时用环境变量 AI_MODULE_LOG_LEVEL=DEBUG 临时打开；分析日志走工作流 UI 展示。
_log_level = getattr(logging, os.environ.get("AI_MODULE_LOG_LEVEL", "INFO").upper(), logging.INFO)
logger.setLevel(_log_level)

# 避免重复添加 handler
if not logger.handlers:
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(_log_level)
    formatter = logging.Formatter(
        "[AI] %(asctime)s.%(msecs)03d %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# 不向上传播，避免重复输出
logger.propagate = False


def _truncate(text: str, max_len: int = 500) -> str:
    """截断超长文本用于日志显示"""
    if text is None:
        return "<None>"
    s = str(text)
    if len(s) <= max_len:
        return s
    return s[:max_len] + f"...<+{len(s) - max_len} chars>"


def _to_json_serializable(obj, max_len: int = 500) -> object:
    """递归将对象转为 JSON 可序列化格式，复合类型也递归展开"""
    if obj is None:
        return None
    if isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, bytes):
        return obj.decode("utf-8", errors="replace")[:max_len]
    if isinstance(obj, dict):
        return {str(k): _to_json_serializable(v, max_len) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_json_serializable(v, max_len) for v in obj]
    # dataclass / 普通对象：转成 dict（_fields_ 或属性）
    if hasattr(obj, "__dataclass_fields__"):
        return {
            f: _to_json_serializable(getattr(obj, f, None), max_len)
            for f in obj.__dataclass_fields__
        }
    if hasattr(obj, "__slots__"):
        return {
            s: _to_json_serializable(getattr(obj, s, None), max_len)
            for s in obj.__slots__
        }
    # 尝试 __dict__
    try:
        return {
            k: _to_json_serializable(v, max_len)
            for k, v in obj.__dict__.items()
            if not k.startswith("_")
        }
    except Exception:
        return _truncate(str(obj), max_len)
