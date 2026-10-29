"""Source-owned AI output windows. Hiding a window never stops its runs."""
import json
import logging
from hashlib import sha256
from pathlib import Path
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton
from ui.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links

_managers = {}


def manager_for(root):
    key = str(Path(root).resolve())
    if key not in _managers:
        _managers[key] = SourceAnalysis(key)
    return _managers[key]


class SourceAnalysis:
    def __init__(self, root, preview_factory=None):
        self.root = root
        self.folder = Path(root) / '.worknode/source-analysis'
        self.factory = preview_factory or MarkdownPreview
        self.windows = {}
        try:
            self.aliases = json.loads((self.folder/'index.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.aliases = {}
        if not isinstance(self.aliases, dict):
            self.aliases = {}

    def target(self, owner, title='', aliases=()):
        identity = self.aliases.get(owner, sha256(owner.encode()).hexdigest())
        if not isinstance(identity, str) or len(identity) != 64 or any(c not in '0123456789abcdef' for c in identity):
            raise ValueError('分析记录索引无效')
        self.folder.mkdir(parents=True, exist_ok=True)
        changed = False
        for key in (owner, *aliases):
            if self.aliases.get(key) != identity:
                self.aliases[key] = identity
                changed = True
        if changed:
            temp = self.folder/'index.tmp'
            temp.write_text(json.dumps(self.aliases, ensure_ascii=False), encoding='utf-8')
            temp.replace(self.folder/'index.json')
        if identity not in self.windows:
            dialog = QDialog()
            dialog.setWindowTitle('查看AI分析 · ' + (title or '任务分析'))
            dialog.resize(1000, 760)
            layout = QVBoxLayout(dialog)
            label = QLabel('分析过程独立保存在当前任务下，关闭窗口不会停止执行。')
            label.setWordWrap(True)
            layout.addWidget(label)
            view = self.factory()
            bind_preview_links(view)
            view.set_project_path(self.root)
            view._source_analysis_path = str(self.folder / (identity + '.md'))
            view._source_analysis_dialog = dialog
            view._source_analysis_runs = {}
            try:
                text = Path(view._source_analysis_path).read_text(encoding='utf-8')
            except OSError:
                text = ''
                parts = json.loads(owner)
                if parts[0] == 'card':
                    from ui.pending_card_analysis import analysis_markdown
                    text = analysis_markdown(self.root, parts[1])
                    Path(view._source_analysis_path).write_text(text + '\n\n', encoding='utf-8')
            view.set_markdown(text)
            layout.addWidget(view, 1)
            stop = QPushButton('停止此处正在进行的分析')
            def cancel():
                if getattr(view, '_source_analysis_stopping', False):
                    return
                from core.ai_module import request_stop_claude, stop_claude
                from core.ai_module.client import run_client_key
                from utils.async_worker import run_cpu
                # Capture before halting the scheduler: finished callbacks can unregister runs.
                keys = [run_client_key(workspace, rid)
                        for rid, workspace in list(view._source_analysis_runs.items())]
                view._source_analysis_stopping = True
                stop.setEnabled(False)
                stop.setText('正在停止此处分析…')
                for key in keys:
                    request_stop_claude(key)  # Cancellation flag and interrupt take effect now.
                handler = getattr(view, '_source_analysis_cancel', None)
                try:
                    if handler is not None:
                        handler()  # Stop queued nodes as well as the currently running client.
                except Exception:
                    logging.getLogger(__name__).exception('停止分析调度失败；仍继续停止当前 AI 客户端')
                finally:
                    def finished(_=None):
                        view._source_analysis_stopping = False
                        stop.setEnabled(True)
                        stop.setText('停止此处正在进行的分析')
                    view._stop_worker = run_cpu(
                        lambda: [stop_claude(key) for key in keys], finished, finished)
            stop.clicked.connect(cancel)
            layout.addWidget(stop)
            self.windows[identity] = (dialog, view)
        if title:
            self.windows[identity][0].setWindowTitle('查看AI分析 · ' + title)
        return self.windows[identity][1]

    def append(self, owner, text):
        target = self.target(owner)
        marker = target.set_active_run('') if hasattr(target, 'set_active_run') else ''
        with open(target._source_analysis_path, 'a', encoding='utf-8') as stream:
            stream.write(marker + text)
        target.append_markdown(text)

    def show(self, owner):
        target = self.target(owner)
        dialog = target._source_analysis_dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()
        return target
