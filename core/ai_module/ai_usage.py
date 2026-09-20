"""项目 token 用量持久化与聚合 — 每次 AI run 的用量落盘 + 跨 run 累计。

纯逻辑模块，无 Qt 依赖。

每次 run 结束（SDK 的 ResultMessage）后，UI 把用量摘要写成**一行 JSON** 追加到
``<项目>/.worknode/usage.jsonl``；「token 消费」对话框读回并聚合展示。

用量口径与 ``core/ai_module/message_handler.build_usage_summary`` 一致：
``input_tokens`` 是**本轮新增**输入（不含缓存），缓存命中/写入单独记两个字段。

费用有两个来源（见 ``AIProjectConfig`` 的单价字段）：
- ``cost_basis == "配置单价计算"``：按项目配置的单价自算 → ``compute_cost``；
- ``cost_basis == "网关注"``：未配置单价时回退网关上报的 ``total_cost_usd``。
本模块只**存**这个结论，不参与计算（计算在 ``core.ai_module.ai_config.compute_cost``）。
"""

from __future__ import annotations

import json
import os
from datetime import datetime

_USAGE_FILENAME = "usage.jsonl"

# 累加时逐项求和的整数字段
_INT_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_creation_tokens",
)


def usage_path(project_dir: str) -> str:
    """返回项目用量记录文件路径（``<project_dir>/.worknode/usage.jsonl``）。"""
    return os.path.join(project_dir, ".worknode", _USAGE_FILENAME)


def make_record(
    usage: dict,
    *,
    step: str = "",
    cost_usd: float | None = None,
    cost_basis: str = "",
) -> dict:
    """把一次 run 的用量摘要整理成一条可落盘的记录。

    Args:
        usage: ``build_usage_summary`` 的产物（``model`` / 各类 token / ``num_turns`` 等）。
        step: 本次 run 的目标步骤标题（便于明细里看出钱花在哪）。
        cost_usd: 已算好的费用（配置单价或网关注）；``None`` 表示没算出来。
        cost_basis: 费用口径说明（「配置单价计算」/「网关注」）。

    Returns:
        记录 dict（含 ``ts``）。字段缺失按 0 处理，不抛异常。
    """
    record: dict = {
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "step": step or "",
        "model": str(usage.get("model") or ""),
    }
    for key in _INT_FIELDS:
        record[key] = _as_int(usage.get(key))
    record["num_turns"] = _as_int(usage.get("num_turns"))
    if cost_usd is not None:
        record["cost_usd"] = float(cost_usd)
        record["cost_basis"] = cost_basis or ""
    return record


def append_usage(project_dir: str, record: dict) -> bool:
    """把一条用量记录追加到 ``usage.jsonl``（自动建目录，失败返回 False）。

    写失败**不能**影响 AI run 本身，故一律吞掉异常只回报结果。
    """
    if not record:
        return False
    path = usage_path(project_dir)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return True
    except (OSError, TypeError, ValueError):
        return False


def read_usage(project_dir: str) -> list[dict]:
    """读回项目的全部用量记录；文件不存在返回空列表。

    坏行（非法 JSON / 不是对象）**只丢该行**，不影响其余记录。
    """
    path = usage_path(project_dir)
    if not os.path.isfile(path):
        return []
    records: list[dict] = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except ValueError:
                    continue
                if isinstance(item, dict):
                    records.append(item)
    except OSError:
        return records
    return records


def aggregate(records: list[dict]) -> dict:
    """把若干用量记录聚合成累计口径。

    返回 ``{runs, input_tokens, output_tokens, cache_read_tokens,
    cache_creation_tokens, total_input_tokens, cost_usd, runs_without_cost,
    cache_hit_rate, by_model, first_ts, last_ts}``。

    - ``total_input_tokens`` = 新增 + 缓存命中 + 缓存写入（计费口径的输入总量）；
    - ``cache_hit_rate`` = 缓存命中 / 输入总量，分母为 0 时返回 ``None``；
    - 缺 ``cost_usd`` 的记录计入 token 但**不计费用**，只累加 ``runs_without_cost``。
    """
    result: dict = {
        "runs": 0,
        "cost_usd": 0.0,
        "total_input_tokens": 0,
        "runs_without_cost": 0,
        "cache_hit_rate": None,
        "by_model": {},
        "first_ts": "",
        "last_ts": "",
    }
    for key in _INT_FIELDS:
        result[key] = 0

    for record in records:
        if not isinstance(record, dict):
            continue
        result["runs"] += 1
        for key in _INT_FIELDS:
            result[key] += _as_int(record.get(key))
        if record.get("cost_usd") is None:
            result["runs_without_cost"] += 1
        else:
            result["cost_usd"] += _as_float(record.get("cost_usd"))

        model = str(record.get("model") or "")
        if model:
            bucket = result["by_model"].setdefault(
                model, {"runs": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0}
            )
            bucket["runs"] += 1
            bucket["input_tokens"] += _as_int(record.get("input_tokens"))
            bucket["output_tokens"] += _as_int(record.get("output_tokens"))
            bucket["cost_usd"] += _as_float(record.get("cost_usd"))

        ts = str(record.get("ts") or "")
        if ts:
            if not result["first_ts"] or ts < result["first_ts"]:
                result["first_ts"] = ts
            if not result["last_ts"] or ts > result["last_ts"]:
                result["last_ts"] = ts

    result["cost_usd"] = round(result["cost_usd"], 6)
    total_input = (
        result["input_tokens"] + result["cache_read_tokens"] + result["cache_creation_tokens"]
    )
    result["total_input_tokens"] = total_input
    if total_input > 0:
        result["cache_hit_rate"] = result["cache_read_tokens"] / total_input
    return result


def _as_int(value) -> int:
    """把任意值转成非负整数（None / 非法值 → 0）。"""
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0


def _as_float(value) -> float:
    """把任意值转成浮点（None / 非法值 → 0.0）。"""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
