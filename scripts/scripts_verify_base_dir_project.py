"""验证「设置基目录 → 独立项目空间」（不加载到项目列表）。

混合验证：
1. 纯逻辑（离线，不碰 Qt/WebEngine/真实 claude CLI）：
   - ensure_project(空目录) 幂等补齐 .worknode/ 契约（schedule.md/session_id.txt/
     output/settings.yaml/.base_dir_project 哨兵/CLAUDE.md），返回 Project，root_step 非空；
     二次调用不覆盖已有 session_id/schedule/settings.yaml（幂等）。
   - ensure_project 对「已有完整 .worknode」的目录直接复用（保留既有 session_id）。
   - list_projects() 过滤掉带 .base_dir_project 哨兵的目录（基目录项目不进项目列表）。
2. 源码断言：file_tree_widget._set_base_dir 发出 base_dir_as_project_selected 且不调
   set_root_path；editor_panel 转发该信号；main_window 连接该信号 + 定义 open_project_dir/
   _on_editor_base_dir_as_project 且 open_project_dir 调 ensure_project/StartWorkPanel
   (project_dir=path)/_create_workspace/_bind_workspace_project/addTab；start_work __init__
   接受 project_dir 并传给 _load_initial_project。
3. _init_claude_session 线程回归：_run 闭包 to_posix_path 重绑定 skill_path/
   lesson_path 前 isdir 先读（nonlocal 修复；修复前 UnboundLocalError 杀线程，
   CLAUDE.md 永不生成）。桩掉 CLI 子进程后验证 CLAUDE.md 生成 + posix 路径。

注意：StartWorkPanel/MainWindow 内含或嵌套 MarkdownPreview(QWebEngineView)，在 Bash 沙箱
必崩 exit 127，一律只做源码断言，不实例化。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# 控制台可能是 GBK，无法编码 ✅ 等 Emoji；统一按 UTF-8 输出，避免结尾成功行报错。
if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 先写好 CLAUDE.md 以跳过 ensure_project 内部的 _init_claude_session（真实 claude CLI 子进程），
# 保证测试确定性、不触发网络/不卡住。因此这里直接构造一个带 CLAUDE.md 的项目目录再测幂等补齐。
CLAUDE_MD_PATH = os.path.join(ROOT, "core", "styles", "_no_such_claude.md")  # unused, 防误用


def _read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read()


# ── 1. ensure_project 幂等补齐 + 复用 ──
import core.project.project_manager as pm
from core.ai_module.ai_config import project_config_path

tmp = tempfile.mkdtemp(prefix="wb_bdp_")
# 预置一个已有 session_id + CLAUDE.md（模拟「已初始化」目录，触发不了 claude CLI）
os.makedirs(os.path.join(tmp, ".worknode", "output"), exist_ok=True)
existing_sid = "session-abc-123"
with open(os.path.join(tmp, ".worknode", "session_id.txt"), "w", encoding="utf-8") as f:
    f.write(existing_sid)
with open(os.path.join(tmp, "CLAUDE.md"), "w", encoding="utf-8") as f:
    f.write("# CLAUDE.md\n## 项目概述\n项目路径: %s\n" % tmp)
# 预置一个用户定制的 schedule.md，测试不被覆盖
custom_schedule = "# 我的自定义计划\n\n## 步骤 1\n@STATUS 未开始\n\n> content\n"
with open(os.path.join(tmp, ".worknode", "schedule.md"), "w", encoding="utf-8") as f:
    f.write(custom_schedule)
# 预置一个用户定制的 settings.yaml
with open(project_config_path(tmp), "w", encoding="utf-8") as f:
    f.write("model: sonnet\nenv_vars:\n  - key: FOO\n    value: bar\n")

proj = pm.ensure_project(tmp)
assert proj is not None, "ensure_project 应返回 Project"
assert proj.name == os.path.basename(tmp), proj.name
assert proj.local_path == tmp
assert proj.root_step is not None, "root_step 不应为 None（schedule.md 已存在）"
# session_id 复用不重建
assert proj.session_id == existing_sid, f"session_id 应复用，实际 {proj.session_id}"
# schedule.md / settings.yaml / CLAUDE.md 不被覆盖
assert open(os.path.join(tmp, ".worknode", "schedule.md"), encoding="utf-8").read() == custom_schedule
assert open(project_config_path(tmp), encoding="utf-8").read().startswith("model: sonnet")
assert os.path.exists(os.path.join(tmp, ".worknode", ".base_dir_project")), "应写入哨兵"
# 工作产出目录四件套：已有 .worknode 的目录也应被幂等补齐（不重建、不报错）
for d in (os.path.join("docs", "requirements"), os.path.join("docs", "design"),
          os.path.join("docs", "artifacts"), "diagrams"):
    assert os.path.isdir(os.path.join(tmp, ".worknode", d)), f"应补齐 .worknode/{d}"
print("[OK] ensure_project 对已有目录复用 schedule/session/settings + 写入哨兵 + 补齐产出目录")

# ── 2. ensure_project 对空目录幂等补齐（无 CLAUDE.md，但同样跳过 CLI：目录本身无 .worknode）──
raw = tempfile.mkdtemp(prefix="wb_bdp_raw_")
# 空目录 + CLAUDE.md 预写，跳过 CLI 初始化
with open(os.path.join(raw, "CLAUDE.md"), "w", encoding="utf-8") as f:
    f.write("# placeholder\n")
proj2 = pm.ensure_project(raw)
assert proj2 is not None
assert os.path.exists(os.path.join(raw, ".worknode", "schedule.md")), "应补 schedule.md"
assert os.path.exists(project_config_path(raw)), "应补 settings.yaml"
assert os.path.exists(os.path.join(raw, ".worknode", "session_id.txt")), "应补 session_id"
assert os.path.exists(os.path.join(raw, ".worknode", ".base_dir_project")), "应补哨兵"
assert open(os.path.join(raw, ".worknode", "schedule.md"), encoding="utf-8").read() == pm.default_schedule()
# 工作产出目录四件套（docs×3 + diagrams）随 ensure 幂等创建
for d in (os.path.join("docs", "requirements"), os.path.join("docs", "design"),
          os.path.join("docs", "artifacts"), "diagrams"):
    assert os.path.isdir(os.path.join(raw, ".worknode", d)), f"应补齐 .worknode/{d}"
# 幂等：再跑一次 ensure 不炸、目录仍在
pm.ensure_project(raw)
assert os.path.isdir(os.path.join(raw, ".worknode", "diagrams"))
print("[OK] ensure_project 对空目录补齐 .worknode 契约（含产出目录四件套，幂等）")

# ── 3. list_projects 过滤哨兵 ──
ws = tempfile.mkdtemp(prefix="wb_bdp_ws_")
# 正常项目（无哨兵）应列出
normal = os.path.join(ws, "normal")
os.makedirs(os.path.join(normal, ".worknode"), exist_ok=True)
# 基目录项目（带哨兵）应被过滤
bdp = os.path.join(ws, "base_dir_proj")
os.makedirs(os.path.join(bdp, ".worknode"), exist_ok=True)
with open(os.path.join(bdp, ".worknode", ".base_dir_project"), "w", encoding="utf-8") as f:
    f.write("")
listed = pm.list_projects(ws)
assert "normal" in listed, listed
assert "base_dir_proj" not in listed, f"基目录项目应被过滤，实际 {listed}"
print("[OK] list_projects 过滤 .base_dir_project 哨兵目录")

# ── 4. 源码断言：file_tree_widget._set_base_dir 发出新信号、不 set_root_path ──
ftw_src = _read("ui/editor/file_tree_widget.py")
assert "base_dir_as_project_selected = pyqtSignal(str)" in ftw_src
assert "self.base_dir_as_project_selected.emit(dir_path)" in ftw_src
assert "self.set_root_path(dir_path)" not in ftw_src.split("def _set_base_dir")[-1].split("def ")[0], \
    "_set_base_dir 不应再 set_root_path"
assert "def _set_base_dir" in ftw_src
print("[OK] file_tree_widget._set_base_dir 发 base_dir_as_project_selected 且不重挂根")

# ── 5. 源码断言：editor_panel 转发新信号 ──
ep_src = _read("ui/editor/editor_panel.py")
assert "base_dir_as_project_selected = pyqtSignal(str)" in ep_src
assert ".base_dir_as_project_selected.connect(self.base_dir_as_project_selected.emit)" in ep_src
print("[OK] editor_panel 转发 base_dir_as_project_selected")

# ── 6. 源码断言：main_window 连接 + open_project_dir + 处理器 ──
mw_src = _read("ui/main_window.py")
assert "editor.base_dir_as_project_selected.connect(partial(self._on_editor_base_dir_as_project, ctx))" in mw_src
assert "def open_project_dir" in mw_src
assert "def _on_editor_base_dir_as_project" in mw_src
# open_project_dir 的关键调用（Tab 页 = ProjectWorkTab 容器，同 open_project）
open_dir_body = mw_src.split("def open_project_dir")[-1].split("def _project_dir")[0]
for token in ["ensure_project(path)", "StartWorkPanel(path, main_window=self, project_dir=path)",
              "_create_workspace(key, panel=panel)", "panel.set_workspace(ctx)",
              "_bind_workspace_project(ctx, path)", "tab_view._workspace = ctx",
              "directory_label(path,", "self.project_tabs.addTab(tab_view, label",
              "self.project_tabs.setTabToolTip(index, path)"]:
    assert token in open_dir_body, f"open_project_dir 应包含: {token}"
# 去重：已存在则切回（tab_view 优先——panel 已挂进 Tab 容器不是直接页）
assert "self.project_tabs.setCurrentWidget(existing.tab_view or existing.panel)" in open_dir_body
# 不同步当前 workspace 终端（注释说明）
assert "不要在这里同步当前" in mw_src
print("[OK] main_window 连接新信号 + open_project_dir/_on_editor_base_dir_as_project")

# ── 7. 源码断言：start_work 接受 project_dir 显式目录 ──
sw_src = _read("ui/start_work.py")
assert "project_dir: str | None = None" in sw_src or "project_dir=None" in sw_src
assert "self._load_initial_project(project_name, project_dir," in sw_src
assert "def _load_initial_project(self, name: str, project_dir: str | None = None," in sw_src
assert "if not project_dir:" in sw_src.split("def _load_initial_project")[-1].split("def _")[0]
print("[OK] start_work 支持 project_dir 显式目录")

# ── 8. _init_claude_session 线程跑通（nonlocal 修复回归）──
# 真机报过：_run 闭包里 to_posix_path 重绑定 skill_path/lesson_path，而
# 前置的 isdir 读取先于重绑定 → UnboundLocalError（初始化线程整条死掉，
# CLAUDE.md 永不生成、CLI 会话也不起跑）。桩掉 CLI 子进程，验证线程能
# 走完 CLAUDE.md 生成段（含 skill/lesson 段与 posix 展示路径）。
import subprocess as _subprocess_mod  # noqa: E402
import time  # noqa: E402

from utils.helpers import to_posix_path  # noqa: E402


class _FakeProc:
    """Popen 桩：无输出、立即成功退出（不真跑 claude CLI）。"""
    returncode = 0
    stdout = None
    stderr = None

    def wait(self):
        return 0


init_tmp = tempfile.mkdtemp(prefix="wb_bdp_init_")
skills_dir = os.path.join(init_tmp, "skills")
lessons_dir = os.path.join(init_tmp, "lessons")
os.makedirs(skills_dir, exist_ok=True)
os.makedirs(lessons_dir, exist_ok=True)
with open(os.path.join(skills_dir, "auto-testing.md"), "w", encoding="utf-8") as f:
    f.write("x")

_orig_cmd = pm._get_claude_cmd
_orig_popen = _subprocess_mod.Popen
pm._get_claude_cmd = lambda: ["echo"]
_subprocess_mod.Popen = _FakeProc
try:
    logs: list[str] = []
    pm._init_claude_session(
        init_tmp, "sess-init-1",
        skill_path=skills_dir, knowledge_path="", lesson_path=lessons_dir,
        on_log=logs.append,
    )
    # 线程无句柄可 join：轮询 CLAUDE.md（修复前线程死在首个 isdir，永不生成）
    claude_md = os.path.join(init_tmp, "CLAUDE.md")
    for _ in range(100):
        if os.path.exists(claude_md):
            break
        time.sleep(0.05)
    assert os.path.exists(claude_md), "初始化线程应生成 CLAUDE.md（UnboundLocalError 复发则不会）"
    body = open(claude_md, encoding="utf-8").read()
    assert "## SKILL 路径" in body and "## 经验库" not in body, body[:400]
    assert lessons_dir not in body and '@LESSON' not in body, '本地经验入口不写入 AI 项目说明'
    assert to_posix_path(skills_dir) in body, "SKILL 行应使用 posix 展示路径"
    assert "auto-testing.md" in body, "SKILL 文件清单应列出目录内容"
    print("[OK] _init_claude_session 线程跑通（skill/lesson 前置 isdir 读取不再 UnboundLocalError）")
finally:
    pm._get_claude_cmd = _orig_cmd
    _subprocess_mod.Popen = _orig_popen

print("\n✅ scripts_verify_base_dir_project 全部通过")
