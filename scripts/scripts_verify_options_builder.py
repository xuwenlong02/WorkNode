"""验证 options_builder 对每项目 AI 配置（P0+P1）字段的映射。

纯构建，不发起网络 / 不 resume（session_exists=None 走新建分支）。
覆盖：disallowed 合并、mcp_servers/permission_prompt_tool_name 透传、
env 合并不覆盖认证、SDK 不支持字段不写入（tier_models/system_prompt_preset）、
system_prompt preset+append 拼接。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_agent_sdk import ClaudeAgentOptions

from core.ai_module.config import ClaudeConfig
from core.ai_module.options_builder import build_options, _SUPPORTED_OPTIONS


# 构造一个带全量 P0+P1 字段的配置
cfg = ClaudeConfig(
    model="glm-5.2",
    fallback_model="sonnet",
    disallowed_tools=["WebSearch"],
    strict=True,
    permission_prompt_tool_name="AskUserQuestion",
    permission_mode="acceptEdits",
    system_prompt_preset="claude_think",
    system_prompt_append="EXTRA_APPEND",
    mcp_servers=[{"name": "x", "type": "stdio", "command": "echo"}],
    env_vars=[{"key": "FOO", "value": "1"}],
    max_budget_usd=2.5,
    continue_conversation=True,
    max_thinking_tokens=4096,
    thinking=True,
    effort="high",
    output_format="stream-json",
    session_store_flush="batched",
)

opts = build_options(cfg, None, emit_output=None)

# 1. SDK 实际支持的字段全透传
assert opts.model == "glm-5.2"
assert opts.fallback_model == "sonnet"
assert "WebSearch" in opts.disallowed_tools and "WebFetch" in opts.disallowed_tools
assert opts.permission_prompt_tool_name == "AskUserQuestion"
# mcp_servers 经 normalize_servers：dict 键=服务名、值不再含 name（与内建重名/重复名会 ValueError）
assert opts.mcp_servers == {"x": {"type": "stdio", "command": "echo"}}
assert opts.max_budget_usd == 2.5
assert opts.continue_conversation is True
assert opts.max_thinking_tokens == 4096
# thinking 是 SDK ThinkingConfig 结构：bool True + 预算 → enabled+budget_tokens
assert opts.thinking == {"type": "enabled", "budget_tokens": 4096}
assert opts.effort == "high"
assert opts.session_store_flush == "batched"
assert opts.output_format == "stream-json"
print("[OK] SDK 支持字段全部透传（model/fallback/disallowed/mcp/budget/thinking/effort/…）")

# 2. env 合并：项目 FOO 注入，settings.json 认证变量仍保留
assert opts.env.get("FOO") == "1", opts.env
assert "ANTHROPIC_BASE_URL" in opts.env or "ANTHROPIC_AUTH_TOKEN" in opts.env, "认证 env 不应被覆盖"
print("[OK] env 合并：项目变量注入 + 认证 env 保留")

# 3. SDK 不支持的字段不写入（tier_models / system_prompt_preset）且不抛 TypeError
assert "tier_models" not in _SUPPORTED_OPTIONS
assert not hasattr(opts, "tier_models")
print("[OK] SDK 不支持字段（tier_models）被守卫跳过，未写入 opts")

# 4. system_prompt 结构：preset 用配置值 + append 拼接
#    append 末尾固定拼「代码提交与发布规则」（execution_policy，不可配置段）
from core.ai_module.execution_policy import CODE_SUBMISSION_POLICY, with_execution_policy
sp = opts.system_prompt
assert isinstance(sp, dict) and sp["type"] == "preset", sp
assert sp["preset"] == "claude_think", sp
assert sp["append"].startswith("EXTRA_APPEND") and sp["append"].endswith(CODE_SUBMISSION_POLICY), sp
print("[OK] system_prompt preset+append 拼接（含固定执行规则段）")

# 5. 默认配置（无系统提示）也带执行规则段（append 恒非空）
opts2 = build_options(ClaudeConfig(permission_mode="acceptEdits"), None, emit_output=None)
sp2 = opts2.system_prompt
assert sp2.get("append") == with_execution_policy(''), sp2
print("[OK] 无自定义系统提示时 append 只含执行规则段")

print("\n=== ALL OPTIONS_BUILDER VERIFICATIONS PASSED ===")
