"""web 块的「插件设置」对话框（右键 web 块 → 插件设置）：引导字段 + 「🧪 测试请求」。

用户原话「不是让你在设置的地方增加一个测试验证，调试的功能吗」——测试请求要放在已有块的
设置对话框里，按当前输入（含没保存的改动）真发一次。发送器换成假的，不联网。
"""
import os
import threading
import time
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from core.md_plugins.editing import plugin_body, plugin_source  # noqa: E402
from core.md_plugins.params import parse_info_rest  # noqa: E402
from core.md_plugins.templates import template_for  # noqa: E402
from ui.components.plugin_edit_dialog import PARAMETER_FIELDS, PluginEditDialog  # noqa: E402
from ui.components.web_request_tester import WebRequestTester  # noqa: E402

PR_COMMENTS = 'https://api.gitcode.com/api/v5/repos/team/repo/pulls/178/comments?per_page=100&page=1'
FENCE = ('```web { protocol: https, method: GET, address: "' + PR_COMMENTS + '", '
         'headers: ["Authorization: Bearer demo-token-0001"], fields: ["评论人: $[*].user.name"] }\n```')


class FakeSend:
    """假发送器：记下作业；``gate`` 置了 Event 就卡到它被放行（模拟在途的慢请求）。"""

    def __init__(self):
        self.jobs = []
        self.gate = None
        self.interrupted = 0

    def __call__(self, job):
        self.jobs.append(job)
        job.interrupt = self._interrupt
        if self.gate is not None:
            self.gate.wait(5)
        job.subject = f'请求: {job.request.method} {job.request.url}'
        if job.cancelled.is_set():
            return '⏹ 请求已停止', -1
        job.status_text = '❌ HTTP 401 Unauthorized · 0.25 秒'
        return ('HTTP 401 Unauthorized · 0.25 秒 · 401 B · application/json\n响应头:\n  Server: elb\n\n'
                '（接口返回的是错误：响应体原样显示，不按 select / fields 取值）\n{"message": "invalid token"}\n'
                '提示：检查请求头里的认证信息'), 1

    def _interrupt(self):
        self.interrupted += 1


def spin(app, test, timeout=5.0):
    """转事件循环直到条件成立（发送在工作线程里，结果经排队信号回 UI 线程）。"""
    deadline = time.monotonic() + timeout
    while not test() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    return bool(test())


def params_of(source):
    return parse_info_rest(plugin_source(source)['args'])[0]


class WebSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QApplication
        # 同进程里别的模块可能要 import 真 WebEngine 模块：应用创建前先立好共享上下文
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(['test_web_settings_dialog'])
        cls.send = FakeSend()

    def dialog(self, raw=FENCE, saved=None):
        def factory(parent):
            return WebRequestTester(parent, sender=self.send)
        dialog = PluginEditDialog(raw, saved.append if saved is not None else lambda _source: None,
                                  tester_factory=factory)
        self.addCleanup(dialog.close)
        return dialog

    def error_of(self, dialog):
        with self.assertRaises(ValueError) as caught:
            dialog.updated_source()
        return str(caught.exception)

    def test_web_has_guided_fields_and_untouched_save_rewrites_nothing(self):
        dialog = self.dialog()
        keys = [field.key for field in PARAMETER_FIELDS['web']]
        self.assertEqual(keys, ['protocol', 'method', 'address', 'headers', 'timeout', 'verify', 'redirects',
                                'proxy', 'format', 'select', 'fields', 'layout', 'template', 'cell_width', 'output',
                                'name'])
        self.assertEqual(list(dialog.inputs), keys)
        self.assertEqual([type(dialog.inputs[key]).__name__ for key in ('protocol', 'method', 'address', 'headers')],
                         ['ChoiceBox', 'ChoiceBox', 'QLineEdit', 'QPlainTextEdit'])
        self.assertEqual([dialog.inputs['protocol'].itemData(i) for i in range(dialog.inputs['protocol'].count())],
                         [None, 'http', 'https'])
        self.assertEqual((dialog.inputs['protocol'].itemText(0), dialog.inputs['protocol'].currentData()),
                         ('跟随地址', 'https'))
        self.assertEqual((dialog.inputs['method'].currentData(), dialog.inputs['method'].itemText(0)),
                         ('GET', '默认（GET）'))
        self.assertEqual(dialog.inputs['address'].text(), PR_COMMENTS)
        self.assertEqual(dialog.inputs['headers'].toPlainText(), 'Authorization: Bearer demo-token-0001')
        self.assertEqual(dialog.updated_source(), FENCE)
        # 其它插件没有测试按钮；模板里的 web 围栏照样不改写
        lesson = self.dialog('```lesson { name: example }\n```')
        self.assertFalse(hasattr(lesson, 'test_btn'))
        self.assertIsNone(lesson._tester)
        self.assertEqual(self.dialog(template_for('web').fence).updated_source(), template_for('web').fence)

    def test_output_layout_and_template_round_trip(self):
        """输出配置：版式下拉（表格 / 逐条 / 自定义）+ 多行的条目模板；改了能存回去、再打开原样回显。"""
        from ui.widgets.combo_box import ChoiceBox
        source = ('```web { address: "https://api.gitcode.com/x/comments", fields: ["评论人: $[*].user.name", '
                  '"内容: $[*].body"], layout: custom, template: ["- {{评论人}}：", "  {{内容}}"] }\n```')
        saved = []
        dialog = self.dialog(source, saved=saved)
        layout = dialog.inputs['layout']
        self.assertIsInstance(layout, ChoiceBox)
        self.assertEqual([layout.itemText(i) for i in range(layout.count())], ['默认（表格）', '表格', '逐条', '自定义'])
        self.assertEqual(layout.currentData(), 'custom')
        self.assertEqual(dialog.inputs['template'].toPlainText(), '- {{评论人}}：\n  {{内容}}')
        self.assertEqual(dialog.updated_source(), source, '没改就原样保存')
        layout.setCurrentIndex(layout.findData('list'))
        dialog.inputs['template'].clear()
        dialog.save()
        self.assertEqual(dialog.result(), 1, dialog.error.text())
        self.assertEqual(parse_info_rest(plugin_source(saved[0])['args'])[0],
                         {'address': 'https://api.gitcode.com/x/comments',
                          'fields': ['评论人: $[*].user.name', '内容: $[*].body'], 'layout': 'list'})
        reopened = self.dialog(saved[0])
        self.assertEqual(reopened.inputs['layout'].currentData(), 'list')
        self.assertEqual(reopened.inputs['template'].toPlainText(), '', '清空的模板不再写回围栏')
        reopened.inputs['template'].setPlainText('{{不存在}}')
        reopened.save()
        self.assertEqual(reopened.result(), 0)
        self.assertIn('时就不用再写 template', reopened.error.text())

    def test_test_button_sends_the_current_inputs_and_shows_the_result(self):
        saved = []
        dialog = self.dialog(saved=saved)
        self.assertFalse(dialog.test_btn.isHidden())
        self.assertEqual(dialog.test_btn.minimumHeight(), 32)
        self.assertIsNone(dialog._tester)                      # 面板惰性创建：第一次点测试才建
        dialog.inputs['method'].setCurrentIndex(dialog.inputs['method'].findData('POST'))
        dialog.inputs['headers'].setPlainText('Content-Type: application/json\nAuthorization: Bearer demo-token-0002')
        dialog.inputs['fields'].setPlainText('评论人: $[*].user.name\n内容: $[*].body')
        dialog.body_edit.setPlainText('{"a": 1}')
        dialog.test_btn.click()
        tester = dialog._tester
        self.assertIs(dialog.tabs.currentWidget(), tester)
        self.assertEqual([dialog.tabs.tabText(i) for i in range(dialog.tabs.count())], ['参数设置', '内容', '测试结果'])
        self.assertTrue(spin(self.app, lambda: self.send.jobs))
        sent = self.send.jobs[-1]
        self.assertEqual((sent.request.method, sent.request.url, sent.request.body, sent.request.fields),
                         ('POST', PR_COMMENTS, '{"a": 1}', (('评论人', '$[*].user.name'), ('内容', '$[*].body'))))
        self.assertEqual(sent.request.headers,
                         (('Content-Type', 'application/json'), ('Authorization', 'Bearer demo-token-0002')))
        self.assertEqual(sent.command, '{"a": 1}')
        self.assertTrue(spin(self.app, lambda: not tester.is_busy()))
        self.assertEqual(tester.status.text(), '❌ HTTP 401 Unauthorized · 0.25 秒')
        self.assertIn('{"message": "invalid token"}', tester.output.toPlainText())
        # 测试不保存修改：保存回调没被调，改动还留在表单里等用户点「保存修改」
        self.assertEqual(saved, [])
        self.assertIn('demo-token-0002', dialog.updated_source())
        count = len(self.send.jobs)
        dialog.test_btn.click()                                 # 再点一次 = 再发；「测试结果」页不重复加
        self.assertTrue(spin(self.app, lambda: len(self.send.jobs) == count + 1))
        self.assertEqual(dialog.tabs.count(), 3)

    def test_invalid_parameters_are_not_sent_and_not_saved(self):
        dialog = self.dialog()
        dialog.inputs['fields'].setPlainText('评论人: $[?(')
        dialog.test_btn.click()
        tester = dialog._tester
        self.assertEqual(self.send.jobs, [], '参数写错不发请求')
        self.assertTrue(tester.status.text().startswith('参数有误：fields 的「评论人」：JSONPath 无效'), tester.status.text())
        self.assertIs(dialog.tabs.currentWidget(), tester)
        saved = []
        blocked = self.dialog(saved=saved)
        blocked.inputs['fields'].setPlainText('评论人: $[?(')
        blocked.save()
        self.assertEqual((blocked.result(), saved), (0, []))
        self.assertIn('JSONPath 无效', blocked.error.text())
        self.assertIn('demo-token-0001', blocked.inputs['headers'].toPlainText(), '输入保留')
        blocked.inputs['fields'].setPlainText('评论人: $[*].user.name')
        self.assertEqual(blocked.updated_source(), FENCE)
        blocked.inputs['address'].clear()
        self.assertIn('请填写地址', self.error_of(blocked))
        # 协议与地址不一致、未知参数（拼错的键）同样拦在保存之前
        mismatch = self.dialog(FENCE.replace('protocol: https', 'protocol: http'))
        self.assertIn('protocol 写的是 http，地址里却是 https://', self.error_of(mismatch))
        typo = self.dialog(FENCE.replace('method: GET', 'method: GET, protocl: https'))
        self.assertIn('web 围栏的未知参数：protocl', self.error_of(typo))
        # 真机：示例里的 Bearer <令牌> 换了里面的字、尖括号没去——不发请求，直接说清楚
        bracketed = self.dialog(saved=[])
        bracketed.inputs['headers'].setPlainText('Authorization: Bearer <demo-token-0009>')
        bracketed.test_btn.click()
        self.assertEqual(self.send.jobs, [])
        self.assertTrue(bracketed._tester.status.text().startswith(
            '参数有误：请求头 Authorization 的值两头包着一层尖括号'), bracketed._tester.status.text())
        bracketed.save()
        self.assertEqual((bracketed.result(), saved), (0, []))
        self.assertIn('尖括号', bracketed.error.text())
        bracketed.inputs['headers'].setPlainText('Authorization: Bearer demo-token-0009')
        self.assertEqual(params_of(bracketed.updated_source())['headers'], ['Authorization: Bearer demo-token-0009'])

    def test_protocol_follows_the_address(self):
        dialog = self.dialog(FENCE.replace('protocol: https', 'protocol: http').replace('https://api', 'http://api'))
        self.assertEqual(dialog.inputs['protocol'].currentData(), 'http')
        dialog.inputs['address'].setText(PR_COMMENTS)          # 改成 https:// 地址：下拉跟着改
        self.assertEqual(dialog.inputs['protocol'].currentData(), 'https')
        self.assertEqual(params_of(dialog.updated_source())['protocol'], 'https')
        dialog.inputs['address'].setText('192.168.1.100:8080/api/status')   # 地址不带协议：下拉不动
        self.assertEqual(dialog.inputs['protocol'].currentData(), 'https')
        dialog.inputs['address'].setText('mqtt://broker.example.com/topic')  # 下拉里没有的协议不动
        self.assertEqual(dialog.inputs['protocol'].currentData(), 'https')
        # 没显式写过协议的块（跟随地址）：下拉保持「跟随地址」
        plain = self.dialog('```web { address: "https://device.example.com/api" }\n```')
        plain.inputs['address'].setText('http://device.example.com/api')
        self.assertIsNone(plain.inputs['protocol'].currentData())

    def test_stop_and_close_interrupt_an_in_flight_request(self):
        dialog = self.dialog()
        self.send.gate = threading.Event()
        dialog.test_btn.click()
        tester = dialog._tester
        self.assertEqual(dialog.test_btn.text(), '⏹ 停止')
        self.assertTrue(tester.is_busy())
        self.assertTrue(spin(self.app, lambda: self.send.jobs and self.send.jobs[-1].interrupt is not None))
        dialog.test_btn.click()                                 # 在飞时再点 = 停止
        self.assertTrue(self.send.jobs[-1].cancelled.is_set())
        self.send.gate.set()
        self.assertTrue(spin(self.app, lambda: not tester.is_busy()))
        self.assertEqual((tester.status.text(), dialog.test_btn.text()), ('⏹ 已停止', '🧪 测试请求'))
        self.send.gate = threading.Event()
        dialog.test_btn.click()
        dialog.reject()                                         # 关对话框：停掉在飞的请求
        self.assertTrue(spin(self.app, lambda: self.send.jobs[-1].cancelled.is_set()))
        self.send.gate.set()
        self.assertTrue(spin(self.app, lambda: not tester.is_busy()))
        # 保存关窗同样先停请求
        closing = self.dialog()
        self.send.gate = threading.Event()
        closing.test_btn.click()
        closing.save()
        self.assertTrue(spin(self.app, lambda: self.send.jobs[-1].cancelled.is_set()))
        self.assertEqual(closing.result(), closing.DialogCode.Accepted.value)
        self.send.gate.set()
        self.assertTrue(spin(self.app, lambda: not closing._tester.is_busy()))
        self.send.gate = None

    def test_tester_is_imported_lazily_and_body_tab_still_works(self):
        dialog = self.dialog()
        self.assertEqual([dialog.tabs.tabText(i) for i in range(dialog.tabs.count())], ['参数设置', '内容'])
        self.assertEqual(plugin_body(dialog.updated_source()), '')
        dialog.body_edit.setPlainText('{"b": 2}')
        self.assertEqual(plugin_body(dialog.updated_source()), '{"b": 2}')
        source = (Path(__file__).resolve().parents[1] / 'ui' / 'components' / 'plugin_edit_dialog.py').read_text('utf-8')
        self.assertEqual(source.count('from .web_request_tester import WebRequestTester'), 1)
        self.assertIn('from .web_request_tester import WebRequestTester',
                      source.split('def _default_tester')[1].split('class ParameterField')[0],
                      '测试面板只在 _default_tester 工厂体内 import：其它插件不碰 HTTP 执行器')
        self.assertNotIn('web_request_tester', source.split('def _default_tester')[0])


if __name__ == '__main__':
    unittest.main()
