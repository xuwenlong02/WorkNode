"""图片不进上下文：Read 图片 → settings 层 deny 规则直接拒绝（勿回退）。

动机：模型会把截图等图片用 Read 读进会话，图片按 base64 计体积巨大，长测试会话
（多张截图 + resume 历史）会触发网关 400 Prompt exceeds max length。看图唯一
受控入口是 hypium 的 ``hypium_view_shot``（裁剪/降采样/每 run 预算，见
mcp/hypium_tool），本模块负责把「Read 图片」在权限层堵死：

- ``options.settings`` 是「额外 settings JSON 文件路径」（flag settings 层，
  优先级最高），往里写 ``permissions.deny`` 的 Read 规则——deny 优先级高于
  allowed_tools 白名单与各模式默认策略，CLI 在本地直接拒绝、不弹权限卡。
- 无用户 settings 时写独立文件；有则读取用户文件内容合并后写**副本**
  （用户原文件不动）。文件落在系统临时目录，进程级复用、幂等。
"""

from __future__ import annotations

import json
import os
import tempfile
from typing import Any

# 进上下文体积巨大的图片扩展（Read 拒绝；hypium_view_shot 只吃这些）
IMAGE_EXTS = (".jpeg", ".jpg", ".png", ".gif", ".bmp", ".webp")

# 合并后的 settings 文件名（系统临时目录，进程级复用）
_SETTINGS_FILENAME = "worknode_image_read_deny.json"


def is_image_path(path: str) -> bool:
    """按扩展名判断是否图片（大小写不敏感；空值安全返回 False）。"""
    return bool(path) and os.path.splitext(str(path))[1].lower() in IMAGE_EXTS


def image_deny_rules() -> list[str]:
    """生成 Read 图片的 deny 规则清单（gitignore 语义两种写法都写，双保险）。"""
    rules: list[str] = []
    for ext in IMAGE_EXTS:
        rules.append(f"Read(*{ext})")
        rules.append(f"Read(**/*{ext})")
    return rules


def _target_path() -> str:
    return os.path.join(tempfile.gettempdir(), _SETTINGS_FILENAME)


def merge_image_deny_settings(options: Any) -> None:
    """把图片 Read 的 deny 规则合入 options.settings（幂等，失败静默降级）。

    失败（临时目录不可写等）只打日志降级为「提示词约束」，绝不影响 run 本身。
    """
    try:
        target = _target_path()
        merged: dict = {}
        cur = getattr(options, "settings", None)
        # cur 既可能是用户 settings，也可能是本模块上一轮写的 target（重复调用）——
        # 都读进来做基底：后者规则已齐 → 走下面的幂等早退，不会丢已合并的用户配置
        if cur and os.path.isfile(str(cur)):
            try:
                with open(cur, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                merged = loaded if isinstance(loaded, dict) else {}
            except Exception:  # noqa: BLE001 - 用户 settings 读不了就只带我们的规则
                merged = {}
        rules = image_deny_rules()
        perms = dict(merged.get("permissions") or {})
        deny = [str(r) for r in (perms.get("deny") or [])]
        if all(r in deny for r in rules) and str(cur) == target:
            return  # 已是本模块产物且规则齐全，幂等早退
        for r in rules:
            if r not in deny:
                deny.append(r)
        perms["deny"] = deny
        merged["permissions"] = perms
        with open(target, "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, indent=2)
        options.settings = target
    except Exception as e:  # noqa: BLE001 - 写不了 settings 就退化为仅提示词约束
        try:
            from .logger import logger

            logger.warning("写入图片 Read deny 规则失败（退化为提示词约束）: %s", e)
        except Exception:  # noqa: BLE001
            pass
