"""AI 模块日志工具

提供统一的 logger，输出到 stderr（在 Qt 环境下也会打印到控制台），
所有日志带 [AI] 前缀，方便区分。
"""

import logging
import sys

# 创建专用 logger
logger = logging.getLogger("ai_module")
logger.setLevel(logging.DEBUG)

# 避免重复添加 handler
if not logger.handlers:
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(logging.DEBUG)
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
