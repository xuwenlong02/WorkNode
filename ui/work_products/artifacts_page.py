"""开发产物页：四标签（产物文档 / PR 记录 / PR 检视 / 运行产出）。

- 产物文档 = ``DocPageWidget("artifacts")``（完整文档页：清单/就地编辑/AI 生成）；
- PR 记录 = ``PRTableView``（表格 + 复制族，自 pr_table.py）；
- PR 检视 = ``PRReviewPanel`` 原样嵌入（``set_project``/``clear`` 接口不变）；
- 运行产出 = ``MarkdownPreview`` 喂 ``extract_outputs_from_schedule``（原右半区）。

PR 抓取链由 ``PrLoader`` 承载：``set_project`` → ``loader.start`` →
``prs_ready`` → 表格 + 检视面板（dict 装配 = 原 ``_update_pr_review_panel``）。
"""

from ui.i18n import tr
import os

from PyQt6.QtCore import pyqtSignal
from ui.widgets.qt import QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from core.documents.editable_documents import is_editable_document
from core.project.schedule_parser import extract_outputs_from_schedule
from ui.pr_review_panel import PRReviewPanel
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.pr_loader import PrLoader
from ui.work_products.pr_table import PRTableView


class ArtifactsPage(QWidget):
    """开发产物四标签页"""

    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    directories_changed = pyqtSignal(str)

    def refresh_files(self):
        self.doc_page.refresh_files()

    def _open_linked_file(self, target):
        """预览内本地链接分流：Office/PDF 切到产物文档页用共享编辑器打开；其余走默认链接页。"""
        path = target.toLocalFile() if target.isLocalFile() else ''
        if path and is_editable_document(path):
            self.tabs.setCurrentWidget(self.doc_page)
            self.doc_page._open_file(path)
            return None
        return False

    def __init__(self, main_window=None, ai_runner=None, parent=None):
        super().__init__(parent)
        self._project_name = ""
        self._project_dir = ""
        self._ai_runner = ai_runner

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.tabs = QTabWidget()
        # 运行产出等预览里的本地 Office/PDF 链接 → 产物文档页共享编辑器打开；
        # 其余（.md / 网页）返回 False 落回默认链接页。须在 bind_preview_links 之前挂
        # （接收器绑定时读取一次该属性）。
        self.tabs.local_file_link_handler = self._open_linked_file

        # Tab 1: 产物文档（透传 main_window/ai_runner 给 DocPageWidget）
        self.doc_page = DocPageWidget("artifacts", main_window=main_window,
                                      ai_runner=ai_runner)
        self.doc_page.log_signal.connect(self.log_signal.emit)
        self.doc_page.status_changed.connect(self.status_changed.emit)
        self.doc_page.directories_changed.connect(self.directories_changed.emit)
        self.tabs.addTab(self.doc_page, tr("📄 产物文档"))
        # One shared file-task entry remains available on PR and output tabs too.
        corner = QWidget()
        corner_layout = QHBoxLayout(corner)
        corner_layout.setContentsMargins(0, 0, 0, 0)
        self.btn_ai = QPushButton('✨ AI')
        self.btn_ai.setEnabled(False)
        self.btn_ai.setToolTip(tr('修改产物文档中勾选的文件，或直接指定一个或多个文件；无需评审。'))
        self.btn_ai.clicked.connect(self.doc_page._on_ai)
        self.doc_page.btn_generate.hide()
        corner_layout.addWidget(self.btn_ai)
        self.tabs.setCornerWidget(corner)

        # Tab 2: PR 记录
        self.pr_table = PRTableView()
        self.pr_table.log_signal.connect(self.log_signal.emit)
        self.tabs.addTab(self.pr_table, tr("📋 PR 记录"))

        # Tab 3: PR 检视
        self.pr_review_panel = PRReviewPanel()
        self.pr_review_panel.log_signal.connect(self.log_signal.emit)
        self.tabs.addTab(self.pr_review_panel, tr("🔍 PR 检视"))

        # Tab 4: 运行产出（原右半区：@OUTPUT 概览）
        output_wrap = QWidget()
        output_layout = QVBoxLayout(output_wrap)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.setSpacing(4)
        output_layout.addWidget(QLabel(tr("项目产出概览")))
        self.output_preview = MarkdownPreview()
        bind_preview_links(self.output_preview, self.tabs)
        self.output_preview.set_project_path("")
        output_layout.addWidget(self.output_preview, 1)
        self.tabs.addTab(output_wrap, tr("🚀 运行产出"))

        layout.addWidget(self.tabs, 1)

        # PR 抓取链
        self._loader = PrLoader(self)
        self._loader.log_signal.connect(self.log_signal.emit)
        self._loader.status_changed.connect(self.status_changed.emit)
        self._loader.prs_ready.connect(self._on_prs_ready)

    # ------------------------------------------------------------------
    # hub 广播接口
    # ------------------------------------------------------------------
    def set_project(self, project_dir: str, project_name: str) -> None:
        """项目切换：PR 抓取 + 运行产出 + 产物文档，三路刷新"""
        self._project_dir = project_dir or ""
        self._project_name = project_name or ""
        self.btn_ai.setEnabled(bool(self._project_dir and self._ai_runner))
        self.pr_review_panel.set_project_path(self._project_dir)
        self.output_preview.set_project_path(self._project_dir)

        schedule_path = os.path.join(project_dir, ".worknode", "schedule.md") if project_dir else ""
        self.doc_page.set_project(self._project_dir, project_name)
        if schedule_path:
            self._loader.start(project_name, schedule_path)
            self._load_outputs(project_name, schedule_path)

    # ------------------------------------------------------------------
    # PR 数据落位
    # ------------------------------------------------------------------
    def _on_prs_ready(self, prs: list) -> None:
        """PrLoader 数据更新：表格 + 检视面板"""
        self.pr_table.set_prs(prs)
        if prs:
            # 原 _update_pr_review_panel 的 dict 装配
            pr_list = [
                {
                    "number": pr.number,
                    "title": pr.title or pr.raw_line,
                    "url": pr.url,
                    "owner": pr.owner,
                    "repo": pr.repo,
                }
                for pr in prs
            ]
            self.pr_review_panel.set_project(self._project_name, pr_list)
        else:
            self.pr_review_panel.clear()

    # ------------------------------------------------------------------
    # 运行产出（原 _load_outputs 整段搬移）
    # ------------------------------------------------------------------
    def _load_outputs(self, project_name: str, schedule_path: str) -> None:
        """加载项目产出概览到 MarkdownPreview"""
        try:
            # 设置项目路径为项目根目录（.worknode 的父目录），
            # 让 @OUTPUT 中的相对路径能正确解析
            self.output_preview.set_project_path(os.path.dirname(os.path.dirname(schedule_path)))

            outputs_md = extract_outputs_from_schedule(schedule_path)
            if outputs_md:
                self.output_preview.set_markdown(outputs_md)
            else:
                self.output_preview.set_markdown(f"*项目 '{project_name}' 暂无产出记录*")
        except Exception as e:
            self.log_signal.emit(f"加载产出概览失败: {e}\n")
            self.output_preview.set_markdown(f"*加载产出概览失败: {e}*")
