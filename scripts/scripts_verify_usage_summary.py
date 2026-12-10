# -*- coding: utf-8 -*-
"""AI 用量展示简化验证脚本。

用户反馈（两轮）：先去掉 SDK 原始 usage 整表；再压缩行数——轮数合并一行
（SDK 轮数 · 工具调用次数）、token 消耗一行（输入 · 输出），去掉
「（非用户交互次数）」「（网关注）」括注。本验证覆盖：

  1. build_usage_summary：model_usage 完整路径 / usage 回退 / 空 / 多模型合并
  2. 源码断言：message_handler 用 build_usage_summary 上报精简字段；
     main_window._handle_ai_usage 不再渲染整表（无 usage.items() 循环 + 无 表格分隔行），
     且按紧凑格式渲染（模型 / 轮数一行 / token 一行 / 缓存命中率 / 费用，无两句括注）。
"""
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.message_handler import build_usage_summary
from core.ai_module.ai_config import AIProjectConfig, compute_cost
from core.ai_module.pricing import usage_cost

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


class _FakeMsg:
    def __init__(self, model_usage=None, usage=None, total_cost_usd=None):
        self.model_usage = model_usage
        self.usage = usage
        self.total_cost_usd = total_cost_usd


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    # 1. model_usage 完整路径
    m = _FakeMsg(
        model_usage={"glm-5.2": {
            "inputTokens": 1000, "outputTokens": 50,
            "cacheReadInputTokens": 900, "cacheCreationInputTokens": 100,
            "costUSD": 0.0123, "canonicalModel": "glm-5.2",
        }},
        usage={"input_tokens": 1000, "output_tokens": 50},
    )
    s = build_usage_summary(m)
    check("model_usage 完整 → 提炼 5 个指标",
          s == {"model": "glm-5.2", "input_tokens": 1000, "output_tokens": 50,
                "cache_read_tokens": 900, "cache_creation_tokens": 100, "cost_usd": 0.0123},
          f"got={s}")
    check("model_usage 路径无泄漏内部键", set(s.keys()) ==
          {"model", "input_tokens", "output_tokens", "cache_read_tokens",
           "cache_creation_tokens", "cost_usd"})

    # 2. usage 回退路径（下划线键 + total_cost_usd）
    m2 = _FakeMsg(
        usage={"input_tokens": 500, "output_tokens": 20,
               "cache_read_input_tokens": 300, "cache_creation_input_tokens": 50},
        total_cost_usd=0.0045,
    )
    s2 = build_usage_summary(m2)
    check("usage 回退 → 提炼指标",
          s2 == {"input_tokens": 500, "output_tokens": 20,
                 "cache_read_tokens": 300, "cache_creation_tokens": 50, "cost_usd": 0.0045},
          f"got={s2}")

    # 3. 多模型（fallback）合并
    m3 = _FakeMsg(
        model_usage={
            "model-a": {"inputTokens": 100, "outputTokens": 10, "canonicalModel": "model-a"},
            "model-b": {"inputTokens": 200, "outputTokens": 20, "canonicalModel": "model-b"},
        },
    )
    s3 = build_usage_summary(m3)
    check("多模型合并（model 用 + 连接，token 累加）",
          s3.get("model") == "model-a + model-b" and s3.get("input_tokens") == 300,
          f"got={s3}")

    # 4. 空（无任何用量）→ {}
    check("无用量 → 空 dict（调用方不展示）", build_usage_summary(_FakeMsg()) == {})

    # 4.5 compute_cost（按配置单价自算，避免网关注虚高）
    usage = {"input_tokens": 351294, "output_tokens": 3710,
             "cache_read_tokens": 523264, "cache_creation_tokens": 0}
    check("compute_cost 无配置 → 返回 fallback（网关值）",
          compute_cost(usage, None, fallback=2.1109) == 2.1109
          and compute_cost(usage, AIProjectConfig(), fallback=2.1109) == 2.1109)
    c = AIProjectConfig(price_input_per_m=0.5, price_output_per_m=1.5,
                        price_cache_read_per_m=0.1, price_cache_write_per_m=0.4)
    got = compute_cost(usage, c)
    expected = 351294 * 0.5 / 1e6 + 3710 * 1.5 / 1e6 + 523264 * 0.1 / 1e6
    check("compute_cost 按配置单价自算",
          got is not None and abs(got - expected) < 1e-9, f"got={got} expected={expected}")
    check("compute_cost 部分配置（仅 input 价）只算该分项",
          abs(compute_cost(usage, AIProjectConfig(price_input_per_m=1.0)) - 351294 / 1e6) < 1e-9)

    # 5. 源码断言
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_mh = inspect.getsource(sys.modules[build_usage_summary.__module__])
    check("message_handler 用 build_usage_summary 上报精简字段",
          "summary = build_usage_summary(message)" in src_mh
          and "emit_usage(summary)" in src_mh
          and "def build_usage_summary" in src_mh)

    src_mw = open(os.path.join(repo_root, "ui", "main_window.py"), encoding="utf-8").read()
    check("main_window 不再渲染整表（无 usage.items() 循环）",
          "for key, value in usage.items()" not in src_mw and "|---|---|" not in src_mw)
    check("main_window 紧凑渲染：模型 / 轮数一行 / token 一行 / 缓存命中率 / 费用",
          all(t in src_mw for t in ["- 模型:", '" · ".join(round_parts)',
                                    "token 消耗: 输入", " · 输出 `",
                                    "- 缓存命中率:", "- 费用:"]),
          f"tokens={'token 消耗: 输入' in src_mw}, hit={'- 缓存命中率:' in src_mw}, "
          f"cost={'- 费用:' in src_mw}")
    check("轮数与工具调用次数合并一行（round_parts 组装）",
          'round_parts.append(f"{round_label}: `{num_turns}`")' in src_mw
          and 'round_parts.append(f"工具调用次数: `{usage[\'tool_calls\']}`")' in src_mw)
    check("两句括注已删（非用户交互次数 / 费用口径括注）",
          "（非用户交互次数）" not in src_mw and "{cost_basis}）" not in src_mw)
    check("缓存命中率按 缓存读 / (读+新鲜+写) 计算",
          "cr / denom * 100" in src_mw and "denom = inp + cr + cc" in src_mw)
    check("main_window 使用统一费用策略和运行时配置快照",
          "usage_cost(usage, getattr(rs, 'usage_config', None) or cfg)" in src_mw)
    check("main_window 汇总里有「输出速度」（token/s），没有计时数据的 run 不显示这一行",
          'if usage.get("output_tps") is not None:' in src_mw
          and "lines.append(f\"- 输出速度: `{usage['output_tps']:.1f} token/s`\")" in src_mw)
    check("Claude 费用优先使用配置单价并标注来源",
          usage_cost({**usage, 'cost_usd': 99}, c) == (expected, '配置单价计算'))
    profile = AIProjectConfig(price_input_per_m=99, service_profiles={
        'opencode': {'model': 'local/model', 'price_input_per_m': 2}})
    native_usage = {'provider': 'opencode', 'model': 'local/model',
                    'input_tokens': 1_000_000, 'cost_usd': 9}
    check("OpenCode 使用自己的服务单价",
          usage_cost(native_usage, profile) == (2, '配置单价计算'))
    check("多模型费用保持后端估算，避免套用单模型单价",
          usage_cost({**native_usage, 'model_usage': {'a': {}, 'b': {}}}, profile)
          == (9, 'OpenCode 估算'))
    check("已计算费用不受后续配置变动影响",
          usage_cost({**native_usage, 'cost_resolved': True,
                      'cost_usd': 2, 'cost_basis': '配置单价计算'}, AIProjectConfig())
          == (2, '配置单价计算'))
    src_cfg = open(os.path.join(repo_root, "core", "ai_module", "ai_config.py"), encoding="utf-8").read()
    check("ai_config 支持配置单价字段",
          all(f in src_cfg for f in ["price_input_per_m", "price_output_per_m",
                                     "price_cache_read_per_m", "price_cache_write_per_m"])
          and "def compute_cost" in src_cfg)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
