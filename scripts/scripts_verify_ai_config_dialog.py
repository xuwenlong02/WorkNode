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
from PyQt6.QtWidgets import QApplication, QLineEdit, QListWidget, QWidget

app = QApplication.instance() or QApplication([])

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.ai_config as ac
from core.ai_module.constants import ALL_BUILTIN_TOOLS, DEFAULT_ALLOWED_TOOLS
from ui.ai_config_dialog import AIConfigDialog


def _tmp_proj():
    d = tempfile.mkdtemp(prefix="wb_aicfgdlg_")
    os.makedirs(os.path.join(d, ".worknode"), exist_ok=True)
    return d


# ── 1. 构造 + 14 页导航 + 默认值回填 ──
proj = _tmp_proj()
dlg = AIConfigDialog(proj)
assert dlg.nav.count() == 14, dlg.nav.count()
assert dlg.stack.count() == 14, dlg.stack.count()
assert dlg.model_edit.text() == ac.DEFAULT_MODEL, dlg.model_edit.text()
assert dlg.permission_mode.currentData() == "acceptEdits"
assert dlg.max_turns.value() == 0  # 默认 None → 0
assert dlg.effort.currentText() == "medium"
# hypium 默认开启 + 目录页存在
assert dlg.hypium_enable.isChecked() is True, "hypium 默认应开启"
assert hasattr(dlg, "add_dirs_list") and hasattr(dlg, "add_dirs_note_edit")
# 打开后不立即标记未保存
assert dlg._dirty is False, "打开后不应标记未保存"
assert dlg.dirty_label.isHidden() is True
assert dlg.status_label.text().startswith("连接状态"), dlg.status_label.text()
print("[OK] 构造 + 14 页导航 + 默认值回填 + hypium 默认开 + 目录页存在 + 打开不标记未保存")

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

# ── 4b. 技能两行显示：行内注释可编辑 → collect 写回 skill_descriptions ──
if dlg._skill_checks:
    _first = next(iter(dlg._skill_checks))
    dlg._skill_checks[_first].setChecked(True)
    dlg._skill_desc_edits[_first].setText("我改的注释")
    cfg4b = dlg._collect_all()
    assert _first in cfg4b.skills, cfg4b.skills
    assert cfg4b.skill_descriptions.get(_first) == "我改的注释", cfg4b.skill_descriptions
    print("[OK] 技能两行显示 + 注释可编辑写回 skill_descriptions")
else:
    print("[OK] （本环境无技能库，跳过两行注释编辑断言）")

# ── 5. 改动 → 未保存黄点出现 ──
dlg.model_edit.setText("opus")
dlg._mark_dirty()
assert dlg._dirty is True
assert dlg.dirty_label.isHidden() is False
print("[OK] 改动 → 未保存黄点出现")

# ── 6. 应用更改写回 yaml ──
# _on_apply 内部会弹 QMessageBox（离线不可自动关闭），此处直接走 collect+save 验证链路
dlg.spec_text.setPlainText("# 约束\n- 禁止改 .worknode/ 产物\n")
cfg6 = dlg._collect_all()
path = ac.save_config(proj, cfg6)
loaded = ac.load_config(proj)
assert loaded.model == "opus", loaded.model
assert set(loaded.allowed_tools) == set(DEFAULT_ALLOWED_TOOLS), set(loaded.allowed_tools) ^ set(DEFAULT_ALLOWED_TOOLS)
assert loaded.disallowed_tools == []
assert "禁止改 .worknode/" in loaded.project_spec, "项目规格应写回并重载"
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
before = len(dlg._mcp_collect())
dlg.mcp_servers_panel.set_servers([*dlg._mcp_collect(), {'name':'fixture','type':'stdio','command':'never-executed'}],selected='fixture',notify=True)
assert len(dlg._mcp_collect()) == before + 1
dlg._mcp_remove()
r2 = len(dlg._mcp_collect())
assert r2 == before
assert dlg.mcp_servers_panel.add_button.text() == '添加 MCP'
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

# ── 11. 附加目录页：默认目录（来自设置）+ 用户目录，勾选/注释往返、去重 ──
dlg._add_dir_path("C:/extra_dir")
dlg._add_dir_path("C:/extra_dir")      # 去重
dlg.add_dirs_note_edit.setText("测试加目录")
cfg11 = dlg._collect_all()
assert cfg11.add_dirs == ["C:/extra_dir"], cfg11.add_dirs
assert cfg11.add_dirs_note == "测试加目录", cfg11.add_dirs_note
assert cfg11.default_dirs_disabled == [], "默认目录未取消勾选时不应禁用任何 kind"
dlg._config = cfg11  # collect is a draft snapshot; explicitly reload that snapshot.
dlg._load_pages()
meta_paths = [dlg.add_dirs_list.item(i).data(Qt.ItemDataRole.UserRole)[1]
              for i in range(dlg.add_dirs_list.count())]
assert "C:/extra_dir" in meta_paths, meta_paths
assert meta_paths[-1] == "C:/extra_dir", meta_paths  # 用户目录项在末尾
assert dlg.add_dirs_note_edit.text() == "测试加目录", dlg.add_dirs_note_edit.text()
# 取消勾选一个默认目录 → 记入 default_dirs_disabled；恢复→清空
_uncheck = None
for i in range(dlg.add_dirs_list.count()):
    meta = dlg.add_dirs_list.item(i).data(Qt.ItemDataRole.UserRole)
    if meta and meta[0].startswith("default-"):
        _uncheck = i
        dlg.add_dirs_list.item(i).setCheckState(Qt.CheckState.Unchecked)
        break
if _uncheck is not None:
    cfg13 = dlg._collect_all()
    assert cfg13.default_dirs_disabled, cfg13.default_dirs_disabled
    dlg.add_dirs_list.item(_uncheck).setCheckState(Qt.CheckState.Checked)
    assert dlg._collect_all().default_dirs_disabled == [], "恢复勾选后应清空 disabled"
print("[OK] 附加目录页：默认目录 + 用户目录勾选区分、默认目录可禁用、注释往返、去重")

# ── 12. MCP 内建 hypium：默认显示 + 复选框可关 ──
assert dlg.hypium_enable.isChecked() is True, "hypium 默认应开启"
cfg12 = dlg._collect_all()
assert cfg12.enable_hypium is True
dlg.hypium_enable.setChecked(False)
cfg12b = dlg._collect_all()
assert cfg12b.enable_hypium is False, "关掉 hypium 应写回 False"
print("[OK] MCP 内建 hypium：默认开启 + 复选框可关")

# ── 13. initial_page 跳页（右键菜单「技能列表」直达技能页）──
dlg13 = AIConfigDialog(proj, initial_page="技能")
assert dlg13.nav.count() == 14, "跳页不得改变导航项数"
assert dlg13.nav.currentRow() == dlg13._nav_row("技能") != 0, dlg13.nav.currentRow()
assert dlg13.stack.currentIndex() == dlg13.nav.currentRow(), "stack 应同步到该页"
assert dlg13.nav.item(dlg13.nav.currentRow()).text() == "技能"
assert dlg13._dirty is False, "跳页不应把对话框置脏"
assert dlg13._baseline == ac.to_dict(dlg13._config), "跳页不应改动配置基线"
dlg13b = AIConfigDialog(proj, initial_page="附加目录")
assert dlg13b.nav.item(dlg13b.nav.currentRow()).text() == "附加目录"
assert dlg13b._dirty is False
dlg13c = AIConfigDialog(proj)
# 默认页与可见导航均选中概览。
assert dlg13c.nav.currentRow() == 0 and dlg13c.stack.currentIndex() == 0, \
    (dlg13c.nav.currentRow(), dlg13c.stack.currentIndex())
dlg13d = AIConfigDialog(proj, initial_page="不存在的页")
assert dlg13d.nav.currentRow() == 0, "未知页名回退概览"
print("[OK] initial_page 跳页（技能/附加目录直达、默认与未知页回退概览、不置脏、nav 仍 14 项）")

# 清理临时配置（预设写入共享 .worknode，测试后清理）
p = ac.presets_path()
os.path.exists(p) and os.remove(p)

print("\n=== ALL DIALOG VERIFICATIONS PASSED ===")

predefined = ('```flowchart { name: "Checks" }\n[]analyze: Analyze\n```\n\n'
              '```flowchart { name: "Release" }\n[]publish: Publish\n```')
dlg_predefined = AIConfigDialog(proj, initial_page='预定义任务')
assert dlg_predefined.stack.currentWidget() is dlg_predefined._pages['预定义工作流']
dlg_predefined.predefined_text.setPlainText(predefined)
assert dlg_predefined._dirty
assert dlg_predefined.workflow_list.count_label.text() == '2 个'
assert dlg_predefined.workflow_list.preview is None, '未显示页面时不创建画布'
dlg_predefined.workflow_list.set_source_mode(True)
assert dlg_predefined.workflow_list.content_views.currentWidget() is dlg_predefined.workflow_list.selected_source
assert 'Checks' in dlg_predefined.workflow_list.selected_source.toPlainText()
dlg_predefined.workflow_list.set_source_mode(False)
assert dlg_predefined.workflow_list.views.currentWidget() is dlg_predefined.workflow_list.browser
dlg_predefined.predefined_text.setPlainText('```tasklist { name: "Invalid" }\n- [] no\n```')
assert '仅支持 flowchart' in dlg_predefined.workflow_list.notice.text()
dlg_predefined.predefined_text.setPlainText(predefined)
collected = dlg_predefined._collect_all()
assert collected.predefined_tasks == predefined
ac.save_config(proj, collected)
assert AIConfigDialog(proj).predefined_text.toPlainText() == predefined
print('[OK] multiple workflow page navigates, renders lazily, rejects tasklist and persists')

dlg_context = AIConfigDialog(proj)
dlg_context.skill_context_mode.setCurrentIndex(dlg_context.skill_context_mode.findData('full'))
dlg_context.include_project_tree.setChecked(True)
dlg_context.tool_output_limit.setValue(8000)
context_cfg = dlg_context._collect_all()
assert context_cfg.skill_context_mode == 'full'
assert context_cfg.include_project_tree is True
assert context_cfg.tool_output_limit == 8000
ac.save_config(proj, context_cfg)
dlg_context_reopen = AIConfigDialog(proj)
assert dlg_context_reopen.skill_context_mode.currentData() == 'full'
assert dlg_context_reopen.include_project_tree.isChecked()
assert dlg_context_reopen.tool_output_limit.value() == 8000
print('[OK] context budget controls persist and reload')

# Copying a name must not toggle skills or mark configuration dirty.
from unittest.mock import patch
from PyQt6.QtWidgets import QPushButton
from PyQt6.QtGui import QShortcut
from ui.components.skills_picker_dialog import SkillsPickerDialog
with patch.object(ac, 'get_skill_catalog', return_value=[{'name': 'test:技能', 'description': 'description'}]):
    copy_dialog = AIConfigDialog(proj)
check = copy_dialog._skill_checks['test:技能']
before = (check.isChecked(), copy_dialog._dirty)
next(b for b in copy_dialog.findChildren(QPushButton) if b.text() == '复制名称').click()
assert app.clipboard().text() == 'test:技能'
assert (check.isChecked(), copy_dialog._dirty) == before
assert copy_dialog.auto_handoff_tokens.value() == 600000
copy_dialog.auto_handoff_tokens.setValue(80000)
assert copy_dialog._collect_all().auto_handoff_tokens == 80000
picker = SkillsPickerDialog(None, ['test:技能'], ['test:技能'])
picker._list.setCurrentRow(0)
picker._list.findChild(QShortcut).activated.emit()
assert app.clipboard().text() == 'test:技能'
assert picker.checked_skills() == ['test:技能']
print('[OK] skill name copy preserves selection/config and handoff threshold is editable')

# The session page owns the editable control; the old advanced entry navigates there.
assert copy_dialog._pages['会话'].isAncestorOf(copy_dialog.auto_handoff_tokens)
copy_dialog.findChild(QPushButton, 'handoffSettingsLink').click()
assert copy_dialog.nav.currentItem().text() == '会话'
copy_dialog.findChild(QPushButton, 'resetHandoffThreshold').click()
assert copy_dialog.auto_handoff_tokens.value() == 600000
for threshold in (0, 250000, 60000, 600000):
    copy_dialog.auto_handoff_tokens.setValue(threshold)
    with patch('ui.ai_config_dialog.QMessageBox.information'), \
         patch('ui.ai_config_dialog.QMessageBox.warning') as warning:
        copy_dialog._on_apply()
        warning.assert_not_called()
    assert ac.load_config(proj).auto_handoff_tokens == threshold
assert not copy_dialog._dirty
print('[OK] session threshold navigation/reset and Apply persist disabled/custom/default values')

# ── archify 状态行（技能页顶部）：三态回填 + 降级，只提示绝不自动安装 ──
# _refresh_archify_status 内 local import archify_status + run_cpu（回调经队列信号
# 回 UI 线程，离屏无事件循环不投递）→ 对它直调做「同步 run_cpu 桩 + patch 模块属性」
# 的确定性全链路：patch core.integrations.archify.archify_status（方法内 local import
# 于调用期从模块取值，patch 模块属性即生效）。
import core.integrations.archify as _arch_mod
import utils.async_worker as _aw


def _sync_run_cpu(fn, on_ok, on_err=None):
    """同步 run_cpu 桩：立即执行并回调（返回 None 充当 worker 引用，防 GC 语义不破）。"""
    try:
        on_ok(fn())
    except Exception as exc:  # 检测抛异常 → 错误回调（对齐真 run_cpu 的 on_err 路径）
        if on_err:
            on_err(str(exc))
    return None


def _arch_boom():
    raise RuntimeError("probe failed")


arch_dlg = AIConfigDialog(_tmp_proj())
assert arch_dlg._archify_label.objectName() == "mutedText", arch_dlg._archify_label.objectName()
assert arch_dlg._archify_label.text().startswith("archify"), arch_dlg._archify_label.text()
# ① 已装 + Node ≥18 → ✅ 就绪（message 原样回填）
with patch.object(_aw, "run_cpu", _sync_run_cpu), \
     patch.object(_arch_mod, "archify_status",
                  lambda: {"ok": True, "installed": True,
                           "message": "archify 就绪（Node v20.11.0）"}):
    arch_dlg._refresh_archify_status()
    assert arch_dlg._archify_label.text() == "✅ archify 就绪（Node v20.11.0）", arch_dlg._archify_label.text()
    assert arch_dlg._archify_worker is None  # 桩返回 None 也得挂得住（不抛即可）
# ② 已装但 Node 缺/过旧 → ⚠️
with patch.object(_aw, "run_cpu", _sync_run_cpu), \
     patch.object(_arch_mod, "archify_status",
                  lambda: {"ok": False, "installed": True,
                           "message": "已安装 archify，但需要 Node ≥18（当前 v16.20.2）"}):
    arch_dlg._refresh_archify_status()
    assert arch_dlg._archify_label.text().startswith("⚠️"), arch_dlg._archify_label.text()
# ③ 未装 → ℹ️ + 附安装命令（只提示，应用侧无任何安装动作）
with patch.object(_aw, "run_cpu", _sync_run_cpu), \
     patch.object(_arch_mod, "archify_status",
                  lambda: {"ok": False, "installed": False,
                           "message": "未安装 archify（可选技能）。安装：npx skills add tt-a1i/archify -g"}):
    arch_dlg._refresh_archify_status()
    assert arch_dlg._archify_label.text().startswith("ℹ️"), arch_dlg._archify_label.text()
    assert "npx skills add tt-a1i/archify -g" in arch_dlg._archify_label.text()
# ④ 非 dict 返回 → 状态未知（不炸）
with patch.object(_aw, "run_cpu", _sync_run_cpu), \
     patch.object(_arch_mod, "archify_status", lambda: None):
    arch_dlg._refresh_archify_status()
    assert "状态未知" in arch_dlg._archify_label.text()
# ⑤ 检测抛异常 → on_err 回调降级文案
with patch.object(_aw, "run_cpu", _sync_run_cpu), \
     patch.object(_arch_mod, "archify_status", _arch_boom):
    arch_dlg._refresh_archify_status()
    assert "检测失败" in arch_dlg._archify_label.text()
    assert "不影响其它功能" in arch_dlg._archify_label.text()
# ⑥ dict 但 message 为空 → 状态未知（槽直调）
arch_dlg._on_archify_status({"ok": True, "installed": True, "message": "  "})
assert arch_dlg._archify_label.text() == "archify 状态未知", arch_dlg._archify_label.text()
print("[OK] archify 状态行三态（✅就绪/⚠️Node 过旧/ℹ️未装+安装命令）+ 非 dict/异常/空文案降级")
