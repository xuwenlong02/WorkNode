# -*- coding: utf-8 -*-
""".worknode 占用统计与清理验证（core/project/worknode_storage.py + ui/components/storage_dialog.py + 首页入口）。

契约（勿回退）：
  ① 统计：按 .worknode 的一级子目录归类；ai_work 列出最大项；tmp 只把已用完的续接残留
     算作可清理；子项目的 .worknode 被发现（深度上限、跳过依赖 / 构建目录 / 隐藏目录）；
     没有 .worknode 返回 None；
  ② 清理：ai_work 内容删除（保留目录本身与 .gitignore）、tmp 只删残留；keep_days 保留近期
     修改的条目；AI 运行中（active）不动 ai_work；目录通过链接越界时拒绝且不删任何东西；
     cleanup_many 单个项目失败不影响其余；
  ③ 对话框（离屏 + 同步 run）：表头、默认勾选可清理项目、AI 运行中的项目不可勾选、
     汇总文案、选中明细、清理必须确认（选「否」不删）、清理后重新统计、保留天数进确认文案；
  ④ 首页入口：项目选择页有「🧹 占用与清理」按钮，点击带项目清单打开对话框。

环境：纯逻辑 + 离屏 QtWidgets（零 WebEngine）；后台任务换成同步执行，不 processEvents。
"""
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PASSED = 0
FAILED = 0
HOUR = 3600
DAY = 24 * HOUR


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def put(path: Path, size: int) -> Path:
    """写一个指定字节数的文件（二进制写入，不受换行翻译影响）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return path


def readonly_pack(root: Path, size: int = 64) -> Path:
    """CLI 克隆进续接临时目录的插件市场 pack 文件：只读。"""
    path = put(root / "plugins" / "marketplaces" / "ponytail" / ".git" / "objects" / "pack" / "p.pack", size)
    path.chmod(stat.S_IREAD)
    return path


def age(path: Path, seconds: float) -> None:
    """把整棵目录的修改时间拨到过去。"""
    moment = time.time() - seconds
    os.utime(path, (moment, moment))
    for current, names, files in os.walk(path):
        for name in names + files:
            os.utime(os.path.join(current, name), (moment, moment))


def make_project(root, name, ai_entries, *, leftover_age=3 * HOUR) -> Path:
    """带 .worknode 的项目：ai_entries = {ai_work 下的相对路径: 字节数}。

    另放：ai_work/.gitignore（2 字节）、sessions/a.jsonl（10）、ai_out/x.md（20）、
    tmp/claude-resume-old（只剩只读 pack，64 字节，默认 3 小时前的残留；leftover_age=None 不建）、
    tmp/claude-resume-live（转录还在，正在使用）、tmp/claude-shell-snapshot-1（与续接无关）。
    """
    base = Path(root) / name / ".worknode"
    for relative, size in ai_entries.items():
        put(base / "ai_work" / relative, size)
    put(base / "ai_work" / ".gitignore", 2)
    put(base / "sessions" / "a.jsonl", 10)
    put(base / "ai_out" / "x.md", 20)
    if leftover_age is not None:
        leftover = base / "tmp" / "claude-resume-old"
        readonly_pack(leftover)
        age(leftover, leftover_age)  # 拨的是目录（含其中文件）的修改时间
    put(base / "tmp" / "claude-resume-live" / "projects" / "-p" / "s.jsonl", 2)
    put(base / "tmp" / "claude-shell-snapshot-1" / "snap.sh", 5)
    return Path(root) / name


def sync_run(fn, on_result, on_error=None, args=(), kwargs=None):
    """run_cpu 的同步替身：当场执行并回调（界面线程）。"""
    on_result(fn(*args, **(kwargs or {})))


def resolved(root, *parts) -> str:
    return str(Path(root, *parts).resolve())


def core_checks():
    from core.project import worknode_storage as ws

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        project = make_project(root, "p", {"taskA/out.txt": 100, "taskB/hilog.txt": 3000, "tmp/x.tmp": 50})
        usage = ws.measure(project)
        check("① sizes 按 .worknode 一级子目录归类",
              usage.sizes == {"ai_work": 3152, "sessions": 10, "ai_out": 20, "tmp": 71}, usage.sizes)
        check("① ai_work_top 按大小列出直接子项（不含永久保留的 .gitignore）",
              usage.ai_work_top == (("taskB", 3000), ("taskA", 100), ("tmp", 50)), usage.ai_work_top)
        check("① 可清理 = ai_work 里会被删的内容 + tmp 里已用完的残留",
              usage.cleanable == {"ai_work": 3150, "tmp": 64}, usage.cleanable)
        check("① total / cleanable_total / other / files",
              (usage.total, usage.cleanable_total, usage.other, usage.files) == (3253, 3214, 30, 9))
        check("① 没有 .worknode 的目录返回 None", ws.measure(root / "missing") is None)
        check("① 默认只清理 ai_work 与 tmp", ws.CLEANABLE == ("ai_work", "tmp"))

        # ---- 发现子项目的 .worknode ----
        make_project(root, "A", {"a.bin": 10})
        put(root / "B" / "sub" / ".worknode" / "sessions" / "s.jsonl", 7)
        put(root / "B" / "A" / ".worknode" / "inner" / ".worknode" / "x", 1)  # 找到后不再往里找
        put(root / "B" / "node_modules" / "dep" / ".worknode" / "x", 1)      # 依赖目录不进
        put(root / "B" / ".hidden" / ".worknode" / "x", 1)                    # 隐藏目录不进
        put(root / "B" / "build" / ".worknode" / "x", 1)                      # 构建产物不进
        put(root / "C" / "a" / "b" / ".worknode" / "x", 1)                    # 第 3 层：够得着
        put(root / "C" / "a" / "b" / "c" / "d" / ".worknode" / "x", 1)        # 第 5 层：太深
        put(root / "D" / ".worknode" / "x", 1)                                # 项目自己有一份
        put(root / "D" / "sub" / ".worknode" / "x", 1)                        # 子项目还有一份：都要找到
        owners = ws.discover_worknode_owners(root)
        check("① 发现项目与子项目的 .worknode（深度上限 / 跳过依赖·构建·隐藏目录 / 不进入 .worknode 里面）",
              owners == [resolved(root, "A"), resolved(root, "B", "A"), resolved(root, "B", "sub"),
                         resolved(root, "C", "a", "b"), resolved(root, "D"), resolved(root, "D", "sub"),
                         resolved(root, "p")], owners)
        check("① 项目自己没有 .worknode 时只返回子项目",
              ws.discover_worknode_owners(root / "B") == [resolved(root, "B", "A"), resolved(root, "B", "sub")])
        check("① 目录不存在返回空", ws.discover_worknode_owners(root / "nope") == [])

        progress = []
        usages = ws.scan(str(root), ["B", "A", "C", "no-such-project"], on_progress=progress.append)
        check("① scan 覆盖所有项目（含子项目）并按占用降序",
              [Path(u.project_dir).relative_to(root).as_posix() for u in usages] == ["A", "B/sub", "B/A", "C/a/b"],
              [u.project_dir for u in usages])
        check("① scan 的进度回调逐个递增", progress == [1, 2, 3, 4], progress)
        check("① display_name 工作区内显示相对路径、没给工作区显示绝对路径",
              (ws.display_name(usages[1].project_dir, str(root)), ws.display_name(str(root / "A"), ""))
              == (os.path.join("B", "sub"), str(root / "A")))

        fresh = make_project(root, "fresh", {"x.bin": 1}, leftover_age=0)
        check("① 刚建好不到一分钟的续接目录不算可清理（避开还没写完的目录）",
              ws.measure(fresh).cleanable == {"ai_work": 1, "tmp": 0}, ws.measure(fresh).cleanable)
        check("① 清理时同样放过它", ws.cleanup(str(fresh)).freed_bytes == 1
              and (fresh / ".worknode" / "tmp" / "claude-resume-old").is_dir())

        # ---- 清理 ----
        result = ws.cleanup(str(project))
        check("② 释放 = ai_work 内容（不含 .gitignore）+ 只读残留", (result.freed_bytes, result.kept_recent) == (3214, 0), result)
        check("② 清理无失败、无跳过", result.ok and result.skipped == ())
        check("② ai_work 目录本身与 .gitignore 保留",
              sorted(p.name for p in (project / ".worknode" / "ai_work").iterdir()) == [".gitignore"])
        check("② 运行数据不动", (project / ".worknode" / "sessions" / "a.jsonl").is_file()
              and (project / ".worknode" / "ai_out" / "x.md").is_file())
        check("② 只读的 pack 残留被删", not (project / ".worknode" / "tmp" / "claude-resume-old").exists())
        check("② 正在使用的续接目录与其它临时文件保留",
              sorted(p.name for p in (project / ".worknode" / "tmp").iterdir())
              == ["claude-resume-live", "claude-shell-snapshot-1"])
        check("② 再清一次没有东西可删", ws.cleanup(str(project)).freed_bytes == 0)
        check("② 没有 .worknode 时直接返回空账目", ws.cleanup(str(root / "nope")).freed_bytes == 0)

        recent = make_project(root, "keep", {"old/big.bin": 400, "new/small.bin": 30}, leftover_age=None)
        age(recent / ".worknode" / "ai_work" / "old", 3 * DAY)
        result = ws.cleanup(str(recent), keep_days=1)
        check("② keep_days 保留近期修改的条目", (result.freed_bytes, result.kept_recent) == (400, 1), result)
        check("② 旧条目已删、新条目还在",
              not (recent / ".worknode" / "ai_work" / "old").exists()
              and (recent / ".worknode" / "ai_work" / "new" / "small.bin").is_file())
        check("② 保留的条目下次仍按保留期判断", ws.cleanup(str(recent), keep_days=1).kept_recent == 1)

        dated = make_project(root, "dated", {"draft.bin": 700}, leftover_age=10 * DAY)
        result = ws.cleanup(str(dated), keep_days=7)
        check("② keep_days 同样适用于临时目录残留", (result.freed_bytes, result.kept_recent) == (64, 1), result)

        busy = make_project(root, "busy", {"draft.bin": 700})
        result = ws.cleanup(str(busy), active=True)
        check("② AI 运行中不动 ai_work，但残留照样清", result.freed_bytes == 64, result)
        check("② AI 运行中的跳过原因进账目", len(result.skipped) == 1 and "AI 正在运行" in result.skipped[0], result.skipped)
        check("② AI 运行中 ai_work 原样保留", (busy / ".worknode" / "ai_work" / "draft.bin").is_file())
        check("② 可以只清理某一类", ws.cleanup(str(busy), categories=("tmp",)).freed_bytes == 0
              and (busy / ".worknode" / "ai_work" / "draft.bin").is_file())

        outside = root / "outside"
        put(outside / "keep.txt", 11)
        linked = root / "linked"
        (linked / ".worknode").mkdir(parents=True)
        try:
            (linked / ".worknode" / "ai_work").symlink_to(outside, target_is_directory=True)
        except OSError:
            print("[SKIP] ② 链接越界（本机不能建目录符号链接）")
            results = [ws.CleanupResult("skipped"), ws.CleanupResult("skipped")]
        else:
            try:
                ws.cleanup(str(linked))
                check("② ai_work 链接到项目外时拒绝清理", False, "没有抛 ValueError")
            except ValueError:
                check("② ai_work 链接到项目外时拒绝清理", True)
            check("② 拒绝时不删链接目标里的任何东西", (outside / "keep.txt").is_file())
            results = ws.cleanup_many([str(linked), str(busy)], active=[str(busy)])
            check("② cleanup_many 按项目区分 AI 是否在运行",
                  results[1].freed_bytes == 0 and len(results[1].skipped) == 1, results[1])
        check("② cleanup_many 单个失败不影响其余", len(results) == 2 and not results[0].ok and results[-1].ok, results)

        check("① format_size", [ws.format_size(n) for n in (0, 512, 1536, 3 * 1024 ** 2, 39 * 1024 ** 3, 2 * 1024 ** 4)]
              == ["0 B", "512 B", "1.5 KB", "3.0 MB", "39.0 GB", "2.0 TB"])
        check("① category_label", (ws.category_label("ai_work"), ws.category_label("custom")) == ("AI 辅助文件", "custom"))


def dialog_checks():
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication, QMessageBox

    app = QApplication.instance() or QApplication([])
    from ui.components import storage_dialog as module
    from ui.components.storage_dialog import ACTIVE_TOOLTIP, NOTHING_TOOLTIP, STORAGE_COLUMNS, StorageDialog

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        alpha = make_project(root, "alpha", {"a.bin": 3000})
        beta = make_project(root, "beta", {"b.bin": 500})           # AI 正在运行
        put(beta / "sub" / ".worknode" / "ai_work" / "c.bin", 200)  # 子项目，各自独立
        put(beta / "sub" / ".worknode" / "ai_work" / ".gitignore", 2)
        is_beta = lambda path: os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(beta))  # noqa: E731
        dialog = StorageDialog(str(root), ["alpha", "beta"], run=sync_run, is_active=is_beta)
        col = module

        check("③ 表头", [dialog.table.horizontalHeaderItem(c).text() for c in range(len(STORAGE_COLUMNS))]
              == STORAGE_COLUMNS)
        check("③ 行 = 项目 + 子项目的 .worknode，按占用降序",
              [dialog.table.item(r, col.PROJECT_COL).text() for r in range(dialog.table.rowCount())]
              == ["alpha", "beta", os.path.join("beta", "sub")])
        check("③ 列：AI 辅助文件 / 临时目录残留 / 其它 / 合计",
              [dialog.table.item(0, c).text() for c in range(col.AI_WORK_COL, col.TOTAL_COL + 1)]
              == ["2.9 KB", "64 B", "30 B", "3.0 KB"])
        check("③ 可清理的项目默认勾选（一键清理）",
              [dialog.table.item(r, col.CHECK_COL).checkState() for r in range(3)]
              == [Qt.CheckState.Checked, Qt.CheckState.Unchecked, Qt.CheckState.Checked])
        busy_check = dialog.table.item(1, col.CHECK_COL)
        check("③ AI 运行中的项目不可勾选", not (busy_check.flags() & Qt.ItemFlag.ItemIsEnabled)
              and busy_check.toolTip() == ACTIVE_TOOLTIP)
        check("③ selected_projects 不含 AI 运行中的项目", len(dialog.selected_projects()) == 2)
        check("③ 汇总：个数 / 合计 / 可清理", dialog.summary_text() == (
            "共 3 个 .worknode，合计 3.8 KB。可清理约 3.7 KB"
            "（AI 辅助文件 3.6 KB + 临时目录残留 128 B）。AI 正在运行的项目已跳过。"), dialog.summary_text())
        check("③ 状态：统计完成", dialog.status_text() == "统计完成：3 个 .worknode")
        check("③ 项目格悬浮提示列出目录与各类占用",
              str(alpha) in dialog.table.item(0, col.PROJECT_COL).toolTip()
              and "会话记录：10 B" in dialog.table.item(0, col.PROJECT_COL).toolTip())
        dialog.table.selectRow(0)
        check("③ 选中行显示 ai_work 里最大的项",
              dialog.detail_label.text() == "「alpha」的 AI 辅助目录里最大：a.bin 2.9 KB", dialog.detail_label.text())

        with patch.object(module.QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as ask:
            dialog.clean()
        check("③ 清理需要确认", ask.call_count == 1)
        check("③ 选「否」什么都不删", (alpha / ".worknode" / "ai_work" / "a.bin").is_file()
              and (alpha / ".worknode" / "tmp" / "claude-resume-old").is_dir())

        asked = {}

        def answer_yes(parent, title, text, *args, **kwargs):
            asked["text"] = text
            return QMessageBox.StandardButton.Yes

        age(alpha / ".worknode" / "tmp" / "claude-resume-old", 10 * DAY)  # 残留够老，按保留期也该删
        dialog.keep_days.setValue(7)
        with patch.object(module.QMessageBox, "question", side_effect=answer_yes):
            dialog.clean()
        check("③ 确认文案：项目数、不可恢复、保留天数",
              asked["text"].startswith("将永久删除 2 个项目的 AI 辅助文件和临时目录残留")
              and "不进回收站" in asked["text"] and "保留最近 7 天内修改的内容" in asked["text"], asked["text"])
        check("③ 按保留期：近期的辅助文件保留、够老的残留已删",
              (alpha / ".worknode" / "ai_work" / "a.bin").is_file()
              and (beta / "sub" / ".worknode" / "ai_work" / "c.bin").is_file()
              and not (alpha / ".worknode" / "tmp" / "claude-resume-old").exists())
        check("③ 清理后状态行报告释放量与保留条目", dialog.status_text() == "已释放 64 B，按保留期留下了 2 项。",
              dialog.status_text())

        dialog.keep_days.setValue(0)
        with patch.object(module.QMessageBox, "question", side_effect=answer_yes):
            dialog.clean()
        check("③ 全部删除时确认文案给出预计释放量（与实际释放一致）",
              "约 3.1 KB" in asked["text"] and dialog.status_text() == "已释放 3.1 KB。", (asked["text"], dialog.status_text()))
        check("③ 清理后 alpha 与子项目的辅助目录被清空（目录和 .gitignore 还在）",
              sorted(p.name for p in (alpha / ".worknode" / "ai_work").iterdir()) == [".gitignore"]
              and (beta / "sub" / ".worknode" / "ai_work" / ".gitignore").is_file()
              and not (beta / "sub" / ".worknode" / "ai_work" / "c.bin").exists())
        check("③ AI 运行中的 beta 原样保留", (beta / ".worknode" / "ai_work" / "b.bin").is_file()
              and (beta / ".worknode" / "tmp" / "claude-resume-old").is_dir())
        check("③ 运行数据不被清理", (alpha / ".worknode" / "sessions" / "a.jsonl").is_file()
              and (alpha / ".worknode" / "tmp" / "claude-resume-live").is_dir())
        check("③ 清理后自动重新统计（只剩永久保留的 .gitignore 不算可清理）", dialog.summary_text() == (
            "共 3 个 .worknode，合计 644 B。可清理约 564 B"
            "（AI 辅助文件 500 B + 临时目录残留 64 B）。AI 正在运行的项目已跳过。"), dialog.summary_text())
        rows = {dialog.table.item(r, col.PROJECT_COL).text(): r for r in range(dialog.table.rowCount())}
        check("③ 重新统计后表格按新的占用排序", list(rows) == ["beta", "alpha", os.path.join("beta", "sub")], list(rows))
        check("③ 清理完的项目复选框取消并禁用",
              dialog.selected_projects() == []
              and dialog.table.item(rows["alpha"], col.CHECK_COL).toolTip() == NOTHING_TOOLTIP
              and dialog.table.item(rows[os.path.join("beta", "sub")], col.CHECK_COL).toolTip() == NOTHING_TOOLTIP
              and dialog.table.item(rows["beta"], col.CHECK_COL).toolTip() == ACTIVE_TOOLTIP)
        check("③ 结束后按钮恢复可用", dialog.refresh_btn.isEnabled() and dialog.clean_btn.isEnabled() and not dialog.is_busy())
        with patch.object(module.QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as ask:
            dialog.clean()
        check("③ 没有勾选时只提示、不弹确认", dialog.status_text() == "请先勾选要清理的项目。" and ask.call_count == 0,
              dialog.status_text())

        def broken_run(fn, on_result, on_error=None, args=(), kwargs=None):
            on_error("disk offline")

        failing = StorageDialog(str(root), ["alpha"], run=broken_run, is_active=lambda path: False)
        check("③ 后台任务失败显示原因且可重试",
              failing.status_text() == "操作失败：disk offline" and failing.refresh_btn.isEnabled()
              and not failing.is_busy(), failing.status_text())
        empty = StorageDialog(str(root), [], run=sync_run, is_active=lambda path: False)
        check("③ 没有项目时给出空态", empty.summary_text() == "没有找到带 .worknode 的项目。" and empty.table.rowCount() == 0)
        for widget in (dialog, failing, empty):
            widget.deleteLater()


def picker_checks():
    from PyQt6.QtWidgets import QApplication, QMessageBox

    app = QApplication.instance() or QApplication([])
    from ui.components import storage_dialog as module
    from ui.project_picker import ProjectPickerPage

    with tempfile.TemporaryDirectory() as folder:
        opened = []

        def fake_exec(self):
            opened.append((self._workspace_dir, self._entries))
            return 0

        settings = patch("ui.project_picker.load_settings", return_value=SimpleNamespace(workspace_dir=folder))
        with settings, patch("ui.project_picker.project_entries", return_value=["alpha", "beta"]), \
                patch.object(module.StorageDialog, "exec", fake_exec):
            picker = ProjectPickerPage()
            check("④ 首页标题栏有「占用与清理」入口", picker.storage_btn.text() == "🧹 占用与清理")
            picker.storage_btn.click()
            check("④ 点击带工作区和项目清单打开对话框", opened == [(folder, ["alpha", "beta"])], opened)
            picker.deleteLater()

        with settings, patch("ui.project_picker.project_entries", side_effect=OSError("drive removed")), \
                patch("ui.project_picker.QMessageBox.warning", return_value=QMessageBox.StandardButton.Ok) as warn:
            picker = ProjectPickerPage()
            picker._open_storage()
            check("④ 读项目清单失败时提示而不崩", "读取项目目录失败" in warn.call_args.args[2])
            picker.deleteLater()


def main() -> int:
    core_checks()
    dialog_checks()
    picker_checks()
    print(f"\n{'=== ALL VERIFICATIONS PASSED' if not FAILED else '=== VERIFICATIONS FAILED'} ({PASSED} passed, {FAILED} failed) ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
