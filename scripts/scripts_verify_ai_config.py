"""验证 core/ai_module/ai_config.py：深合并 / yaml 往返 / 默认回退 / 预设 / 敏感 env / ping。

纯逻辑，不碰 Qt / WebEngine / 真实网络（ping 用假的不可达 URL）。
"""
import os
import sys
import tempfile
import atexit

# Keep shared presets/catalogue in an owned temporary data directory.
_state = tempfile.TemporaryDirectory(prefix='worknode-ai-config-verification-')
atexit.register(_state.cleanup)
os.environ['WORKNODE_DATA_DIR'] = _state.name

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.ai_config as ac
from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS


def _tmp_proj() -> str:
    d = tempfile.mkdtemp(prefix="wb_aicfg_")
    os.makedirs(os.path.join(d, ".worknode"), exist_ok=True)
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
full.project_spec = "# 约束\n- 禁止改 .worknode/ 产物"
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
expected = ac.default_config()
expected.selected_mcp_servers = []  # Persisted projects explicitly activate no global MCP connections.
assert ac.load_config(proj) == expected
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
assert extra["add_dirs"] is None, "默认 add_dirs 应为 None"
assert extra["add_dirs_note"] is None, "默认 add_dirs_note 应为 None"
assert extra["skill_descriptions"] is None, "默认 skill_descriptions 应为 None"
assert extra["enable_hypium"] is True, "enable_hypium 默认应开"
print("[OK] build_ai_config_extra 只含 run_ai 新增字段 + skills 键")

# ── 9c. 新字段往返：add_dirs / add_dirs_note / skill_descriptions / enable_hypium / default_dirs_disabled ──
proj3 = _tmp_proj()
full_d = ac.default_config()
full_d.add_dirs = ["C:/extra_dir", r"Do:/extra_dir2"]
full_d.add_dirs_note = "测试目录"
full_d.skill_descriptions = {"sample_skill": "自定义注释"}
full_d.enable_hypium = False
full_d.default_dirs_disabled = ["skill_path", "knowledge_path"]
ac.save_config(proj3, full_d)
back_d = ac.load_config(proj3)
assert back_d.add_dirs == ["C:/extra_dir", r"Do:/extra_dir2"], back_d.add_dirs
assert back_d.add_dirs_note == "测试目录", back_d.add_dirs_note
assert back_d.skill_descriptions == {"sample_skill": "自定义注释"}, back_d.skill_descriptions
assert back_d.enable_hypium is False, back_d.enable_hypium
assert back_d.default_dirs_disabled == ["skill_path", "knowledge_path"], back_d.default_dirs_disabled
print("[OK] 新字段往返：add_dirs / add_dirs_note / skill_descriptions / enable_hypium / default_dirs_disabled")

# ── 9d. build_prompt 支持 descriptions 覆写（技能页用户编辑的注释生效）──
# 自带一个技能注册进全局注册表（独立于 9b 的顺序，9b 可能在后面才注册 sample_skill）
from core.ai_module.skills import get_skill_registry
_reg9 = get_skill_registry()
_reg9.register("_ovr_leaf", "模板正文。", description="原简述")
_p9 = _reg9.build_prompt(["_ovr_leaf"], descriptions={"_ovr_leaf": "我改过的注释"})
assert "我改过的注释" in _p9, _p9
assert "原简述" not in _p9, "覆写后不应再用旧简述"
# 未覆写的技能仍用自带简述
_p9b = _reg9.build_prompt(["_ovr_leaf"])
assert "原简述" in _p9b, _p9b
print("[OK] build_prompt descriptions 覆写生效（未覆写回落自带简述）")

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

# ── 9c. 技能双源：extra_skill_dirs（全局技能目录，archify 这类 -g 安装的） ──
# patch 指到临时目录：get_skill_catalog 与 ensure_skills_registered 两处都要吃第二源
from unittest.mock import patch as _patch9c

extra_dir = tempfile.mkdtemp(prefix="wb_skills_global_")
os.makedirs(os.path.join(extra_dir, "archify"), exist_ok=True)
with open(os.path.join(extra_dir, "archify", "SKILL.md"), "w", encoding="utf-8") as f:
    f.write("---\ndescription: 交互图生成技能\n---\n# archify\n用 node CLI 出交互图。\n")
with _patch9c.object(ac, "extra_skill_dirs", return_value=[extra_dir]):
    cat3 = ac.get_skill_catalog(skill_dir)
    names3 = {s["name"] for s in cat3}
    assert "sample_skill" in names3, f"技能库主源丢失: {names3}"
    assert "archify" in names3, f"全局技能目录第二源未进清单: {names3}"
    arch_entry = next(s for s in cat3 if s["name"] == "archify")
    assert "交互图生成技能" in arch_entry["description"], arch_entry
    assert str(arch_entry.get("source") or "").startswith(extra_dir), arch_entry
    # 全局注册表同样要吃第二源（on_demand/full 注入走的都是它）
    ac.ensure_skills_registered(skill_dir)
    gsk = get_skill_registry().get("archify")
    assert gsk is not None and gsk.name == "archify", gsk
    assert "用 node CLI 出交互图" in (gsk.template or ""), gsk.template
# 回归：默认返回 ~/.claude/skills（绝对路径、list 形态；目录不存在也照返回）
_real_dirs = ac.extra_skill_dirs()
assert isinstance(_real_dirs, list) and _real_dirs, _real_dirs
assert all(os.path.isabs(p) for p in _real_dirs), _real_dirs
print("[OK] 技能：extra_skill_dirs 双源注册（catalog/registry 都吃全局技能目录）")

# ── 10. ping_endpoint 不可达（假 URL，不真连外网） ──
from unittest.mock import patch
import requests
with patch('requests.get', side_effect=requests.ConnectionError('unreachable')):
    ok, ms, detail = ac.ping_endpoint("http://127.0.0.1:9/invalid", timeout=1.0)
assert ok is False, f"假端点应不可达，实际 {ok} {detail}"
assert "未配置" not in detail or detail
print("[OK] ping_endpoint 不可达返回 False")

print("\n=== ALL VERIFICATIONS PASSED ===")
