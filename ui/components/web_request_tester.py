# -*- coding: utf-8 -*-
"""「添加插件 ▸ web」的测试面板：按表单里当前的参数真发一次请求，把结果显示出来。

用户原话：「web的配置界面，能不能增加一个测试功能。比如我配好了参数之后，我需要
测试一下通不通啊，需要调试啊」。

- 发送走预览里点 ▶ 的同一个执行器（``ui.preview_web.execute_web``），所以「测试能通」
  等于「插进文档后点 ▶ 也能通」。测试请求不落执行日志、不产生执行事件（只是调试）。
- 每次测试一个 daemon 线程，结果经 Qt 信号回 UI 线程；⏹ 取消在途的请求，不用等它返回。
- 结果区可以切「原始响应」：不按解析配置排版，直接看收到的响应体——排查 select /
  fields 写错时用。切换不重发：用执行器留在作业上的响应对象（``job.response``）重新排版。
"""

from __future__ import annotations

from ui.i18n import tr
import threading
from contextlib import suppress
from dataclasses import dataclass, field, replace

from PyQt6.QtCore import pyqtSignal, QTimer
from ui.widgets.qt import (
    QApplication, QCheckBox, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from core.md_plugins.web import WebRequest
from ui.preview_web import execute_web

#: 结果框最小高（与添加插件对话框里其它多行框同一档）
_OUTPUT_MIN_H = 110
#: 「复制」按钮最小高（对话框里的按钮高度 ≥ 30）
_COPY_BTN_MIN_H = 30
#: 「已复制」反馈停留时间（毫秒）
_COPY_FEEDBACK_MS = 1800
_IDLE_HINT = "点「🧪 测试请求」按当前参数发送一次，结果显示在这里。"


@dataclass
class WebTestJob:
    """一次测试的作业：字段同预览执行器的作业——``execute_web`` 读 ``payload`` / ``command``，
    回填 ``subject`` / ``status_text`` / ``interrupt`` / ``response``。"""

    request: WebRequest
    payload: dict
    command: str
    label: str = ""
    interrupt: object = None              # 执行器登记的打断函数（在途时才有）
    cancelled: threading.Event = field(default_factory=threading.Event)   # 点过 ⏹
    status_text: str = ""
    subject: str = ""
    command_label: str = "请求体"
    cwd: str = ""                        # 测试请求不落文件：项目根留空（见 preview_web.save_response_body）
    response: object = None              # 执行器回填的 WebResponse（没拿到响应时为 None）


def _send(job: WebTestJob) -> tuple[str, int]:
    """默认发送方式：预览里点 ▶ 用的同一个执行器。"""
    return execute_web(job, lambda _text: None)


class WebRequestTester(QWidget):
    """测试面板：一行状态 + 结果框；「复制」把结果全文放进剪贴板，「原始响应」在解析结果和收到的原文之间切换。"""

    #: 有请求在发 / 发完了（宿主据此把按钮在「测试请求」和「停止」之间切换）
    busy_changed = pyqtSignal(bool)
    #: 工作线程 → UI 线程：(作业, 输出, 退出码)
    _done = pyqtSignal(object, str, int)

    def __init__(self, parent=None, sender=None):
        super().__init__(parent)
        # 发送函数（测试注入点）：``sender(job) -> (输出, 退出码)``，在工作线程里跑
        self._sender = sender or _send
        self._current = None      # 在飞的作业
        self._last = None         # 最近发完的作业（切「原始响应」时按它重新排版）
        self._output = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        row = QHBoxLayout()
        self.status = QLabel()
        self.status.setWordWrap(True)
        row.addWidget(self.status, 1)
        # 复制：结果框里显示的全部文字（勾了「原始响应」就是原始响应）；没有内容时置灰
        self.copy_btn = QPushButton(tr("📋 复制"))
        self.copy_btn.setMinimumHeight(_COPY_BTN_MIN_H)
        self.copy_btn.setToolTip(tr("把结果里的全部文字复制到剪贴板（勾了「原始响应」就是收到的原始响应）"))
        self.copy_btn.clicked.connect(self.copy_output)
        self.copy_btn.setEnabled(False)
        row.addWidget(self.copy_btn)
        self.raw_toggle = QCheckBox(tr("原始响应"))
        self.raw_toggle.setToolTip(
            tr("不按解析配置排版，直接显示收到的响应体（排查 select / fields 写错时用）；切换不重发"))
        self.raw_toggle.setEnabled(False)
        row.addWidget(self.raw_toggle)
        layout.addLayout(row)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(_OUTPUT_MIN_H)
        self.output.setStyleSheet("font-family: Consolas, monospace;")
        layout.addWidget(self.output, 1)
        self.raw_toggle.toggled.connect(self._render)
        self._done.connect(self._finish)
        self.status.setText(_IDLE_HINT)

    def is_busy(self) -> bool:
        return self._current is not None

    def text(self) -> str:
        """结果框里当前显示的全部文字。"""
        return self.output.toPlainText()

    def copy_output(self) -> bool:
        """把结果全文复制到剪贴板；没有可复制的内容返回 False（按钮是灰的）。"""
        text = self.output.toPlainText()
        if not text:
            return False
        QApplication.clipboard().setText(text)
        self.copy_btn.setText(tr("✅ 已复制"))
        QTimer.singleShot(_COPY_FEEDBACK_MS, self._restore_copy_button)
        return True

    def _restore_copy_button(self) -> None:
        self.copy_btn.setText(tr("📋 复制"))

    def start(self, request: WebRequest) -> None:
        """按请求规格发一次（上一轮还在飞就先停掉它）。"""
        self.stop()
        job = WebTestJob(
            request=request, command=request.body,
            payload={"label": f"测试 · HTTP {request.method}", "request": request.payload()})
        self._current, self._last, self._output = job, None, ""
        self.raw_toggle.setChecked(False)
        self.raw_toggle.setEnabled(False)
        self.status.setText(f"⏳ 正在发送 {request.method} {request.url} …")
        self.output.setPlainText("")
        self.copy_btn.setEnabled(False)
        self.busy_changed.emit(True)
        threading.Thread(target=self._run, args=(job,), daemon=True).start()

    def stop(self) -> bool:
        """取消在飞的请求；没有在飞的返回 False。"""
        job = self._current
        if job is None:
            return False
        # 先记「已停止」再调打断函数：⏹ 早于执行器登记打断函数时，登记完它自己看得到
        job.cancelled.set()
        if job.interrupt is not None:
            with suppress(Exception):     # 打断手段失效时请求会在超时后自己结束
                job.interrupt()
        return True

    def shutdown(self) -> None:
        """对话框收起 / 销毁时调用：不留还在发的测试请求。"""
        self.stop()

    def show_error(self, text: str) -> None:
        """参数有误：不发请求，直接把原因显示出来。"""
        self._current = self._last = None
        self._output = ""
        self.raw_toggle.setChecked(False)
        self.raw_toggle.setEnabled(False)
        self.status.setText("参数有误：" + text)
        self.output.setPlainText("")
        self.copy_btn.setEnabled(False)

    def _run(self, job: WebTestJob) -> None:
        """工作线程：发请求，把结果交回 UI 线程。"""
        try:
            output, code = self._sender(job)
        except Exception as exc:  # noqa: BLE001 - 任何异常都收敛成一条失败结果
            output, code = f"[错误] 测试失败: {exc}", 1
        with suppress(RuntimeError):      # 面板已随对话框销毁
            self._done.emit(job, output, code)

    def _finish(self, job: WebTestJob, output: str, code: int) -> None:
        if job is not self._current:
            return                      # 迟到的回执：这一轮已被新的测试取代
        self._current, self._last, self._output = None, job, output
        self.status.setText(job.status_text or ("⏹ 已停止" if code < 0 else f"退出码 {code}"))
        self.raw_toggle.setEnabled(job.response is not None)
        self._render()
        self.busy_changed.emit(False)

    def _render(self, *_args) -> None:
        job = self._last
        if job is None:
            return
        text = self._output
        if job.response is not None and self.raw_toggle.isChecked():
            text = job.response.render(replace(job.request, format="text", select="", fields=()))
        self.output.setPlainText(f"{job.subject}\n\n{text}" if job.subject else text)
        self.copy_btn.setEnabled(bool(text.strip()))


__all__ = ["WebTestJob", "WebRequestTester", "execute_web"]
