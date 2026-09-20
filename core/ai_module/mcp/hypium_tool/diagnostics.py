"""诊断与取证：截图 / 系统弹窗截图 / 锁屏状态 / 超时诊断。

对应 SKILL 陷阱：
- 截图文件名强制 ``.jpeg``（陷阱 #1）。
- 系统弹窗走 ``snapshot_display``（陷阱 #13），应用层 ``capture_screen`` 拍不到。
- 锁屏状态走 hidumper 行解析（陷阱 #12），不暴露 ``is_display_locked``（API 无此方法）。
"""

from __future__ import annotations

import json
import os
from typing import Optional

from .by_builder import build_by
from .config import DEVICE_TMP_PREFIX, SCREENSHOT_DIR, ensure_shot_dir
from .driver_manager import get_driver_manager


def _save_jpeg(path: str) -> str:
    """确保路径以 .jpeg 结束（SKILL 陷阱 #1）。"""
    ensure_shot_dir()
    if not path.lower().endswith(".jpeg"):
        path = os.path.splitext(path)[0] + ".jpeg"
    return path


def capture_screenshot(step_desc: str, in_pc: bool = True) -> dict:
    """应用层窗口截图（capture_screen）落 .jpeg，返回路径 + 尺寸。

    拍不到系统弹窗（拍照/震动/Toast），系统弹窗请用 hypium_system_dialog_screenshot。
    """
    drv = get_driver_manager().driver
    path = _save_jpeg(os.path.join(SCREENSHOT_DIR, f"{step_desc or 'shot'}.jpeg"))
    drv.capture_screen(path, in_pc=in_pc)
    size = None
    try:
        size = drv.get_display_size()
    except Exception:  # noqa: BLE001
        pass
    return {"path": path, "screen": [int(s) for s in size] if size else None,
            "note": "原图仅供人工确认；请用 user.confirm 的 test_case 按步骤登记，禁止 AI 看图"}


def capture_system_dialog(step_desc: str) -> dict:
    """系统/弹窗级别截图：设备侧 snapshot_display 再 pull 回本地 .jpeg。

    应用层 capture_screen 只拍 app Surface，系统弹窗（权限/后台弹窗）要拍整屏。
    """
    drv = get_driver_manager().driver
    path = _save_jpeg(os.path.join(SCREENSHOT_DIR, f"{step_desc or 'dialog'}.jpeg"))
    dev_path = f"{DEVICE_TMP_PREFIX}/{os.path.basename(path)}"
    # snapshot_display 输出位图；失败会抛，交由 MCP 层转成错误文本
    drv.shell(f"snapshot_display -f {dev_path}", timeout=10)
    drv.pull_file(dev_path, path, timeout=30)
    return {"path": path, "note": "原图仅供人工确认；请按步骤登记 test_case，禁止 AI 看图"}


def _run_shell_grep(cmds: list[str], keywords: str) -> list[str]:
    """跑一组 shell 命令，收集包含任一关键字的行（best-effort）。"""
    drv = get_driver_manager().driver
    out: list[str] = []
    for cmd in cmds:
        try:
            raw = drv.shell(cmd, timeout=15) or ""
        except Exception:  # noqa: BLE001
            continue
        for line in raw.splitlines():
            if any(k.lower() in line.lower() for k in keywords):
                out.append(line.strip())
    return out


def lock_state() -> dict:
    """返回屏幕锁屏状态（best-effort）。

    用 hidumper 行解析（陷阱 #12）：不依赖 API 无的 is_display_locked。不同设备
    输出格式不一，故既给启发式 ``locked``（探测到关键行），也给 ``raw`` 原文，
    供模型/调用方自行判断。
    """
    raw = _run_shell_grep(
        ["hidumper -s PowerManagerService",
         "hidumper -s 1010",
         "hidumper -s WindowManagerService -a 'DisplayState'"],
        ["lock", "unlock", "screen", "display", "awake"],
    )
    locked = any(("awake" == k or k in line.lower()) and "unlock" not in line.lower()
                 for k, line in [("awake", l) for l in raw]) or \
        any("locked" in l.lower() and "false" not in l.lower() for l in raw)
    return {"locked": locked, "raw": raw[:40]}


def current_app() -> dict:
    """读取当前前台应用与页面（多窗口 / 跨应用跳转的验证手段之一）。

    ``diagnose`` 的前台应用取证与 ``hypium_current_app`` 工具同源复用本函数。
    """
    pkg, page = get_driver_manager().driver.current_app()
    return {"package": pkg, "page": page}


def diagnose(text=None, type=None, step_desc="diagnose") -> dict:
    """标准超时诊断取证：截图 + 前台应用/页 + hilog + 控件是否存在。

    命中「一屏信息」返回给模型，让它判断是启动失败 / 页面未跳 / 定位条件错误 /
    系统弹窗拦截，而不是盲目重试——SKILL“失败即停”的取证一环。
    """
    drv = get_driver_manager().driver
    shot = None
    try:
        shot = capture_screenshot(step_desc=f"diag_{step_desc}")["path"]
    except Exception:  # noqa: BLE001
        shot = ""
    fg = None
    try:
        fg = current_app()
    except Exception:  # noqa: BLE001
        fg = None
    exists = None
    try:
        by = build_by(text=text, type=type) if (text or type) else None
        if by is not None:
            exists = bool(drv.check_component_exist(by, expect_exist=True, wait_time=3))
    except Exception:  # noqa: BLE001
        exists = None
    return {
        "step": step_desc,
        "screenshot": shot,
        "foreground": fg,
        "component_exists": exists,
        "note": "系统弹窗请再调 hypium_system_dialog_screenshot；"
                "如需完整日志看 SCREENSHOT_DIR 下 last_hilog_*.txt；"
                "截图仅供人工确认，不得交给 AI 看图",
    }
