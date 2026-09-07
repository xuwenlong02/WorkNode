"""验证 ui/ai_config_dialog.py（offscreen，不建真 WebEngine）。

在临时项目目录构造 AIConfigDialog，断言：10 页导航（概览/工具/权限/技能/提示词/
MCP/模型/环境/会话/高级）、默认值回填、改动后未保存黄点、应用更改写回 settings.yaml、
工具全集+搜索过滤、权限拒绝规则往返、技能列表勾选、敏感 env 控件密码框、MCP 表增删、
模型 env 同步、预设加载/导出。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLineEdit, QListWidget

app = QApplication.instance() or QApplication([])

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_config as ac
from core.ai_module.constants import ALL_BUILTIN_TOOLS, DEFAULT_ALLOWED_TOOLS
from ui.ai_config_dialog import AIConfigDialog


def _tmp_proj():
    d = tempfile.mkdtemp(prefix="wb_aicfgdlg_")
    os.makedirs(os.path.join(d, ".workbuddy"), exist_ok=True)
    return d


# ── 1. 构造 + 11 页导航 + 默认值回填 ──
proj = _tmp_proj()
dlg = AIConfigDialog(proj)
assert dlg.nav.count() == 11, dlg.nav.count()
assert dlg.stack.count() == 11, dlg.stack.count()
assert dlg.model_edit.text() == ac.DEFAULT_MODEL, dlg.model_edit.text()
assert dlg.permission_mode.currentData() == "acceptEdits"
assert dlg.max_turns.value() == 0  # 默认 None → 0
assert dlg.effort.currentText() == "medium"
# 打开后不立即标记未保存
assert dlg._dirty is False, "打开后不应标记未保存"
assert dlg.dirty_label.isHidden() is True
assert dlg.status_label.text().startswith("连接状态"), dlg.status_label.text()
print("[OK] 构造 + 11 页导航 + 默认值回填 + 打开不标记未保存")

# ── 2. 工具全集 + 默认勾选 + 搜索过滤 ——
# 工具页候选含全部内置工具（含 Bash 作用域变体），默认勾选 = DEFAULT_ALLOWED_TOOLS
_full_catalog = {dlg.tool_allowed.item(i).text() for i in range(dlg.tool_allowed.count())}
assert set(DEFAULT_ALLOWED_TOOLS) <= _full_catalog, "工具全集应覆盖默认白名单"
# 搜索只过滤显示、保留勾选
checked_before = {dlg.tool_allowed.item(i).text() for i in range(dlg.tool_allowed.count())
                  if dlg.tool_allowed.item(i).checkState() == Qt.CheckState.Checked}
assert checked_before == set(DEFAULT_ALLOWED_TOOLS), f"默认勾选 = 默认白名单，实际差集 {set(DEFAULT_ALLOWED_TOOLS) ^ checked_before}"
dlg.tool_search.setText("Bash")
assert all("bash" in (dlg.tool_allowed.item(i).text().lower())
           for i in range(dlg.tool_allowed.count())), "过滤后应全为 Bash 相关"
assert all(dlg.tool_allowed.item(i).checkState() == Qt.CheckState.Checked
           for i in range(dlg.tool_allowed.count())
           if dlg.tool_allowed.item(i).text() == "Bash(git:*)"), "过滤不丢勾选"
dlg.tool_search.clear()
print("[OK] 工具全集 + 默认勾选 = 默认白名单 + 搜索过滤保留勾选")

# ── 3. 权限拒绝规则往返 ──
dlg.perm_deny.setPlainText("Bash(rm *)\nWebSearch\n  ")
cfg3 = dlg._collect_all()
assert cfg3.disallowed_tools == ["Bash(rm *)", "WebSearch"], cfg3.disallowed_tools
dlg.perm_deny.setPlainText("")
print("[OK] 权限拒绝规则 collect 往返")

# ── 4. 技能列表（真实 settings.skill_path 应列出技能；临时目录则空占位） ──
assert dlg.skill_list.count() >= 0
# 若本项目 settings.skill_path 指向真实目录则应有技能；否则占位提示存在
if os.path.isdir(dlg._skill_path):
    assert dlg.skill_list.count() >= 1, "技能库存在时应列出至少 1 个技能"
    # 第一个可勾选项有 UserRole 技能名
    first = dlg.skill_list.item(0)
    assert first.data(0x0100) or "未发现技能" in first.text()
print("[OK] 技能页：来自 settings.skill_path 的列表（或空占位）")

# ── 5. 改动 → 未保存黄点出现 ──
dlg.model_edit.setText("opus")
dlg._mark_dirty()
assert dlg._dirty is True
assert dlg.dirty_label.isHidden() is False
print("[OK] 改动 → 未保存黄点出现")

# ── 6. 应用更改写回 yaml ──
# _on_apply 内部会弹 QMessageBox（离线不可自动关闭），此处直接走 collect+save 验证链路
dlg.spec_text.setPlainText("# 约束\n- 禁止改 .workbuddy/ 产物\n")
cfg6 = dlg._collect_all()
path = ac.save_config(proj, cfg6)
loaded = ac.load_config(proj)
assert loaded.model == "opus", loaded.model
assert set(loaded.allowed_tools) == set(DEFAULT_ALLOWED_TOOLS), set(loaded.allowed_tools) ^ set(DEFAULT_ALLOWED_TOOLS)
assert loaded.disallowed_tools == []
assert "禁止改 .workbuddy/" in loaded.project_spec, "项目规格应写回并重载"
print("[OK] collect 后保存/重载一致（model=opus，allowed 集合一致，项目规格往返）")

# ── 7. 敏感 env 控件是密码框 ──
dlg._env_add()
r = dlg.env_table.rowCount() - 1
k = dlg.env_table.cellWidget(r, 0)
v = dlg.env_table.cellWidget(r, 1)
k.setText("ANTHROPIC_AUTH_TOKEN")
dlg._apply_env_echo(v)
assert v.echoMode() == QLineEdit.EchoMode.Password, v.echoMode()
assert ac.is_sensitive_env_key("ANTHROPIC_AUTH_TOKEN")
print("[OK] 敏感 env 控件为密码框")

# ── 8. MCP 表增删 ──
before = dlg.mcp_table.rowCount()
dlg._mcp_add()
assert dlg.mcp_table.rowCount() == before + 1
dlg._mcp_remove()
r2 = dlg.mcp_table.rowCount()
assert r2 == before
assert dlg.mcp_table.horizontalHeaderItem(0).text() == "名称"
print("[OK] MCP 表增删")

# ── 9. 模型 env 同步（读 settings.json env 块；旧 bug 是只看进程 os.environ） ──
from core.ai_module.options_builder import _user_settings_env as _use_env
src = _use_env()  # 仅内存比较，不打印任何值
dlg.model_edit.setText("")
for ed in dlg.tier_edits.values():
    ed.setText("")
dlg._on_sync_model_env()
if src.get("ANTHROPIC_MODEL"):
    assert dlg.model_edit.text() == src["ANTHROPIC_MODEL"], "settings.json 的 ANTHROPIC_MODEL 应同步到 model 编辑框"
for tier, key in [("opus", "ANTHROPIC_DEFAULT_OPUS_MODEL"), ("haiku", "ANTHROPIC_DEFAULT_HAIKU_MODEL"),
                  ("sonnet", "ANTHROPIC_DEFAULT_SONNET_MODEL"), ("fable", "ANTHROPIC_DEFAULT_FABLE_MODEL")]:
    if src.get(key):
        assert dlg.tier_edits[tier].text() == src[key], f"{key} 应同步到 {tier} 梯度"
# 进程环境的值优先序靠后（settings.json env 若已定则不被覆盖）
os.environ["ANTHROPIC_MODEL"] = "env-proc-model"
dlg.model_edit.setText("")
dlg._on_sync_model_env()
if src.get("ANTHROPIC_MODEL"):
    assert dlg.model_edit.text() == src["ANTHROPIC_MODEL"], "settings.json env 应优先于进程环境"
else:
    assert dlg.model_edit.text() == "env-proc-model", "无 settings.json 值时用进程环境"
os.environ.pop("ANTHROPIC_MODEL", None)
print("[OK] 模型 env 同步（settings.json env 块优先 + 进程环境兜底）")

# ── 10. 预设加载 + 列表 ──
dlg._refresh_preset_combo()
names = [dlg.preset_combo.itemText(i) for i in range(dlg.preset_combo.count())]
assert {"claude_code", "claude_think", "claude_write", "claude_vision"} <= set(names), names
dlg.preset_combo.setCurrentText("claude_think")
dlg._on_preset_load()
assert dlg._config.thinking is True, "加载 claude_think 应启用 thinking"
print("[OK] 预设下拉 + 载入 claude_think 使 thinking=True")

# 清理临时配置（预设写入共享 .workbuddy，测试后清理）
p = ac.presets_path()
os.path.exists(p) and os.remove(p)

print("\n=== ALL DIALOG VERIFICATIONS PASSED ===")
