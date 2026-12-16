"""「按模板生成」对话框：各文档页共用的入口（2026-12-08 取代原来的「按模板生成文件」页）。

一次勾选多个模板文件，每个模板生成一个输出文件，全部放产出目录（默认 ``<项目>/output``，
可在这里改）；任务要求对这一批文件生效。模板在后台读取（``inspect_template``：Word / PPT /
Excel 文件解析要一点时间），全部读完才能生成。点「下一步」只是定下任务清单，AI 参数和补充要求
在页面随后弹出的「AI 协助」窗口里给；两步里任何一步取消都不发任务。
"""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import (
    QDialog, QDialogButtonBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidgetItem,
    QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from core.documents.file_templates import CONVERSIONS, FILE_FILTER, FORMATS, FileTemplate, inspect_template
from core.documents.template_outputs import list_outputs
from core.documents.template_tasks import TemplateJob, output_name, plan_jobs
from core.project.product_settings import product_output_dir, save_product_settings
from ui.widgets.checkable_file_list import CheckableFileList
from ui.work_products.document_directories import DocumentDirectoriesPicker
from utils.async_worker import run_cpu

READING = '读取中…'
#: 能当模板的文件后缀（小写）
TEMPLATE_SUFFIXES = frozenset(str(suffix).lower() for suffix in FORMATS | CONVERSIONS.keys())


class TemplateGenerateDialog(QDialog):
    """勾选模板 → 填任务要求 → ``jobs()`` / ``instruction()`` 交给页面去跑。"""

    output_dir_changed = pyqtSignal(str)   # 参数是项目目录：产出目录改了，文档页要刷新清单

    def __init__(self, project_dir, parent=None, *, inspect=inspect_template, worker=run_cpu):
        super().__init__(parent)
        self.project_dir = str(project_dir)
        self._inspect, self._worker = inspect, worker
        self._templates: dict[str, FileTemplate] = {}   # 已读好的模板（路径 → FileTemplate）
        self._errors: dict[str, str] = {}               # 读取失败的模板（路径 → 原因）
        self._reading: set[str] = set()
        self._added: list[str] = []                     # 用「添加文件…」选进来的、不在模板目录里的文件
        self._jobs: tuple[TemplateJob, ...] = ()
        self.setWindowTitle(tr('按模板生成文件'))
        self.resize(860, 600)
        self.setMinimumSize(640, 480)
        layout = QVBoxLayout(self)
        hint = QLabel(tr('勾选要参考的模板文件：每个模板生成一个新文件，任务要求对这一批文件都生效。'
                      '生成时保留原模板；生成的新文件可以在本页打开和修改。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)

        body = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(body, 1)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel(tr('模板文件（模板目录当前层的文件；别处的用「添加文件…」选）')))
        self.file_list = CheckableFileList()
        self.file_list.checked_paths_changed.connect(self._sync_summary)
        left_layout.addWidget(self.file_list, 1)
        source_row = QHBoxLayout()
        self.directory_picker = DocumentDirectoriesPicker(scope='templates')
        source_row.addWidget(self.directory_picker)
        self.add_button = QPushButton(tr('添加文件…'))
        self.add_button.setToolTip(tr('从任意位置选模板文件，不必先加进模板目录'))
        self.add_button.clicked.connect(self._add_files)
        source_row.addWidget(self.add_button, 0, Qt.AlignmentFlag.AlignTop)
        left_layout.addLayout(source_row)
        body.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.addWidget(QLabel(tr('产出目录（生成的新文件放这里；是项目设置，需求 / 设计 / 产物文档也在它下面）')))
        output_row = QHBoxLayout()
        self.output_path = QLineEdit()
        self.output_path.setReadOnly(True)
        output_row.addWidget(self.output_path, 1)
        self.output_button = QPushButton(tr('更改…'))
        self.output_button.clicked.connect(self._choose_output)
        output_row.addWidget(self.output_button)
        right_layout.addLayout(output_row)
        right_layout.addWidget(QLabel(tr('将生成的文件')))
        self.summary = QLabel(tr('还没有勾选模板。'))
        self.summary.setObjectName('mutedText')
        self.summary.setWordWrap(True)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        right_layout.addWidget(self.summary, 1)
        right_layout.addWidget(QLabel(tr('任务要求（这一批文件共用；也可以稍后在 AI 协助窗口里补充）')))
        self.instructions = QPlainTextEdit()
        self.instructions.setMinimumHeight(120)
        right_layout.addWidget(self.instructions, 1)
        self.error = QLabel('')
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        right_layout.addWidget(self.error)
        body.addWidget(right)
        body.setStretchFactor(0, 1)
        body.setStretchFactor(1, 1)

        buttons = QDialogButtonBox()
        self.generate_button = buttons.addButton(tr('下一步：AI 生成'), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr('取消'), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.directory_picker.set_project(self.project_dir)
        self.directory_picker.changed.connect(lambda _project: self.reload())
        self.reload()
        self._show_output()

    # ------------------------------------------------------------------ 模板清单
    def reload(self):
        """模板目录里的文件 + 添加过的文件；已经勾选的保持勾选。"""
        listed = [str(path) for path in list_outputs(self.project_dir)] + self._added
        blocked = self.file_list.blockSignals(True)
        try:
            self.file_list.clear()
            for path in sorted(dict.fromkeys(listed), key=str.casefold):
                if Path(path).suffix.lower() not in TEMPLATE_SUFFIXES or not Path(path).is_file():
                    continue
                try:
                    label = str(Path(path).relative_to(Path(self.project_dir).resolve()))
                except ValueError:
                    label = path
                item = QListWidgetItem(label)
                item.setToolTip(path)
                item.setData(Qt.ItemDataRole.UserRole, str(path))
                self.file_list.addItem(item)
        finally:
            self.file_list.blockSignals(blocked)
        self.file_list.finish_reload()
        self._sync_summary()

    def _add_files(self):
        paths, _filter = QFileDialog.getOpenFileNames(self, tr('选择模板文件'), self.project_dir, FILE_FILTER)
        self._added += [path for path in paths if path not in self._added]
        self.reload()
        self.file_list.set_checked_paths([*self.file_list.checked_paths(), *paths])
        self._sync_summary()

    def _sync_summary(self):
        """右列的「将生成的文件」；新勾选的模板开始后台读取，取消勾选的丢掉读好的内容。"""
        checked = self.file_list.checked_paths()
        for path in checked:
            if path in self._templates or path in self._errors or path in self._reading:
                continue
            self._reading.add(path)
            def done(template, path=path):
                self._reading.discard(path)
                self._templates[path] = template
                self._sync_summary()
            def failed(problem, path=path):
                self._reading.discard(path)
                self._errors[path] = str(problem)
                self._sync_summary()
            self._worker(lambda path=path: self._inspect(path), done, failed)
        for path in [path for path in [*self._templates, *self._errors] if path not in checked]:
            self._templates.pop(path, None)
            self._errors.pop(path, None)
        lines = []
        for path in checked:
            template = self._templates.get(path)
            if template is not None:
                lines.append(f'{output_name(template.path, template.extension)}　（{len(template.fields)} 个位置）')
            elif path in self._errors:
                lines.append(f'{Path(path).name}　读取失败：{self._errors[path]}')
            else:
                lines.append(f'{Path(path).name}　{READING}')
        self.summary.setText('\n'.join(lines) if lines else tr('还没有勾选模板。'))
        ready = bool(checked) and all(path in self._templates for path in checked)
        self.generate_button.setEnabled(ready)
        self.generate_button.setToolTip(
            '' if ready else '勾选的模板都读取成功后才能生成' if checked else '先勾选模板文件')

    # ------------------------------------------------------------------ 产出目录
    def _show_output(self):
        self.output_path.setText(product_output_dir(self.project_dir))
        self.output_path.setToolTip(self.output_path.text())   # 路径太长时输入框只看得到末尾，完整的放悬浮提示

    def _choose_output(self):
        path = QFileDialog.getExistingDirectory(self, tr('选择产出目录'), product_output_dir(self.project_dir))
        if not path:
            return
        try:
            save_product_settings(self.project_dir, output_dir=path)
        except (OSError, ValueError) as problem:
            self.error.setText('产出目录未保存：' + str(problem))
            return
        self.error.setText('')
        self._show_output()
        self.output_dir_changed.emit(self.project_dir)

    # ------------------------------------------------------------------ 结果
    def _accept(self):
        try:
            self._jobs = plan_jobs([self._templates[path] for path in self.file_list.checked_paths()],
                                   product_output_dir(self.project_dir))
        except ValueError as problem:
            self.error.setText(str(problem))
            return
        self.accept()

    def jobs(self) -> tuple[TemplateJob, ...]:
        """要执行的生成任务（对话框被接受后才有）。"""
        return self._jobs

    def instruction(self) -> str:
        return self.instructions.toPlainText()
