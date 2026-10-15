# -*- coding: utf-8 -*-
"""悬浮 AI 窗口「运行配置卡 + 长粘贴落盘」验证（floating_ai_window / ai_assistant / start_work）。

两个特性（勿回退）：
  ① 运行配置卡：悬浮窗内临时勾选本次运行用哪些**技能/工具**——技能就是
     `_temp_skills` 的第三个编辑入口（右键 picker / 代码视图按钮 / 悬浮窗同一
     真相源），工具是平行的 `_temp_tools`（优先级：临时 > cfg.allowed_tools）；
     勾选即时生效、静默无横幅；「♻ 恢复默认」发 None。
  ② 长粘贴落盘：输入框粘贴超过 LONG_PASTE_THRESHOLD(3000) 字符 → 原文被吞、
     经 long_paste 信号交宿主落盘 `<项目>/.worknode/files/paste_<时间戳>.{md,txt}`，
     输入框只回填一行 `📎 已存为文件：<路径>`；无项目/写失败回填原文（绝不丢内容）。

#7 UI-逻辑分离链：FloatingAIWindow 发信号 → AIAssistant 转发 → StartWorkPanel 落
业务（_temp_skills/_temp_tools 状态 + 文件落盘 + 路径行回填）。

环境注意：offscreen QtWidgets（FloatingAIWindow 零 WebEngine，scripts_verify_scroll_wrap
已证可离屏构造）；**绝不调 processEvents**（离屏 + translucent 顶层窗组合会崩）；
面板逻辑用 `StartWorkPanel.__new__` 壳（纯属性访问，不跑 QWidget.__init__——壳上
缺构造期属性时 getattr 会落 RuntimeError，凡测试路径触及的属性必须显式补齐，
见 scripts_verify_session_context.py:82 头注）。
"""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def read_src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class _Sig:
    """信号记录桩（同线程直连语义）。"""

    def __init__(self):
        self.calls = []

    def emit(self, *args):
        self.calls.append(args)
        return True

    def __len__(self):
        return len(self.calls)


class _FakeAI:
    """AIAssistant 替身：记录 set_run_choices / set_model_choices /
    set_preset_choices / insert_at_cursor 调用。"""

    def __init__(self):
        self.choices = []
        self.model_pushes = []
        self.preset_pushes = []
        self.inserted = []

    def set_run_choices(self, skills, skills_picked, tools, tools_picked):
        self.choices.append((list(skills), list(skills_picked),
                             list(tools), list(tools_picked)))

    def set_model_choices(self, model, models, effort):
        self.model_pushes.append((model, list(models), effort))

    def set_preset_choices(self, choices):
        self.preset_pushes.append(list(choices))

    def set_codegraph_default(self, enabled, scope=""):
        pass

    def insert_at_cursor(self, text):
        self.inserted.append(text)


def main() -> int:
    from PyQt6.QtCore import Qt, QMimeData
    from PyQt6.QtWidgets import QApplication, QLabel

    app = QApplication.instance() or QApplication([])
    assert app is not None

    from ui.floating_ai_window import (
        FloatingAIWindow, LONG_PASTE_THRESHOLD, _PasteAwareTextEdit)
    from ui.components.ai_assistant import AIAssistant
    from ui.start_work import StartWorkPanel, _save_paste_attachment

    # ===== §1 运行配置卡 UI（直接构造，不 show） =====
    print("—— §1 运行配置卡 UI ——")
    w = FloatingAIWindow()
    check("1a 默认收起（_config_frame 隐藏）", w._config_frame.isHidden())
    check("1b caption 初始形态（技能 0 · 工具 0 · ›）",
          w._config_toggle_btn.text() == "运行配置  ·  技能 0 ·  工具 0  ›",
          f"got={w._config_toggle_btn.text()!r}")
    check("1c 阈值常量 = 3000", LONG_PASTE_THRESHOLD == 3000)

    w._config_toggle_btn.setChecked(True)  # toggled → _toggle_config_panel
    check("1d 展开后 frame 可见", not w._config_frame.isHidden())
    w._config_toggle_btn.setChecked(False)
    check("1e 再收起", w._config_frame.isHidden())
    check("1f 列表最小高 160（防塌）",
          w._skills_list.minimumHeight() == 160
          and w._tools_list.minimumHeight() == 160)

    sig_sk, sig_tl = [], []
    w.skills_applied.connect(lambda v: sig_sk.append(v))
    w.tools_applied.connect(lambda v: sig_tl.append(v))

    w.set_run_choices(["s1", "s2", "s3"], ["s2"], ["Read", "Bash"], ["Read"])
    check("1g 填充三个技能项、s2 勾选",
          w._skills_list.count() == 3
          and w._skills_list.item(1).text() == "s2"
          and w._skills_list.item(1).checkState() == Qt.CheckState.Checked
          and w._skills_list.item(0).checkState() == Qt.CheckState.Unchecked)
    check("1h _loading 守卫：程序性填充不发 applied",
          not sig_sk and not sig_tl, f"sig_sk={sig_sk} sig_tl={sig_tl}")
    check("1i caption 计数刷新（技能 1 · 工具 1）",
          "技能 1" in w._config_toggle_btn.text()
          and "工具 1" in w._config_toggle_btn.text(),
          f"got={w._config_toggle_btn.text()!r}")

    w.set_run_choices([], [], ["Read"], ["Read"])
    check("1j 空技能 → 占位行（不可勾）",
          w._skills_list.count() == 1
          and w._skills_list.item(0).flags() == Qt.ItemFlag.NoItemFlags)
    w.set_run_choices(["Read"], ["Read"], [], [])
    check("1k 空工具 → 占位行", w._tools_list.count() == 1
          and w._tools_list.item(0).flags() == Qt.ItemFlag.NoItemFlags)
    w.set_run_choices(["a", "a", "", "b"], ["a"], ["t1", "t1"], ["t1"])
    check("1l 去重 + 跳过空名（a/b 两项、t1 一项）",
          w._skills_list.count() == 2 and w._tools_list.count() == 1)

    # ===== §1b 运行配置单行 + 思考深度冰糖葫芦滑块 =====
    print("—— §1b 配置单行/冰糖葫芦滑块 ——")
    check("1m1 滑块默认 = medium（与「标准编码」默认预设同档）",
          w._effort_slider.value() == 2 and w._effort_slider.effort() == "medium")
    check("1m2 六档 = 默认 + low/medium/high/xhigh/max（由浅到深）",
          [v for _, v, _ in w._effort_slider.STOPS] == ["", "low", "medium", "high", "xhigh", "max"])
    check("1m3 滑块 tooltip 讲清拖动用法 + 跟随配置",
          "由浅到深" in w._effort_slider.toolTip() and "跟随配置" in w._effort_slider.toolTip())
    w._effort_slider.set_effort("xhigh")
    w.set_model_choices("m", [], "low")  # 宿主重推：保留用户档位、默认值只进 tooltip
    check("1m4 宿主重推保留用户档位", w._effort_slider.effort() == "xhigh")
    check("1m5 set_effort 不认识的值回落默认档", (w._effort_slider.set_effort("bogus"), w._effort_slider.effort() == "") [1])
    check("1m6 默认档 tooltip 带当前配置深度（Low）",
          "当前配置：Low" in w._effort_slider.toolTip())
    w._effort_slider.set_effort("high")  # 收尾：留一档非默认，供 get_run_options 断言
    check("1m7 滑块档位进 get_run_options（effort=high）",
          w.get_run_options().get("effort") == "high")
    w._effort_slider.set_effort("")
    check("1m8 回默认档不产生 effort 键", "effort" not in w.get_run_options())
    check("1m9 五个配置控件同住一个布局父级（单行形态，含权限按钮）",
          {c.parent() for c in (w._model_combo, w._effort_slider, w._preset_combo,
                                w._thinking_combo, w._perm_btn)} == {w._composer})
    check("1m10 技能/工具按钮在携带内容行（composer 之外）",
          w._skills_btn.parent() is not w._composer and w._tools_btn.parent() is not w._composer)
    captions = [c for c in w._composer.findChildren(QLabel)
                if c.objectName() == "composerCaption"]
    check("1m11 配置项名称标签在控件下方（上下放，不占横向宽度）",
          {c.text() for c in captions} == {"模型", "思考深度", "运行预设", "扩展思考", "权限模式"}
          and all(c.parent() is w._composer for c in captions))

    # ===== §1c 权限模式 = 输入框内弹出多选列表 =====
    print("—— §1c 权限多选浮层 ——")
    check("1n1 按钮显示当前生效模式（全名在 tooltip，标签在按钮下方）",
          w._perm_btn.text() == "接受编辑 ▾" and "自动接受编辑" in w._perm_btn.toolTip())
    check("1n2 浮层是 Popup 窗、列表五档齐全",
          w._perm_popup.windowFlags() & Qt.WindowType.Popup
          and w._perm_list.count() == 5)
    perm_keys = [w._perm_list.item(i).data(Qt.ItemDataRole.UserRole)
                 for i in range(w._perm_list.count())]
    check("1n3 档位键齐全", set(perm_keys) == {
        "default", "acceptEdits", "plan", "dontAsk", "bypassPermissions"})
    check("1n4 默认只勾 acceptEdits", w.get_selected_permission_mode() == "acceptEdits")
    check("1n5 每档带说明（ToolTipRole 非空）",
          all(w._perm_list.item(i).data(Qt.ItemDataRole.ToolTipRole)
              for i in range(w._perm_list.count())))
    from ui.floating_ai_window import PERM_RANK
    check("1n6 PERM_RANK 宽松度从低到高",
          PERM_RANK == ("plan", "dontAsk", "default", "acceptEdits", "bypassPermissions"))
    perm_by_key = dict(zip(perm_keys, [w._perm_list.item(i) for i in range(w._perm_list.count())]))

    def set_perm(key, state):
        perm_by_key[key].setCheckState(
            Qt.CheckState.Checked if state else Qt.CheckState.Unchecked)
    set_perm("plan", True)
    check("1n7 多选取最宽：plan + acceptEdits → acceptEdits",
          w.get_selected_permission_mode() == "acceptEdits")
    set_perm("acceptEdits", False)
    check("1n8 只勾 plan → plan", w.get_selected_permission_mode() == "plan")
    set_perm("bypassPermissions", True)
    check("1n9 勾上最宽档 → bypassPermissions", w.get_selected_permission_mode() == "bypassPermissions")
    set_perm("plan", False); set_perm("bypassPermissions", False)
    check("1n10 全不勾 → 回默认 acceptEdits",
          w.get_selected_permission_mode() == "acceptEdits")
    set_perm("acceptEdits", True)  # 收尾复位
    fw_src = read_src("ui/floating_ai_window.py")
    check("1n11 旧形态已删（整行按钮 + 内嵌展开卡，源码守卫）",
          "_perm_toggle_btn" not in fw_src and "_perm_frame" not in fw_src
          and "PERM_RANK" in fw_src)

    # ===== §2 勾选信号（列表原序 / 恢复默认） =====
    print("—— §2 勾选信号 ——")
    w.set_run_choices(["s1", "s2", "s3"], ["s2"], ["t1", "t2"], ["t1"])
    sig_sk.clear(); sig_tl.clear()
    w._skills_list.item(1).setCheckState(Qt.CheckState.Unchecked)  # s2 取消
    check("2a 取消勾选即时发清单（此刻为空）",
          sig_sk == [[]], f"sig_sk={sig_sk}")
    w._skills_list.item(2).setCheckState(Qt.CheckState.Checked)  # s3 勾选
    w._skills_list.item(0).setCheckState(Qt.CheckState.Checked)  # s1 勾选
    check("2b 清单保持列表原序（s1 在 s3 前）",
          sig_sk[-1] == ["s1", "s3"], f"last={sig_sk[-1]}")
    w._tools_list.item(1).setCheckState(Qt.CheckState.Checked)
    check("2c 工具勾选走 tools_applied",
          sig_tl == [["t1", "t2"]], f"sig_tl={sig_tl}")

    sig_sk.clear(); sig_tl.clear()
    w._on_run_reset()
    check("2d ♻ 恢复默认：两条清单都发 None",
          sig_sk == [None] and sig_tl == [None],
          f"sig_sk={sig_sk} sig_tl={sig_tl}")

    # ===== §3 AIAssistant 转发链 =====
    print("—— §3 AIAssistant 转发链 ——")
    a = AIAssistant()
    opened = []
    a.window_opened.connect(lambda: opened.append(1))
    a.ai_float_btn.click()  # 真实按钮入口：创建 + show → emit
    check("3a 创建窗口时 window_opened", len(opened) == 1, f"opened={len(opened)}")
    check("3b 窗口已创建", a._ai_window is not None)

    a.ai_float_btn.click()  # 可见 → 隐藏分支（不 emit）
    check("3c 隐藏分支不重推", len(opened) == 1, f"opened={len(opened)}")
    a.ai_float_btn.click()  # 重新显示 → emit
    check("3d 重显示再推 window_opened", len(opened) == 2, f"opened={len(opened)}")

    fwd_sk, fwd_tl, fwd_att = [], [], []
    a.skills_applied.connect(lambda v: fwd_sk.append(v))
    a.tools_applied.connect(lambda v: fwd_tl.append(v))
    a.attachment_requested.connect(lambda v: fwd_att.append(v))
    a._ai_window.skills_applied.emit(["x"])
    a._ai_window.tools_applied.emit(None)
    a._ai_window.long_paste.emit("LONG" * 1000)
    check("3e 三信号经 AIAssistant 转发",
          fwd_sk == [["x"]] and fwd_tl == [None] and fwd_att == ["LONG" * 1000])

    fake = _FakeAI()
    a._ai_window = fake
    a.set_run_choices(["s"], ["s"], ["t"], [])
    check("3f set_run_choices 转发到窗口",
          fake.choices == [(["s"], ["s"], ["t"], [])], f"choices={fake.choices}")
    a.insert_at_cursor("📎 行")
    check("3g insert_at_cursor 转发", fake.inserted == ["📎 行"])
    a._ai_window = None
    a.set_run_choices([], [], [], [])
    a.insert_at_cursor("x")
    check("3h 窗口不存在时两 API 均为 no-op",
          len(fake.choices) == 1 and fake.inserted == ["📎 行"])

    # ===== §4 长粘贴（阈值边界 + 落盘 + 端到端） =====
    print("—— §4 长粘贴落盘 ——")
    ed = _PasteAwareTextEdit()
    got = []
    ed.long_paste.connect(got.append)
    ok_text = "x" * LONG_PASTE_THRESHOLD  # 恰好 3000：阈值内，走原路径
    mime = QMimeData(); mime.setText(ok_text)
    ed.insertFromMimeData(mime)  # Qt void 虚函数，返回 None——只断言行为
    check("4a 阈值内（3000）原样插入、不发信号",
          ed.toPlainText() == ok_text and not got)

    ed2 = _PasteAwareTextEdit()
    got2 = []
    ed2.long_paste.connect(got2.append)
    long_text = "y" * (LONG_PASTE_THRESHOLD + 1)  # 3001：吞掉
    mime2 = QMimeData(); mime2.setText(long_text)
    ed2.insertFromMimeData(mime2)
    check("4b 超阈值（3001）吞掉原文、发 long_paste",
          ed2.toPlainText() == "" and got2 == [long_text])

    # Exercise the actual window input: emitting window.long_paste directly misses
    # a broken input-to-window signal connection and silently lost clipboard text.
    paste_window = FloatingAIWindow()
    with tempfile.TemporaryDirectory() as paste_dir:
        paste_host = SimpleNamespace(_project=SimpleNamespace(local_path=paste_dir),
                                     ai_assistant=paste_window)
        paste_window.long_paste.connect(
            lambda text: StartWorkPanel._on_ai_attachment(paste_host, text))
        QApplication.clipboard().setText("短文本粘贴")
        paste_window.ai_prompt.paste()
        check("4b1 弹窗短文本剪贴板粘贴原样插入",
              paste_window.ai_prompt.toPlainText() == "短文本粘贴")
        paste_window.ai_prompt.clear()
        QApplication.clipboard().setText(long_text)
        paste_window.ai_prompt.paste()
        attachments = list(Path(paste_dir).glob('.worknode/files/*'))
        check("4b2 弹窗长文本粘贴经完整信号链落盘并回填路径",
              len(attachments) == 1
              and attachments[0].read_text(encoding='utf-8') == long_text
              and str(attachments[0]) in paste_window.ai_prompt.toPlainText())
    paste_window.long_paste.disconnect()
    paste_window.ai_prompt.clear()
    fallback_host = SimpleNamespace(_project=None, ai_assistant=paste_window)
    paste_window.long_paste.connect(
        lambda text: StartWorkPanel._on_ai_attachment(fallback_host, text))
    paste_window.ai_prompt.paste()
    check("4b3 弹窗无项目时长粘贴回退原文，内容不丢",
          paste_window.ai_prompt.toPlainText() == long_text)
    paste_window.deleteLater()

    with tempfile.TemporaryDirectory() as tmp:
        p_txt = _save_paste_attachment(tmp, "纯文本，无标记")
        check("4c 无围栏/标题 → .txt", p_txt and p_txt.endswith(".txt"), f"p={p_txt}")
        p_md1 = _save_paste_attachment(tmp, "# 标题\n正文")
        check("4d 行首 # → .md", p_md1 and p_md1.endswith(".md"))
        p_md2 = _save_paste_attachment(tmp, "```python\nprint(1)\n```")
        check("4e 含 ``` 围栏 → .md", p_md2 and p_md2.endswith(".md"))
        check("4f 落盘在 .worknode/files/ 下",
              all(os.path.dirname(p).endswith(os.path.join(".worknode", "files"))
                  for p in (p_txt, p_md1, p_md2)))
        check("4g 内容往返逐字节一致",
              Path(p_txt).read_text(encoding="utf-8") == "纯文本，无标记"
              and Path(p_md1).read_text(encoding="utf-8") == "# 标题\n正文")
        check("4h 文件名 paste_ 前缀 + 时间戳形态",
              all(os.path.basename(p).startswith("paste_") for p in (p_txt, p_md1, p_md2)))

        # 冲突 _NN 序号：同一秒内两次必然撞名（跨秒则重试）。
        # 早前保存（4c-4e）可能已占掉当秒的 _01 槽位 → q2 拿到任意 _NN 都算对
        suffixed = False
        for _ in range(5):
            q1 = _save_paste_attachment(tmp, "c1")
            q2 = _save_paste_attachment(tmp, "c2")
            stem2 = os.path.basename(q2).rsplit(".", 1)[0]
            if os.path.basename(q1)[6:20] == os.path.basename(q2)[6:20]:
                suffixed = stem2[-3] == "_" and stem2[-2:].isdigit()
                break
        check("4i 同秒冲突加 _NN 序号", suffixed)

        blocker = Path(tmp) / "blocker.txt"
        blocker.write_text("x", encoding="utf-8")
        check("4j OSError → None（路径被普通文件挡住）",
              _save_paste_attachment(str(blocker), "x") is None)

    # —— _on_ai_attachment 端到端（__new__ 壳）——
    with tempfile.TemporaryDirectory() as tmp:
        shell = StartWorkPanel.__new__(StartWorkPanel)
        rec = _FakeAI()
        shell.__dict__["ai_assistant"] = rec
        shell._project = SimpleNamespace(local_path=tmp)
        StartWorkPanel._on_ai_attachment(shell, "z" * 4000)
        check("4k 落盘成功 → 回填 📎 路径行",
              len(rec.inserted) == 1 and rec.inserted[0].startswith("📎 已存为文件："),
              f"inserted={rec.inserted}")
        att_path = rec.inserted[0].split("：", 1)[1] if rec.inserted and "：" in rec.inserted[0] else ""
        check("4l 文件真实存在且内容完整",
              bool(att_path) and os.path.isfile(att_path)
              and Path(att_path).read_text(encoding="utf-8") == "z" * 4000)

        shell2 = StartWorkPanel.__new__(StartWorkPanel)
        rec2 = _FakeAI()
        shell2.__dict__["ai_assistant"] = rec2
        shell2._project = None  # 无项目：回填原文，内容不丢
        StartWorkPanel._on_ai_attachment(shell2, "保命原文")
        check("4m 无项目 → 原文回填（绝不丢内容）",
              rec2.inserted == ["保命原文"], f"inserted={rec2.inserted}")

        shell3 = StartWorkPanel.__new__(StartWorkPanel)
        rec3 = _FakeAI()
        shell3.__dict__["ai_assistant"] = rec3
        # blocker 必须建在本块自己的 tmp 里（上一个 with 块的目录已删除，
        # 引用旧路径时 makedirs 会重建目录反而落盘成功）
        blocker3 = Path(tmp) / "blocker.txt"
        blocker3.write_text("x", encoding="utf-8")
        shell3._project = SimpleNamespace(local_path=str(blocker3))
        StartWorkPanel._on_ai_attachment(shell3, "降级原文")
        check("4n 写失败 → 原文回填", rec3.inserted == ["降级原文"])

    # ===== §5 面板逻辑（__new__ 壳 + 源码断言） =====
    print("—— §5 面板逻辑与接线 ——")
    sh = StartWorkPanel.__new__(StartWorkPanel)
    sh._temp_tools = ["Bash"]
    check("5a _tools_for_run：临时覆盖优先",
          sh._tools_for_run(SimpleNamespace(allowed_tools=["Read"])) == ["Bash"])
    sh._temp_tools = None
    check("5b 无临时 → cfg.allowed_tools",
          sh._tools_for_run(SimpleNamespace(allowed_tools=["Read", "Write"]))
          == ["Read", "Write"])
    check("5c cfg 缺属性 → []",
          sh._tools_for_run(SimpleNamespace()) == [])
    sh._project = None
    sh._ai_cfg = SimpleNamespace(allowed_tools=["X"])
    check("5d cfg=None 回退 _ai_cfg（不读盘）", sh._tools_for_run() == ["X"])

    sh2 = StartWorkPanel.__new__(StartWorkPanel)
    StartWorkPanel._on_window_tools_applied(sh2, ["A", "", "B"])
    check("5e 工具勾选写 _temp_tools（过滤空名）", sh2._temp_tools == ["A", "B"])
    StartWorkPanel._on_window_tools_applied(sh2, [])
    check("5f 空清单 → None（回退默认白名单）", sh2._temp_tools is None)
    StartWorkPanel._on_window_tools_applied(sh2, None)
    check("5g 恢复默认 → None", sh2._temp_tools is None)

    # —— 技能静默路径：真 _on_temp_skills_changed（悬浮窗 silent / picker 横幅）——
    sh3 = StartWorkPanel.__new__(StartWorkPanel)
    sh3._temp_skills = None
    sh3._project = None
    sh3._ai_cfg = None
    sh3._active_curated = lambda: None
    sh3.__dict__["ai_assistant"] = None
    sh3.ai_output_signal = _Sig()
    synced = []
    sh3._sync_ai_window_choices = lambda: synced.append(1)
    StartWorkPanel._on_window_skills_applied(sh3, ["技能A", ""])
    check("5h 悬浮窗技能静默生效（无横幅、写 _temp_skills、重推悬浮窗）",
          sh3._temp_skills == ["技能A"] and not len(sh3.ai_output_signal)
          and len(synced) == 1,
          f"temp={sh3._temp_skills} banners={len(sh3.ai_output_signal)} synced={len(synced)}")
    StartWorkPanel._on_window_skills_applied(sh3, None)
    check("5i 悬浮窗恢复默认 → _temp_skills=None（仍静默）",
          sh3._temp_skills is None and not len(sh3.ai_output_signal))
    sh3.ai_output_signal.calls.clear()
    StartWorkPanel._on_temp_skills_changed(sh3, ["技能B"])  # picker 路径：默认横幅
    check("5j picker 路径保持横幅反馈",
          len(sh3.ai_output_signal) == 1
          and "临时技能" in sh3.ai_output_signal.calls[0][0])

    # —— 真 _sync_ai_window_choices 推四元组 ——
    sh4 = StartWorkPanel.__new__(StartWorkPanel)
    rec4 = _FakeAI()
    sh4._temp_skills = None
    sh4._temp_tools = None
    sh4._project = None
    sh4._ai_cfg = SimpleNamespace(skills=["报告"], allowed_tools=["Read"],
                                  disallowed_tools=[], model="m1",
                                  tier_models={"t2": "m2"}, effort="low")
    sh4._active_curated = lambda: None
    sh4.__dict__["ai_assistant"] = rec4
    StartWorkPanel._sync_ai_window_choices(sh4)
    check("5k 推送四元组：候选=配置层技能、生效=配置层工具、目录含自定义工具",
          len(rec4.choices) == 1
          and rec4.choices[0][0] == ["报告"] and rec4.choices[0][1] == ["报告"]
          and rec4.choices[0][3] == ["Read"] and "Read" in rec4.choices[0][2],
          f"choices={rec4.choices}")
    check("5k2 模型/预设清单随 _sync 推送（四内置预设全在、带说明）",
          rec4.model_pushes == [("m1", ["m2"], "low")]
          and len(rec4.preset_pushes) == 1
          and all(k in (p[0] for p in rec4.preset_pushes[0])
                  for k in ("claude_code", "claude_think", "claude_write", "claude_vision"))
          and all(p[2] for p in rec4.preset_pushes[0]),
          f"models={rec4.model_pushes} presets={rec4.preset_pushes}")
    sh5 = StartWorkPanel.__new__(StartWorkPanel)  # 裸壳：ai_assistant 缺失
    StartWorkPanel._sync_ai_window_choices(sh5)  # __dict__ 守卫：安全返回
    check("5l 裸壳（无 ai_assistant）安全返回不抛", True)

    # —— 源码断言（接线 / 所见即所发 / 守卫形态）——
    src = read_src("ui/start_work.py")
    check("5m _dispatch_ai_run 用 _tools_for_run 组 allowed_tools",
          "else self._tools_for_run(cfg)" in src
          and "allowed_tools=list(tools_for_run) if tools_for_run else None" in src)
    check("5n 无配置文件 + 临时工具也带上",
          'elif self._temp_tools:' in src
          and 'cfg_kwargs = {"allowed_tools": list(self._temp_tools)}' in src)
    check("5o 快照 allowed_tools 与真实 run 同源",
          '"allowed_tools": self._tools_for_run(cfg)' in src)
    check("5p 四信号接线齐全",
          "self.ai_assistant.window_opened.connect(self._sync_ai_window_choices)" in src
          and "self.ai_assistant.skills_applied.connect(self._on_window_skills_applied)" in src
          and "self.ai_assistant.tools_applied.connect(self._on_window_tools_applied)" in src
          and "self.ai_assistant.attachment_requested.connect(self._on_ai_attachment)" in src)
    check("5q 重推时机三处（window_opened/技能变化/AI 配置关闭）",
          src.count("self._sync_ai_window_choices()") >= 3)
    check("5r __dict__ 守卫（__new__ 壳防 RuntimeError）",
          'self.__dict__.get("ai_assistant")' in src
          and 'self.__dict__.get("_project")' in src)

    fw = read_src("ui/floating_ai_window.py")
    check("5s 悬浮窗：阈值常量 + _loading 守卫 + runConfigCard 入 QSS",
          "LONG_PASTE_THRESHOLD = 3000" in fw and "if self._loading:" in fw
          and fw.count("runConfigCard") >= 2)
    aa = read_src("ui/components/ai_assistant.py")
    check("5t AIAssistant：统一显示入口发 window_opened、long_paste 转发",
          aa.count("self.window_opened.emit()") == 1 and "def _show_ai_window(" in aa
          and "long_paste.connect(self.attachment_requested.emit)" in aa)

    print(f"\n=== {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
