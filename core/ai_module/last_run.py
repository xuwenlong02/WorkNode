"""每项目最近一次 AI run 结果落盘（「首页」🟠报错 徽章数据源，纯逻辑零 Qt）。

``<项目>/.worknode/last_run.json``：

- 写点：``MainWindow._handle_ai_finished`` 收尾（``ok = 退出码 0 且无错误文本``，
  退出码 0 兼表跑完与用户取消 → 都算 ok，取消不是报错）；
- 读点：``core/project_stats.gather_stats``（→ ``ProjectStats.last_run_ok``），
  其缓存指纹含本文件 mtime → 首页轮询 ≤5s 拿到新态，无需整页刷新。

对齐 ``core/ai_module/pending_questions.py`` / ``core/ai_module/ai_usage.py`` 风格：原子替换写
（``.tmp`` + ``os.replace``）、读侧坏文件给安全空值，**绝不抛**（run 收尾
不因落盘失败报错）。
"""

from __future__ import annotations

import json
import os
from datetime import datetime

LAST_RUN_FILENAME = "last_run.json"


def last_run_path(project_dir: str) -> str:
    """``<项目>/.worknode/last_run.json`` 路径。"""
    return os.path.join(project_dir, ".worknode", LAST_RUN_FILENAME)


def read_last_run(project_dir: str) -> dict:
    """读最近一次 run 结果；缺文件/坏 JSON/非 dict → ``{}``（绝不抛）。"""
    try:
        with open(last_run_path(project_dir), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001  徽章只是展示，坏了给空值
        return {}


def write_last_run(project_dir: str, ok: bool, error: str = "") -> bool:
    """落盘最近一次 run 结果（原子替换）；失败返回 False，绝不抛。

    best-effort：调用点在 AI run 收尾槽里，落盘失败不允许影响收尾链路。
    """
    try:
        path = last_run_path(project_dir)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        record = {
            "ok": bool(ok),
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "error": str(error or ""),
        }
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(record, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except Exception:  # noqa: BLE001
        return False
