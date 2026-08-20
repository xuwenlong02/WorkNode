"""工具函数"""

import os
from datetime import datetime, timedelta, timezone


def ensure_dir(path: str) -> None:
    """确保目录存在"""
    os.makedirs(path, exist_ok=True)


def get_iso_timestamp(days_ago: int = 0) -> str:
    """获取 ISO8601 格式时间戳"""
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def normalize_path(path: str) -> str:
    """标准化路径（统一分隔符）"""
    return os.path.normpath(path)


def to_posix_path(path: str) -> str:
    """路径分隔符统一为 /（用于展示与 AI 提示词，Windows/WSL/Linux 通用）"""
    return str(path).replace("\\", "/")
