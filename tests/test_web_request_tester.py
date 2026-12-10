"""「添加插件 ▸ web」测试面板（ui/components/web_request_tester.py）。

按请求规格真发一次、显示状态和输出、⏹ 停止在途的请求、「原始响应」切换不重发。
发送函数可注入（离屏不联网）；最后一条用本机回环服务走真实执行器。
"""
import json
import os
import threading
import time
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from core.md_plugins.web import parse_web  # noqa: E402
from tests.test_web_fence import STATUS_JSON, local_server  # noqa: E402
from ui.components.web_request_tester import WebRequestTester  # noqa: E402

ADDRESS = 'http://device.example.com/api/status'


def spin(until, timeout=10.0):
    """转事件循环直到条件成立（工作线程的结果经排队信号回 UI 线程）。"""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    deadline = time.monotonic() + timeout
    while not until() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    return bool(until())


def fake_sender(output='{"ok": true}', code=0, status='✅ HTTP 200 OK · 0.01 秒'):
    """造一个发送函数：记下作业，回填执行器会回填的那几项。"""
    calls = []

    def send(job):
        calls.append(job)
        job.subject = f'请求: {job.request.method} {job.request.url}'
        job.status_text = status
        return output, code
    return send, calls


class WebRequestTesterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtCore import QCoreApplication, Qt
        from PyQt6.QtWidgets import QApplication
        # 同进程里后面的模块可能要 import 真 WebEngine 模块：应用创建前先立好共享上下文
        QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(['test_web_request_tester'])

    def make_tester(self, sender=None):
        tester = WebRequestTester(sender=sender)
        self.addCleanup(tester.shutdown)
        self.addCleanup(tester.deleteLater)
        return tester

    def test_start_reports_busy_then_shows_the_result(self):
        send, calls = fake_sender()
        tester = self.make_tester(send)
        busy = []
        tester.busy_changed.connect(busy.append)
        request = parse_web('{"a": 1}', {'address': ADDRESS, 'method': 'POST'})
        tester.start(request)
        self.assertTrue(tester.is_busy())
        self.assertEqual(busy, [True])
        self.assertTrue(tester.status.text().startswith('⏳ 正在发送 POST http://device.example.com/api/status'))
        self.assertEqual(tester.output.toPlainText(), '')
        self.assertTrue(spin(lambda: not tester.is_busy()))
        # 发出去的就是面板拿到的请求规格：payload 同执行器的输入，正文同请求体
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].payload['request'], request.payload())
        self.assertEqual(calls[0].command, request.body)
        self.assertEqual((tester.status.text(), tester.output.toPlainText()),
                         ('✅ HTTP 200 OK · 0.01 秒', f'请求: POST {ADDRESS}\n\n{{"ok": true}}'))
        self.assertEqual(busy, [True, False], '发完了要通知宿主把按钮换回「测试请求」')
        self.assertFalse(tester.raw_toggle.isEnabled(), '假发送器没有响应对象：无从切原始响应')

    def test_a_stopped_request_reads_stopped_and_an_exception_reads_failed(self):
        send, _calls = fake_sender(output='⏹ 请求已停止', code=-1, status='')
        tester = self.make_tester(send)
        tester.start(parse_web('', {'address': ADDRESS}))
        self.assertTrue(spin(lambda: not tester.is_busy()))
        self.assertEqual(tester.status.text(), '⏹ 已停止')
        self.assertIn('⏹ 请求已停止', tester.output.toPlainText())

        def broken(_job):
            raise RuntimeError('boom')
        tester = self.make_tester(broken)
        tester.start(parse_web('', {'address': ADDRESS}))
        self.assertTrue(spin(lambda: not tester.is_busy()))
        self.assertEqual(tester.status.text(), '退出码 1')
        self.assertIn('[错误] 测试失败: boom', tester.output.toPlainText())

    def test_stop_cancels_the_in_flight_request(self):
        for registered in (True, False):
            with self.subTest(interrupt_registered=registered):
                entered, finish = threading.Event(), threading.Event()
                interrupted = []

                def send(job):
                    if registered:
                        job.interrupt = lambda: interrupted.append('called')   # 执行器在途时登记的打断函数
                    entered.set()
                    finish.wait(10)
                    return '⏹ 请求已停止', -1
                tester = self.make_tester(send)
                tester.start(parse_web('', {'address': ADDRESS}))
                self.assertTrue(entered.wait(10))
                self.assertTrue(tester.stop())
                self.assertEqual(bool(interrupted), registered, '登记过的打断函数才被调用')
                self.assertTrue(tester._current.cancelled.is_set(), '⏹ 早于登记点也记下，登记完自己看得到')
                finish.set()
                self.assertTrue(spin(lambda: not tester.is_busy()))
                self.assertFalse(tester.stop(), '没有在飞的请求')

    def test_a_late_result_from_the_replaced_request_is_dropped(self):
        entered, finish = threading.Event(), threading.Event()

        def send(job):
            entered.set()
            finish.wait(10)
            return '请求的输出', 0
        tester = self.make_tester(send)
        request = parse_web('', {'address': ADDRESS})
        tester.start(request)
        self.assertTrue(entered.wait(10))
        old = tester._current
        finish.set()
        self.assertTrue(spin(lambda: not tester.is_busy()))
        tester.start(request)
        # 上一轮的回执迟到了：不能把新一轮的状态顶掉
        tester._finish(old, '请求的输出', 0)
        self.assertTrue(tester.is_busy())
        self.assertTrue(tester.status.text().startswith('⏳'))
        tester.stop()
        self.assertTrue(spin(lambda: not tester.is_busy()))

    def test_show_error_displays_the_reason_without_sending(self):
        send, calls = fake_sender()
        tester = self.make_tester(send)
        tester.show_error('JSONPath 无效：$[?(')
        self.assertEqual((tester.status.text(), tester.output.toPlainText(), tester.is_busy()),
                         ('参数有误：JSONPath 无效：$[?(', '', False))
        self.assertEqual(calls, [])

    def test_real_request_and_raw_toggle_do_not_resend(self):
        with local_server() as (base, seen):
            tester = self.make_tester()      # 默认发送器 = 预览里点 ▶ 的同一个执行器
            request = parse_web('', {'address': base + '/api/status', 'fields': ['名称: $.list[*].name']})
            tester.start(request)
            self.assertTrue(spin(lambda: not tester.is_busy()))
            self.assertRegex(tester.status.text(), r'^✅ HTTP 200 OK · \d+\.\d\d 秒$')
            table = tester.output.toPlainText()
            self.assertTrue(table.endswith('名称\n------\n摄像头\n门磁'), table)
            self.assertTrue(tester.raw_toggle.isEnabled())
            tester.raw_toggle.setChecked(True)       # 原始响应：不按 fields 排版，也不重发
            raw = tester.output.toPlainText()
            self.assertTrue(raw.startswith(f'请求: GET {base}/api/status\n\nHTTP 200 OK · '), raw)
            self.assertEqual(json.loads(raw.rsplit('\n\n', 1)[1]), STATUS_JSON)
            tester.raw_toggle.setChecked(False)
            self.assertEqual(tester.output.toPlainText(), table)
            self.assertEqual(len(seen), 1, '切换显示不重发')

    def test_copy_puts_the_displayed_output_on_the_clipboard(self):
        """「📋 复制」：复制结果框里的全部文字（勾了原始响应就是原始响应）；没有内容时是灰的。"""
        from PyQt6.QtWidgets import QApplication
        clipboard = self.app.clipboard()
        previous = clipboard.text()
        self.addCleanup(clipboard.setText, previous)     # 别把用户剪贴板里的东西冲掉
        with local_server() as (base, seen):
            tester = self.make_tester()
            self.assertGreaterEqual(tester.copy_btn.minimumHeight(), 30)
            self.assertFalse(tester.copy_btn.isEnabled(), '还没有结果：复制是灰的')
            self.assertFalse(tester.copy_output())
            tester.start(parse_web('', {'address': base + '/api/status', 'fields': ['名称: $.list[*].name'],
                                        'output': '.worknode/output/status.json'}))
            self.assertFalse(tester.copy_btn.isEnabled(), '在飞时置灰')
            self.assertTrue(spin(lambda: not tester.is_busy()))
            clipboard.setText('占位')
            self.assertTrue(tester.copy_output())
            self.assertEqual(clipboard.text(), tester.output.toPlainText())
            self.assertIn('响应体另存: 测试请求不写文件', clipboard.text(), '测试请求不落文件，结果里如实说明')
            self.assertEqual(tester.copy_btn.text(), '✅ 已复制')
            tester.raw_toggle.setChecked(True)
            self.assertTrue(tester.copy_output())
            self.assertEqual(json.loads(clipboard.text().rsplit('\n\n', 1)[1]), STATUS_JSON, '复制的是当前显示的原始响应')
            self.assertTrue(spin(lambda: tester.copy_btn.text() == '📋 复制'), '反馈过后按钮文字复原')
            self.assertEqual(len(seen), 1, '复制不重发')
            tester.show_error('参数写错了')
            self.assertFalse(tester.copy_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()
