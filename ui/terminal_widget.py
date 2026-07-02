"""终端控件 - 支持 PowerShell 和 WSL"""

import os
import re

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QPlainTextEdit,
    QSizePolicy, QListWidget, QListWidgetItem,
)
from PyQt6.QtCore import Qt, QProcess, pyqtSlot, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor, QGuiApplication


class TerminalWidget(QWidget):
    """
    通用终端控件，支持 PowerShell 和 WSL。
    用户直接在输出区域输入命令，效果类似真实终端。
    """

    # 信号：命令执行完成（命令文本，结果文件路径）
    command_finished = pyqtSignal(str, str)

    def __init__(self, name: str, program: str, args: list[str] = None, parent=None):
        super().__init__(parent)
        self.name = name
        self.program = program
        self.args = args or []
        self.process: QProcess | None = None
        self._prompt_shown = False
        # Tab 补全相关
        self._completer_popup: QListWidget | None = None
        self._completer_candidates: list[str] = []
        self._completer_index = -1
        self._completer_prefix = ""
        self._completer_word_start = 0
        self._is_wsl = (name == "WSL")
        # WSL 当前工作目录（用于本地文件补全）
        self._current_wsl_cwd = "/mnt/e/work"
        # 命令补全缓存（避免每次补全都启动 wsl.exe）
        self._cached_wsl_commands: list[str] | None = None
        # 命令缓存最后尝试时间（失败后 30s 内不重试）
        self._cmd_cache_last_attempt = 0
        # 路径转换缓存（避免每次补全都启动 wsl.exe wslpath）
        self._wsl_path_cache: dict[str, str] = {}
        # 命令执行结果保存相关
        self._last_command: str = ""
        self._command_output_buffer: list[str] = []
        self._is_collecting_output: bool = False
        self._save_output_enabled: bool = False  # 只有程序内部执行时才保存输出
        self._project_path: str = ""
        self._step_title: str = ""
        # 命令历史
        self._command_history: list[str] = []
        self._history_index: int = -1
        self._history_temp_buffer: str = ""
        self._init_ui()
        self._init_process()

    # ---------- UI 初始化 ----------
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        # 输出区域（可编辑，用于模拟终端输入）
        self.output = QPlainTextEdit(self)
        self.output.setFont(QFont("Consolas", 10))
        self.output.setStyleSheet(
            "background-color: #1e1e1e; color: #d4d4d4;"
        )
        self.output.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # 安装事件过滤器，拦截键盘输入
        self.output.installEventFilter(self)
        layout.addWidget(self.output)

        # 记录当前输入行的起始位置
        self._input_start_pos = 0
        # 当前输入的缓冲区
        self._input_buffer = ""

        # 鼠标事件：只在非选择模式下强制光标位置
        # 允许用户框选文本进行复制

    # ---------- 事件过滤器 ----------
    def eventFilter(self, obj, event):
        """拦截键盘事件，实现终端式输入。

        支持复制/粘贴、命令历史、终端式输入。
        """
        if obj is self.output and event.type() == event.Type.KeyPress:
            key_event = event
            key = key_event.key()
            modifiers = key_event.modifiers()

            # Ctrl+Shift+C / Ctrl+Insert: 复制选中的文本
            if (key == Qt.Key.Key_C and modifiers == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)) or \
               (key == Qt.Key.Key_Insert and modifiers == Qt.KeyboardModifier.ControlModifier):
                self.output.copy()
                return True

            # Ctrl+Shift+V / Shift+Insert: 粘贴
            if (key == Qt.Key.Key_V and modifiers == (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)) or \
               (key == Qt.Key.Key_Insert and modifiers == Qt.KeyboardModifier.ShiftModifier):
                clipboard = QGuiApplication.clipboard()
                text = clipboard.text()
                if text:
                    for ch in text:
                        self._insert_input_char(ch)
                return True

            # Ctrl+C: 如果有选中文本则复制，否则终止当前进程
            if key == Qt.Key.Key_C and modifiers == Qt.KeyboardModifier.ControlModifier:
                if self.output.textCursor().hasSelection():
                    self.output.copy()
                else:
                    if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
                        self._append_output("^C\n")
                        self.process.terminate()
                return True

            # Ctrl+Z: 发送挂起信号（PowerShell/WSL 中暂停前台进程）
            if key == Qt.Key.Key_Z and modifiers == Qt.KeyboardModifier.ControlModifier:
                if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
                    self._append_output("^Z\n")
                    # 发送 Ctrl+Z 字符到进程（ASCII 26 = SUB/EOF）
                    self.process.write(b'\x1a')
                return True

            # Ctrl+A: 全选（只选输入区域）
            if key == Qt.Key.Key_A and modifiers == Qt.KeyboardModifier.ControlModifier:
                cursor = self.output.textCursor()
                cursor.setPosition(self._clamp_pos(self._input_start_pos))
                cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
                self.output.setTextCursor(cursor)
                return True

            # Enter/Return 执行命令（如果有补全候选，先确认补全）
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self._is_wsl and self._completer_candidates:
                    self._apply_completion()
                    return True
                self._execute_command()
                return True

            # Backspace 删除前一个字符
            if key == Qt.Key.Key_Backspace:
                cursor = self.output.textCursor()
                if cursor.position() > self._input_start_pos:
                    cursor.movePosition(QTextCursor.MoveOperation.PreviousCharacter, QTextCursor.MoveMode.KeepAnchor)
                    cursor.removeSelectedText()
                    self._input_buffer = self._input_buffer[:-1]
                return True

            # Delete 删除后一个字符
            if key == Qt.Key.Key_Delete:
                cursor = self.output.textCursor()
                if cursor.position() >= self._input_start_pos:
                    cursor.movePosition(QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor)
                    cursor.removeSelectedText()
                    # 重新计算缓冲区
                    self._recalc_input_buffer()
                return True

            # 方向键处理（只在输入区域有效）
            if key == Qt.Key.Key_Left:
                cursor = self.output.textCursor()
                if cursor.position() > self._input_start_pos:
                    cursor.movePosition(QTextCursor.MoveOperation.PreviousCharacter)
                    self.output.setTextCursor(cursor)
                return True

            if key == Qt.Key.Key_Right:
                cursor = self.output.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)
                self.output.setTextCursor(cursor)
                return True

            # Home 移动到行首
            if key == Qt.Key.Key_Home:
                cursor = self.output.textCursor()
                cursor.setPosition(self._clamp_pos(self._input_start_pos))
                self.output.setTextCursor(cursor)
                return True

            # End 移动到行尾
            if key == Qt.Key.Key_End:
                cursor = self.output.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
                self.output.setTextCursor(cursor)
                return True

            # Tab 补全（WSL 智能提示，PowerShell 插入空格）
            if key == Qt.Key.Key_Tab:
                if modifiers == Qt.KeyboardModifier.ShiftModifier:
                    # Shift+Tab 反向循环补全（必须在普通 Tab 之前检查）
                    if self._is_wsl and self._completer_candidates:
                        self._cycle_completer(-1)
                        return True
                elif modifiers == Qt.KeyboardModifier.NoModifier:
                    if self._is_wsl:
                        if self._completer_candidates:
                            self._cycle_completer(1)
                        else:
                            self._trigger_tab_completion()
                        return True
                    else:
                        self._insert_input_char("    ")
                        return True

            # 上下箭头：命令历史或补全候选循环
            if key == Qt.Key.Key_Up:
                if self._is_wsl and self._completer_candidates:
                    self._cycle_completer(-1)
                    return True
                # 命令历史：上一条
                self._history_navigate(-1)
                return True

            if key == Qt.Key.Key_Down:
                if self._is_wsl and self._completer_candidates:
                    self._cycle_completer(1)
                    return True
                # 命令历史：下一条
                self._history_navigate(1)
                return True

            # 普通字符输入（如果有补全候选，先取消补全）
            if key_event.text() and not modifiers & (
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.MetaModifier
            ):
                # 确保光标在输入区域内
                cursor = self.output.textCursor()
                if cursor.position() < self._input_start_pos:
                    cursor.movePosition(QTextCursor.MoveOperation.End)
                    self.output.setTextCursor(cursor)
                if self._is_wsl and self._completer_candidates:
                    self._hide_completer_popup()
                self._insert_input_char(key_event.text())
                return True

            # 其他按键忽略
            return True

        return super().eventFilter(obj, event)

    # ---------- Tab 补全相关 ----------
    def _get_word_under_cursor(self) -> tuple[str, int]:
        """获取光标所在位置的完整单词及其在 _input_buffer 中的起始位置"""
        # 先确保缓冲区与显示内容同步
        self._recalc_input_buffer()
        if not self._input_buffer:
            return "", 0
        buf = self._input_buffer
        # 光标在 _input_buffer 中的相对位置
        cursor = self.output.textCursor()
        rel_pos = cursor.position() - self._input_start_pos
        rel_pos = max(0, min(rel_pos, len(buf)))
        # 找当前单词的起始位置（向前找）
        start = rel_pos
        while start > 0 and buf[start - 1] not in ' \t|&;<>()$`"\\':
            start -= 1
        # 找当前单词的结束位置（向后找）
        end = rel_pos
        while end < len(buf) and buf[end] not in ' \t|&;<>()$`"\\':
            end += 1
        word = buf[start:end]
        return word, start

    def _trigger_tab_completion(self):
        """触发 WSL bash 的 Tab 补全（本地实现，不依赖 bash compgen）"""
        # 确保缓冲区同步
        self._recalc_input_buffer()
        word, word_start = self._get_word_under_cursor()
        if not word:
            return
        self._completer_prefix = word
        self._completer_word_start = word_start
        self._completer_candidates = []
        self._completer_index = -1

        # 判断是否是第一个单词（命令补全）
        first_space = self._input_buffer.find(' ')
        is_command = (first_space == -1) or (word_start < first_space)

        if is_command:
            candidates = self._get_local_command_completions(word)
        else:
            candidates = self._get_local_file_completions(word)

        if not candidates:
            return

        # 只有一个候选时直接补齐
        if len(candidates) == 1:
            self._apply_completion(candidates[0])
            return

        # 多个候选时：先尝试最长公共前缀补齐
        common_prefix = self._get_common_prefix(candidates)
        if common_prefix and common_prefix != word:
            # 有更长公共前缀，直接补齐到最长公共前缀
            self._apply_completion(common_prefix)
            return

        # 没有更长公共前缀：在控制台输出候选列表（类似 bash 的 tab 补全行为）
        self._show_candidates_in_console(candidates, is_command)

    def _get_common_prefix(self, candidates: list[str]) -> str:
        """获取候选列表的最长公共前缀"""
        if not candidates:
            return ""
        prefix = candidates[0]
        for candidate in candidates[1:]:
            # 逐个字符比较，缩短公共前缀
            i = 0
            while i < len(prefix) and i < len(candidate) and prefix[i] == candidate[i]:
                i += 1
            prefix = prefix[:i]
            if not prefix:
                break
        return prefix

    def _show_candidates_in_console(self, candidates: list[str], is_command: bool):
        """在控制台输出候选列表，并重新显示当前输入行"""
        # 隐藏弹窗（如果有）
        self._hide_completer_popup()

        # 在控制台输出候选列表
        self._append_output("\n")
        if is_command:
            self._append_output("  ".join(candidates) + "\n")
        else:
            # 文件补全：每行显示一个
            for cand in candidates:
                self._append_output(cand + "\n")

        # 重新显示当前输入行（提示符 + 已输入内容）
        current_input = self._input_buffer
        self._append_output(current_input)
        self._input_start_pos = self.output.textCursor().position() - len(current_input)

        # 光标移到行尾
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
        self.output.setTextCursor(cursor)

    def _on_mouse_press(self, event):
        """鼠标点击事件：允许选择文本，点击后如果开始输入则光标回到输入区域末尾"""
        # 调用原始的 mousePressEvent，允许正常选择文本
        QPlainTextEdit.mousePressEvent(self.output, event)
        # 如果点击位置在输入区域下方，强制光标回到输入区域
        cursor = self.output.textCursor()
        if cursor.position() < self._input_start_pos:
            # 只有在不是选择模式时才强制回到输入区
            if not cursor.hasSelection():
                cursor.setPosition(self._clamp_pos(self._input_start_pos))
                self.output.setTextCursor(cursor)

    def _on_mouse_double_click(self, event):
        """鼠标双击事件：允许选择文本"""
        # 调用原始的 mouseDoubleClickEvent
        QPlainTextEdit.mouseDoubleClickEvent(self.output, event)

    def _get_local_file_completions(self, prefix: str) -> list[str]:
        """获取当前工作目录下匹配 prefix 的文件/目录名（本地实现）"""
        # 确定搜索目录和匹配模式
        if '/' in prefix:
            base_dir = os.path.dirname(prefix) or '.'
            search_prefix = os.path.basename(prefix)
        else:
            base_dir = '.'
            search_prefix = prefix

        # 如果 base_dir 是相对路径（如 . 或 ./xxx），需要基于当前 WSL 工作目录
        # _current_wsl_cwd 是从 bash 提示符中提取的当前工作目录
        if not base_dir.startswith('/'):
            base_dir = os.path.join(self._current_wsl_cwd, base_dir)

        # 规范化路径（去除 . 和 ..）
        # 注意：os.path.normpath 是 Windows 风格的，对于 WSL 路径需要手动处理
        parts = base_dir.split('/')
        normalized_parts = []
        for part in parts:
            if part == '..':
                if normalized_parts and normalized_parts[-1] != '':
                    normalized_parts.pop()
            elif part and part != '.':
                normalized_parts.append(part)
        base_dir = '/' + '/'.join(normalized_parts) if normalized_parts else '/'

        # 将 WSL 路径转换为 Windows 路径以便 Python 可以访问
        win_base = self._wsl_to_win_path(base_dir)
        if not win_base or not os.path.isdir(win_base):
            return []

        completions = []
        try:
            for name in os.listdir(win_base):
                if name.startswith(search_prefix):
                    full_path = os.path.join(win_base, name)
                    if os.path.isdir(full_path):
                        name += '/'
                    completions.append(name)
        except OSError:
            pass
        return sorted(set(completions))

    def _get_local_command_completions(self, prefix: str) -> list[str]:
        """获取 WSL 中匹配 prefix 的 Linux 命令。

        首次调用时通过 wsl.exe compgen 加载并缓存完整命令列表。
        若加载失败，10 秒后自动重试（避免因 WSL 未就绪导致永久失效）。
        同时提供常见命令作为回退，确保即使 WSL 不可用也有基本补全。
        """
        import subprocess
        import time

        now = time.time()
        # 缓存为空或需要重试时，重新加载
        if self._cached_wsl_commands is None or (
            not self._cached_wsl_commands
            and now - self._cmd_cache_last_attempt > 10
        ):
            self._cmd_cache_last_attempt = now
            try:
                result = subprocess.run(
                    ["wsl.exe", "bash", "-c", "compgen -abck | sort -u"],
                    capture_output=True, text=True, timeout=5,
                )
                if result.returncode == 0 and result.stdout:
                    self._cached_wsl_commands = sorted(set(
                        line.strip() for line in result.stdout.splitlines() if line.strip()
                    ))
                else:
                    self._cached_wsl_commands = []
            except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
                self._cached_wsl_commands = []

        # 从缓存中匹配
        commands = self._cached_wsl_commands if self._cached_wsl_commands else []
        if not commands:
            # 回退：提供常见 Linux 命令
            commands = self._get_fallback_commands()
        return [cmd for cmd in commands if cmd.startswith(prefix)][:20]

    def _get_fallback_commands(self) -> list[str]:
        """返回常见 Linux 命令列表（当 WSL compgen 不可用时作为回退）"""
        return sorted([
            "ls", "cd", "pwd", "cat", "grep", "find", "echo", "mkdir", "rm",
            "cp", "mv", "touch", "chmod", "chown", "ps", "top", "kill", "tar",
            "zip", "unzip", "git", "ssh", "curl", "wget", "python", "python3",
            "node", "npm", "vim", "nano", "less", "more", "head", "tail",
            "awk", "sed", "sort", "uniq", "wc", "diff", "patch", "make",
            "gcc", "g++", "go", "rustc", "cargo", "docker", "kubectl",
            "apt", "yum", "pacman", "brew", "pip", "pip3", "conda",
            "bash", "zsh", "fish", "sh", "tmux", "screen", "htop", "df",
            "du", "free", "uptime", "uname", "whoami", "id", "groups",
            "which", "whereis", "locate", "man", "info", "help", "exit",
            "clear", "history", "alias", "export", "source", "sudo", "su",
        ])

    def _wsl_to_win_path(self, wsl_path: str) -> str:
        """将 WSL 路径转换为 Windows 路径格式。

        /mnt/x/ 路径直接转换（快速），其他路径使用缓存或 wslpath 转换。
        对于非 /mnt/ 的绝对路径，尝试基于当前 cwd 的驱动器推导作为回退。
        """
        import subprocess

        if not wsl_path:
            return ""

        # 匹配 /mnt/x/... 格式（快速路径，无需启动 wsl.exe）
        match = re.match(r'^/mnt/([a-z])/(.*)$', wsl_path)
        if match:
            drive = match.group(1).upper()
            rest = match.group(2).replace('/', '\\')
            return f"{drive}:\\{rest}"

        # 检查缓存
        if wsl_path in self._wsl_path_cache:
            return self._wsl_path_cache[wsl_path]

        # 对于非 /mnt/ 路径（如 /home/user），使用 wslpath 转换（结果缓存）
        try:
            result = subprocess.run(
                ["wsl.exe", "wslpath", "-w", wsl_path],
                capture_output=True, text=True, timeout=2,
            )
            if result.returncode == 0:
                win_path = result.stdout.strip()
                self._wsl_path_cache[wsl_path] = win_path
                return win_path
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            pass

        # 最终回退：基于当前 cwd 的驱动器推导
        # 例如 /home/user + cwd=/mnt/e/work → E:\home\user
        # 避免递归调用：只检查 _current_wsl_cwd 是否是 /mnt/ 格式
        cwd_win = ""
        if self._current_wsl_cwd and self._current_wsl_cwd.startswith("/mnt/"):
            cwd_match = re.match(r'^/mnt/([a-z])/', self._current_wsl_cwd)
            if cwd_match:
                drive = cwd_match.group(1).upper()
                rest = wsl_path.lstrip('/').replace('/', '\\')
                cwd_win = f"{drive}:\\{rest}"
        if cwd_win:
            return cwd_win
        return ""

    def _show_completer_popup(self, candidates: list[str]):
        """显示补全候选列表（使用弹窗方式，支持上下箭头选择）"""
        if not candidates:
            return

        # 只有一个候选时直接补齐
        if len(candidates) == 1:
            self._apply_completion(candidates[0])
            return

        self._completer_candidates = candidates
        self._completer_index = 0

        # 创建或更新弹窗
        if self._completer_popup is None:
            self._completer_popup = QListWidget(self)
            self._completer_popup.setWindowFlags(Qt.WindowType.Popup)
            self._completer_popup.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._completer_popup.setFocusProxy(self.output)
            self._completer_popup.itemClicked.connect(self._on_completer_item_clicked)
            self._completer_popup.setStyleSheet(
                "QListWidget { background-color: #2d2d2d; color: #d4d4d4; "
                "border: 1px solid #555555; }"
                "QListWidget::item:selected { background-color: #094771; color: #ffffff; }"
                "QListWidget::item { padding: 2px 4px; }"
            )

        self._completer_popup.clear()
        for cand in candidates:
            QListWidgetItem(cand, self._completer_popup)
        self._completer_popup.setCurrentRow(0)

        # 计算弹窗位置：在光标下方，确保不超出屏幕边界
        cursor = self.output.textCursor()
        rect = self.output.cursorRect(cursor)
        global_pos = self.output.mapToGlobal(rect.bottomLeft())

        # 调整位置，确保弹窗不超出屏幕边界
        screen = QGuiApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            popup_w = 250
            popup_h = min(len(candidates), 8) * 20 + 4
            x = global_pos.x()
            y = global_pos.y()
            # 右侧超出 → 向左偏移
            if x + popup_w > screen_geo.right():
                x = max(screen_geo.left(), screen_geo.right() - popup_w)
            # 底部超出 → 显示在光标上方
            if y + popup_h > screen_geo.bottom():
                y = global_pos.y() - popup_h - rect.height()
                # 确保不超出顶部
                y = max(screen_geo.top(), y)
            global_pos.setX(x)
            global_pos.setY(y)

        self._completer_popup.move(global_pos)

        # 设置大小
        self._completer_popup.setFixedWidth(250)
        max_visible = min(len(candidates), 8)
        self._completer_popup.setFixedHeight(max_visible * 20 + 4)
        self._completer_popup.show()

    def _hide_completer_popup(self):
        """隐藏补全弹窗"""
        if self._completer_popup and self._completer_popup.isVisible():
            self._completer_popup.hide()
        self._completer_candidates = []
        self._completer_index = -1

    def _cycle_completer(self, direction: int):
        """循环选择补全候选（在弹窗中高亮）"""
        if not self._completer_candidates:
            return
        n = len(self._completer_candidates)
        self._completer_index = (self._completer_index + direction) % n
        if self._completer_popup:
            self._completer_popup.setCurrentRow(self._completer_index)

    def _refresh_completer_display(self):
        """刷新补全候选列表显示（现在通过弹窗实现）"""
        pass

    def _apply_completion(self, text: str | None = None):
        """应用当前选中的补全"""
        if text is None:
            if 0 <= self._completer_index < len(self._completer_candidates):
                text = self._completer_candidates[self._completer_index]
            else:
                return
        # 替换前缀为补全文本
        cursor = self.output.textCursor()
        # 删除前缀
        prefix_len = len(self._completer_prefix)
        cursor.setPosition(self._clamp_pos(self._input_start_pos + self._completer_word_start))
        cursor.movePosition(
            QTextCursor.MoveOperation.Right,
            QTextCursor.MoveMode.KeepAnchor,
            prefix_len
        )
        cursor.removeSelectedText()
        # 插入补全文本
        cursor.insertText(text)
        self.output.setTextCursor(cursor)
        # 更新缓冲区
        self._recalc_input_buffer()
        self._hide_completer_popup()

    def _on_completer_item_clicked(self, item: QListWidgetItem):
        """点击补全项"""
        text = item.text()
        self._apply_completion(text)

    def _insert_input_char(self, text: str):
        """插入字符到输入缓冲区"""
        # 确保光标在输入区域内，如果不在则强制回到末尾
        cursor = self.output.textCursor()
        if cursor.position() < self._input_start_pos:
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.output.setTextCursor(cursor)

        # 获取当前光标位置相对于输入起始位置的偏移
        rel_pos = cursor.position() - self._input_start_pos
        rel_pos = max(0, min(rel_pos, len(self._input_buffer)))

        # 在光标位置插入文本
        cursor.insertText(text)
        self.output.setTextCursor(cursor)

        # 更新输入缓冲区：在正确位置插入文本
        self._input_buffer = self._input_buffer[:rel_pos] + text + self._input_buffer[rel_pos:]

    def _recalc_input_buffer(self):
        """重新计算输入缓冲区"""
        cursor = self.output.textCursor()
        cursor.setPosition(self._clamp_pos(self._input_start_pos))
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        self._input_buffer = cursor.selectedText()

    def _clamp_pos(self, pos: int) -> int:
        """将光标位置限制在文档有效范围内，避免 setPosition 越界警告"""
        doc_len = self.output.document().characterCount()
        # characterCount 含末尾隐含的块分隔符，有效范围 [0, doc_len-1]
        max_pos = max(0, doc_len - 1)
        return max(0, min(pos, max_pos))

    def execute_command_directly(self, command: str) -> None:
        """程序内部执行命令（点击执行按钮时使用），会保存输出到文件"""
        # 设置保存输出标志
        self._save_output_enabled = True
        # 写入命令到输入缓冲区
        self._input_buffer = command
        # 执行命令
        self._execute_command()

    def _execute_command(self):
        """执行当前输入的命令"""
        # 重新计算输入缓冲区（从提示符后到文档末尾），确保包含所有输入内容
        self._recalc_input_buffer()

        # 换行，准备显示输出
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText("\n")
        self.output.setTextCursor(cursor)

        # 记录当前命令，用于后续保存输出和命令历史
        cmd = self._input_buffer.strip()
        self._last_command = cmd
        self._command_output_buffer = []
        self._is_collecting_output = True

        # 添加到命令历史（不重复添加相同命令）
        if cmd:
            if not self._command_history or self._command_history[-1] != cmd:
                self._command_history.append(cmd)
            self._history_index = len(self._command_history)
            self._history_temp_buffer = ""

        # 写入进程 - 使用原始缓冲区内容（保留空格等）
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.write((self._input_buffer + "\n").encode("utf-8"))

        # 清空缓冲区
        self._input_buffer = ""
        # 等待 shell 输出提示符后更新输入起始位置
        # 提示符会在 on_stdout_ready 中处理

    def set_working_directory(self, path: str):
        """设置工作目录（cd 到指定路径）"""
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            # PowerShell 用 cd，WSL 用 cd（bash 通用）
            if self.name == "PowerShell":
                self.process.write(f"cd '{path}'\n".encode("utf-8"))
            else:
                # WSL: 将 Windows 路径转换为 WSL 路径 (e.g. E:\\work -> /mnt/e/work)
                wsl_path = self._win_to_wsl_path(path)
                # 延迟更新 _current_wsl_cwd：cd 命令执行后，shell 输出新提示符时
                # _extract_wsl_cwd_from_prompt 会自动更新
                self.process.write(f"cd '{wsl_path}'\n".encode("utf-8"))

    @staticmethod
    def _win_to_wsl_path(win_path: str) -> str:
        """将 Windows 路径转换为 WSL 路径格式"""
        import re
        # 匹配盘符路径如 E:\\work\\RN\\WorkBuddy
        match = re.match(r'^([A-Za-z]):[\\\\/]?(.*)$', win_path)
        if match:
            drive = match.group(1).lower()
            rest = match.group(2).replace('\\\\', '/').replace('\\', '/').strip('/')
            return f"/mnt/{drive}/{rest}"
        # 已经是类 Unix 路径
        return win_path.replace('\\\\', '/').replace('\\', '/')

    def _extract_wsl_cwd_from_prompt(self, text: str):
        """从 WSL bash 提示符中提取当前工作目录"""
        # 匹配常见的 bash 提示符格式: user@host:/path$ 或 user@host:/path#
        # 也匹配简单的 /path$ 或 /path#
        import re
        # 尝试多种提示符格式
        patterns = [
            # user@host:/path$ 或 user@host:/path#
            r'[@\s]((/[^\s#\\$]+))[#\\$]',
            # 简单的 /path$ 或 /path#
            r'(:\s)?(/[^\s#\\$]+)[#\\$]',
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                # 取最后一个捕获组（路径部分）
                path = match.group(match.lastindex)
                if path and path.startswith('/'):
                    self._current_wsl_cwd = path
                    return

    def _show_prompt(self):
        """显示命令提示符"""
        self._append_output(f">>> ")

    def _history_navigate(self, direction: int) -> None:
        """导航命令历史（direction: -1=上一条, 1=下一条）"""
        if not self._command_history:
            return

        if direction == -1:
            # 上一条
            if self._history_index > 0:
                if self._history_index == len(self._command_history):
                    # 第一次按上箭头，保存当前输入
                    self._history_temp_buffer = self._input_buffer
                self._history_index -= 1
                self._set_input_buffer(self._command_history[self._history_index])
        elif direction == 1:
            # 下一条
            if self._history_index < len(self._command_history) - 1:
                self._history_index += 1
                self._set_input_buffer(self._command_history[self._history_index])
            elif self._history_index == len(self._command_history) - 1:
                # 到最后一条后再按，恢复临时输入
                self._history_index = len(self._command_history)
                self._set_input_buffer(self._history_temp_buffer)

    def _set_input_buffer(self, text: str) -> None:
        """设置输入缓冲区内容（替换当前输入行）"""
        # 删除当前输入行内容（从提示符后开始到文档末尾）
        cursor = self.output.textCursor()
        cursor.setPosition(self._clamp_pos(self._input_start_pos))
        cursor.movePosition(QTextCursor.MoveOperation.End, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        # 插入新内容
        cursor.insertText(text)
        self.output.setTextCursor(cursor)
        self._input_buffer = text
        # 光标移到行尾
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.output.setTextCursor(cursor)
        # 保持 _input_start_pos 不变（提示符位置），不要更新为新内容的末尾

    def set_project_info(self, project_path: str = "", step_title: str = "") -> None:
        """设置当前项目和步骤信息，用于保存命令输出"""
        self._project_path = project_path
        self._step_title = step_title

    def _save_command_result(self, command: str, output: str) -> str | None:
        """保存命令执行结果到 .workbuddy/results/ 目录"""
        import datetime
        import random
        import os

        if not self._project_path:
            return None

        try:
            # 创建 results 目录
            results_dir = os.path.join(self._project_path, ".workbuddy", "results")
            os.makedirs(results_dir, exist_ok=True)

            # 生成文件名
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            random_num = random.randint(1000, 9999)
            filename = f"{timestamp}_{random_num}.md"
            filepath = os.path.join(results_dir, filename)

            # 写入结果
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# 命令执行结果\n\n")
                f.write(f"**终端**: {self.name}\n\n")
                f.write(f"**命令**: `{command}`\n\n")
                f.write(f"**时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                f.write("```\n")
                f.write(output)
                f.write("\n```\n")

            return filepath
        except Exception:
            return None

    # ---------- 进程管理 ----------
    def _init_process(self):
        self.process = QProcess(self)
        self.process.setProgram(self.program)

        # WSL 启动交互式 shell，PowerShell 也启动交互式模式
        if self.name == "WSL":
            self.process.setArguments(["bash", "-i"])
        elif self.name == "PowerShell":
            # 使用 -NoLogo 避免显示版权信息，-NoExit 保持交互模式
            self.process.setArguments(["-NoLogo", "-NoExit"])
        else:
            self.process.setArguments(self.args)

        # 合并 stderr 到 stdout，简化处理
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)

        self.process.readyReadStandardOutput.connect(self.on_stdout_ready)
        self.process.finished.connect(self.on_process_finished)
        self.process.errorOccurred.connect(self.on_process_error)

        self.process.start()

        # PowerShell 启动后延迟设置提示符，确保进程已就绪
        if self.name == "PowerShell":
            pass  # 使用默认提示符，无需自定义

    def start(self):
        """启动进程（若尚未启动）"""
        if self.process.state() == QProcess.ProcessState.NotRunning:
            self.process.start()

    def stop(self):
        """终止进程"""
        if self.process and self.process.state() != QProcess.ProcessState.NotRunning:
            # 先尝试优雅终止
            self.process.terminate()
            if not self.process.waitForFinished(2000):
                # 超时后强制 kill
                self.process.kill()
                self.process.waitForFinished(1000)

    def closeEvent(self, event):
        self.stop()
        event.accept()

    # ---------- 信号槽 ----------
    @pyqtSlot()
    def on_stdout_ready(self):
        data = self.process.readAllStandardOutput()
        text = data.data().decode("utf-8", errors="replace")

        # 先移除 OSC 序列（终端标题设置，如 ESC ]0;user@host:path BEL）
        # 必须在移除 ANSI 转义之前处理，因为 _remove_ansi_escapes 会移除 ESC ]
        clean_text = self._remove_osc_sequences(text)
        # 移除 ANSI 转义序列（颜色、光标移动等），保持输出纯净
        clean_text = self._remove_ansi_escapes(clean_text)
        # 移除响铃字符
        clean_text = clean_text.replace('\x07', '')
        # 过滤 WSL 启动时的噪声输出
        clean_text = self._filter_wsl_startup_noise(clean_text)

        # 收集命令输出（用于保存到文件）
        if self._is_collecting_output and clean_text.strip():
            self._command_output_buffer.append(clean_text)

        self._append_output(clean_text)

        # 尝试从 WSL 提示符中提取当前工作目录
        if self._is_wsl:
            self._extract_wsl_cwd_from_prompt(clean_text)

        # 检测命令执行完成（通过提示符）
        if self._is_collecting_output and self._detect_prompt(clean_text):
            self._is_collecting_output = False
            # 只有程序内部执行时才保存输出
            if self._save_output_enabled and self._last_command and self._command_output_buffer:
                full_output = "".join(self._command_output_buffer)
                # 过滤掉提示符本身
                full_output = self._strip_prompt_from_output(full_output)
                if full_output.strip():
                    self._save_and_emit_command_result(self._last_command, full_output)
            # 重置保存标志
            self._save_output_enabled = False
            self._command_output_buffer = []
            self._last_command = ""

        # 每次输出后都更新输入起始位置，并显示命令提示符
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        # 只有在没有用户输入时才更新 _input_start_pos，避免覆盖用户正在输入的内容
        if not self._input_buffer:
            self._input_start_pos = cursor.position()
        self._input_buffer = ""

    def _detect_prompt(self, text: str) -> bool:
        """检测文本中是否包含 shell 提示符（表示命令执行完成）。

        策略：简单检测，只要检测到提示符模式就认为命令完成。
        因为命令执行后，shell 会输出新的提示符。
        """
        lines = text.split('\n')
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            # 检测常见提示符模式
            # PowerShell: PS C:\path> 或 >
            # WSL bash: user@host:/path$ 或 /path# 或 /path$
            if stripped.startswith('PS ') and '>' in stripped:
                return True
            if stripped.endswith('$') or stripped.endswith('#') or stripped.endswith('>'):
                # 确保不是普通文本行（提示符通常包含路径或特殊字符）
                if any(c in stripped for c in [':', '/', '\\', '@', '~']):
                    return True
        return False

    def _strip_prompt_from_output(self, output: str) -> str:
        """从输出中移除提示符行"""
        lines = output.split('\n')
        filtered = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('PS ') and '>' in stripped:
                continue
            # 只移除明确的 bash 提示符（包含路径信息），不移除普通以 $ 结尾的行
            if stripped.endswith('$') or stripped.endswith('#'):
                if any(c in stripped for c in [':', '/', '\\', '@', '~']):
                    continue
            filtered.append(line)
        return '\n'.join(filtered)

    def _save_and_emit_command_result(self, command: str, output: str) -> None:
        """保存命令结果，在本终端输出区显示保存路径，并发射信号通知外部"""
        filepath = self._save_command_result(command, output)
        if filepath:
            # 在本终端的输出区显示保存路径（命令是在这里执行的）
            self._append_output(f"[命令结果已保存] {filepath}\n")
            if hasattr(self, 'command_finished'):
                # 发射信号：命令完成，附带文件路径（外部不再需要重复显示）
                self.command_finished.emit(command, filepath)

    @pyqtSlot(int, QProcess.ExitStatus)
    def on_process_finished(self, exit_code, _):
        self._append_output(f"\n[{self.name}] 进程退出，代码: {exit_code}\n")

    @pyqtSlot(QProcess.ProcessError)
    def on_process_error(self, error):
        self._append_output(f"\n[{self.name}] 错误: 无法启动进程 ({error})\n")

    # ---------- 辅助方法 ----------
    def _append_output(self, text: str):
        """追加输出到文本区域"""
        self.output.insertPlainText(text)
        # 滚动到底部
        scrollbar = self.output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    @staticmethod
    def _remove_ansi_escapes(text: str) -> str:
        """移除 ANSI 转义序列（CSI 序列）"""
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        return ansi_escape.sub('', text)

    @staticmethod
    def _remove_osc_sequences(text: str) -> str:
        """移除 OSC 序列（终端标题设置，如 ESC ]0;user@host:path BEL）"""
        # OSC 序列格式: ESC ] number ; text BEL 或 ESC ] number ; text ESC \
        # 注意：必须在 _remove_ansi_escapes 之前调用，因为后者会移除 ESC ]
        # 匹配 ESC ] 开头的序列，到 BEL 或 ESC \ 结束
        osc_pattern = re.compile(r'\x1B\].*?(?:\x07|\x1B\\)')
        text = osc_pattern.sub('', text)
        # 处理残留的 BEL 字符
        text = text.replace('\x07', '')
        return text

    @staticmethod
    def _filter_wsl_startup_noise(text: str) -> str:
        """过滤 WSL 启动时的噪声输出（如 Windows 路径警告等），保留空行"""
        lines = text.split('\n')
        filtered = []
        for line in lines:
            stripped = line.strip()
            # 跳过 wslpath 警告
            if stripped.startswith('wslpath:'):
                continue
            filtered.append(line)
        return '\n'.join(filtered)
