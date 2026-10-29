"""输入区多选浮层与模型/思考深度真实发送链路回归（不调用模型）。"""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLabel
from core.ai_module import ai_config
from core.ai_module.model_catalog import ModelChoice
from ui.components.ai_assistant import AIAssistant
from ui.start_work import StartWorkPanel


def main():
    app = QApplication.instance() or QApplication([])
    assistant = AIAssistant()
    assistant.ai_float_btn.click()
    w = assistant._ai_window
    w.set_run_choices(["skill-a", "skill-b"], [], ["Read", "Write"], [])
    w.set_model_choices("configured-model", ["custom-model"], "medium")
    w.set_model_catalog('claude', [ModelChoice('custom-model', 'Custom'), ModelChoice('catalog-model', 'Catalog')])
    w.set_preset_choices(ai_config.preset_choices())
    assert w._preset_combo.count() == 1 + len(ai_config.list_presets())
    assert w._preset_combo.currentData() == "claude_code"
    assert w._preset_combo.currentText() == "标准编码"
    assert w.get_run_options()["preset"] == "claude_code"
    w._preset_combo.setCurrentIndex(0)  # 后续验证显式选择“沿用项目”的兼容行为。
    w.set_text("Keep this prompt")
    sent = []
    assistant.ai_run_requested.connect(lambda *args: sent.append(args))

    # 思考深度冰糖葫芦滑块（用户拍板：运行配置一行放完 + 由浅到深拖珠选档）
    s = w._effort_slider
    assert s.value() == 2 and s.effort() == "medium"
    assert w.get_run_options()['effort'] == 'medium'
    s.set_effort('')
    assert [v for _, v, _ in s.STOPS] == ["", "low", "medium", "high", "xhigh", "max"]
    assert "由浅到深" in s.toolTip() and "跟随配置" in s.toolTip()
    s.set_default_hint("Low")
    assert "当前配置：Low" in s.toolTip()  # 空心珠（跟随配置档）提示带配置默认值
    s.set_effort("medium")
    assert s.value() == 2 and "Medium" in s.toolTip().splitlines()[0]
    assert "当前配置" not in s.toolTip()   # 非默认档只讲本档，不带配置值
    # 点击/拖动按 x 吸附最近珠（离屏直调映射逻辑，不依赖事件循环）
    width = s.width()
    step = (width - s._PAD * 2) / (len(s.STOPS) - 1)
    s._apply_position(-10)          # 签子左侧之外 → 第 0 档（默认/跟随配置）
    assert s.value() == 0
    s._apply_position(width + 10)   # 最右 → Max
    assert s.value() == 5 and s.effort() == "max"
    s._apply_position(s._PAD + 2.6 * step)  # 偏向第 3 档 → High
    assert s.value() == 3 and s.effort() == "high"
    s.set_effort("")
    # 运行配置单行（源码级守卫，勿回退成两行）：模型/滑块/预设/思考同一 choice_row，
    # 技能/工具按钮迁至「携带内容」行右端
    src = (Path(__file__).resolve().parents[1] / "ui" / "floating_ai_window.py").read_text(encoding="utf-8")
    assert "run_row" not in src
    assert src.count("composer_layout.addLayout(choice_row)") == 1
    for name in ("_model_combo", "_effort_slider", "_preset_combo", "_thinking_combo", "_perm_btn"):
        assert f"add_choice(self.{name}," in src, name
    assert "context_row.addWidget(self._skills_btn)" in src
    assert "context_row.addWidget(self._tools_btn)" in src
    # 权限模式 = 输入框内弹出多选列表（勿回退成主布局整行按钮 + 内嵌展开卡）
    assert "_perm_toggle_btn" not in src and "_perm_frame" not in src
    assert "PERM_RANK" in src
    # 上下放（用户拍板「标签放下面，上下放，免得占空间」）：五个配置项的名称标签
    # 在控件下方（QLabel#composerCaption），不占横向宽度
    captions = [c for c in w._composer.findChildren(QLabel) if c.objectName() == "composerCaption"]
    assert {c.text() for c in captions} == {"模型", "思考深度", "运行预设", "扩展思考", "权限模式"}
    assert "composerCaption" in src

    # 模拟宿主在每次勾选后同步回推，连续点击不关闭、不丢焦点、不删除原条目。
    w.skills_applied.connect(lambda picked: w.set_run_choices(
        ["skill-a", "skill-b"], picked, ["Read", "Write"], []))
    for button, view in ((w._skills_btn, w._skills_list), (w._tools_btn, w._tools_list)):
        button.click()
        assert w._run_popup.isVisible()
        first = view.item(0)
        for i in (0, 1):
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.visualItemRect(view.item(i)).center())
            assert view.item(i).checkState() == Qt.CheckState.Checked
            assert w._run_popup.isVisible()
        assert view.item(0) is first
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.visualItemRect(first).center())
        assert first.checkState() == Qt.CheckState.Unchecked
        w._picker_done_btn.click()
        assert not w._run_popup.isVisible()

    # 权限模式多选浮层：按钮住进输入卡、默认 acceptEdits、多选按最宽生效、全不勾回默认
    assert w._composer.isAncestorOf(w._perm_btn)
    assert w._perm_btn.text() == "接受编辑 ▾"
    assert w.get_selected_permission_mode() == "acceptEdits"
    w._perm_btn.click()
    assert w._perm_popup.isVisible()
    perm_items = {w._perm_list.item(i).data(Qt.ItemDataRole.UserRole): w._perm_list.item(i)
                  for i in range(w._perm_list.count())}
    assert set(perm_items) == {"default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"}
    for key, item in perm_items.items():
        assert item.data(Qt.ItemDataRole.ToolTipRole)          # 每档都有说明（控件给出说明）
    def click_perm(key):
        QTest.mouseClick(w._perm_list.viewport(), Qt.MouseButton.LeftButton,
                         pos=w._perm_list.visualItemRect(perm_items[key]).center())
    click_perm("plan")
    assert w.get_selected_permission_mode() == "acceptEdits"   # plan 更严：不降级生效档
    click_perm("plan")                                          # 取消勾选
    click_perm("default"); click_perm("bypassPermissions")
    assert w.get_selected_permission_mode() == "bypassPermissions"  # 多选取最宽
    assert "跳过权限检查" in w._perm_btn.toolTip()
    for key in list(perm_items):                                # 全不勾 → 回默认
        if perm_items[key].checkState() == Qt.CheckState.Checked:
            click_perm(key)
    assert w.get_selected_permission_mode() == "acceptEdits"
    w._perm_done_btn.click()
    assert not w._perm_popup.isVisible()
    assert w.get_text() == "Keep this prompt" and not sent

    # The permission test above made an explicit temporary choice; the next
    # tests exercise project/preset inheritance with no temporary override.
    assert w.get_run_options()['permission_explicit'] is True
    w._provider_permission_choices['claude'] = None
    w._restore_permissions()
    w._model_combo.setCurrentIndex(w._model_combo.findData("custom-model"))
    w._effort_slider.set_effort("high")
    w.set_model_choices("configured-model", [], "low")
    assert assistant.get_run_options() == {"provider": "claude", "model": "custom-model", "effort": "high", "enable_code_analysis": False, "spec_review_enabled": True}
    assert not w._model_combo.isEditable()
    w._model_combo.setCurrentIndex(w._model_combo.findData('catalog-model'))
    assert assistant.get_run_options()["model"] == "catalog-model"
    assistant.ai_float_btn.click()
    assistant.ai_float_btn.click()
    assert assistant.get_run_options()["model"] == "catalog-model"

    # 预设/扩展思考：默认跟随配置（不产生覆盖键）；四个内置预设都在且带说明
    assert "preset" not in assistant.get_run_options()
    assert "thinking" not in assistant.get_run_options()
    for name in ("claude_code", "claude_think", "claude_write", "claude_vision"):
        i = w._preset_combo.findData(name)
        assert i > 0 and w._preset_combo.itemData(i, Qt.ItemDataRole.ToolTipRole)
    w._preset_combo.setCurrentIndex(w._preset_combo.findData("claude_think"))
    w._thinking_combo.setCurrentIndex(w._thinking_combo.findData(True))
    assert assistant.get_run_options() == {
        "provider": "claude", "model": "catalog-model", "effort": "high",
        "preset": "claude_think", "thinking": True, "enable_code_analysis": False, "spec_review_enabled": True}
    # 宿主重推清单（window_opened）保留用户已选预设
    w.set_preset_choices(ai_config.preset_choices())
    assert w._preset_combo.currentData() == "claude_think"
    w._preset_combo.setCurrentIndex(0)
    w._thinking_combo.setCurrentIndex(0)

    # 调用真实分发方法，截获最终 run_ai 参数，验证有/无项目配置及覆盖优先级。
    with tempfile.TemporaryDirectory() as directory:
        cfg = ai_config.default_config()
        cfg.model, cfg.effort = "configured-model", "low"
        runner = Mock(return_value="run-1")
        panel = SimpleNamespace(
            _main_window=SimpleNamespace(run_ai=runner),
            _project=SimpleNamespace(local_path=directory, session_id=""),
            _workspace=None, _ai_cfg=cfg, ai_assistant=assistant,
            _temp_tools=None, _build_extra_args=lambda extra: dict(extra),
            _effective_add_dirs=lambda cfg: [], _active_curated=lambda: None,
            _skills_for_run=lambda *args: [], _tools_for_run=lambda cfg: [],
            _consume_pending_answers=lambda *args, **kwargs: None,
        )
        def dispatch(extra=None):
            StartWorkPanel._dispatch_ai_run(
                panel, "prompt", "system", "scope", extra or {},
                manage_running=False, session_sink=lambda sid: None)
            return runner.call_args.kwargs

        for with_config in (False, True):
            if with_config:
                ai_config.save_config(directory, cfg)
            result = dispatch()
            assert result['spec_review_enabled'] is True
            w.spec_review_cb.setChecked(False)
            assert dispatch()['spec_review_enabled'] is False
            w.spec_review_cb.setChecked(True)
            assert result["model"] == "catalog-model" and result["effort"] == "high"
            assert dispatch({"model": "explicit-model"})["model"] == "explicit-model"
            for effort in ("low", "medium", "high", "xhigh", "max"):
                w._effort_slider.set_effort(effort)
                assert w._effort_slider.effort() == effort
                assert dispatch()["effort"] == effort
            w._effort_slider.set_effort("high")
        w._model_combo.setCurrentIndex(0)
        w._effort_slider.set_effort("")
        result = dispatch()
        assert result["model"] == "configured-model" and result["effort"] == "low"
        assert ai_config.load_config(directory).model == "configured-model"

        # 预设临时套用：字段进本次 run、配置文件不动；显式开关/深度 > 预设 > 项目配置
        w._preset_combo.setCurrentIndex(w._preset_combo.findData("claude_think"))
        result = dispatch()
        assert result["thinking"] is True and result["effort"] == "high"
        assert result["model"] == "sonnet" and result["permission_mode"] == "acceptEdits"
        w._thinking_combo.setCurrentIndex(w._thinking_combo.findData(False))
        assert dispatch()["thinking"] is False  # 显式思考开关盖过预设
        w._effort_slider.set_effort("low")
        assert dispatch()["effort"] == "low"    # 显式深度盖过预设
        w._preset_combo.setCurrentIndex(w._preset_combo.findData("claude_write"))
        w._thinking_combo.setCurrentIndex(0)
        w._effort_slider.set_effort("")
        result = dispatch()
        assert result["permission_mode"] == "bypassPermissions"  # 预设权限生效
        w._preset_combo.setCurrentIndex(0)
        result = dispatch()
        assert result["model"] == "configured-model" and result["effort"] == "low"
        assert result["thinking"] is False  # 切回默认不粘住预设（_ai_cfg 未被污染）
        saved = ai_config.load_config(directory)
        assert saved.thinking is False and saved.model == "configured-model"  # 预设不落盘

    # 无配置文件项目 + 显式选预设 → cfg_kwargs 照常组装，预设字段进入本次 run
    with tempfile.TemporaryDirectory() as bare:
        panel._project = SimpleNamespace(local_path=bare, session_id="")
        panel._ai_cfg = ai_config.load_config(bare)
        w._preset_combo.setCurrentIndex(w._preset_combo.findData("claude_think"))
        result = dispatch()
        assert result["thinking"] is True and result["effort"] == "high"
        w._preset_combo.setCurrentIndex(0)

    w.exec_btn.click()
    assert len(sent) == 1 and sent[0][0] == "Keep this prompt"
    assert not w.isVisible()
    assistant.close()
    print("PASS: multi-select mouse clicks, retained prompt/options, model/effort dispatch and defaults")
    return 0


if __name__ == "__main__":
    sys.exit(main())
