"""项目 token 用量落盘/读回/聚合验证脚本（纯 Python，零 Qt/WebEngine 依赖）。

覆盖 `core/ai_module/ai_usage.py`：
1. `usage_path` 指到 `<项目>/.worknode/usage.jsonl`。
2. `append_usage`：自动建目录、一行一条、中文不转义、写失败返回 False 不抛。
3. `read_usage`：缺文件空表；坏行/非对象行**只丢该行**，其余照读。
4. `aggregate`：空表不崩；token 累加；`total_input_tokens`；
   `cache_hit_rate == cache_read / (input + cache_read + cache_creation)`；
   缺 `cost_usd` 的记录计入 token 但不计费用（只累加 `runs_without_cost`）；
   按模型分组；首末时间。
5. `make_record`：字段齐全、缺字段按 0、`cost_usd=None` 不写费用键。
"""

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.ai_usage import (
    aggregate,
    append_usage,
    make_record,
    read_usage,
    usage_path,
)

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


def main() -> None:
    tmp = tempfile.mkdtemp(prefix="wb_usage_")
    try:
        # 1. 路径
        eq("usage_path 指向 <项目>/.worknode/usage.jsonl",
           usage_path(tmp).replace("\\", "/").endswith("/.worknode/usage.jsonl"), True)
        eq("空项目 read_usage 返回空表", read_usage(tmp), [])

        # 2. append
        r1 = make_record(
            {"model": "glm-4.6", "input_tokens": 1000, "output_tokens": 200,
             "cache_read_tokens": 8000, "cache_creation_tokens": 0, "num_turns": 3},
            step="步骤一：实现功能", cost_usd=0.0123, cost_basis="配置单价计算",
        )
        r2 = make_record(
            {"model": "glm-4.6", "input_tokens": 500, "output_tokens": 100,
             "cache_read_tokens": 2000, "cache_creation_tokens": 500, "num_turns": 1},
            step="步骤二", cost_usd=0.004, cost_basis="网关注",
        )
        check("append 第一次返回 True", append_usage(tmp, r1) is True)
        check("append 第二次返回 True", append_usage(tmp, r2) is True)
        check("usage.jsonl 已生成", os.path.isfile(usage_path(tmp)))
        raw = open(usage_path(tmp), encoding="utf-8").read()
        eq("两次 append → 2 行", len([ln for ln in raw.splitlines() if ln.strip()]), 2)
        check("中文不转义（ensure_ascii=False）", "步骤一：实现功能" in raw)
        check("每行都是合法 JSON",
              all(isinstance(json.loads(ln), dict) for ln in raw.splitlines() if ln.strip()))
        eq("空 record 不写盘", append_usage(tmp, {}), False)

        # 3. read_usage 容错：坏行 / 非对象行只丢该行
        with open(usage_path(tmp), "a", encoding="utf-8") as f:
            f.write("{坏行，不是 JSON\n")
            f.write("[1, 2, 3]\n")
            f.write("\n")
            f.write(json.dumps({"model": "glm-4.6", "input_tokens": 1, "output_tokens": 1},
                               ensure_ascii=False) + "\n")
        recs = read_usage(tmp)
        eq("坏行/数组行/空行被跳过，只剩 3 条", len(recs), 3)
        check("读回的都是 dict", all(isinstance(r, dict) for r in recs))

        # 4. aggregate
        agg = aggregate(recs)
        eq("runs 计数", agg["runs"], 3)
        eq("input 累加", agg["input_tokens"], 1000 + 500 + 1)
        eq("output 累加", agg["output_tokens"], 200 + 100 + 1)
        eq("cache_read 累加", agg["cache_read_tokens"], 8000 + 2000)
        eq("cache_creation 累加", agg["cache_creation_tokens"], 500)
        eq("total_input_tokens = 新增 + 命中 + 写入",
           agg["total_input_tokens"], 1000 + 500 + 1 + 8000 + 2000 + 500)
        eq("cache_hit_rate = cache_read / (input+read+creation)",
           agg["cache_hit_rate"], 10000 / (1000 + 500 + 1 + 8000 + 2000 + 500))
        check("第三条缺 cost_usd → 只计入 runs_without_cost",
              agg["runs_without_cost"] == 1)
        check("费用只累加有 cost 的记录",
              abs(agg["cost_usd"] - (0.0123 + 0.004)) < 1e-9, f"{agg['cost_usd']}")
        check("按模型分组存在且计数正确",
              agg["by_model"].get("glm-4.6", {}).get("runs") == 3, f"{agg['by_model']}")
        check("首末时间已填", bool(agg["first_ts"]) and bool(agg["last_ts"])
              and agg["first_ts"] <= agg["last_ts"], f"{agg['first_ts']}~{agg['last_ts']}")

        # 空表聚合不崩、口径为 0 / None
        empty = aggregate([])
        eq("空表 runs=0", empty["runs"], 0)
        eq("空表 cost=0", empty["cost_usd"], 0)
        eq("空表 total_input=0", empty["total_input_tokens"], 0)
        check("空表 cache_hit_rate 为 None（分母 0）", empty["cache_hit_rate"] is None)
        eq("空表 by_model 为空", empty["by_model"], {})
        # 全零 token 也不能除零
        check("全零 token 的 cache_hit_rate 仍为 None",
              aggregate([{"input_tokens": 0, "output_tokens": 0}])["cache_hit_rate"] is None)

        # 5. make_record 字段语义
        eq("record 含 ts/step/model", all(k in r1 for k in ("ts", "step", "model")), True)
        eq("record 缺字段按 0", make_record({})["input_tokens"], 0)
        check("cost_usd=None 时不写费用键",
              "cost_usd" not in make_record({"model": "m"}) and "cost_basis" not in make_record({"model": "m"}))
        eq("cost_basis 落盘", r2["cost_basis"], "网关注")

        # 6. 写失败不影响调用方（.worknode 是文件 → makedirs 失败）
        blocked = tempfile.mkdtemp(prefix="wb_usage_blocked_")
        with open(os.path.join(blocked, ".worknode"), "w", encoding="utf-8") as f:
            f.write("占位文件")
        check("写失败返回 False 不抛异常", append_usage(blocked, r1) is False)
        eq("写失败后 read_usage 仍返回空表", read_usage(blocked), [])
        shutil.rmtree(blocked, ignore_errors=True)

        # 7. 输出速度：带计时的 run 落盘 model_seconds / output_tps，聚合给整体与按模型的速度
        fast = make_record({"model": "glm-5.4", "input_tokens": 10, "output_tokens": 840,
                            "model_seconds": 20.0, "output_tps": 42.0})
        slow = make_record({"model": "gpt-fixture", "input_tokens": 10, "output_tokens": 160,
                            "model_seconds": 20.049, "output_tps": 7.98})
        legacy = make_record({"model": "gpt-fixture", "input_tokens": 10, "output_tokens": 99999})
        eq("带计时的记录写 model_seconds", fast["model_seconds"], 20.0)
        eq("model_seconds 保留到毫秒", slow["model_seconds"], 20.049)
        eq("output_tps 落盘两位小数", slow["output_tps"], 7.98)
        check("没有计时的记录不写这两项", "model_seconds" not in legacy and "output_tps" not in legacy)
        check("make_record 缺字段按 0 / 不写", "model_seconds" not in make_record({}))
        speed = aggregate([fast, slow, legacy])
        eq("整体 model_seconds 只累加有计时的记录", round(speed["model_seconds"], 3), 40.049)
        eq("整体输出速度 = 有计时记录的输出 ÷ 它们等模型的时间",
           round(speed["output_tps"], 2), round(1000 / 40.049, 2))
        eq("按模型速度 glm-5.4", speed["by_model"]["glm-5.4"]["output_tps"], 42.0)
        eq("按模型速度不含没计时那条的 token",
           speed["by_model"]["gpt-fixture"]["output_tps"], 160 / 20.049)
        eq("没计时的记录 token 照常累计", speed["output_tokens"], 840 + 160 + 99999)
        check("聚合结果不留内部字段",
              "timed_output_tokens" not in speed
              and all("timed_output_tokens" not in bucket for bucket in speed["by_model"].values()))
        eq("没有计时记录时速度为 None", empty["output_tps"], None)
        eq("没有计时记录时 model_seconds 为 0", empty["model_seconds"], 0.0)

        print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
