"""验证 core/ai_config.py：深合并 / yaml 往返 / 默认回退 / 预设 / 敏感 env / ping。

纯逻辑，不碰 Qt / WebEngine / 真实网络（ping 用假的不可达 URL）。
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_config as ac
from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS


def _tmp_proj() -> str:
    d = tempfile.mkdtemp(prefix="wb_aicfg_")
    os.makedirs(os.path.join(d, ".workbuddy"), exist_ok=True)
    return d


# ── 1. default_config 独立实例 + 默认对齐 ──
c1 = ac.default_config()
c2 = ac.default_config()
assert c1.model == ac.DEFAULT_MODEL, c1.model
assert c1.allowed_tools == list(DEFAULT_ALLOWED_TOOLS), c1.allowed_tools
assert c1.permission_mode == "acceptEdits"
assert c1.max_turns is None
# 改 c1 不应影响 c2（独立实例，不共享可变容器）
c1.allowed_tools.append("X")
assert "X" in c1.allowed_tools and "X" not in c2.allowed_tools, "默认实例不应共享可变容器"
print("[OK] default_config 独立实例 + 默认对齐")

# ── 2. merge_config 深合并 ──
base = {"model": "a", "tier_models": {"opus": "o1", "haiku": "h"}, "env_vars": [{"key": "K", "value": "V"}]}
ov = {"model": "b", "tier_models": {"haiku": "h2"}, "env_vars": [{"key": "K2", "value": "V2"}]}
m = ac.merge_config(base, ov)
assert m["model"] == "b"
assert m["tier_models"] == {"opus": "o1", "haiku": "h2"}, m["tier_models"]  # dict 递归
assert m["env_vars"] == [{"key": "K2", "value": "V2"}]  # list 覆盖不拼接
assert base["model"] == "a" and base["tier_models"]["opus"] == "o1", "不应改入参"
print("[OK] merge_config 深合并（dict 递归 / list 覆盖 / 不改入参）")

# ── 3. load_config 缺文件回退默认；存在时合并字段 ──
proj = _tmp_proj()
cfg = ac.load_config(proj)
assert cfg == ac.default_config(), "缺文件应回退默认"
# 写入部分字段，加载应补全缺失默认（allowed_tools 自动补）
partial = {"model": "sonnet", "enable_session_store": False}
with open(ac.project_config_path(proj), "w", encoding="utf-8") as f:
    ac.yaml.safe_dump(partial, f)
cfg2 = ac.load_config(proj)
assert cfg2.model == "sonnet"
assert cfg2.enable_session_store is False
assert cfg2.allowed_tools == list(DEFAULT_ALLOWED_TOOLS), "缺失 allowed_tools 补默认"
assert cfg2.max_turns is None
print("[OK] load_config 缺文件回退默认 + 部分字段补全")

# ── 4. save/load 往返一致 ──
proj2 = _tmp_proj()
full = ac.default_config()
full.model = "opus"
full.effort = "high"
full.thinking = True
full.max_budget_usd = 1.5
full.env_vars = [{"key": "ANTHROPIC_BASE_URL", "value": "https://x.invalid"}]
full.project_spec = "# 约束\n- 禁止改 .workbuddy/ 产物"
ac.save_config(proj2, full)
back = ac.load_config(proj2)
assert back.model == "opus" and back.effort == "high" and back.thinking is True
assert back.max_budget_usd == 1.5
assert back.env_vars == [{"key": "ANTHROPIC_BASE_URL", "value": "https://x.invalid"}]
assert back.project_spec == full.project_spec, "项目规格应往返一致"
print("[OK] save/load 往返一致（含 project_spec）")

# ── 5. max_turns: 0 -> None ──
with open(ac.project_config_path(proj), "w", encoding="utf-8") as f:
    ac.yaml.safe_dump({"max_turns": 0}, f)
assert ac.load_config(proj).max_turns is None, "max_turns=0 应归一为 None"
print("[OK] max_turns 0 -> None")

# ── 6. reset_to_default ──
ac.reset_to_default(proj)
assert ac.load_config(proj) == ac.default_config()
print("[OK] reset_to_default 写回基默认")

# ── 7. 预设 ──
names = ac.list_presets()
assert {"claude_code", "claude_think", "claude_write", "claude_vision"} <= set(names), names
assert len(names) >= 4, names
# apply_preset 差异生效
think = ac.apply_preset("claude_think")
assert think.thinking is True and think.max_thinking_tokens == 8192 and think.effort == "high"
# 存为名预设 + 重新加载
import shutil
p = ac.presets_path()
before = ac.load_presets()
ac.save_as_preset("my_custom", ac.default_config())
after = ac.load_presets()
assert "my_custom" in after and "my_custom" not in before
# 清理
os.remove(p) if os.path.exists(p) else None
print("[OK] 预设：内置 4 个 + apply_preset 生效 + 存为命名预设")

# ── 8. 敏感 env 识别 + env_dict ──
assert ac.is_sensitive_env_key("ANTHROPIC_AUTH_TOKEN")
assert ac.is_sensitive_env_key("my_secret")
assert not ac.is_sensitive_env_key("model")
d = ac.env_dict(ac.from_dict({"env_vars": [{"key": "A", "value": "1"}, {"key": "A", "value": "2"}, {"key": ""}]}))
assert d == {"A": "2"}, d
print("[OK] 敏感 env 识别 + env_dict 合并重复 key")

# ── 9. build_ai_config_extra 不含 run_ai 已透传字段 ──
extra = ac.build_ai_config_extra(ac.default_config())
assert "model" not in extra and "allowed_tools" not in extra and "max_turns" not in extra
assert extra["system_prompt_preset"] == "claude_code"
assert extra["continue_conversation"] is False
assert extra["output_format"] == "stream-json"
assert extra["skills"] is None, "默认 skills 应为 None（未勾选）"
print("[OK] build_ai_config_extra 只含 run_ai 新增字段 + skills 键")

# ── 9b. 技能：get_skill_catalog / ensure_skills_registered ──
skill_dir = tempfile.mkdtemp(prefix="wb_skills_")
skill_sub = os.path.join(skill_dir, "sample_skill", "SKILL.md")
os.makedirs(os.path.dirname(skill_sub), exist_ok=True)
with open(skill_sub, "w", encoding="utf-8") as f:
    f.write("---\ndescription: 一句话描述示例\n---\n# 技能正文\n用法说明。\n")
cat = ac.get_skill_catalog(skill_dir)
assert len(cat) == 1 and cat[0]["name"] == "sample_skill", cat
assert "一句话描述示例" in cat[0]["description"], cat[0]["description"]
# frontmatter 缺失时用首行做简述
no_fm = os.path.join(skill_dir, "plain", "SKILL.md")
os.makedirs(os.path.dirname(no_fm), exist_ok=True)
with open(no_fm, "w", encoding="utf-8") as f:
    f.write("# 首行标题\n正文\n")
cat2 = ac.get_skill_catalog(skill_dir)
by_name = {s["name"]: s["description"] for s in cat2}
assert "首行标题" in by_name.get("plain", ""), by_name.get("plain")
# 全局注册表灌入
from core.ai_module.skills import get_skill_registry
ac.ensure_skills_registered(skill_dir)
sk = get_skill_registry().get("sample_skill")
assert sk is not None and sk.name == "sample_skill", sk
print("[OK] 技能：get_skill_catalog 列出 name+简述 + ensure_skills_registered 灌入全局注册表")

# ── 10. ping_endpoint 不可达（假 URL，不真连外网） ──
ok, ms, detail = ac.ping_endpoint("http://127.0.0.1:9/invalid", timeout=1.0)
assert ok is False, f"假端点应不可达，实际 {ok} {detail}"
assert "未配置" not in detail or detail
print("[OK] ping_endpoint 不可达返回 False")

print("\n=== ALL VERIFICATIONS PASSED ===")
