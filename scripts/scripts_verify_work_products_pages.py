"""验证：工作产出三页改造（ui/work_products/ 包拆分 + archify 集成骨架）。

覆盖（offscreen + Fake 桩，绝不实例化真 WebEngine / AsyncWorker / AI）：
1. 包拆分契约：旧 ui/work_products.py 已删、包 __init__ re-export、
   main_window import 路径不变
2. hub：三卡片路由 / 子页懒构造 / 项目选择广播 / 返回卡片页
3. 空态：未设工作目录 / 工作目录无项目 / 未选项目 / 无文档
4. DocPage：目录自愈 / 清单 mtime 降序排序 / _first_heading 围栏感知 /
   _sanitize_filename / ai_runner=None 时生成·停止按钮隐藏 /
   ai_runner 就位时 archify 后台预热只跑一次
5. DocPage 就地编辑提交：nth>1 同文重复写回 / 源码漂移不盲写 /
   未打开文档 / 写盘 IO 失败 / prose-gap / document 整文替换 / 非法 idx
6. PR 表模型：展示分支 / 状态钉色 / 字体 / tooltip / 表头 / get_pr 边界
7. PrLoader 信号：缺 schedule / 非 GitCode / 无 token 不建 AsyncWorker / 围栏内 URL 跳过
8. ai_runner kwargs 契约：workspace_key='_products'、allowed_tools 含
   Bash(node:*)、cwd=项目目录、单飞互斥、收尾令牌守卫、停止走
   run_client_key('_products', rid) 前缀键
9. prompts 两态：archify 就绪（IR→CLI→```archify 围栏）/ 未就绪降级纯 Mermaid
   + 三页差异段（用户故事 / 接口契约 / changes.md+```output）
10. ✨ 生成链：弹既有「AI 协助」悬浮窗（AIAssistant.request_execution）
    → user_note 注入 + AI 参数合并（弹窗显式 > 预设 > 项目配置）→ run；
    取消/关窗零副作用（callback 不被调、零 run、零 AI 输出 tab）
"""
import builtins
import os
import shutil
import sys
import tempfile
from contextlib import ExitStack
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# WebEngine import 顺序契约：QtWebEngineWidgets 须先于 QApplication import。
# 本脚本全部走 FakePreview 桩（不实例化真 WebEngine），import 只为满足顺序。
import ui.widgets.markdown_preview  # noqa: F401

from PyQt6.QtCore import Qt, pyqtSignal  # noqa: E402
from PyQt6.QtWidgets import QApplication, QPushButton, QTabWidget, QWidget  # noqa: E402

# 必须带 argv[0]（勿回退成 QApplication([])）：页面一旦加载，空 argv 时 Chromium 取不到
# 可执行路径，首次 setHtml 同步原生中止 exit 127、没有 traceback——第 10b 节构造
# DocPageWidget 后整个脚本无声退出就是这个（2026-12-02），换回 sys.argv 即过。
app = QApplication.instance() or QApplication(sys.argv)

import ui.work_products.panel as wp_panel_mod  # noqa: E402
import ui.work_products.doc_page as dp_mod  # noqa: E402
import ui.work_products.artifacts_page as ap_mod  # noqa: E402
import ui.work_products.pr_loader as prl_mod  # noqa: E402
import ui.work_products.ai_runner as ai_runner_mod  # noqa: E402
from ui.work_products import WorkProductsPanel  # noqa: E402
from ui.work_products.panel import PAGE_DEFS, DOCUMENT_KINDS  # noqa: E402
from ui.work_products.doc_page import DocPageWidget, _first_heading, _sanitize_filename  # noqa: E402
from ui.work_products.artifacts_page import ArtifactsPage  # noqa: E402
from ui.work_products.pr_table import PRTableModel  # noqa: E402
from ui.work_products.pr_loader import PrLoader  # noqa: E402
from ui.work_products.ai_runner import (  # noqa: E402
    ProductsAIRunner, WORKSPACE_KEY, products_allowed_tools,
)
from ui.work_products.prompts import (  # noqa: E402
    build_doc_prompt, DESIGN_FILENAME, KIND_TITLES, requirements_summary,
)
from core.ai_module import ai_config  # noqa: E402
from copy import deepcopy  # noqa: E402
from ui.components.doc_entry_card import DocEntryCard  # noqa: E402
from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS  # noqa: E402
from core.ai_module.client import run_client_key  # noqa: E402
from core.project.project_manager import list_projects  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ════════════════════════════════════════════════════════════════════
# 桩：FakePreview / FakePRReviewPanel / load_settings / run_cpu
# ════════════════════════════════════════════════════════════════════

class FakePreview(QWidget):
    """MarkdownPreview 桩：记录调用，sources 字典喂 editable_source。"""
    edit_block_committed = pyqtSignal(str, str, str)
    archify_open_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.inline_enabled = False
        self.project_paths = []
        self.md_calls = []          # [(text, restore_scroll)]
        self.sources = {}           # {idx: {kind, raw, nth, ...}}
        self.failed_idx = []
        self._edit_commit_handler = None

    def enable_inline_edit(self):
        self.inline_enabled = True

    def set_project_path(self, path):
        self.project_paths.append(path)

    def set_markdown(self, text, restore_scroll=None):
        self.md_calls.append((text, restore_scroll))

    def editable_source(self, idx):
        return self.sources.get(str(idx))

    def decode_scroll_restore(self, scroll):
        return ("decoded", scroll)

    def inline_edit_commit_failed(self, idx):
        self.failed_idx.append(str(idx))


class FakePRReviewPanel(QWidget):
    """PRReviewPanel 桩：记录 set_project / clear。"""
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.projects = []
        self.cleared = 0
        self.project_path = ""

    def set_project_path(self, path):
        self.project_path = path

    def set_project(self, name, pr_dicts):
        self.projects.append((name, pr_dicts))

    def clear(self):
        self.cleared += 1


class _FakeSettings:
    def __init__(self):
        self.workspace_dir = ""
        self.gitcode_token = ""


FAKE_SETTINGS = _FakeSettings()
FAKE_ARCHIFY = {
    "installed": True, "skill_md": "C:/fake/.claude/skills/archify/SKILL.md",
    "cli": "C:/fake/.claude/skills/archify/bin/archify.mjs",
    "node_path": "C:/fake/node.exe", "node_major": 22,
    "ok": True, "message": "archify 可用（桩）",
}

RUN_CPU_CALLS = []


def _fake_run_cpu(fn, on_ok=None, on_err=None):
    """同步 run_cpu 桩：记录 + 同步执行（零线程，确定性）。"""
    RUN_CPU_CALLS.append(getattr(fn, "__name__", str(fn)))
    try:
        result = fn()
        if on_ok:
            on_ok(result)
    except Exception as e:  # pragma: no cover - 桩防御
        if on_err:
            on_err(e)
    return object()


STACK = ExitStack()
STACK.enter_context(mock.patch.object(dp_mod, "MarkdownPreview", FakePreview))
STACK.enter_context(mock.patch.object(dp_mod, "run_cpu", _fake_run_cpu))
STACK.enter_context(mock.patch('ui.work_products.document_loader.run_cpu',
    lambda fn, ready, failed: ready(fn()) or object()))
STACK.enter_context(mock.patch('ui.components.ai_model_catalog.run_cpu',
    lambda fn, ready, failed: ready([]) or object()))
STACK.enter_context(mock.patch.object(dp_mod, "archify_status",
                                       lambda force=False: FAKE_ARCHIFY))
STACK.enter_context(mock.patch.object(dp_mod, "cached_status", lambda: None))
STACK.enter_context(mock.patch.object(ap_mod, "MarkdownPreview", FakePreview))
STACK.enter_context(mock.patch.object(ap_mod, "PRReviewPanel", FakePRReviewPanel))
STACK.enter_context(mock.patch.object(wp_panel_mod, "load_settings",
                                       lambda: FAKE_SETTINGS))
STACK.enter_context(mock.patch("core.project.project_registry.registered_project_dirs", return_value=[]))
STACK.enter_context(mock.patch.object(prl_mod, "load_settings",
                                       lambda: FAKE_SETTINGS))
FAKE_SETTINGS.gitcode_token = ""


def _read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


TMP_DIRS = []


def _mkdtemp(prefix):
    d = tempfile.mkdtemp(prefix=prefix)
    TMP_DIRS.append(d)
    return d


# ════════════════════════════════════════════════════════════════════
# 1. 包拆分契约
# ════════════════════════════════════════════════════════════════════
assert not os.path.isfile(os.path.join(ROOT, "ui", "work_products.py")), \
    "旧 ui/work_products.py 应已删除（内容迁入包内）"
assert os.path.isfile(os.path.join(ROOT, "ui", "work_products", "__init__.py"))
assert WorkProductsPanel is wp_panel_mod.WorkProductsPanel, "__init__ 应 re-export 同一类"
with open(os.path.join(ROOT, "ui", "main_window.py"), "r", encoding="utf-8") as f:
    _mw_src = f.read()
assert "from ui.work_products import WorkProductsPanel" in _mw_src, \
    "main_window 应保持从包根 import（零改动契约）"
print("[OK] 1 包拆分契约：旧文件已删 / __init__ re-export / main_window import 不变")


# ════════════════════════════════════════════════════════════════════
# 2. hub：卡片路由 / 懒构造（先建页后选项目）
# ════════════════════════════════════════════════════════════════════
WS = _mkdtemp("wb_wp_ws_")
for name in ("alpha", "beta"):
    os.makedirs(os.path.join(WS, name, ".worknode"), exist_ok=True)
PROJECTS = list_projects(WS)
assert PROJECTS == ["alpha", "beta"], PROJECTS
FAKE_SETTINGS.workspace_dir = WS

panel = WorkProductsPanel()
assert panel.stack.count() == 1 + len(PAGE_DEFS), "卡片页 + 三页 slot"
assert panel.stack.currentIndex() == 0
assert set(panel._page_indices) == {item[0] for item in PAGE_DEFS}
assert all(i > 0 for i in panel._page_indices.values())
assert panel._pages == {}, "子页应懒构造（构造期为空）"

cards = panel.findChildren(DocEntryCard)
assert len(cards) == len(PAGE_DEFS), f"每个功能均有入口卡片, got {len(cards)}"

# 卡片点击 → 进入对应页（懒构造）
cards[0].clicked.emit()
assert "requirements" in panel._pages
req_page = panel._pages["requirements"]
assert isinstance(req_page, DocPageWidget)
assert panel.stack.currentIndex() == panel._page_indices["requirements"]
# 未选项目时懒构造页不补喂（guard：_current_project_dir 为空）
assert req_page._project_dir == ""
assert req_page.preview.md_calls == [("*请先在上方选择项目*", None)], \
    "构造期空态提示应为『请先在上方选择项目』"

# 懒构造幂等：同页同实例
assert panel._ensure_page("requirements") is req_page

# 返回卡片页
panel._show_cards()
assert panel.stack.currentIndex() == 0

# artifacts 页走 ArtifactsPage 分支
panel._enter_page("artifacts")
art_page = panel._pages["artifacts"]
assert isinstance(art_page, ArtifactsPage)
assert panel.stack.count() == 1 + len(PAGE_DEFS), "进页不增删 stack 页"
print("[OK] 2 hub 卡片路由 / 懒构造 / 返回卡片页 / artifacts 分支")


# ════════════════════════════════════════════════════════════════════
# 3. 项目广播：on_show 自动选首项 → 广播已构造页 → 切项目再广播 → 新页补喂
# ════════════════════════════════════════════════════════════════════
panel.on_show()
assert [panel.project_combo.itemText(i) for i in range(panel.project_combo.count())] == PROJECTS
# 带 placeholder 的 combo 不会自动选首项；首次进入也必须建立可用项目上下文。
assert panel.project_combo.currentIndex() == 0
assert panel._current_project == "alpha", "选中首项应触发广播"
assert panel._current_project_dir == os.path.join(WS, "alpha")
# 已构造页被广播补喂 + 目录自愈
assert req_page._project_dir == os.path.join(WS, "alpha")
assert os.path.isdir(os.path.join(WS, "alpha", "output", "requirements"))
assert req_page.preview.project_paths[-1] == os.path.join(WS, "alpha")
assert art_page.doc_page._project_dir == os.path.join(WS, "alpha")
# alpha 无 schedule.md → PR 空态 → 检视面板 clear
assert art_page.pr_review_panel.cleared >= 1

# 切到 beta：已构造页全部重喂
panel.project_combo.setCurrentText("beta")
assert req_page._project_dir == os.path.join(WS, "beta")
assert req_page.preview.project_paths[-1] == os.path.join(WS, "beta")
assert art_page.doc_page._project_dir == os.path.join(WS, "beta")
# 面板状态行收到子页 status_changed：combo 选 beta 后 doc_page「N 篇文档」先落、
# ArtifactsPage 内 PrLoader 的同步状态（beta 无 schedule.md）最后覆盖——两个都是
# 「子页 status_changed → hub 状态行」链路的证据，断言最终写者
assert "未找到 PR" in panel.status_label.text() and "beta" in panel.status_label.text(), \
    panel.status_label.text()
panel.on_show()
assert panel.project_combo.currentText() == "beta", "刷新应保留已选项目"
assert req_page._project_dir == os.path.join(WS, "beta")

# 之后才进 design：懒构造 + 当前上下文（beta）直接补喂
panel._enter_page("design")
des_page = panel._pages["design"]
assert isinstance(des_page, DocPageWidget)
assert des_page._project_dir == os.path.join(WS, "beta")

# 切回 alpha：两页都已构造 → 都要更新
panel.project_combo.setCurrentText("alpha")
assert req_page._project_dir == os.path.join(WS, "alpha")
assert des_page._project_dir == os.path.join(WS, "alpha")
print("[OK] 3 项目广播：on_show 首选 / 广播已构造页 / 懒构造页补喂 / 切换再广播")


# ════════════════════════════════════════════════════════════════════
# 4. 空态：未设工作目录 / 无项目
# ════════════════════════════════════════════════════════════════════
FAKE_SETTINGS.workspace_dir = ""
panel2 = WorkProductsPanel()
panel2.on_show()
assert panel2.status_label.text() == "请先设置工作目录"
assert panel2.project_combo.count() == 0

EMPTY_WS = _mkdtemp("wb_wp_empty_")
FAKE_SETTINGS.workspace_dir = EMPTY_WS
panel2.on_show()
assert panel2.status_label.text() == "工作目录下没有项目"
print("[OK] 4 空态：未设工作目录 / 工作目录无项目")


# ════════════════════════════════════════════════════════════════════
# 5. DocPage：按钮隐藏 / 目录自愈 / 排序 / _first_heading / _sanitize_filename /
#    archify 预热一次 / 打开失败路径
# ════════════════════════════════════════════════════════════════════
FAKE_SETTINGS.workspace_dir = WS  # 恢复（后续 standalone DocPage 不再读 settings）

page = DocPageWidget("requirements", ai_runner=None)
assert page.btn_generate.isHidden() and page.btn_stop.isHidden(), \
    "ai_runner=None 时生成/停止按钮应隐藏"
assert page.preview.inline_enabled is True, "文档预览构造即 enable_inline_edit"
assert page.preview._edit_commit_handler == page._on_edit_committed

# ai_runner 就位：按钮可见 + archify 后台预热只跑一次（§3 已预热过其它页，用增量断言）
warm_runner = ProductsAIRunner(None)
page_w = DocPageWidget("requirements", ai_runner=warm_runner)
assert not page_w.btn_generate.isHidden() and not page_w.btn_stop.isHidden()
assert not page_w.btn_generate.isEnabled(), "未选项目时应禁用生成并提示原因"
assert "选择项目" in page_w.btn_generate.toolTip()
PD = _mkdtemp("wb_wp_pd_")
# run_cpu 桩记 fn.__name__，而 dp_mod.archify_status 已被 patch 成 lambda →
# 记录恒为 '<lambda>'；该接缝上 run_cpu 的唯一消费方就是 _warm_archify 预热，
# _archify_warmed 又防重复 → 按总量增量断言
_warm_before = len(RUN_CPU_CALLS)
page_w.set_project(PD, "p")
assert page_w.btn_generate.isEnabled()
page_w.set_project(PD, "p")  # 二次 set_project 不再预热
assert len(RUN_CPU_CALLS) == _warm_before + 1, RUN_CPU_CALLS
assert page_w._archify_warmed is True

# 目录自愈：不存在的项目目录也能建出 output/<kind>（产出目录下）
SELF_HEAL = _mkdtemp("wb_wp_heal_")
page.set_project(SELF_HEAL, "p")
assert os.path.isdir(os.path.join(SELF_HEAL, "output", "requirements"))

# 清单排序：mtime 降序 + 首标题 + UserRole + 计数 + status
SORTD = _mkdtemp("wb_wp_sort_")
docs_dir = os.path.join(SORTD, "output", "requirements")
os.makedirs(docs_dir, exist_ok=True)
from core.project.product_document_sources import save_directory_selection
save_directory_selection(SORTD, [docs_dir, os.path.join(SORTD, 'output', 'design')])
now = os.path.getmtime(docs_dir)
_write(os.path.join(docs_dir, "a.md"), "# 甲文档\n内容A\n")
_write(os.path.join(docs_dir, "b.md"), "# 乙文档\n内容B\n")
_write(os.path.join(docs_dir, "c.md"), "# 丙文档\n内容C\n")
os.utime(os.path.join(docs_dir, "a.md"), (now - 3000, now - 3000))
os.utime(os.path.join(docs_dir, "b.md"), (now - 2000, now - 2000))
os.utime(os.path.join(docs_dir, "c.md"), (now - 1000, now - 1000))
statuses = []
page.status_changed.connect(statuses.append)
page.set_project(SORTD, "p")
assert page.file_list.count() == 3
assert page.file_list.item(0).data(Qt.ItemDataRole.UserRole) == os.path.join(docs_dir, "c.md")
assert page.file_list.item(1).data(Qt.ItemDataRole.UserRole) == os.path.join(docs_dir, "b.md")
assert page.file_list.item(2).data(Qt.ItemDataRole.UserRole) == os.path.join(docs_dir, "a.md")
assert page.count_label.text() == "3 篇文档"
assert page.file_list.item(0).text() == "【生成文档】 c.md"
assert "output/requirements/c.md" in page.file_list.item(0).data(Qt.ItemDataRole.UserRole + 2)
assert "丙文档" in page.file_list.item(0).data(Qt.ItemDataRole.UserRole + 2)
assert any("3 篇文档" in s for s in statuses), statuses

# 行选择 → 打开文件 → set_markdown(text, None)
page.file_list.setCurrentRow(0)
assert page._current_file == os.path.join(docs_dir, "c.md")
assert page.preview.md_calls[-1] == ("# 丙文档\n内容C\n", None)

# 打开缺失文件 → log + 回空态
logs = []
page.log_signal.connect(logs.append)
page._open_file(os.path.join(docs_dir, "gone.md"))
assert page._current_file == ""
assert any("打开文档失败" in x for x in logs)
assert page.preview.md_calls[-1][0] == "*请在左侧选择要打开的文档*"

# _first_heading：围栏内的 # 不算
FH = _mkdtemp("wb_wp_fh_")
p1 = os.path.join(FH, "fenced.md")
_write(p1, "```\n# 围栏内标题\n```\n# 真标题\n")
assert _first_heading(p1) == "真标题"
p2 = os.path.join(FH, "none.md")
_write(p2, "正文没有标题\n")
assert _first_heading(p2) == ""
assert _first_heading(os.path.join(FH, "missing.md")) == ""

# _sanitize_filename
assert _sanitize_filename("") == "未命名"
assert _sanitize_filename("///") == "未命名"
name = _sanitize_filename("需求 概要/设计:v2")
assert "/" not in name and ":" not in name and " " not in name
assert "需求" in name and name.endswith("v2"), name
assert _sanitize_filename("keep-ok_1.汉") == "keep-ok_1-汉", \
    "‘.’不在保留集（\\w/CJK/连字符），应压成 ‘-’"
print("[OK] 5 DocPage：按钮态 / 目录自愈 / mtime 排序 / 标题与文件名助手 / archify 预热一次")

# 单份设计文档是设计页默认正文，不必先点击左侧文件才能看到图表。
design_dir = os.path.join(SORTD, "output", "design")
_write(os.path.join(design_dir, DESIGN_FILENAME), "# 项目开发设计文档\n\n## 总体架构\n")
design_primary = DocPageWidget("design")
design_primary.set_project(SORTD, "p")
assert design_primary._current_file == os.path.join(design_dir, DESIGN_FILENAME)
assert design_primary.preview.md_calls[-1][0].startswith("# 项目开发设计文档")


# ════════════════════════════════════════════════════════════════════
# 6. 就地编辑提交（文件直写，绝不盲写）
# ════════════════════════════════════════════════════════════════════
ED = _mkdtemp("wb_wp_edit_")
edoc = os.path.join(ED, "output", "requirements", "spec.md")
FENCE_A = '```python\nprint("a")\n```'
FENCE_B = '```python\nprint("b")\n```'
DOC_TEXT = f"# 规格\n\n{FENCE_A}\n\n中间正文\n\n{FENCE_A}\n"
_write(edoc, DOC_TEXT)
save_directory_selection(ED, [os.path.dirname(edoc)])
epage = DocPageWidget("requirements", ai_runner=None)
epage.set_project(ED, "p")
epage._open_file(edoc)
assert epage._current_file == edoc
pv = epage.preview
elogs = []
epage.log_signal.connect(elogs.append)

# 6a. nth=1 同文重复：只替换第二处
pv.sources = {"0": {"kind": "code", "raw": FENCE_A, "nth": 0},
              "1": {"kind": "code", "raw": FENCE_A, "nth": 1}}
ret = epage._on_edit_committed("1", FENCE_B, "sc1")
assert ret is True
on_disk = _read(edoc)
assert on_disk.count('print("a")') == 1, "第一处围栏不应被动"
assert on_disk.count('print("b")') == 1
assert on_disk.index('print("b")') > on_disk.index('print("a")'), "应替换第二处"
_second = DOC_TEXT.index(FENCE_A, DOC_TEXT.index(FENCE_A) + 1)
expected = DOC_TEXT[:_second] + FENCE_B + DOC_TEXT[_second + len(FENCE_A):]
assert on_disk == expected, "nth=1 写回应精确命中第二处"
# 成功后 refresh_files(keep) → setCurrentRow(0)（原 -1 → 0 触发重开）→ 带滚动位重渲
assert pv.md_calls[-1][0] == expected
assert pv.md_calls[-1][1] == ("decoded", "sc1")
assert epage._pending_scroll is None, "重开后待恢复滚动位应已消费"

# 6b. 源码漂移：raw 不在盘上 → 失败 + 文件不动 + failed_idx
before = _read(edoc)
pv.sources = {"0": {"kind": "code", "raw": "```python\nprint('旧')\n```", "nth": 0}}
ret = epage._on_edit_committed("0", "x", "")
assert ret is False
assert _read(edoc) == before, "漂移时绝不盲写"
assert pv.failed_idx == ["0"]
assert any("源码已变化" in x for x in elogs)

# 6c. 未打开文档
epage._current_file = ""
pv.sources = {"0": {"kind": "code", "raw": FENCE_A, "nth": 0}}
ret = epage._on_edit_committed("0", "x", "")
assert ret is False
assert any("没有打开的文档" in x for x in elogs)
epage._current_file = edoc

# 6d. 写盘 IO 失败：读得进写不出 → 失败 + 文件不动
_write(edoc, DOC_TEXT)
pv.sources = {"0": {"kind": "code", "raw": FENCE_A, "nth": 0}}
before = _read(edoc)
_real_open = builtins.open


def _flaky_open(file, mode="r", *args, **kwargs):
    if "w" in mode and os.path.abspath(str(file)) == os.path.abspath(edoc):
        raise OSError("disk full (桩)")
    return _real_open(file, mode, *args, **kwargs)


with mock.patch("builtins.open", new=_flaky_open):
    ret = epage._on_edit_committed("0", FENCE_B, "")
assert ret is False
assert _read(edoc) == before, "IO 失败时文件不动"
assert any("写入文档失败" in x for x in elogs)

# 6e. prose-gap：offset 处插入（document 一致才写）
cur = _read(edoc)
pv.sources = {"2": {"kind": "prose-gap", "raw": "", "offset": 3, "end": 3,
                    "document": cur}}
ret = epage._on_edit_committed("2", "新插入段落", "sc2")
assert ret is True
new_text = _read(edoc)
assert new_text.startswith(cur[:3]), "prose-gap 前缀应保留"
assert "新插入段落" in new_text

# 6f. document 整文替换
cur = _read(edoc)
pv.sources = {"3": {"kind": "document", "raw": cur}}
ret = epage._on_edit_committed("3", "# 全新文档\n", "")
assert ret is True
assert _read(edoc) == "# 全新文档\n"

# 6g. 非法 idx（非数字 / 未登记）
ret = epage._on_edit_committed("abc", "x", "")
assert ret is False and any("未找到编辑块登记" in x for x in elogs)
ret = epage._on_edit_committed("99", "x", "")
assert ret is False and pv.failed_idx[-1] == "99"
print("[OK] 6 就地编辑提交：nth>1 / 漂移不盲写 / 未打开 / IO 失败 / prose-gap / document / 非法 idx")


# ════════════════════════════════════════════════════════════════════
# 7. PR 表模型
# ════════════════════════════════════════════════════════════════════
from core.project.schedule_parser import PRInfo  # noqa: E402

model = PRTableModel()
assert model.rowCount() == 0 and model.columnCount() == 7

gh = PRInfo(raw_line="- PR: https://github.com/foo/bar/pull/12")
gc_basic = PRInfo(raw_line="- PR: https://gitcode.com/own/repo/pull/7",
                  url="https://gitcode.com/own/repo/pull/7", number=7,
                  owner="own", repo="repo", is_gitcode=True)
gc_full = PRInfo(raw_line="- PR: ...", url="https://gitcode.com/own/repo/pull/8",
                 number=8, owner="own", repo="repo", is_gitcode=True,
                 title="修复登录", author="城meto", state="merged",
                 created_at="2026-10-01T12:00:00", merged_at="2026-10-02T13:00:00")
model.set_prs([gh, gc_basic, gc_full])
assert model.rowCount() == 3

D = Qt.ItemDataRole.DisplayRole


def disp(row, col):
    return model.data(model.index(row, col), D)


# 非 GitCode：只有标题列给原文，其余 "-"
assert disp(0, 1) == gh.raw_line
assert disp(0, 0) == "-" and disp(0, 2) == "-" and disp(0, 3) == "-"
# GitCode 基础：编号/加载中/链接
assert disp(1, 0) == "#7"
assert disp(1, 1) == "加载中..."
assert disp(1, 3) == "-" and disp(1, 6) == gc_basic.url
# GitCode 详情 + 日期截断
assert disp(2, 1) == "修复登录" and disp(2, 2) == "城meto"
assert disp(2, 3) == "merged"
assert disp(2, 4) == "2026-10-01" and disp(2, 5) == "2026-10-02"

# 状态钉色（功能色不随主题）
FR = Qt.ItemDataRole.ForegroundRole
assert model.data(model.index(2, 3), FR).name() == "#8e44ad"
gc_full.state = "opened"
assert model.data(model.index(2, 3), FR).name() == "#27ae60"
gc_full.state = "draft"
assert model.data(model.index(2, 3), FR).name() == "#7f8c8d"
gc_full.state = ""
assert model.data(model.index(2, 3), FR) is None
from PyQt6.QtGui import QColor  # noqa: E402
assert PRTableModel._STATE_COLORS["opened"] == QColor("#27ae60")
assert PRTableModel._STATE_COLORS["merged"] == QColor("#8e44ad")
assert PRTableModel._STATE_COLORS["closed"] == QColor("#e74c3c")

# 错误态：col3 显示「错误」
gc_full.error = "未配置 GitCode Token"
assert disp(2, 3) == "错误"
gc_full.error = ""

# 字体 / tooltip / 表头
font = model.data(model.index(0, 6), Qt.ItemDataRole.FontRole)
assert font is not None and font.family() == "Consolas"
assert model.data(model.index(2, 1), Qt.ItemDataRole.ToolTipRole) == "修复登录"
assert model.data(model.index(2, 6), Qt.ItemDataRole.ToolTipRole) == gc_full.url
H = Qt.Orientation.Horizontal
assert [model.headerData(i, H, D) for i in range(7)] == [
    "PR 编号", "标题", "作者", "状态", "创建时间", "合入时间", "PR 链接"]

# get_pr 边界 + set_prs 重置
assert model.get_pr(0) is gh and model.get_pr(2) is gc_full
assert model.get_pr(3) is None and model.get_pr(-1) is None
model.set_prs([gh])
assert model.rowCount() == 1
print("[OK] 7 PR 表模型：展示分支 / 钉色 / 字体 / tooltip / 表头 / 边界")


# ════════════════════════════════════════════════════════════════════
# 8. PrLoader 信号（同步直连，无事件循环）
# ════════════════════════════════════════════════════════════════════
assert FAKE_SETTINGS.gitcode_token == ""


def _run_loader(schedule_text=None, project="x"):
    ld = PrLoader()
    got_prs, got_status, got_logs = [], [], []
    ld.prs_ready.connect(got_prs.append)
    ld.status_changed.connect(got_status.append)
    ld.log_signal.connect(got_logs.append)
    sd = _mkdtemp("wb_wp_sched_")
    path = os.path.join(sd, ".worknode", "schedule.md")
    if schedule_text is not None:
        _write(path, schedule_text)
    ld.start(project, path)
    return ld, got_prs, got_status, got_logs


# 8a. 缺 schedule → 未找到 PR
ld, prs, sts, _ = _run_loader(None)
assert prs == [[]] and any("未找到 PR" in s for s in sts)
assert getattr(ld, "_worker", None) is None

# 8b. 非 GitCode PR：title=raw_line，无 AsyncWorker
GH_SCHED = "# 项目\n\n- PR: https://github.com/foo/bar/pull/12\n"
ld, prs, sts, _ = _run_loader(GH_SCHED, project="ghp")
assert len(prs) == 1 and len(prs[0]) == 1
pr = prs[0][0]
assert pr.is_gitcode is False and pr.title == pr.raw_line
assert any("(GitCode: 0, 其他: 1)" in s for s in sts), sts
assert getattr(ld, "_worker", None) is None, "无 token 时不应建 AsyncWorker"

# 8c. GitCode PR + 无 token：error 标注，不建 AsyncWorker
GC_SCHED = "# 项目\n\n- PR: https://gitcode.com/own/repo/pull/123\n"
ld, prs, sts, _ = _run_loader(GC_SCHED, project="gcp")
assert len(prs[0]) == 1
pr = prs[0][0]
assert pr.is_gitcode is True and pr.number == 123
assert pr.owner == "own" and pr.repo == "repo"
assert "未配置 GitCode Token" in pr.error
assert getattr(ld, "_worker", None) is None

# 8d. 围栏内 URL 不提取（围栏感知）
FENCED = "# 项目\n\n```gitbash\n- PR: https://gitcode.com/own/repo/pull/9\n```\n"
ld, prs, sts, _ = _run_loader(FENCED)
assert prs == [[]] and any("未找到 PR" in s for s in sts)
print("[OK] 8 PrLoader：缺 schedule / 非 GitCode / 无 token 不建 worker / 围栏跳过")


# ════════════════════════════════════════════════════════════════════
# 9. ProductsAIRunner kwargs 契约
# ════════════════════════════════════════════════════════════════════
assert WORKSPACE_KEY == "_products"
assert "Bash(node:*)" in products_allowed_tools()
assert products_allowed_tools() == sorted(set(DEFAULT_ALLOWED_TOOLS) | {"Bash(node:*)"})
assert run_client_key("_products", "rid") == "_products::rid"


class FakeMW:
    def __init__(self, run_id="rid"):
        self.run_id = run_id
        self.calls = []
        self.raise_exc = None

    def run_ai(self, **kwargs):
        self.calls.append(kwargs)
        if self.raise_exc is not None:
            raise self.raise_exc
        return self.run_id


class NoAI:
    pass


out_widget = QWidget()
mw = FakeMW()
runner = ProductsAIRunner(mw)
beats = []
runner.state_changed.connect(beats.append)
ok = runner.run(prompt="P", cwd=ED, run_label="需求概要设计 生成",
                output_widget=out_widget)
assert ok is True and beats == [True]
assert len(mw.calls) == 1
kw = mw.calls[0]
assert kw["user_prompt"] == "P"
assert kw["workspace_key"] == "_products"
assert kw["cwd"] == str(ED)
assert kw["run_label"] == "需求概要设计 生成"
assert kw["output_widget"] is out_widget
assert kw["allowed_tools"] == products_allowed_tools()
assert "Bash(node:*)" in kw["allowed_tools"]
assert kw["enable_hypium"] is False and kw["enable_user_tool"] is False
assert kw["enable_code_analysis"] is False and kw["enable_ask_user"] is False
assert kw["enable_history"] is False and kw["enable_actions"] is False
assert kw["mcp_servers"] == []
# 默认不限轮数（用户拍板「不要 max-turn 限制」：文档生成 run 跑到 25 轮被
# "Reached maximum number of turns (25)" 打死过；None = 不写进 SDK options）
assert kw["max_turns"] is None
assert kw["on_result"] is None and callable(kw["on_finished"])
# AI 参数默认值与 run() 形参一致（不传即默认；工作产出页的合并逻辑在 doc_page）
assert kw["model"] is None and kw["effort"] is None
assert kw["thinking"] is False
assert kw["permission_mode"] == "acceptEdits"
assert kw["max_thinking_tokens"] is None

# 顺序追加：同项目同会话键（同 run_label）的第二次请求排队，不打断当前 run。
# （2026-11-19 语义升级：跨项目/跨任务默认并行，仅同会话键排队——勿改回全局单飞）
assert runner.run(prompt="P2", cwd=ED, run_label="需求概要设计 生成",
                  output_widget=out_widget) is True
assert len(mw.calls) == 1

# 收尾：token 守卫 + 状态回落 + 复跑可再起
spy = []
finished = kw["on_finished"]
finished(0, "")
assert runner.is_running
finished(0, "")  # 陈旧重复收尾：token 已清，不再触发
app.processEvents()
assert len(mw.calls) == 2 and mw.calls[1]['user_prompt'] == 'P2'
mw.calls[1]['on_finished'](0, '')
assert not runner.is_running and beats[-1] is False
assert runner.run(prompt="P3", cwd=ED, run_label="x",
                  output_widget=out_widget) is True
assert len(mw.calls) == 3
mw.calls[2]["on_finished"](0, "")  # 关闭在飞 P3 run（收尾卫生）

# run_id 为空 → 自动收尾「AI 未启动」
mw0 = FakeMW(run_id="")
r0 = ProductsAIRunner(mw0)
b0 = []
r0.state_changed.connect(b0.append)
assert r0.run(prompt="P", cwd=ED, run_label="x", output_widget=out_widget) is True
assert b0 == [True, False] and not r0.is_running

# run_ai 抛异常 → 启动失败收尾（带错误文本）
mwx = FakeMW()
mwx.raise_exc = ValueError("boom")
rx = ProductsAIRunner(mwx)
sx = []
rx.state_changed.connect(sx.append)
assert rx.run(prompt="P", cwd=ED, run_label="x", output_widget=out_widget,
              on_finished=lambda c, e="": sx.append((c, e))) is True
# 异常路径：state_changed(True) → state_changed(False) → on_finished(1, 错误文本)
assert sx == [True, False, (1, "AI 启动失败: boom")], sx

# 无 run_ai 宿主 → False（不触发状态）
rno = ProductsAIRunner(NoAI())
bno = []
rno.state_changed.connect(bno.append)
assert rno.run(prompt="P", cwd=ED, run_label="x", output_widget=out_widget) is False
assert bno == []

# 停止：后台 stop_claude(run_client_key('_products', rid))
mws = FakeMW(run_id="rid")
rs = ProductsAIRunner(mws)
rs.run(prompt="P", cwd=ED, run_label="x", output_widget=out_widget)
stopped = []
with mock.patch.object(ai_runner_mod, "run_cpu", _fake_run_cpu), \
        mock.patch("core.ai_module.client.stop_claude",
                   lambda key: stopped.append(key)):
    rs.stop()
assert stopped == ["_products::rid"], stopped
# 空闲停止：不碰 client
stopped2 = []
with mock.patch.object(ai_runner_mod, "run_cpu", _fake_run_cpu), \
        mock.patch("core.ai_module.client.stop_claude",
                   lambda key: stopped2.append(key)):
    rs2 = ProductsAIRunner(FakeMW())
    rs2.stop()
assert stopped2 == []
print("[OK] 9 ai_runner：kwargs 契约 / 单飞 / token 守卫 / 启动失败 / 停止前缀键")


# ════════════════════════════════════════════════════════════════════
# 10. prompts 两态 + 三页差异段
# ════════════════════════════════════════════════════════════════════
assert KIND_TITLES == {"requirements": "需求概要设计",
                       "design": "开发设计文档",
                       "artifacts": "开发产物文档"}
assert DocPageWidget.KIND_TITLES is KIND_TITLES, "页面标题与提示词单一事实源"

PROJ = _mkdtemp("wb_wp_prompt_")
SKILL_MD = FAKE_ARCHIFY["skill_md"]
ok_arch = dict(FAKE_ARCHIFY)

p_req = build_doc_prompt("requirements", PROJ, "proj名", archify=ok_arch)
docs_req = os.path.join(PROJ, "output", "requirements")
diagrams = os.path.join(PROJ, ".worknode", "diagrams")
# 就绪态：IR → node CLI → ```archify 围栏
assert "## 绘图规则（archify 就绪）" in p_req
assert "先 Read" in p_req and SKILL_MD in p_req
assert diagrams in p_req and "ir.json" in p_req
assert "doctor/validate/deliver" in p_req
assert "```archify" in p_req
assert "≤8 节点" in p_req
# 头部 / 范围 / 通用约束
assert "为项目「proj名」生成《需求概要设计》。" in p_req
assert "## 目标与可写范围" in p_req and docs_req in p_req
assert "不改动任何其他文件" in p_req
assert "## 通用约束" in p_req and "≤500 行" in p_req
assert "CLAUDE.md" in p_req and "schedule.md" in p_req  # 材料段
# 需求页差异段
assert "用户故事（Given-When-Then 格式）" in p_req
assert "业务流程图" in p_req
assert "```archify" in p_req

# 未就绪：None 与 ok=False 都降级纯 Mermaid
from core.documents.doc_style import LIMITS  # noqa: E402
p_none = build_doc_prompt("design", PROJ, "proj名", archify=None)
p_bad = build_doc_prompt("design", PROJ, "proj名",
                         archify={"installed": False, "ok": False, "message": "未装"})
for p in (p_none, p_bad):
    assert "## 绘图规则（archify 未就绪，全部图用 Mermaid 表达）" in p
    assert f"单图节点 ≤{LIMITS['diagram_nodes']}、连线 ≤{LIMITS['diagram_edges']}" in p, \
        "配图上限取自 doc_style.LIMITS（2026-12-08 按 diagram-design 收紧到 9 / 12）"
    assert "一张图只表达一个意思" in p
    assert "```archify" not in p
    assert "Mermaid" in p

# 写作与配图规范（2026-12-02 用户报：太宽泛、太啰嗦、图多而乱、这里一下那里一下）：
# 默认文本在 config/doc_style.yaml，三页生成提示词都带；「怎么写」排在最后（交付前自查）
for p in (p_req, p_none):
    assert "## 写作与配图规范" in p
    assert "### 先想清楚再动笔" in p and "### 行文" in p and "### 不重复" in p and "### 配图" in p
    assert "### 修改既有文档" not in p, "生成新文档不带修改类要求"
    assert p.index("## 写作与配图规范") > p.index("## 绘图规则"), "怎么写放在最后"
    # 2026-12-08 用户要求「需要用图时按 diagram-design 规范」：先做减法、拆总览 + 细节、强调色克制
    assert "按 diagram-design 规范" in p and "画完再过一遍" in p and "拆成「总览 + 细节」" in p
    assert "最多给 1–2 个关键节点上色" in p and "选对图型" in p
assert f"节点不超过 {LIMITS['diagram_nodes']} 个" in p_req and f"连线不超过 {LIMITS['diagram_edges']} 条" in p_req
assert "一张图只表达一个意思" in p_req and "组与组之间连「组」" in p_req
assert "同一信息只讲一次" in p_req and "结论先行" in p_req and "不在各主题之间来回跳" in p_req
# 各页的内容要求不再逼着多画图
assert "必须成图" not in p_none and "至少一条主流程" not in p_none
assert "业务主流程用一张业务流程图" in p_req and "不为凑数配图" in p_req
assert "一张架构总览图" in p_none

# 现有设计文档的体检：目标文档已存在时附上（增量完善先看见已有的重复和超限的图）
PROJ5 = _mkdtemp("wb_wp_doccheck_")
design_dir5 = os.path.join(PROJ5, "output", "design")
os.makedirs(design_dir5, exist_ok=True)
_write(os.path.join(design_dir5, DESIGN_FILENAME),
       "# 设计\n\n## 2. 结论\n\n综上所述，可行。综上所述，仍可行。\n\n## 2. 结论\n\n```mermaid\nflowchart TB\n"
       + "\n".join(f"    n{i}[\"节点{i}\"] --> n{i + 1}" for i in range(LIMITS['diagram_nodes'] + 2)) + "\n```\n")
p_des5 = build_doc_prompt("design", PROJ5, "p5", archify=None)
assert "## 现有文档体检（增量完善时一并处理" in p_des5
assert "「综上所述」出现 2 次" in p_des5 and "章节编号 2 出现 2 次" in p_des5
assert f"{LIMITS['diagram_nodes'] + 3} 个节点" in p_des5
assert "## 现有文档体检" not in p_none and "## 文档体检" not in p_none, "目标文档不存在时不附体检"
print("[OK] 10 prompts-b 写作与配图规范注入三页 + 配图上限收紧 + 现有设计文档体检")

# 设计页差异段 + 材料第 5 步指向注入段；空需求目录 → 警示段（含来源目录）
p_des = build_doc_prompt("design", PROJ, "proj名", archify=None)
assert os.path.join(PROJ, "output", "design", DESIGN_FILENAME) in p_des
assert "禁止拆成多篇" in p_des and "所有设计主题都作为该文档的章节" in p_des
assert "宁可拆成多篇" not in p_des and "≤500 行" not in p_des
assert "不按主题新建其他 Markdown 文件" in p_des
assert "接口契约" in p_des and "关键链路时序图" in p_des and "erDiagram" in p_des
assert os.path.join(PROJ, "output", "requirements") in p_des
assert "「需求输入」段" in p_des
assert "## 需求输入" in p_des and "⚠️" in p_des and "设计依据与假设" in p_des
assert "schedule.md" in p_des.split("## 需求输入", 1)[1].split("##", 1)[0]
# 材料第 5 步：指向注入段（宿主代读），不再让模型自己 Glob 需求目录
assert "需求正文已由宿主直接注入下方「需求输入」段" in p_des
assert "勿重复整目录 Read" in p_des
assert "Glob " + os.path.join(PROJ, "output", "requirements") not in p_des

# 需求正文注入（宿主代读）：文件名标题 + 正文进提示词
PROJ2 = _mkdtemp("wb_wp_reqinj_")
req_dir2 = os.path.join(PROJ2, "output", "requirements")
os.makedirs(req_dir2, exist_ok=True)
_write(os.path.join(req_dir2, "登录规格.md"),
       "# 登录\n\n- 支持账号密码登录\n- 密码连续错误 5 次锁定 10 分钟")
_write(os.path.join(req_dir2, "支付规格.md"),
       "# 支付\n\n- 支付宝/微信双通道")
p_des2 = build_doc_prompt("design", PROJ2, "p2", archify=None)
assert "## 需求输入（设计必须与以下需求逐条对得上）" in p_des2
assert f"需求来源目录：{req_dir2}" in p_des2
assert "### 登录规格.md" in p_des2 and "### 支付规格.md" in p_des2
assert "密码连续错误 5 次锁定 10 分钟" in p_des2
assert "支付宝/微信双通道" in p_des2
assert "⚠️" not in p_des2.split("## 需求输入", 1)[1].split("## 绘图规则", 1)[0]
# 注入段位于材料之后、绘图规则之前
assert p_des2.index("## 素材收集") < p_des2.index("## 需求输入") < p_des2.index("## 绘图规则")

# 超预算截断：单文件超预算 → 截断标记 + 原路径 + 尾部哨兵不进提示词
PROJ3 = _mkdtemp("wb_wp_reqclip_")
req_dir3 = os.path.join(PROJ3, "output", "requirements")
os.makedirs(req_dir3, exist_ok=True)
big = "# 大需求\n\n" + "需求条目内容。\n" * 3000 + "\n尾部哨兵绝不能进提示词。"
_write(os.path.join(req_dir3, "大规格.md"), big)
p_des3 = build_doc_prompt("design", PROJ3, "p3", archify=None)
assert "超预算截断" in p_des3
assert os.path.join(req_dir3, "大规格.md") in p_des3
assert "尾部哨兵绝不能进提示词" not in p_des3
assert "已按篇幅截断" in p_des3  # clip_to_tokens 自带标记

# 超篇数上限：13 篇 → 前 12 篇注入 + 「未注入」清单提示
PROJ4 = _mkdtemp("wb_wp_reqcap_")
req_dir4 = os.path.join(PROJ4, "output", "requirements")
os.makedirs(req_dir4, exist_ok=True)
for i in range(13):
    _write(os.path.join(req_dir4, f"规格{i:02d}.md"), f"# 规格{i}\n\n- 条目{i}")
p_des4 = build_doc_prompt("design", PROJ4, "p4", archify=None)
assert "### 规格00.md" in p_des4 and "### 规格11.md" in p_des4
assert "### 规格12.md" not in p_des4
assert "另有 1 篇未注入" in p_des4 and "规格12.md" in p_des4

# 产物页差异段：changes.md + ```output 引用 + git 材料
p_art = build_doc_prompt("artifacts", PROJ, "proj名", archify=None)
assert "必产 changes.md" in p_art
assert "```output" in p_art and ".worknode/output/<文件名>" in p_art
assert "git log --oneline -30" in p_art and "git show --stat" in p_art
assert os.path.join(PROJ, "output", "artifacts") in p_art
assert "## 写作与配图规范" in p_art, "产物页同样带写作与配图规范"
# 需求/产物页不注入需求段（仅设计页代读注入）
assert "## 需求输入" not in p_req
assert "## 需求输入" not in p_art
print("[OK] 10 prompts：就绪/未就绪两态 + 三页差异段 + 设计页需求正文注入"
      "（代读/截断/超篇数/空目录警示）+ 单一事实源标题")


# ════════════════════════════════════════════════════════════════════
# 10a. 用户指引段（生成前对话框的说明进提示词）+ requirements_summary 三态
# ════════════════════════════════════════════════════════════════════
NOTE = "需求在 docs/需求规格.md，参考资料 README，本次重点登录模块"
p_note = build_doc_prompt("design", PROJ2, "p2", archify=None, user_note=NOTE)
assert "## 用户要求（决定本次操作与目标文件）" in p_note
assert NOTE in p_note
assert "用户明确点名的文件优先于勾选列表" in p_note
assert "文档唯一可写位置" not in p_note
# 与需求正文注入共存（同一次 run 两者都在）
assert "### 登录规格.md" in p_note and "### 支付规格.md" in p_note

# 空说明 / 纯空白 → 不注入段（走常规骨架）
for blank in ("", "   \n  "):
    p_blank = build_doc_prompt("requirements", PROJ, "p", archify=None,
                               user_note=blank)
    assert "## 用户指引" not in p_blank

# requirements_summary 三态（与 _requirements_section 同一份目录事实）
s_empty = requirements_summary(PROJ)  # 无 requirements 目录
assert "暂无需求文档" in s_empty and "需求概要设计" in s_empty, s_empty
s_two = requirements_summary(PROJ2)    # 2 篇
assert s_two == "已自动注入 requirements 目录 2 篇需求文档正文（无需再指路）", s_two
s_over = requirements_summary(PROJ4)   # 13 篇
assert "前 12 篇" in s_over and "共 13 篇" in s_over, s_over
print("[OK] 10a 用户指引段：注入/位置/优先声明/空白跳过 + summary 三态")


# ════════════════════════════════════════════════════════════════════
# 10b. ✨ 生成弹既有「AI 协助」悬浮窗（AIAssistant.request_execution）
#      → user_note 进提示词 + AI 参数合并（弹窗显式 > 预设 > 项目配置）→ run
# ════════════════════════════════════════════════════════════════════
class FakeAIAssistant(QWidget):
    """AIAssistant 桩：类级行为喂参（实例在 DocPageWidget 构造内创建）。

    request_execution 记录 (title, callback)；next_confirm=False 模拟用户
    关窗/取消（callback 不被调用 → 零副作用）；True 按「发送」三参协议回调
    (text, permission_mode, run_options)。模型/预设推送记录在实例上。
    """

    window_opened = pyqtSignal()
    ai_output_signal = pyqtSignal(str)
    run_stop_requested = pyqtSignal()
    # 技能/工具随项目同步（2026-11-19 起 sync_assistant_choices 会连这两个信号、调下面两个方法）：
    # 桩上缺了它们，构造期就在槽内抛 AttributeError——PyQt6 对槽内未处理异常直接 qFatal，
    # 整个脚本在第 10b 节无声中止（exit 0xC0000409，没有 traceback）。
    skills_applied = pyqtSignal(object)
    tools_applied = pyqtSignal(object)
    instances = []
    req_calls = []       # [(title, callback)]
    next_confirm = True
    next_text = ""
    next_permission = "acceptEdits"
    next_options = {}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model_calls = []
        self.preset_calls = []
        self.context_calls = []
        self.run_choices_calls = []
        FakeAIAssistant.instances.append(self)

    def set_model_choices(self, model, models, effort):
        self.model_calls.append((model, list(models), effort))

    def set_model_context(self, project_dir, cfg):
        self.context_calls.append((project_dir, cfg))

    def set_run_choices(self, configured, picked, tool_catalog, tools):
        self.run_choices_calls.append((list(configured or []), list(picked or []),
                                       list(tool_catalog or []), list(tools or [])))

    def set_scope(self, scope):
        self.scope = scope

    def set_preset_choices(self, choices):
        self.preset_calls.append(list(choices))

    def request_execution(self, title, on_confirm):
        FakeAIAssistant.req_calls.append((title, on_confirm))
        if FakeAIAssistant.next_confirm:
            on_confirm(FakeAIAssistant.next_text,
                       FakeAIAssistant.next_permission,
                       dict(FakeAIAssistant.next_options))


def _reset_fake_ai():
    FakeAIAssistant.instances.clear()
    FakeAIAssistant.req_calls.clear()
    FakeAIAssistant.next_confirm = True
    FakeAIAssistant.next_text = ""
    FakeAIAssistant.next_permission = "acceptEdits"
    FakeAIAssistant.next_options = {}


gmw = FakeMW()
grunner = ProductsAIRunner(gmw)
glogs = []
_reset_fake_ai()
with mock.patch.object(dp_mod, "AIAssistant", FakeAIAssistant):
    gpage = DocPageWidget("design", ai_runner=grunner)
gpage.log_signal.connect(glogs.append)
assert isinstance(gpage.ai_assistant, FakeAIAssistant)

# 未选项目 → log 提示 + 不弹悬浮窗
gpage._on_generate()
assert any("请先在上方选择项目再生成" in s for s in glogs)
assert FakeAIAssistant.req_calls == []
gpage.set_project(PROJ2, "gp")

# 取消/关窗 → callback 不被调：零 run、零 AI 输出 tab（零副作用）
_reset_fake_ai()
FakeAIAssistant.next_confirm = False
gpage._on_generate()
assert len(FakeAIAssistant.req_calls) == 1  # 悬浮窗照弹（记一次请求）
assert len(gmw.calls) == 0, "取消/关窗绝不应发 run"
assert gpage.ai_output is None and gpage.tabs.count() == 1
assert any("已自动注入 requirements 目录 2 篇需求文档正文" in s for s in glogs)

# 「发送」带说明 → run：用户指引段 + 需求注入共存 + 懒建 AI 输出 tab
_reset_fake_ai()
FakeAIAssistant.next_text = "需求在 docs/需求规格.md，参考资料 README"
gpage._on_generate()
req_title, _cb = FakeAIAssistant.req_calls[-1]
assert req_title == "开发设计文档 · 文件任务"
assert len(gmw.calls) == 1
gp = gmw.calls[0]
assert "## 用户要求（决定本次操作与目标文件）" in gp["user_prompt"]
assert "需求在 docs/需求规格.md" in gp["user_prompt"]
assert "### 登录规格.md" in gp["user_prompt"]  # 需求注入与用户指引同 run 共存
assert gp["cwd"] == PROJ2
assert gp["run_label"] == "开发设计文档 文件任务"
assert gp["output_widget"] is gpage.ai_output  # 懒建的流式输出 tab
assert gp["on_result"] is None and callable(gp["on_finished"])
assert gpage.tabs.count() == 2
assert gpage.tabs.tabText(1) == "✨ AI 输出"
assert gpage.ai_output.project_paths[-1] == PROJ2  # set_project_path 已喂
# PROJ2 无 settings.yaml → load_config 回默认配置：默认参数显式发 run
cfgd = ai_config.default_config()
assert gp["model"] == cfgd.model and gp["effort"] == cfgd.effort
assert gp["thinking"] is False
assert gp["permission_mode"] == "acceptEdits"
assert gp["max_thinking_tokens"] is None
gp["on_finished"](0, "")  # 收尾卫生（关闭在飞 run）

# 留空说明 → 照样生成，但无用户指引段（需求注入保留）
_reset_fake_ai()
FakeAIAssistant.next_text = ""
gpage._on_generate()
gp2 = gmw.calls[-1]["user_prompt"]
assert "## 用户指引" not in gp2
assert "### 支付规格.md" in gp2
gmw.calls[-1]["on_finished"](0, "")

# requirements 页：标题带「需求概要设计」+ 无需求注入段 + 无状态行 log
_reset_fake_ai()
rlogs2 = []
with mock.patch.object(dp_mod, "AIAssistant", FakeAIAssistant):
    rpage2 = DocPageWidget("requirements", ai_runner=grunner)
rpage2.log_signal.connect(rlogs2.append)
rpage2.set_project(PROJ2, "gp")
FakeAIAssistant.next_text = ""
rpage2._on_generate()
assert FakeAIAssistant.req_calls[-1][0] == "需求概要设计 · 文件任务"
assert rlogs2 == []  # 需求注入状态行仅设计页
assert "## 需求输入" not in gmw.calls[-1]["user_prompt"]
gmw.calls[-1]["on_finished"](0, "")

# 项目配置接管：悬浮窗默认档（acceptEdits/无 model）→ cfg 值生效
PX = _mkdtemp("wb_wp_cfg_")
cfgx = ai_config.default_config()
cfgx.model = "cfg-model"
cfgx.permission_mode = "bypassPermissions"
cfgx.max_thinking_tokens = 4096
ai_config.save_config(PX, cfgx)
_reset_fake_ai()
with mock.patch.object(dp_mod, "AIAssistant", FakeAIAssistant):
    xpage = DocPageWidget("requirements", ai_runner=grunner)
xpage.set_project(PX, "px")
FakeAIAssistant.next_text = ""
xpage._on_generate()
kwx = gmw.calls[-1]
assert kwx["model"] == "cfg-model"
assert kwx["permission_mode"] == "bypassPermissions"  # acceptEdits=未显式→cfg 接管
assert kwx["max_thinking_tokens"] == 4096
assert kwx["effort"] == "medium" and kwx["thinking"] is False
kwx["on_finished"](0, "")

# 弹窗显式 > 项目配置：model/effort/thinking/permission 直通（PX 有 cfg 也照覆盖）
_reset_fake_ai()
FakeAIAssistant.next_permission = "plan"
FakeAIAssistant.next_options = {"model": "popup-model", "effort": "high",
                                "thinking": True}
xpage._on_generate()
kwx = gmw.calls[-1]
assert kwx["model"] == "popup-model"
assert kwx["effort"] == "high"
assert kwx["thinking"] is True
assert kwx["permission_mode"] == "plan"  # 显式权限不吃 cfg 接管
kwx["on_finished"](0, "")

# 运行预设：preset 名 → apply_preset 只改本次内存 cfg（假件，勿写真 preset 库）
preset_seen = []


def _fake_apply_preset(name, cfg=None):
    preset_seen.append((name, cfg))
    c = deepcopy(cfg) if cfg is not None else ai_config.default_config()
    c.model = "preset-model"
    return c


_reset_fake_ai()
FakeAIAssistant.next_options = {"preset": "某预设"}
with mock.patch.object(dp_mod.ai_config, "apply_preset", _fake_apply_preset):
    xpage._on_generate()
assert preset_seen and preset_seen[0][0] == "某预设"
assert preset_seen[0][1] is not None  # 以当前项目 cfg 为底
assert gmw.calls[-1]["model"] == "preset-model"
assert gmw.calls[-1]["permission_mode"] == "bypassPermissions"  # 预设不改权限
gmw.calls[-1]["on_finished"](0, "")

# 悬浮窗弹出推配置：window_opened → set_model_choices + set_preset_choices
_reset_fake_ai()
gpage.ai_assistant.window_opened.emit()
m0 = gpage.ai_assistant.model_calls
assert len(m0) == 1 and m0[0][0] == cfgd.model
assert m0[0][1] == list((cfgd.tier_models or {}).values())
assert m0[0][2] == cfgd.effort
assert gpage.ai_assistant.preset_calls
assert gpage.ai_assistant.preset_calls[-1] == ai_config.preset_choices()
print("[OK] 10b AI 协助弹窗链：request_execution 借悬浮窗 / 取消零副作用 / "
      "user_note 注入 / 参数合并（显式>预设>项目配置）+ 推配置")


# 10c. 真实 Qt 显示链：未加入布局的子控件仍可能随父页面显示，不能只用 QObject 桩。
from ui.floating_ai_window import FloatingAIWindow  # noqa: E402

live_mw = FakeMW()
live_panel = WorkProductsPanel(live_mw)
live_panel.on_show()
live_panel.resize(1100, 720)
live_panel.show()
for i, (kind, _icon, _title, _desc) in enumerate(item for item in PAGE_DEFS if item[0] in DOCUMENT_KINDS):
    live_panel._enter_page(kind)
    live_page = live_panel._pages[kind]
    live_doc = live_page.doc_page if kind == "artifacts" else live_page
    # 产物页的入口是标签栏角落的「✨ AI」（doc_page.btn_generate 已隐藏），其余两页是「✨ AI 生成」
    entry = live_page.btn_ai if kind == "artifacts" else live_doc.btn_generate
    assert entry.isVisible(), f"{kind} 生成入口应可见"
    assert entry.isEnabled() and live_doc._project_dir == os.path.join(WS, "alpha"), \
        "首次进入应自动传递所选项目，不手动补喂上下文"
    visible_buttons = [b.text() for b in live_page.findChildren(QPushButton) if b.isVisible()]
    assert not any("会话管理" in text or "AI 协助" in text for text in visible_buttons), \
        f"{kind} 不应显示额外的会话管理/悬浮窗入口：{visible_buttons}"

    entry.click()
    live_window = live_doc.ai_assistant._ai_window
    assert isinstance(live_window, FloatingAIWindow) and live_window.isVisible()
    assert live_window.windowTitle() == "AI 协助"
    assert len(live_mw.calls) == i and live_doc.ai_output is None
    live_window.close_btn.click()
    assert not live_window.isVisible() and len(live_mw.calls) == i

    entry.click()
    assert live_doc.ai_assistant._ai_window is live_window and live_window.isVisible()
    live_window.ai_prompt.setPlainText(f"补充 {kind} 文档说明")
    live_window.exec_btn.click()
    # The shared floating composer now collapses after Send; execution still starts once.
    assert not live_window.isVisible() and len(live_mw.calls) == i + 1
    assert f"补充 {kind} 文档说明" in live_mw.calls[-1]["user_prompt"]
    assert live_mw.calls[-1]["output_widget"] is live_doc.ai_output
    live_mw.calls[-1]["on_finished"](0, "")
    assert not live_doc.ai_assistant.isVisible()

# 项目列表被清空时也要清除子页上下文，避免继续向旧项目生成。
FAKE_SETTINGS.workspace_dir = EMPTY_WS
live_panel.on_show()
assert live_panel._current_project_dir == "" and live_panel.project_combo.currentIndex() == -1
for kind, _icon, _title, _desc in PAGE_DEFS:
    if kind not in DOCUMENT_KINDS:
        continue
    live_page = live_panel._pages[kind]
    live_doc = live_page.doc_page if kind == "artifacts" else live_page
    entry = live_page.btn_ai if kind == "artifacts" else live_doc.btn_generate
    assert live_doc._project_dir == "" and not entry.isEnabled()
    live_doc._on_generate()
    assert live_panel.status_label.text() == "请先在上方选择项目再生成", \
        f"{kind} 的操作提示应显示在当前页面"
FAKE_SETTINGS.workspace_dir = WS
live_panel.hide()
print("[OK] 10c 三页真实 Qt 显示：首次进入即可打开同款协助窗 / 无额外入口 / "
      "关闭不运行 / 发送生成 / 缺项目禁用并在页面提示")


# ════════════════════════════════════════════════════════════════════
# 11. ArtifactsPage 四 tab + PR 接线（standalone）
# ════════════════════════════════════════════════════════════════════
APD = _mkdtemp("wb_wp_art_")
os.makedirs(os.path.join(APD, ".worknode"), exist_ok=True)
_write(os.path.join(APD, ".worknode", "schedule.md"),
       "# 项目\n\n- PR: https://gitcode.com/own/repo/pull/123\n"
       "- PR: https://github.com/foo/bar/pull/12\n")
apage2 = ArtifactsPage()
tabs4 = [t for t in apage2.findChildren(QTabWidget) if t.count() == 4]
assert len(tabs4) == 1, "产物页应有一组四标签容器"
assert [tabs4[0].tabText(i) for i in range(4)] == [
    "📄 产物文档", "📋 PR 记录", "🔍 PR 检视", "🚀 运行产出"]
assert isinstance(apage2.doc_page, DocPageWidget)
assert apage2.doc_page.kind == "artifacts"

apage2.set_project(APD, "beta")
# PR 表：2 行（顺序 = 文件行序）
model_ap = apage2.pr_table._model
assert model_ap.rowCount() == 2
assert model_ap.data(model_ap.index(0, 0), D) == "#123"
assert model_ap.data(model_ap.index(1, 1), D).startswith("- PR: https://github.com")
# 检视面板：set_project 收到 dict 装配（title 回落 raw_line）
frp = apage2.pr_review_panel
assert len(frp.projects) == 1 and frp.projects[0][0] == "beta"
pr_dicts = frp.projects[0][1]
assert len(pr_dicts) == 2
assert pr_dicts[0]["number"] == 123 and pr_dicts[0]["owner"] == "own"
assert "gitcode.com" in pr_dicts[0]["url"]
assert pr_dicts[1]["number"] == 12  # 非 GitCode 也解析 pull/{n} 编号（is_gitcode=False）
# 运行产出：schedule 含一级标题 → 概览 = 标题行（outputs_md 非空走标题分支）
assert ("# 项目", None) in apage2.output_preview.md_calls, apage2.output_preview.md_calls
# 空态分支：无标题无 @OUTPUT 的 schedule → 暂无产出记录
APD2 = _mkdtemp("wb_wp_art2_")
os.makedirs(os.path.join(APD2, ".worknode"), exist_ok=True)
_write(os.path.join(APD2, ".worknode", "schedule.md"), "只是正文，没有标题与产出。\n")
apage2.output_preview.md_calls.clear()
apage2.set_project(APD2, "beta")
outs = [t for t in apage2.output_preview.md_calls if "暂无产出记录" in t[0]]
assert outs, apage2.output_preview.md_calls
# 产物文档子页共享 FakePreview + 目录自愈
assert apage2.doc_page.preview.inline_enabled is True
assert os.path.isdir(os.path.join(APD, "output", "artifacts"))
print("[OK] 11 ArtifactsPage：四标签 / PR 表 + 检视 dict 装配 / 运行产出空态 / 子页自愈")


for d in TMP_DIRS:
    shutil.rmtree(d, ignore_errors=True)

print("\n=== ALL VERIFICATIONS PASSED ===")
