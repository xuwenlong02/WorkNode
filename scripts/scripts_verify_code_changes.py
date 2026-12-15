"""AI 代码修改审阅卡片验证（core 纯函数 + ChangeTracker 消息流 + 渲染/接线，零真 WebEngine）。

Fake 策略：
- §1/§2 纯 Python：Fake 消息对象 + **真实** claude_agent_sdk 块类型（TextBlock/ToolUseBlock
  是 dataclass，直接构造；isinstance 判定走真路径）；
- §3-§6 MarkdownPreview 用 FakeWeb 桩（对齐 scripts_verify_ai_run_group_view.py 手法，
  只断言生成的 HTML / JS 字符串，不建真 WebEngine、不 processEvents）；
- §7 AIOutputTabs 离屏 + FakePreview 工厂；§8/§9 源码守卫与抑制行为（壳 MainWindow）。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from claude_agent_sdk import TextBlock, ThinkingBlock, ToolUseBlock

from core.ai_module import code_changes as cc
from core.ai_module.code_changes import (
    ChangeTracker, FILE_TOOLS, MAX_TOTAL_BYTES, NO_REASON,
    apply_reject, build_change_diff, diff_stat, normalize_reason,
    read_snapshot, sanitize_id, write_snapshot,
)

from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import QObject
import ui.widgets.markdown_preview as mdp
import ui.preview_link_page as preview_link_page
import ui.main_window as mw_mod
from ui.project_workspace import ProjectWorkspace


# ---------------------------------------------------------------------------
# Fake 消息（块类型用真 SDK dataclass）
# ---------------------------------------------------------------------------

class FakeAssistantMessage:
    def __init__(self, blocks):
        self.content = blocks


class FakeUserMessage:
    def __init__(self, result, tool_use_id="", is_error=False):
        # tool_use_result 为 dict（对齐 SDK UserMessage.tool_use_result 的文件修改形态）
        self.tool_use_result = result if isinstance(result, dict) else None
        self.content = [{"tool_use_id": tool_use_id, "content": "", "is_error": is_error}]
        self._result_dict = result if isinstance(result, dict) else None

    def with_result_id(self):
        """结果 dict 自带 tool_use_id 的形态（部分 CLI 版本）。"""
        if self._result_dict is not None:
            self.tool_use_result = dict(self._result_dict, tool_use_id=self.content[0]["tool_use_id"])
        return self


def write_call(tid, path, content):
    return ToolUseBlock(id=tid, name="Write", input={"file_path": path, "content": content})


def edit_call(tid, path, old, new):
    return ToolUseBlock(id=tid, name="Edit",
                        input={"file_path": path, "old_string": old, "new_string": new})


def edit_result(path, old, new, tid=""):
    d = {"filePath": path, "oldString": old, "newString": new}
    if tid:
        d["tool_use_id"] = tid
    return d


def create_result(path, content, tid=""):
    d = {"type": "create", "filePath": path, "content": content}
    if tid:
        d["tool_use_id"] = tid
    return d


class Tracker:
    """on_change 收集器。"""

    def __init__(self, cwd):
        self.changes = []
        self.errors = 0
        self.tracker = ChangeTracker(cwd, self._on_change)

    def _on_change(self, change):
        self.changes.append(change)

    def boom(self, change):
        raise RuntimeError("callback boom")


# ---------------------------------------------------------------------------
# §1 core 纯函数
# ---------------------------------------------------------------------------

class TestPureFunctions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def tp(self, name):
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    # -- id / reason ------------------------------------------------------
    def test_sanitize_id(self):
        self.assertEqual(sanitize_id("toolu_01AB-xyz"), "toolu_01AB-xyz")
        self.assertEqual(sanitize_id("工具.调用/路径"), "________")
        self.assertEqual(len(sanitize_id("a" * 100)), 64)
        self.assertEqual(sanitize_id(12345), "12345")

    def test_normalize_reason(self):
        self.assertEqual(normalize_reason("  a\n\nb  c\r\n d "), "a b c d")
        self.assertEqual(normalize_reason(""), "")
        self.assertEqual(normalize_reason("\n\t "), "")
        # 跨行说明与单行同键（分组键稳定）
        self.assertEqual(normalize_reason("修复\n登录 bug"), normalize_reason("修复 登录 bug"))

    # -- 快照读写逐字节往返 --------------------------------------------------
    def test_snapshot_roundtrip_matrix(self):
        cases = {
            "lf.txt": "a\nb\nc\n",
            "crlf.txt": "a\r\nb\r\nc\r\n",
            "bom.txt": "﻿中文内容\n",          # BOM 以 ﻿ 留在文本里
            "no_trailing.txt": "没有尾换行",
            "empty.txt": "",
            "cn.txt": "中文内容\n第二行\n",
            "mixed.txt": "x\r\ny\nz\r\n",
        }
        for name, text in cases.items():
            p = self.tp(name)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            content, exists = read_snapshot(str(p))
            self.assertTrue(exists, name)
            self.assertEqual(content, text, name)          # 逐字节往返（含 CRLF/BOM）
            write_snapshot(str(p), content)
            with open(p, "r", encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), text, name)      # 写回同样逐字节
            self.assertFalse(list(self.dir.glob("*.wbtmp")), name)  # 无 tmp 残留

    def test_read_snapshot_missing(self):
        content, exists = read_snapshot(str(self.dir / "nope.txt"))
        self.assertEqual((content, exists), ("", False))

    def test_read_snapshot_too_large(self):
        import core.ai_module.code_changes as m
        p = self.tp("big.txt")
        p.write_text("xx", encoding="utf-8")                 # 2 字节 > 上限 1
        old = m.MAX_FILE_BYTES
        m.MAX_FILE_BYTES = 1
        try:
            content, exists = read_snapshot(str(p))
            self.assertEqual((content, exists), (None, True))
        finally:
            m.MAX_FILE_BYTES = old

    def test_read_snapshot_gbk(self):
        p = self.tp("gbk.txt")
        p.write_bytes("中文".encode("gbk"))
        content, exists = read_snapshot(str(p))
        self.assertEqual((content, exists), (None, True))   # 非 utf-8 → 跳过捕获

    # -- diff ---------------------------------------------------------------
    def test_build_change_diff(self):
        d = build_change_diff("a\nb\nc\n", "a\nB\nc\n", "src/x.py")
        self.assertIn("--- a/src/x.py", d)
        self.assertIn("+++ b/src/x.py", d)
        self.assertIn("@@", d)
        self.assertIn("-b", d)
        self.assertIn("+B", d)

    def test_build_change_diff_same_empty(self):
        self.assertEqual(build_change_diff("同\n", "同\n", "p"), "")

    def test_build_change_diff_truncation(self):
        before = "".join(f"l{i}\n" for i in range(600))
        after = "".join(f"L{i}\n" for i in range(600))
        d = build_change_diff(before, after, "p", max_lines=50)
        self.assertLessEqual(len(d.splitlines()), 51)
        self.assertIn("已截断", d)

    def test_diff_stat(self):
        d = build_change_diff("a\nb\nc\n", "a\nB\nC\nD\n", "p")
        added, removed = diff_stat(d)
        self.assertEqual((added, removed), (3, 2))          # +B +C +D / -b -c；a/b 头不计

    # -- apply_reject 决策表 --------------------------------------------------
    def _record(self, before, after, existed_before, name="f.py"):
        p = self.tp(name)
        return p, dict(change_id="t1", file_path=str(p), before=before, after=after,
                       existed_before=existed_before, project_dir=str(self.dir))

    def test_reject_revert_modified_file(self):
        p, rec = self._record("旧内容\n", "新内容\n", True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write("新内容\n")
        self.assertEqual(apply_reject(rec), "reverted")
        self.assertEqual(p.read_text(encoding="utf-8"), "旧内容\n")

    def test_reject_conflict_then_force(self):
        p, rec = self._record("旧\n", "AI版\n", True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write("后续又被改\n")                          # AI 之后又改 / 用户手改
        self.assertEqual(apply_reject(rec), "conflict")
        self.assertEqual(p.read_text(encoding="utf-8"), "后续又被改\n")  # 未盲写
        self.assertEqual(apply_reject(rec, force=True), "reverted")
        self.assertEqual(p.read_text(encoding="utf-8"), "旧\n")

    def test_reject_missing_and_noop(self):
        # f.py 从未在盘上（改动后被人删走）→ missing；新建文件本就不存在 → noop
        p, rec = self._record("旧\n", "新\n", True)
        self.assertFalse(p.exists())
        self.assertEqual(apply_reject(rec), "missing")
        p2, rec2 = self._record("", "新文件\n", False, name="new.py")
        self.assertEqual(apply_reject(rec2), "noop")

    def test_reject_new_file_deletes_with_backup(self):
        p, rec = self._record("", "AI 新建\n", False, name="gen.py")
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write("AI 新建\n")
        self.assertEqual(apply_reject(rec), "reverted")
        self.assertFalse(p.exists())                        # 恢复「改动前不存在」
        backup = self.dir / ".worknode" / "review_rejects" / "t1__gen.py"
        self.assertEqual(backup.read_text(encoding="utf-8"), "AI 新建\n")

    def test_reject_new_file_conflict_force_deletes(self):
        p, rec = self._record("", "v1\n", False, name="c.py")
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write("v2 改过\n")
        self.assertEqual(apply_reject(rec), "conflict")
        self.assertEqual(apply_reject(rec, force=True), "reverted")
        self.assertFalse(p.exists())
        backup = self.dir / ".worknode" / "review_rejects" / "t1__c.py"
        self.assertEqual(backup.read_text(encoding="utf-8"), "v2 改过\n")  # 备份的是当前内容

    def test_reject_existing_empty_file_writeback_not_delete(self):
        # 原本就存在的空文件：existed_before=True → 写回空内容，不删除
        p, rec = self._record("", "填了内容\n", True, name="e.py")
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write("填了内容\n")
        self.assertEqual(apply_reject(rec), "reverted")
        self.assertTrue(p.exists())
        self.assertEqual(p.read_text(encoding="utf-8"), "")


# ---------------------------------------------------------------------------
# §2 ChangeTracker 消息流
# ---------------------------------------------------------------------------

class TestChangeTracker(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.src = self.dir / "src"
        self.src.mkdir()
        self.t = Tracker(str(self.dir))

    def tearDown(self):
        self.temp.cleanup()

    def put(self, rel, text):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return str(p)

    def read(self, rel):
        with open(self.dir / rel, "r", encoding="utf-8", newline="") as f:
            return f.read()

    # -- reason 归属 ---------------------------------------------------------
    def test_reason_in_separate_preceding_message(self):
        self.t.tracker.observe_assistant(FakeAssistantMessage([TextBlock(text="修改原因：修复空值异常")]))
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("split", "a.txt", "new")]))
        self.put("a.txt", "new")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "new"), "split"))
        self.assertEqual(self.t.changes[0]['reason'], "修改原因：修复空值异常")
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("next", "b.txt", "next")]))
        self.put("b.txt", "next")
        self.t.tracker.observe_user(FakeUserMessage(create_result("b.txt", "next"), "next"))
        self.assertEqual(self.t.changes[1]['reason'], '')

    def test_intervening_tool_consumes_explanation(self):
        self.t.tracker.observe_assistant(FakeAssistantMessage([TextBlock(text="读取文件定位问题")]))
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            ToolUseBlock(id="read", name="Read", input={"file_path": "a.txt"})]))
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("write", "a.txt", "new")]))
        self.put("a.txt", "new")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "new"), "write"))
        self.assertEqual(self.t.changes[0]['reason'], '')

    def test_reason_whole_message_attribution(self):
        # 一段说明 + 3 个文件工具（工具在文字后）→ 3 个 change 同 reason_key
        self.put("src/b.py", "旧B")                          # Edit 的目标须先在盘上
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            TextBlock(text="修复登录跳转：改路由、改守卫、补文档。"),
            write_call("t1", "src/a.py", "A 新内容\n"),
            edit_call("t2", "src/b.py", "旧B", "新B"),
            ToolUseBlock(id="t9", name="Bash", input={"command": "pytest"}),  # 非文件工具不登记
        ]))
        self.put("src/a.py", "A 新内容\n")
        self.put("src/b.py", "新B")
        self.t.tracker.observe_user(FakeUserMessage(create_result("src/a.py", "A 新内容\n"), "t1"))
        self.t.tracker.observe_user(FakeUserMessage(edit_result("src/b.py", "旧B", "新B"), "t2"))
        self.assertEqual(len(self.t.changes), 2)
        keys = {c["reason_key"] for c in self.t.changes}
        self.assertEqual(len(keys), 1)
        self.assertIn("修复登录跳转", self.t.changes[0]["reason"])
        # 非文件工具（Bash）绝不产生 change
        self.assertTrue(all(c["tool"] in FILE_TOOLS for c in self.t.changes))

    def test_reason_text_after_tools_counts(self):
        # 文字在工具之后也计入（拼接整条消息全部 TextBlock）
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t1", "a.txt", "内容\n"),
            TextBlock(text="说明在后"),
        ]))
        self.put("a.txt", "内容\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "内容\n"), "t1"))
        self.assertEqual(self.t.changes[0]["reason"], "说明在后")

    def test_thinking_block_not_reason(self):
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            ThinkingBlock(thinking="内心独白", signature="s"),
            TextBlock(text="可见说明"),
            write_call("t1", "a.txt", "x\n"),
        ]))
        self.put("a.txt", "x\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "x\n"), "t1"))
        self.assertEqual(self.t.changes[0]["reason"], "可见说明")
        self.assertNotIn("内心独白", self.t.changes[0]["reason"])

    def test_empty_reason_turn_sentinel(self):
        # 空原因：两回合各自成组（turn 哨兵），reason 字段为空串
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("t1", "a.txt", "1\n")]))
        self.put("a.txt", "1\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "1\n"), "t1"))
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("t2", "b.txt", "2\n")]))
        self.put("b.txt", "2\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("b.txt", "2\n"), "t2"))
        self.assertEqual(len(self.t.changes), 2)
        self.assertTrue(self.t.changes[0]["reason_key"].startswith("\x00turn:"))
        self.assertNotEqual(self.t.changes[0]["reason_key"], self.t.changes[1]["reason_key"])
        self.assertEqual(self.t.changes[0]["reason"], "")
        self.assertEqual(NO_REASON, "未说明原因")            # UI 展示文案由宿主取该常量

    def test_multiline_reason_key_folds(self):
        # 同一跨行 reason（内容等价）→ 同 key 并卡
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            TextBlock(text="第一步\n改 a"), write_call("t1", "a.txt", "1\n")]))
        self.put("a.txt", "1\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "1\n"), "t1"))
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            TextBlock(text="第一步  改 a"), write_call("t2", "b.txt", "2\n")]))
        self.put("b.txt", "2\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("b.txt", "2\n"), "t2"))
        self.assertEqual(self.t.changes[0]["reason_key"], self.t.changes[1]["reason_key"])

    # -- 跳过路径 -------------------------------------------------------------
    def test_is_error_skipped(self):
        self.put("a.txt", "旧\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            edit_call("t1", "a.txt", "旧", "新")]))
        self.put("a.txt", "新\n")
        self.t.tracker.observe_user(FakeUserMessage(edit_result("a.txt", "旧", "新"),
                                                   "t1", is_error=True))
        self.assertEqual(self.t.changes, [])

    def test_before_equals_after_skipped(self):
        # CLI 抢先写盘/工具没生效 → 无可见变化，无卡
        self.put("a.txt", "原样\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            edit_call("t1", "a.txt", "原样", "改")]))
        # 不动盘（工具未生效）
        self.t.tracker.observe_user(FakeUserMessage(edit_result("a.txt", "原样", "改"), "t1"))
        self.assertEqual(self.t.changes, [])

    def test_edit_old_string_missing_skipped(self):
        # 污染检测②：old_string 不在 before（before 已被 CLI 抢先写盘污染）→ 无卡
        self.put("a.txt", "版本1\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            edit_call("t1", "a.txt", "版本0 的旧串", "新串")]))
        self.put("a.txt", "版本1 改后\n")                    # CLI 在我们读 before 前已写过
        self.t.tracker.observe_user(FakeUserMessage(
            edit_result("a.txt", "版本0 的旧串", "新串"), "t1"))
        self.assertEqual(self.t.changes, [])

    def test_edit_crlf_tolerant_still_captures(self):
        # old_string 行尾差异（\r）不误杀：CRLF 盘内容 + LF old_string → 照常捕获
        with open(self.dir / "a.txt", "w", encoding="utf-8", newline="") as f:
            f.write("行一\r\n行二\r\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            edit_call("t1", "a.txt", "行一\n行二", "行一\n行二改")]))
        with open(self.dir / "a.txt", "w", encoding="utf-8", newline="") as f:
            f.write("行一\r\n行二改\r\n")
        self.t.tracker.observe_user(FakeUserMessage(
            edit_result("a.txt", "行一\n行二", "行一\n行二改"), "t1"))
        self.assertEqual(len(self.t.changes), 1)

    def test_too_large_and_gbk_skipped(self):
        import core.ai_module.code_changes as m
        p = self.dir / "big.txt"
        p.write_text("x" * 10, encoding="utf-8")
        old = m.MAX_FILE_BYTES
        m.MAX_FILE_BYTES = 5
        try:
            self.t.tracker.observe_assistant(FakeAssistantMessage([
                write_call("t1", "big.txt", "new\n")]))
            self.assertEqual(self.t.tracker._pending, {})   # before 读失败 → 不登记
            self.t.tracker.observe_user(FakeUserMessage(create_result("big.txt", "new\n"), "t1"))
            self.assertEqual(self.t.changes, [])
        finally:
            m.MAX_FILE_BYTES = old
        gbk = self.dir / "gbk.txt"
        gbk.write_bytes("中文".encode("gbk"))
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t2", "gbk.txt", "n\n")]))
        self.assertEqual(self.t.tracker._pending, {})

    def test_callback_exception_swallowed(self):
        boom = ChangeTracker(str(self.dir), lambda c: (_ for _ in ()).throw(RuntimeError("x")))
        boom.observe_assistant(FakeAssistantMessage([write_call("t1", "a.txt", "1\n")]))
        self.put("a.txt", "1\n")
        boom.observe_user(FakeUserMessage(create_result("a.txt", "1\n"), "t1"))  # 不抛
        boom.observe_user(FakeUserMessage(edit_result("a.txt", "1", "2")))       # 后续消息继续

    # -- 路径与字段 -------------------------------------------------------------
    def test_relative_path_resolved(self):
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t1", "src/deep/mod.py", "内容\n")]))
        self.put("src/deep/mod.py", "内容\n")
        self.t.tracker.observe_user(FakeUserMessage(
            create_result("src/deep/mod.py", "内容\n"), "t1"))
        c = self.t.changes[0]
        self.assertEqual(c["file_path"], os.path.normcase(os.path.abspath(str(self.dir / "src/deep/mod.py"))))
        self.assertEqual(c["project_dir"], str(self.dir))
        self.assertEqual(c["tool"], "Write")

    def test_change_id_sanitized(self):
        weird = "toolu/中文.001"
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call(weird, "a.txt", "1\n")]))
        self.put("a.txt", "1\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "1\n"), weird))
        self.assertEqual(self.t.changes[0]["change_id"], sanitize_id(weird))

    def test_new_file_existed_before_false(self):
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t1", "new.py", "新建\n")]))
        self.put("new.py", "新建\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("new.py", "新建\n"), "t1"))
        c = self.t.changes[0]
        self.assertFalse(c["existed_before"])
        self.assertEqual(c["before"], "")
        self.assertEqual(c["after"], "新建\n")
        # 拒绝 = 删除（自含 record 直接可回退）
        self.assertEqual(apply_reject(c), "reverted")
        self.assertFalse((self.dir / "new.py").exists())

    # -- 链式与配对 ---------------------------------------------------------------
    def test_chained_same_file_before_is_prev_after(self):
        # A 改 f → 卡1；B 再改 f → 卡2 的 before == 卡1 的 after（只撤 B 保 A）
        self.put("f.py", "v0\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            TextBlock(text="先改成 v1"), edit_call("t1", "f.py", "v0", "v1")]))
        self.put("f.py", "v1\n")
        self.t.tracker.observe_user(FakeUserMessage(edit_result("f.py", "v0", "v1"), "t1"))
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            TextBlock(text="再改成 v2"), edit_call("t2", "f.py", "v1", "v2")]))
        self.put("f.py", "v2\n")
        self.t.tracker.observe_user(FakeUserMessage(edit_result("f.py", "v1", "v2"), "t2"))
        c1, c2 = self.t.changes
        self.assertEqual((c1["before"], c1["after"]), ("v0\n", "v1\n"))
        self.assertEqual((c2["before"], c2["after"]), ("v1\n", "v2\n"))
        self.assertTrue(c2["existed_before"])
        # 拒 B → 精确回退为 v1（保 A）
        self.assertEqual(apply_reject(c2), "reverted")
        self.assertEqual(self.read("f.py"), "v1\n")

    def test_new_file_then_edit_existed_before_true(self):
        # AI 新建后被再次编辑：第二次的拒绝 = 写回第一次的 after（非删除）
        self.t.tracker.observe_assistant(FakeAssistantMessage([write_call("t1", "n.py", "v1\n")]))
        self.put("n.py", "v1\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("n.py", "v1\n"), "t1"))
        self.t.tracker.observe_assistant(FakeAssistantMessage([edit_call("t2", "n.py", "v1", "v2")]))
        self.put("n.py", "v2\n")
        self.t.tracker.observe_user(FakeUserMessage(edit_result("n.py", "v1", "v2"), "t2"))
        self.assertFalse(self.t.changes[0]["existed_before"])
        self.assertTrue(self.t.changes[1]["existed_before"])
        self.assertEqual(apply_reject(self.t.changes[1]), "reverted")
        self.assertEqual(self.read("n.py"), "v1\n")

    def test_id_pairing_and_fifo_fallback(self):
        # 无 id 结果：按路径在登记序里找同路径首项（同回合两文件交错不误配）
        self.put("a.txt", "0\n")
        self.put("b.txt", "0\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t1", "a.txt", "A\n"), write_call("t2", "b.txt", "B\n")]))
        self.put("b.txt", "B\n")                             # b 的结果先到
        self.t.tracker.observe_user(FakeUserMessage(create_result("b.txt", "B\n")))
        self.assertEqual(len(self.t.changes), 1)
        self.assertEqual(self.t.changes[0]["after"], "B\n")  # 命中 b，不是队首 a
        self.put("a.txt", "A\n")
        self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "A\n")))
        self.assertEqual(len(self.t.changes), 2)

    def test_result_dict_carries_id(self):
        # 结果 dict 自带 tool_use_id 的形态
        self.put("a.txt", "0\n")
        self.put("b.txt", "0\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            write_call("t1", "a.txt", "A\n"), write_call("t2", "b.txt", "B\n")]))
        self.put("b.txt", "B\n")
        self.t.tracker.observe_user(
            FakeUserMessage(create_result("b.txt", "B\n"), "t2").with_result_id())
        self.assertEqual(self.t.changes[0]["change_id"], "t2")

    def test_unknown_result_ignored(self):
        # 从未登记的旁路写入（无 pending）→ 不炸、无卡
        self.t.tracker.observe_user(FakeUserMessage(create_result("zzz.txt", "A\n")))
        self.assertEqual(self.t.changes, [])

    def test_total_bytes_limit_stops_capture(self):
        import core.ai_module.code_changes as m
        old = m.MAX_TOTAL_BYTES
        m.MAX_TOTAL_BYTES = 2
        try:
            self.put("a.txt", "0\n")
            self.t.tracker.observe_assistant(FakeAssistantMessage([
                write_call("t1", "a.txt", "A\n")]))          # before 2 字节 → 注册后到限
            self.put("a.txt", "A\n")
            self.t.tracker.observe_user(FakeUserMessage(create_result("a.txt", "A\n"), "t1"))
            self.assertEqual(len(self.t.changes), 1)         # 第一条照常出卡
            self.t.tracker.observe_assistant(FakeAssistantMessage([
                write_call("t2", "b.txt", "B\n")]))          # 已到限 → 关闭、不再登记
            self.assertTrue(self.t.tracker._closed)
            self.assertNotIn("t2", self.t.tracker._pending)
            self.put("b.txt", "B\n")
            self.t.tracker.observe_user(FakeUserMessage(create_result("b.txt", "B\n"), "t2"))
            self.assertEqual(len(self.t.changes), 1)         # 无第二条卡
        finally:
            m.MAX_TOTAL_BYTES = old

    def test_multiedit_old_strings_all_checked(self):
        # MultiEdit：所有 edits[].old_string 都要在 before 中，缺一即污染跳过
        self.put("m.py", "one\ntwo\n")
        self.t.tracker.observe_assistant(FakeAssistantMessage([
            ToolUseBlock(id="t1", name="MultiEdit", input={
                "file_path": "m.py",
                "edits": [{"old_string": "one", "new_string": "ONE"},
                          {"old_string": "不存在", "new_string": "X"}]})]))
        self.put("m.py", "ONE\ntwo\n")
        self.t.tracker.observe_user(FakeUserMessage(
            edit_result("m.py", "one", "ONE"), "t1"))
        self.assertEqual(self.t.changes, [])                 # 第二条 old 不在 → 跳过


# ---------------------------------------------------------------------------
# §3-§6 MarkdownPreview 审阅卡渲染（FakeWeb 桩，零真 WebEngine，不 processEvents）
# ---------------------------------------------------------------------------

class _FakeSignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot, *_args):
        self._slots.append(slot)


class _FakePage:
    def __init__(self):
        self.js_calls = []

    def setWebChannel(self, ch):
        pass

    def runJavaScript(self, js):
        self.js_calls.append(js)


class _FakeWeb(QWidget):
    """QWidget 子类（QVBoxLayout.addWidget 要求），只记录加载与 JS。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._page = _FakePage()
        self.loadStarted = _FakeSignal()
        self.loadFinished = _FakeSignal()
        self.renderProcessTerminated = _FakeSignal()
        self.examples_requested = _FakeSignal()
        self.loaded_html = []

    def page(self):
        return self._page

    def settings(self):
        return self

    def setAttribute(self, *args):
        pass

    def setPage(self, page):
        self._page_of_page = page

    def setHtml(self, html):
        self.loaded_html.append(html)

    def setUrl(self, url):
        self.loaded_html.append("URL:" + url.toString())


class _FakeLinkPage:
    """PreviewLinkPage 桩：_init_ui 会建真 QWebEnginePage，沙箱必崩，换掉。"""

    def __init__(self, parent=None):
        self.link_activated = _FakeSignal()

    def consume_rejected_link_load(self):
        return False


class _FakeChannel:
    def __init__(self, parent=None):
        pass

    def registerObject(self, name, obj):
        pass


def _files():
    """标准两文件展示 dict（宿主 main_window 备好的形态）。"""
    return [
        {"change_id": "t1", "path": "src/a.py", "abs_path": "E:/p/src/a.py",
         "diff": "--- a/src/a.py\n+++ b/src/a.py\n@@ -1 +1 @@\n-old\n+new",
         "added": 1, "removed": 1},
        {"change_id": "t2", "path": "src/b.py", "abs_path": "E:/p/src/b.py",
         "diff": "@@ -0,0 +1 @@\n+全新", "added": 1, "removed": 0},
    ]


class TestPreviewCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._old_view = mdp.QWebEngineView
        cls._old_channel = mdp.QWebChannel
        from ui.components import diagram_web_view
        cls._old_diagram_view = diagram_web_view.DiagramWebView
        diagram_web_view.DiagramWebView = _FakeWeb
        mdp.QWebEngineView = _FakeWeb
        mdp.QWebChannel = _FakeChannel
        # _init_ui 里 PreviewLinkPage 是真 QWebEnginePage（from ui.preview_link_page
        # 运行时 import），不在 mdp 桩覆盖面内——不换掉的话 offscreen 构造即原生中止。
        cls._old_link_page = preview_link_page.PreviewLinkPage
        preview_link_page.PreviewLinkPage = _FakeLinkPage
        cls.app = QApplication.instance() or QApplication([sys.argv[0]])

    @classmethod
    def tearDownClass(cls):
        from ui.components import diagram_web_view
        diagram_web_view.DiagramWebView = cls._old_diagram_view
        mdp.QWebEngineView = cls._old_view
        mdp.QWebChannel = cls._old_channel
        preview_link_page.PreviewLinkPage = cls._old_link_page

    def setUp(self):
        self.md = mdp.MarkdownPreview()

    def js(self):
        return self.md.web._page.js_calls

    # -- §3 卡片构建 ---------------------------------------------------------
    def test_card_html_structure(self):
        html = self.md._build_change_card_html("g1", "run1", "修复登录跳转", _files())
        self.assertIn('id="chg-g1"', html)
        self.assertIn('data-run-id="run1"', html)
        self.assertIn('<div class="chg-reason">修复登录跳转</div>', html)
        for cid in ("t1", "t2"):
            self.assertIn(f'id="chgfile-{cid}"', html)
            self.assertIn(f'data-change-id="{cid}"', html)
            self.assertIn('data-state="pending"', html)
        self.assertIn('onclick="event.stopPropagation();onChangeFileAnswer(this, true)"', html)
        self.assertIn('onclick="event.stopPropagation();onChangeFileAnswer(this, false)"', html)
        self.assertIn('<code class="hljs">', html)           # 防 hljs 重染抹内联色
        self.assertNotIn('<details class="change-file" open>', html)  # 文件行默认收起（展开由用户决定）
        self.assertLess(html.index('chg-reason'), html.index('<details class="change-file"'))
        self.assertIn('title="E:/p/src/a.py"', html)
        self.assertIn('class="chg-added" title="新增行数">+1</span>', html)
        self.assertIn('class="chg-removed" title="删除行数">-1</span>', html)
        # 每文件一行：summary 内 路径 → 统计 → 按钮（行尾），点行展开差异
        row = html.split('id="chgfile-t1"', 1)[1].split('</details>', 1)[0]
        self.assertIn('<summary class="chg-file-head">', row)
        self.assertLess(row.index('<code '), row.index('chg-stat'))
        self.assertLess(row.index('chg-stat'), row.index('onChangeFileAnswer(this, true)'))
        self.assertIn('<span class="chg-actions">', row)
        self.assertIn('class="chg-btn chg-copy"', row)
        self.assertIn('onclick="onChangeFileCopy(event, this)"', row)
        # 啰嗦件全删：卡头标题/聚合统计/提示行/全部接受拒绝/「修改内容与差异」标签
        for gone in ("chg-title", "chg-meta", "chg-hint", "onChangeGroupAnswer", "修改内容与差异"):
            self.assertNotIn(gone, html)

    def test_card_four_color_spans(self):
        html = self.md._build_change_card_html("g", "r", "x", [
            {"change_id": "t", "path": "a.py", "abs_path": "a.py",
             "diff": "@@ -1 +1 @@\n-旧\n+新\n 上下文", "added": 1, "removed": 1}])
        self.assertIn("color:#0550ae", html)                 # @@
        self.assertIn("color:#1a7f37", html)                 # +
        self.assertIn("color:#c0392b", html)                 # -
        self.assertIn("color:#57606a", html)                 # 上下文

    def test_card_escaping(self):
        html = self.md._build_change_card_html("g", "r", "x", [
            {"change_id": "t", "path": "a<b.py", "abs_path": "E:/x/a<b.py",
             "diff": "+含 <b>标签</b>", "added": 1, "removed": 0}])
        self.assertNotIn("<b>", html)                            # 卡片不用 b 标签，残留即未转义
        self.assertIn("a&lt;b.py", html)
        self.assertIn("&lt;b&gt;标签&lt;/b&gt;", html)
        self.assertIn('title="E:/x/a&lt;b.py"', html)

    def test_card_reason_outside_diff_and_not_truncated(self):
        html = self.md._build_change_card_html("g", "r", "", _files()[:1])
        self.assertNotIn("未说明原因", html)
        long_reason = "长" * 200
        html2 = self.md._build_change_card_html("g", "r", long_reason, _files()[:1])
        self.assertIn(long_reason, html2)
        row = html2.split('<details class="change-file"', 1)[1].split('</details>', 1)[0]
        self.assertNotIn(long_reason, row)

    def test_card_answered_row_rendered(self):
        files = _files()
        files[0] = dict(files[0], state="answered", note="✅ 已接受")
        html = self.md._build_change_card_html("g1", "r", "x", files)
        self.assertIn('id="chgfile-t1" data-change-id="t1" data-state="answered"', html)
        self.assertIn('change-file answered', html)
        self.assertIn('<span class="chg-note">✅ 已接受</span>', html)

    def test_format_diff_spans_extracted_shared(self):
        # 四色循环抽成纯函数且 append_action_diff 复用（勿手抄第二份）
        self.assertTrue(hasattr(mdp, "_format_diff_spans"))
        src = (Path(__file__).resolve().parents[1] / "ui" / "widgets" / "markdown_preview.py"
               ).read_text(encoding="utf-8")
        body_src = src[src.index("def append_action_diff"):src.index("def append_action_block")]
        self.assertIn("_format_diff_spans(diff_text)", body_src)
        self.assertNotIn("color:#1a7f37", body_src)          # 循环本体不在原方法里

    # -- §4 append / update ----------------------------------------------------
    def test_append_change_card_to_log(self):
        self.md.append_change_card("g1", "run1", "理由", _files())
        kind, payload = self.md._append_log[-1]
        self.assertEqual(kind, "html")
        self.assertIn('id="chg-g1"', payload)
        self.assertTrue(self.md.web.loaded_html)             # 首次追加触发整页渲染

    def test_update_change_card_replaces_log_entry_in_place(self):
        self.md.append_change_card("g1", "run1", "理由", _files()[:1])
        before_log = list(self.md._append_log)
        n_js = len(self.js())
        files2 = _files()                                     # 并入第二个文件
        self.md._page_ready = True                            # 桩页面手动补就绪
        self.md.update_change_card("g1", "run1", "理由", files2)
        # log：总数不变、位置不变、内容已替换且含新文件行
        self.assertEqual(len(self.md._append_log), len(before_log))
        entries = [p for k, p in self.md._append_log if 'id="chg-g1"' in p]
        self.assertEqual(len(entries), 1)
        self.assertIn('id="chgfile-t2"', entries[0])
        self.assertIn('id="chgfile-t1"', entries[0])
        # live DOM：原位替换脚本（getElementById + replaceChild）
        self.assertGreater(len(self.js()), n_js)
        last = self.js()[-1]
        self.assertIn("getElementById", last)
        self.assertIn("replaceChild", last)
        self.assertNotIn("appendChild", last)

    def test_update_change_card_not_ready_only_marks(self):
        self.md.append_change_card("g1", "run1", "理由", _files()[:1])
        self.md._page_ready = False                           # 页面加载中
        self.md._needs_render = False
        n_js = len(self.js())
        self.md.update_change_card("g1", "run1", "理由", _files())
        self.assertEqual(len(self.js()), n_js)                # 不发 JS
        self.assertTrue(self.md._needs_render)                # 等加载完成统一重渲
        self.assertIn('id="chgfile-t2"',
                      [p for k, p in self.md._append_log if 'id="chg-g1"' in p][0])

    def test_update_change_card_no_log_entry_degrades_to_append(self):
        n = len(self.md._append_log)
        self.md._page_ready = True
        self.md.update_change_card("nogroup", "run1", "理由", _files()[:1])  # 不抛
        self.assertEqual(len(self.md._append_log), n + 1)

    def test_update_marker_not_confused_by_prefix_group(self):
        # group_id 前缀相似（g1 / g1-2）：闭合引号保证 marker 精确
        self.md.append_change_card("g1", "run1", "理由", _files()[:1])
        self.md.append_change_card("g1-2", "run1", "理由", _files()[:1])
        self.md._page_ready = True
        self.md.update_change_card("g1", "run1", "理由", _files())
        g1 = [p for k, p in self.md._append_log if 'id="chg-g1"' in p]
        self.assertEqual(len(g1), 1)
        g12 = [p for k, p in self.md._append_log if 'id="chg-g1-2"' in p]
        self.assertEqual(len(g12), 1)
        self.assertIn('id="chgfile-t2"', g1[0])
        self.assertNotIn('id="chgfile-t2"', g12[0])

    # -- §5 mark_change_state ----------------------------------------------------
    def test_mark_change_state_answered(self):
        self.md.mark_change_state("t1", "⌛ 已回退 src/a.py")
        last = self.js()[-1]
        self.assertIn('getElementById("chgfile-t1")', last)
        self.assertIn('dataset.state="answered"', last)
        self.assertIn("classList.add('answered')", last)
        self.assertIn("chg-note", last)
        self.assertIn("querySelector('.chg-file-head')", last)  # 注记落在 summary 行（折叠时也可见）
        self.assertIn(json.dumps("⌛ 已回退 src/a.py"), last)  # 非 ASCII 走 \u 转义（同 mark_ask_user_state）

    def test_mark_change_state_pending_reset(self):
        self.md.mark_change_state("t1", "已取消回退，可重新选择", state="pending")
        last = self.js()[-1]
        self.assertIn('dataset.state="pending"', last)
        self.assertIn("classList.remove('answered')", last)
        self.assertIn(json.dumps("已取消回退，可重新选择"), last)

    # -- §6 模板 JS / CSS / 桥 ----------------------------------------------------
    def test_template_js_handlers(self):
        tmpl = self.md._html_template
        self.assertIn("function wbChangeAnswerRow", tmpl)
        self.assertIn("function onChangeFileAnswer", tmpl)
        self.assertNotIn("function onChangeGroupAnswer", tmpl)  # 全部接受/拒绝按钮已删（用户拍板「不需要」）
        self.assertIn("bridge.onChangeAnswered", tmpl)
        self.assertIn("row.dataset.changeId", tmpl)
        # 就地锁定：置 state + answered 类（复用权限卡模式）
        self.assertIn("row.dataset.state = 'answered'", tmpl)
        # stopPropagation 防点按钮顺带翻转差异折叠——该防护在 Python 构建器的
        # onclick 属性里（§3 test_card_html_structure 已断），模板本体不含。

    def test_template_css(self):
        tmpl = self.md._html_template
        for sel in (".change-card", ".chg-reason", ".chg-btn", ".change-file",
                    ".change-file.answered .chg-accept", ".change-file.answered .chg-reject",
                    ".chg-actions", ".chg-note", ".chg-file-head"):
            self.assertIn(sel, tmpl, sel)

    def test_bridge_signal_emission(self):
        bridge = mdp._JsBridge()
        got = []
        bridge.change_answered.connect(lambda cid, aj: got.append((cid, aj)))
        bridge.onChangeAnswered("t1", '{"accept": false}')
        self.assertEqual(got, [("t1", '{"accept": false}')])
        before = self.app.clipboard().text()
        try:
            diff = '--- a/中文.py\n+++ b/中文.py\n-旧 <tag>\n+新 & "值"\n'
            self.assertTrue(bridge.onCopyText(diff))
            self.assertEqual(self.app.clipboard().text(), diff)
        finally:
            self.app.clipboard().setText(before)
        # 桥 → 控件信号连接（真构造的预览已连）
        self.assertIn("self._bridge.change_answered.connect(self.change_answered)",
                      (Path(__file__).resolve().parents[1] / "ui" / "widgets" / "markdown_preview.py"
                       ).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# §7 AIOutputTabs 作答信号中继
# ---------------------------------------------------------------------------

class _RelaySignal:
    def __init__(self):
        self._slots = []

    def connect(self, slot):
        self._slots.append(slot)

    def emit(self, *args):
        # 兼容 signal→signal 续接（槽是容器 pyqtSignal 的绑定对象）
        for slot in list(self._slots):
            getattr(slot, "emit", slot)(*args)


class _RelayPreview(QWidget):
    """MarkdownPreview 桩；has_change_signal=False 模拟旧 Fake 工厂（无新信号）。"""

    has_change_signal = True

    def __init__(self):
        super().__init__()
        self.buffer = ""
        self._append_log = []
        self.ask_user_answered = _RelaySignal()
        self.permission_answered = _RelaySignal()
        if self.has_change_signal:
            self.change_answered = _RelaySignal()

    def set_markdown(self, t):
        self.buffer = t
        self._append_log = [("md", t)]

    def append_markdown(self, t):
        self.buffer += t
        self._append_log.append(("md", t))

    def clear(self):
        self.buffer = ""
        self._append_log = []

    def set_project_path(self, p):
        pass

    def _cleanup_temp_html(self):
        pass


class TestOutputTabsRelay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([sys.argv[0]])

    def test_change_answered_bubbles_to_container(self):
        from ui.components.ai_output_tabs import AIOutputTabs
        tabs = AIOutputTabs(preview_factory=_RelayPreview)
        got = []
        tabs.change_answered.connect(lambda cid, aj: got.append((cid, aj)))
        view = tabs.ensure_run_view("r1")          # 物化即续接三信号
        view.change_answered.emit("t9", '{"accept": true}')
        self.assertEqual(got, [("t9", '{"accept": true}')])

    def test_fake_without_change_signal_does_not_raise(self):
        from ui.components.ai_output_tabs import AIOutputTabs

        class NoSigPreview(_RelayPreview):
            has_change_signal = False

        tabs = AIOutputTabs(preview_factory=NoSigPreview)   # getattr 守卫：不炸
        view = tabs.ensure_run_view("r2")
        self.assertTrue(getattr(view, "_wb_answer_relay", False))
        self.assertFalse(hasattr(view, "change_answered"))


# ---------------------------------------------------------------------------
# §8 client / 源码接线守卫（含时序红线）
# ---------------------------------------------------------------------------

class TestClientWiring(unittest.TestCase):
    """client.py 的 tracker 接线：创建点、分发顺序（时序红线）。"""

    def source(self, name):
        root = Path(__file__).resolve().parents[1]
        return (root / name).read_text(encoding="utf-8")

    def test_config_has_callback_field(self):
        src = self.source("core/ai_module/config.py")
        self.assertIn("on_code_change", src)

    def test_client_init_and_creation(self):
        src = self.source("core/ai_module/claude/client.py")
        self.assertIn("self._change_tracker = None", src)
        self.assertIn("ChangeTracker(", src)
        self.assertIn("config.on_code_change is not None", src)

    def test_timing_redline_observe_user_before_handle(self):
        # 时序红线：observe_user 必须先于 handle_user_message（登记 meta 先于 tool_diff
        # 抑制查询）；observe_assistant 同理先于 handle_assistant_message
        src = self.source("core/ai_module/claude/client.py")
        i_obs_user = src.index("self._change_tracker.observe_user(message)")
        i_handle_user = src.index("handle_user_message(message, emit_output)")
        self.assertLess(i_obs_user, i_handle_user)
        i_obs_ast = src.index("self._change_tracker.observe_assistant(message)")
        i_handle_ast = src.index("handle_assistant_message(message, emit_output)")
        self.assertLess(i_obs_ast, i_handle_ast)


# ---------------------------------------------------------------------------
# §8b main_window 源码接线守卫
# ---------------------------------------------------------------------------

class TestMainWindowWiring(unittest.TestCase):
    """main_window.py 的审阅卡接线：信号/连接/闭包/两槽/抑制/不回收。"""

    def source(self, name="ui/main_window.py"):
        root = Path(__file__).resolve().parents[1]
        return (root / name).read_text(encoding="utf-8")

    def _method_body(self, src: str, name: str) -> str:
        start = src.index(f"def {name}(")
        nxt = src.find("\n    def ", start)
        return src[start:nxt if nxt > 0 else len(src)]

    def test_signal_declared_and_connected(self):
        src = self.source()
        self.assertIn("ai_code_change_signal = pyqtSignal(object, str, str, str)", src)
        self.assertIn("self.ai_code_change_signal.connect(self._handle_code_change)", src)

    def test_closure_and_config_param(self):
        src = self.source()
        self.assertIn("def _on_code_change(change: dict) -> None:", src)
        self.assertIn("self.ai_code_change_signal.emit(", src)
        # 全部 run 生效：ClaudeConfig 传参（config 在 run_ai 内构造，调用方零改动）
        self.assertIn("on_code_change=_on_code_change", src)

    def test_both_slots_exist(self):
        src = self.source()
        self.assertIn("def _handle_code_change(", src)
        self.assertIn("def _on_change_answered(", src)

    def test_tool_diff_suppression_after_task_guard(self):
        src = self.source()
        body = self._method_body(src, "_handle_ai_output")
        start = body.index('elif subtype.startswith("tool_diff(")')
        rest = body[start:]
        end = rest.index("elif", 4)  # 下一个分支（system:）为止
        branch = rest[:end]
        self.assertIn("if action_id in rs.task_tool_ids:", branch)
        self.assertIn("if action_id in self._code_change_meta:", branch)
        # 抑制检查在 task 守卫之后、兜底渲染之前（顺序即语义）
        self.assertLess(branch.index("rs.task_tool_ids"),
                        branch.index("self._code_change_meta"))
        self.assertLess(branch.index("self._code_change_meta"),
                        branch.index("append_action_diff"))

    def test_meta_dicts_initialised(self):
        src = self.source()
        self.assertIn("self._code_change_meta", src)
        self.assertIn("self._code_change_groups", src)

    def test_finished_does_not_reclaim_change_meta(self):
        # 审阅允许 run 结束后进行：_handle_ai_finished 不回收审阅卡 meta
        src = self.source()
        body = self._method_body(src, "_handle_ai_finished")
        self.assertNotIn("_code_change_meta", body)

    def test_answer_slot_does_not_take_run(self):
        # 作答槽不调 _take_run（run 可能已结束），只用 _ws_alive + meta
        body = self._method_body(self.source(), "_on_change_answered")
        self.assertNotIn("self._take_run(", body)
        self.assertIn("self._ws_alive(ctx)", body)
        # 冲突弹窗默认 No（绝不盲目覆盖后续改动）
        self.assertIn("QMessageBox.StandardButton.No,", body)

    def test_answer_signals_getattr_guard(self):
        body = self._method_body(self.source(), "_connect_target_answer_signals")
        self.assertIn('getattr(target, "change_answered", None)', body)


# ---------------------------------------------------------------------------
# §9 抑制行为（壳 MainWindow：卡已登记 → 不再 append_action_diff；未登记 → 兜底）
# ---------------------------------------------------------------------------

class _SupTarget:
    def __init__(self):
        self.diff_calls = []
    def append_action_diff(self, action_id, diff_text):
        self.diff_calls.append((action_id, diff_text))
    def append_markdown(self, t):
        pass


class _SupCtx(ProjectWorkspace):
    """真 ProjectWorkspace 的 run 级状态机 + 假输出控件（对齐
    scripts_verify_ai_diff._FakeCtx 手法：不写镜像假件，不调 super().__init__
    ——真实现会实例化 QWebEngineView）。"""

    def __init__(self):
        QObject.__init__(self)  # 初始化 sip 侧，否则 _ws_alive 恒假
        self.key = "_default"
        self.main_window = None
        self.panel = None
        self.lightweight = False
        self.output_target = _SupTarget()
        self.ai_output = None
        self.log_output = None
        self.terminals = {}
        self.editor_panel = None
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None


class TestToolDiffSuppression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([sys.argv[0]])

    def _make_win(self):
        win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
        ctx = _SupCtx()
        win._workspaces = {"_default": ctx}
        win._active_key = "_default"
        win._pending_permission_meta = {}
        win._pending_ask_meta = {}
        win._code_change_meta = {}
        for name in ("_ws_alive", "_active_workspace", "_display_ai", "_take_run",
                     "_append_ai_output_ctx", "_handle_ai_output"):
            setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
        win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
        return win, ctx

    def test_suppressed_when_card_registered(self):
        win, ctx = self._make_win()
        target = ctx.output_target
        run_id = ctx.begin_run(output_widget=target).run_id
        win._code_change_meta["toolu_1"] = ("meta", "占位")   # 键存在即抑制
        win._handle_ai_output(ctx, run_id, "+ x", "tool_diff(toolu_1)")
        self.assertEqual(target.diff_calls, [])

    def test_fallback_render_when_not_registered(self):
        win, ctx = self._make_win()
        target = ctx.output_target
        run_id = ctx.begin_run(output_widget=target).run_id
        win._code_change_meta["toolu_1"] = ("meta", "占位")
        win._handle_ai_output(ctx, run_id, "+ x", "tool_diff(toolu_2)")  # 未登记
        self.assertEqual(target.diff_calls, [("toolu_2", "+ x")])

    def test_empty_meta_dict_falls_back(self):
        win, ctx = self._make_win()
        target = ctx.output_target
        run_id = ctx.begin_run(output_widget=target).run_id
        win._handle_ai_output(ctx, run_id, "+ y", "tool_diff(toolu_3)")
        self.assertEqual(target.diff_calls, [("toolu_3", "+ y")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
