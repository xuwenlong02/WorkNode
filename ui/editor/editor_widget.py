"""Monaco Editor 控件

基于 qtmonaco 的 Monaco Editor 封装。
直接使用 qtmonaco.Monaco 类，通过其 connector API 进行通信。
"""

import os
import json

from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import QEvent, pyqtSignal, Qt

# 导入 qtmonaco
from qtmonaco import Monaco
from core.documents.working_copy import document_uri


class EditorWidget(QWidget):
    """Monaco Editor 控件

    基于 qtmonaco.Monaco 的封装，提供文件打开、内容获取等功能。
    """

    # 信号
    file_saved = pyqtSignal(str, str)  # (path, content)
    content_changed = pyqtSignal(str, str)  # (path, content)
    cursor_position_changed = pyqtSignal(str, int, int)  # (path, line, column)
    save_requested = pyqtSignal()  # 用户按 Ctrl+S（Monaco 内按键）：请求宿主保存（保存逻辑在宿主）

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_file: str = ""
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 创建 Monaco 编辑器
        self._monaco = Monaco(parent=self)
        self._monaco.setSizePolicy(
            self._monaco.sizePolicy().Policy.Expanding,
            self._monaco.sizePolicy().Policy.Expanding
        )
        layout.addWidget(self._monaco)

        # 连接信号
        self._monaco.text_changed.connect(self._on_text_changed)
        self._monaco.initialized.connect(self._install_menu_icons)

        # Monaco 是 QWebEngineView：接受 ShortcutOverride 后宿主的 QShortcut
        # 收不到 Ctrl+S（qtmonaco 页面内也无保存绑定），须在控件层拦截——
        # MarkdownPreview 同款 eventFilter 模式，见 eventFilter
        self._monaco.installEventFilter(self)

    def _install_menu_icons(self):
        from ui.components.menu_icons import monaco_menu_icons_script
        self._monaco.page().runJavaScript(monaco_menu_icons_script())

    def eventFilter(self, obj, event) -> bool:
        """拦截 Monaco（QWebEngineView）上的 Ctrl+S → 发 save_requested 交宿主保存。"""
        if obj is self._monaco and event.type() == QEvent.Type.KeyPress:
            if (event.key() == Qt.Key.Key_S
                    and event.modifiers() == Qt.KeyboardModifier.ControlModifier):
                self.save_requested.emit()
                return True
        return super().eventFilter(obj, event)

    def _on_text_changed(self, text: str):
        """处理编辑器内容变化"""
        self.content_changed.emit(self._current_file, text)

    def open_file(self, path: str, content: str = "", language: str = "") -> None:
        """在编辑器中打开文件"""
        self._current_file = path
        if not language:
            language = self._detect_language(path)

        # 设置编辑器内容
        self._monaco.set_text(content, language=language, uri=document_uri(path))


    def reload_file(self, path: str, content: str) -> None:
        """重新加载文件内容（AI 修改后热刷新）"""
        if self._current_file == path:
            self._monaco.set_text(content, language=self._detect_language(path), uri=document_uri(path))

    def go_to(self, line: int, column: int = 1):
        self._monaco.set_cursor(max(1, line), max(1, column), move_to_position="center")
        self._monaco.setFocus()

    def show_diff(self, original: str, modified: str, path: str):
        self._monaco.open_diffs(original, modified, language=self._detect_language(path))
        self._monaco.set_readonly(True)

    def editor_action(self, action: str):
        if action not in {"actions.find", "editor.action.startFindReplaceAction", "editor.action.formatDocument"}:
            raise ValueError("Unsupported editor action")
        self._monaco.page().runJavaScript(
            "if(window.qtmonaco) window.qtmonaco.editor.getAction(" + json.dumps(action) + ").run();")

    def set_word_wrap(self, enabled: bool):
        self._monaco._connector.send("update_editor_options", {"wordWrap": "on" if enabled else "off"})

    def set_problems(self, problems):
        markers = [{"startLineNumber": p.line, "startColumn": p.column,
                    "endLineNumber": p.line, "endColumn": p.column + 1,
                    "message": p.message, "severity": 8 if p.severity == "error" else 4}
                   for p in problems]
        self._monaco.page().runJavaScript("if(window.qtmonaco){const q=window.qtmonaco;"
            "if(q.editor.getModel())q.monaco.editor.setModelMarkers(q.editor.getModel(),'worknode-python',"
            + json.dumps(markers, ensure_ascii=True) + ");}")

    def get_content(self) -> str:
        """获取当前编辑器内容"""
        return self._monaco.get_text()

    def get_current_file(self) -> str:
        """获取当前打开的文件路径"""
        return self._current_file

    @staticmethod
    def _detect_language(path: str) -> str:
        """根据文件扩展名检测语言"""
        ext_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescriptreact',
            '.jsx': 'javascriptreact',
            '.html': 'html',
            '.css': 'css',
            '.scss': 'scss',
            '.less': 'less',
            '.json': 'json',
            '.xml': 'xml',
            '.md': 'markdown',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'cpp',
            '.hpp': 'cpp',
            '.java': 'java',
            '.go': 'go',
            '.rs': 'rust',
            '.php': 'php',
            '.rb': 'ruby',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.scala': 'scala',
            '.r': 'r',
            '.sql': 'sql',
            '.sh': 'shell',
            '.bash': 'shell',
            '.ps1': 'powershell',
            '.dockerfile': 'dockerfile',
            '.yaml': 'yaml',
            '.yml': 'yaml',
            '.toml': 'toml',
            '.ini': 'ini',
            '.cfg': 'ini',
            '.conf': 'ini',
            '.vue': 'vue',
            '.dart': 'dart',
            '.lua': 'lua',
            '.perl': 'perl',
            '.pl': 'perl',
            '.clj': 'clojure',
            '.cljs': 'clojure',
            '.coffee': 'coffeescript',
            '.elm': 'elm',
            '.erl': 'erlang',
            '.fs': 'fsharp',
            '.fsx': 'fsharp',
            '.groovy': 'groovy',
            '.hs': 'haskell',
            '.jl': 'julia',
            '.ml': 'ocaml',
            '.nim': 'nim',
            '.pas': 'pascal',
            '.pp': 'pascal',
            '.proto': 'protobuf',
            '.rkt': 'racket',
            '.sol': 'solidity',
            '.tcl': 'tcl',
            '.v': 'verilog',
            '.vhdl': 'vhdl',
            '.zig': 'zig',
        }
        ext = os.path.splitext(path)[1].lower()
        return ext_map.get(ext, 'plaintext')
