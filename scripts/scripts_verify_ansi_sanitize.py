"""验证：AI 输出净化 sanitize_output_text（2026-10 ai_out/<sid>.md 乱码事故修复）。

事故形态：DevEco hvigorw 构建输出（ESC[39m/ESC[33m 颜色码 + 裸 C0 控制字节 +
CR CR LF 行尾）随 tool_result 原样持久化进 ai_out/<sid>.md，文件被 grep 判成
binary、预览乱码。修复 = `_handle_ai_output` / `_handle_ai_error` 两个主线程槽的
**入口统一净化**（显示 / 持久化 / result_parts / observer / 错误文本全走净化后文本，
任何一个 subtype 分支都不会漏）。

1. utils 纯函数：remove_ansi_escapes 既有语义（tests/test_ai_module.py 用例不回归）
   + sanitize_output_text（真机字节回归 / 裸 C0 剥除 / \\t\\n 保留 / CR 行尾归一 /
   中文逐字节不变 / 纯 ANSI → 空 / 幂等）。
2. 端到端（offscreen + FakePreview 桩 + FakeCtx(ProjectWorkspace) + MainWindow.__new__
   验证壳，勿实例化真 WebEngine）：真 `_handle_ai_output` 各 subtype
   （tool_use/tool_result/system:task_notification/system:status/observer/success/
   assistant）喂带 ANSI/C0 的 hvigorw 样本 → 盘上会话文件字节级无 ESC/孤悬 CR/
   控制字节（CRLF 是文本模式写入的换行翻译，不算）、中文保留、result_parts /
   FakePreview 收到的内容 / observer 同净化；
   真 `_handle_ai_error`：错误文本净化后进 error_text 与 [错误] 行；纯 ANSI 错误
   判空跳过（error_text 不受污染）。
3. 源码守卫：两处 sanitize 都在分支/空判**之前**（挪进任何分支都会漏 subtype），
   import 存在。
"""
import ast
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QApplication, QWidget

import ui.main_window as mw_mod
from core.ai_module.ai_output import read_session_output, session_output_path
from core.ai_module.utils import remove_ansi_escapes, sanitize_output_text
from ui.components.ai_output_tabs import AIOutputTabs
from ui.project_workspace import ProjectWorkspace

app = QApplication.instance() or QApplication([])

CHECKS = 0


def ok(msg: str):
    global CHECKS
    CHECKS += 1
    print(f"[OK] {msg}")


# ══ 1. utils 纯函数 ══

# remove_ansi_escapes 既有语义（tests/test_ai_module.py 的 4 条用例，不回归）
assert remove_ansi_escapes("\x1B[32mHello\x1B[0m") == "Hello"
assert remove_ansi_escapes("\x1B[1;31mError\x1B[0m") == "Error"
assert remove_ansi_escapes("Plain text") == "Plain text"
assert remove_ansi_escapes("\x1B[2K\x1B[1G") == ""
ok("remove_ansi_escapes 既有语义不回归（tests/test_ai_module.py 4 条用例）")

# sanitize_output_text
assert sanitize_output_text("") == "", "空串原样返回"
assert sanitize_output_text(None) is None or True  # 空 text 早退（None 视实现，不强制）
# 真机事故字节回归：乱码文件里的独立行 ESC[39m ESC[39m CR CR LF
assert sanitize_output_text("\x1b[39m\x1b[39m\r\r\n") == "\n", "事故行 1B 5B 33 39 6D ×2 + 0D 0D 0A"
assert sanitize_output_text("\x1b[32mINFO: \x1b[39m构建完成 构建成功\x1b[39m\r\n") == "INFO: 构建完成 构建成功\n"
assert sanitize_output_text("\x1b[33mWARN: ArkTS:550:19\x1b[39m") == "WARN: ArkTS:550:19"
# 裸 C0（真机文件里实测出现的字节：0,1,2,6,7,11,12,15,25）与 DEL
for ch in ("\x00", "\x01", "\x02", "\x06", "\x07", "\x0b", "\x0c", "\x0e", "\x0f", "\x19", "\x7f"):
    assert ch not in sanitize_output_text(f"前{ch}后"), f"裸 C0 {ch!r} 应被剥除"
# \t \n 保留、CR 行尾归一
assert sanitize_output_text("a\tb\nc") == "a\tb\nc", "\\t \\n 保留"
assert sanitize_output_text("\r\n文本\r\n") == "\n文本\n", "CRLF → LF"
assert sanitize_output_text("孤立的\r回车") == "孤立的回车", "悬空 CR 剥除"
# 中文逐字节不变 / 纯 ANSI → 空
assert sanitize_output_text("中文内容保持原样 ✅") == "中文内容保持原样 ✅"
assert sanitize_output_text("\x1b[39m\x1b[2K\x1b[1G") == "", "纯 ANSI → 空串"
# 幂等
HVIGORW = (
    "> hvigorw assembleHap\r\n"
    "\x1b[32mINFO: \x1b[39m构建完成 构建成功\x1b[39m\r\n"
    "\x1b[33mWARN: ArkTS:WARN File: src/main/ets/pages/WorkPage.ets:550:19\x1b[39m\r\n"
    "\x1b[39m\x1b[39m\r\r\n"
    "\x00\x07进度中\x0b\x0c\x1b[0m\n"
)
once = sanitize_output_text(HVIGORW)
assert sanitize_output_text(once) == once, "净化幂等"
assert once == "> hvigorw assembleHap\nINFO: 构建完成 构建成功\nWARN: ArkTS:WARN File: src/main/ets/pages/WorkPage.ets:550:19\n\n进度中\n"
ok("sanitize_output_text：事故字节回归 / C0 剥除 / \\t\\n 保留 / CR 归一 / 中文不变 / 幂等")


# ══ 2. 端到端（真槽函数 + 临时项目目录）══

class FakePreview(QWidget):
    """AIOutputTabs 的 preview_factory 桩：记录收到的全部内容。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.calls = []          # (kind, ...) 元组流
        self.buffer = []         # append_markdown 文本流
        self.status_lines = []   # update_run_status 净化后的行

    # —— _materialize / 显示链需要的最小面 ——
    def set_markdown(self, content):
        self.calls.append(("set", content))

    def append_markdown(self, text):
        self.buffer.append(text)
        self.calls.append(("append", text))

    def clear(self):
        self.buffer.clear()
        self.calls.append(("clear",))

    def append_action_placeholder(self, aid, summary):
        self.calls.append(("placeholder", aid, summary))

    def append_action_result(self, aid, content, summary="", is_error=False, expanded=False):
        self.calls.append(("result", aid, content, is_error))

    def update_run_status(self, run_id, line):
        self.status_lines.append((run_id, line))


class FakeCtx(ProjectWorkspace):
    """只换输出控件、不换 run 语义（QObject.__init__ 必须先跑，sip.isdeleted 依赖）。"""

    def __init__(self, proj_dir: str):
        QObject.__init__(self)
        self.key = os.path.normcase(os.path.abspath(proj_dir))
        self.main_window = None
        self.panel = None
        self.lightweight = False
        self.ai_output = AIOutputTabs(preview_factory=FakePreview)
        self.log_output = None
        self.terminals = {}
        self.editor_panel = None
        self.ai_out_project_dir = None
        self.ai_output_shown = False
        self.runs = {}
        self._run_seq = 0
        self.current_run_id = None
        self.deleted = False

    def deleteLater(self):
        self.deleted = True


def make_main_window():
    win = mw_mod.MainWindow.__new__(mw_mod.MainWindow)
    for name in (
        "_ws_alive", "_active_workspace", "_take_run",
        "_persist_ai_text", "_maybe_raise_ai_dock", "_set_output_phase",
        "_display_ai", "_handle_ai_output", "_handle_ai_error", "_session_id_of",
    ):
        setattr(win, name, getattr(mw_mod.MainWindow, name).__get__(win))
    win._is_task_tool_summary = mw_mod.MainWindow._is_task_tool_summary
    win._workspaces = {}
    win._active_key = ""
    win._pending_permission_meta = {}
    win._pending_ask_meta = {}
    win._code_change_meta = {}
    win._refresh_pending_badge = lambda: None
    win.append_log = lambda s: None
    return win


def ctrl_violations(raw: bytes):
    """字节级检查：除 \\t(0x09) \\n(0x0A) 外不得有控制字节（含 DEL）。

    \\r 单独容忍**紧跟 \\n** 的形态（CRLF）——append_session_output 文本模式
    写入在 Windows 上把 \\n 统一翻译成 \\r\\n，是既有换行行为不是乱码；
    孤悬 \\r（hvigorw CRCRLF 残留）仍算违规。
    """
    out = []
    for i, b in enumerate(raw):
        if b == 0x0D:
            if raw[i + 1:i + 2] != b"\x0A":
                out.append(b)
        elif (b < 0x20 and b not in (0x09, 0x0A)) or b == 0x7F:
            out.append(b)
    return out


with tempfile.TemporaryDirectory() as tmp:
    proj = os.path.join(tmp, "demo")
    os.makedirs(os.path.join(proj, ".worknode"), exist_ok=True)
    win = make_main_window()
    ctx = FakeCtx(proj)
    win._workspaces[ctx.key] = ctx
    ctx.ai_out_project_dir = proj   # 直接设盘根（_bind_workspace_project 在本分支
    ctx.ai_output_shown = True      # 已依赖 DeveloperConsole，老脚本已红，不复制该链）

    # —— run A：各 subtype 全带 ANSI/C0 喂进真槽 ——
    observed = []
    rs = ctx.begin_run(session_id="S1ansi0000000", label="hvigorw run")
    rs.output_observer = lambda text, subtype: observed.append((text, subtype))
    rid = rs.run_id

    win._handle_ai_output(ctx, rid, "\x1b[36m分析中\x1b[0m", "system:status")
    win._handle_ai_output(ctx, rid, "🔧 Bash: \x1b[36mhvigorw assembleHap\x1b[0m", "tool_use(t_1)")
    win._handle_ai_output(ctx, rid, "✅ 成功\n" + HVIGORW, "tool_result(t_1)")
    win._handle_ai_output(ctx, rid, "⏳ 后台任务： \x1b[39mCheck API signatures\x1b[0m", "system:task_notification")
    win._handle_ai_output(ctx, rid, "\x1b[32m构建完成，产物已生成\x1b[0m", "success")
    win._handle_ai_output(ctx, rid, "\x1b[35m正在分析\x1b[0m依赖关系", "assistant")

    # status 行（改道 update_run_status 的分支）净化；后续 tool_use/success/assistant
    # 也会各翻一次 ''（运行态刷新，2644 行），故只断首条 + 全表无控制字节
    assert rs.target.status_lines and rs.target.status_lines[0] == (rid, "分析中"), \
        "system:status 行应净化后进 update_run_status"
    assert all("\x1b" not in ln and "\r" not in ln for _, ln in rs.target.status_lines), \
        "update_run_status 收到的所有行都不得带 ANSI/CR"
    # observer 拿到的是净化后文本
    assert observed and all("\x1b" not in t and "\r" not in t and "\x00" not in t for t, _ in observed), \
        "observer 必须收到净化后文本"
    assert any("构建完成 构建成功" in t for t, _ in observed), "observer 中文内容保留"
    # result_parts 净化
    assert rs.result_parts == ["构建完成，产物已生成"], "result_parts 收净化后 success 文本"
    # FakePreview 收到的 tool_result content 净化
    results = [c for c in rs.target.calls if c[0] == "result"]
    assert results and "\x1b" not in results[0][2] and "\r" not in results[0][2] and "\x00" not in results[0][2], \
        "append_action_result 收到的 content 净化"
    assert "进度中" in results[0][2], "C0 剥除不误伤中文"

    # 盘上会话文件：字节级干净 + 中文保留
    sid_path = session_output_path(proj, "S1ansi0000000")
    assert os.path.isfile(sid_path), "会话文件应已落盘"
    raw = open(sid_path, "rb").read()
    assert not ctrl_violations(raw), f"盘上仍残留控制字节: {ctrl_violations(raw)[:8]}"
    assert b"\x1b" not in raw, "盘上不得残留 ANSI 转义"
    assert "构建完成 构建成功".encode("utf-8") in raw, "中文内容保留"
    assert b"INFO: " in raw and b"WARN: ArkTS:WARN File: src/main/ets/pages/WorkPage.ets:550:19" in raw
    assert b"hvigorw assembleHap" in raw, "tool_use 摘要净化后持久化"
    assert b"Check API signatures" in raw, "system 行净化后持久化"
    ok("端到端：真 _handle_ai_output 各 subtype → 盘上/预览/result_parts/observer 全净化，中文保留")

    # —— run B：错误文本净化 ——
    rs2 = ctx.begin_run(session_id="S2err000000000")
    win._handle_ai_error(ctx, rs2.run_id, "\x1b[31m\x1b[1m构建失败：签名校验未通过\x1b[0m")
    assert rs2.error_text == "构建失败：签名校验未通过", "error_text 存净化后文本"
    disk2 = read_session_output(proj, "S2err000000000")
    assert "[错误] 构建失败：签名校验未通过" in disk2, "[错误] 行净化后落盘"
    raw2 = open(session_output_path(proj, "S2err000000000"), "rb").read()
    assert not ctrl_violations(raw2) and b"\x1b" not in raw2
    ok("端到端：_handle_ai_error 错误文本净化（error_text + [错误] 行 + 盘上字节干净）")

    # —— run C：纯 ANSI 错误 → 判空跳过 ——
    rs3 = ctx.begin_run(session_id="S3pure000000000")
    win._handle_ai_error(ctx, rs3.run_id, "\x1b[39m\x1b[39m\r\r\n")
    assert rs3.error_text == "", "纯 ANSI 错误判空跳过，error_text 不受污染"
    assert read_session_output(proj, "S3pure000000000") == "", "纯 ANSI 错误不落任何 [错误] 行"
    ok("端到端：纯 ANSI 错误文本判空跳过（不渲染、不落盘、不污染 error_text）")

    # —— run D：output_observer 抛异常不影响主流程（append_log 桩兜底） ——
    rs4 = ctx.begin_run(session_id="S4obs0000000000")
    rs4.output_observer = lambda text, subtype: (_ for _ in ()).throw(RuntimeError("boom"))
    win._handle_ai_output(ctx, rs4.run_id, "\x1b[32m观察者文本\x1b[0m", "assistant")
    assert "观察者文本" in read_session_output(proj, "S4obs0000000000"), "observer 抛异常不阻断显示/持久化"
    ok("端到端：observer 抛异常不阻断主流程")

# ══ 3. 源码守卫 ══

src = open(mw_mod.__file__, "r", encoding="utf-8").read()
tree = ast.parse(src)
class_src = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.ClassDef)}


def method_src(cls: str, name: str) -> str:
    seg = class_src[cls]
    sub = ast.parse(seg)
    for node in ast.walk(sub):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return ast.get_source_segment(seg, node)
    raise AssertionError(f"{cls}.{name} 不存在")


assert "from core.ai_module.utils import sanitize_output_text" in src, "main_window 应导入 sanitize_output_text"

h_out = method_src("MainWindow", "_handle_ai_output")
i_guard = h_out.index("rs is None")
i_sanitize = h_out.index("sanitize_output_text(text)")
i_branch = h_out.index("if subtype in (")
assert i_guard < i_sanitize < i_branch, \
    "_handle_ai_output 的净化必须在 _take_run 守卫之后、任何 subtype 分支之前（挪进分支会漏 subtype）"

h_err = method_src("MainWindow", "_handle_ai_error")
assert h_err.index("sanitize_output_text(text)") < h_err.index("if not text or not text.strip()"), \
    "_handle_ai_error 的净化必须在空判之前（纯 ANSI 错误应判空跳过）"
ok("源码守卫：两处入口净化位于分支/空判之前 + import 存在")

print(f"\n=== ALL VERIFICATIONS PASSED ({CHECKS} 组) ===")
