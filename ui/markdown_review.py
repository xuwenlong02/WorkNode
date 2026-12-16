"""Optional review overlay adapter; preview rendering and editing stay independent."""
import json
import logging
import time
import uuid
from logging.handlers import RotatingFileHandler

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from core.documents.review_mapping import review_source_map


def overlay_problem(status):
    """页面回传的覆盖层状态 → 没生效的原因（给用户看的中文）；None = 已生效。"""
    if status is None:
        return None            # 还没同步过：不预警
    if not isinstance(status, dict) or status.get('stage') == 'no-result':
        return '文档页面没有响应'
    stage = status.get('stage')
    if stage == 'not-ready':
        return '文档页面还在加载'
    if stage == 'no-container':
        return '当前显示的不是文档页面'
    if stage == 'stale-page':
        return '文档刚重新渲染，正在重新应用'
    if stage == 'error':
        return '评审脚本出错：' + str(status.get('error') or '未知错误')[:160]
    if not status.get('mapped'):
        return '这份文档没有能定位到源码的段落'
    return None


def _logger():
    """评审覆盖层的落地日志：`.worknode/logs/review-overlay.log`（界面「点了没反应」时唯一的现场证据）。"""
    logger = logging.getLogger('worknode.review-overlay')
    if not logger.handlers:
        try:
            from config.runtime_paths import state_dir
            directory = state_dir() / 'logs'
            directory.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(directory / 'review-overlay.log', maxBytes=262144,
                                          backupCount=1, encoding='utf-8')
        except OSError:
            handler = logging.NullHandler()
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


class PreviewReview(QObject):
    requested = pyqtSignal(str)
    status_changed = pyqtSignal()   # 覆盖层状态变了：已生效，或没生效及原因（见 overlay_problem）

    #: 页面没生效时的重试间隔；文档加载慢、刚重渲、看门狗放行页面都会让第一次同步落空
    RETRY_MS = (200, 500, 1000, 2000, 4000, 8000, 15000)
    #: 瞬时状态：页面还在加载 / 文档刚换页 / 页面没回话——每次换文档都会经过，不算故障
    TRANSIENT_STAGES = ('not-ready', 'no-result', 'stale-page')
    #: 瞬时状态持续这么久（毫秒）才提示用户：正常加载不该在界面上闪一条警告
    TRANSIENT_NOTICE_MS = 2000

    def __init__(self, preview):
        super().__init__(preview)
        self.preview = preview
        self.path, self.source, self.comments = '', '', []
        self.enabled = False
        self.token = uuid.uuid4().hex
        self.status = None          # 页面最近一次回传的覆盖层状态（None = 还没同步过）
        # 轻量预览 / 测试桩没有页面可同步：不算「评审模式没生效」
        self._has_page = (getattr(preview, 'page_ready', None) is not None
                          or getattr(preview, 'web', None) is not None)
        self._jump = None          # 待执行的跳转 [起始行, 结束行]；页面加载中时等就绪后再执行
        self._retries = 0
        self._seq = 0              # 同步序号：只认最新一次同步的回执
        self._retry_timer = QTimer(self)
        self._retry_timer.setSingleShot(True)
        self._retry_timer.timeout.connect(self._retry)
        self._transient_since = None   # 当前状态是瞬时状态时，它从什么时候开始（monotonic）
        self._gave_up = False          # 这一轮「重试用尽」已记过日志
        self._notice_timer = QTimer(self)
        self._notice_timer.setSingleShot(True)
        self._notice_timer.timeout.connect(self.status_changed.emit)
        bridge = getattr(preview, '_bridge', None)
        if bridge is not None:
            bridge.document_review_requested.connect(self.requested.emit)
        ready = getattr(preview, 'page_ready', None)
        if ready is not None:
            # 整页就绪的唯一出口（含加载看门狗放行页面的那条路，它不发 loadFinished）
            ready.connect(self._page_ready)
        else:
            web = getattr(preview, 'web', None)
            if web is not None:
                web.loadFinished.connect(self.push)

    def set_document(self, path, source, comments):
        if (path, source) != (self.path, self.source):
            self.token = uuid.uuid4().hex
            self.status = None
            self._retries = 0
            self._transient_since = None
            self._notice_timer.stop()
        self.path, self.source, self.comments = path, source, comments
        self.push()

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        self._retries = 0
        self.push()

    @property
    def _watching(self):
        """评审模式开着、有文档、且有页面可同步：这时页面没生效才值得报。"""
        return bool(self.enabled and self.path and self._has_page)

    def _reason(self):
        """页面没生效的原因（瞬时状态也算）；关着或已生效返回 None。"""
        return overlay_problem(self.status) if self._watching else None

    @property
    def problem(self):
        """给用户看的原因：关着、已生效、或瞬时状态还在宽限期内（正常加载不该闪警告）返回 None。"""
        if (self._transient_since is not None
                and time.monotonic() - self._transient_since < self.TRANSIENT_NOTICE_MS / 1000):
            return None
        return self._reason()

    def locate(self, location):
        """把文档滚到这段行号（右侧评审列表点击跳转）；文档还在加载时等它就绪。"""
        self._jump = [int(location[0]), int(location[1])]
        self._run_jump()

    def _run_jump(self):
        if self._jump is None:
            return
        web = getattr(self.preview, 'web', None)
        if (web is None or not getattr(self.preview, '_page_initialized', True)
                or not getattr(self.preview, '_page_ready', True)):
            return
        pending, self._jump = self._jump, None
        web.page().runJavaScript('window.wbReview && window.wbReview.locate(' + json.dumps(pending) + ')')

    def _page_ready(self):
        self._retries = 0
        self.push()

    def _retry(self):
        if self.enabled:
            self.push()

    def _applied(self, result, seq=None):
        """页面执行完第 ``seq`` 次同步：记下覆盖层状态，没生效就按间隔重试并落日志。

        更新的一次同步已经发出后，旧一次的回执作废：否则「上一轮：评审还关着」的回执
        会赶在「这一轮：评审已开」之后到达，被误判成没生效（界面上闪一条警告、白重试一次）。
        """
        if seq is not None and seq != self._seq:
            return
        changed = result != self.status
        self.status = result if isinstance(result, dict) else {'stage': 'no-result'}
        reason = self._reason()
        self._track_transient(reason)
        delay = self._schedule_retry(reason)
        self._log(reason, changed, delay)
        if changed:
            self.status_changed.emit()
        # 页面刚加载完时映射尚未建立：等这次状态同步落地再执行排队的跳转
        self._run_jump()

    def _track_transient(self, reason):
        """瞬时状态（页面加载中 / 文档刚换页）每次换文档都会经过：记下它从何时开始，
        到宽限期满发一次信号——状态没变就不会有别的信号，界面这时来读 problem 才拿得到原因。"""
        if not (reason and self.status.get('stage') in self.TRANSIENT_STAGES):
            self._transient_since = None
            self._notice_timer.stop()
            return
        now = time.monotonic()
        if self._transient_since is None:
            self._transient_since = now
        self._notice_timer.start(
            max(0, int(self.TRANSIENT_NOTICE_MS - (now - self._transient_since) * 1000)) + 1)

    def _schedule_retry(self, reason):
        """没生效就按间隔重试，用尽为止（之后只靠 page_ready / 重新开关 / 换文档）。返回这次的间隔。"""
        if not reason or self._retries >= len(self.RETRY_MS):
            self._retry_timer.stop()
            return 0
        delay = self.RETRY_MS[self._retries]
        self._retries += 1
        self._retry_timer.start(delay)
        return delay

    def _log(self, reason, changed, delay):
        """落地日志：非瞬时的没生效立刻记并带上重试间隔；瞬时的只在重试用尽时记一次；恢复生效记一行。"""
        if not reason:
            self._gave_up = False
            if changed and self._watching:
                _logger().info('overlay active path=%s mapped=%s', self.path, self.status.get('mapped'))
            return
        detail = json.dumps(self.status, ensure_ascii=False)[:600]
        if self._retry_timer.isActive():
            self._gave_up = False
            if changed and self._transient_since is None:
                _logger().info('overlay inactive path=%s reason=%s retry_in_ms=%s detail=%s',
                               self.path, reason, delay, detail)
        elif not self._gave_up:
            self._gave_up = True
            _logger().warning('overlay inactive path=%s reason=%s (gave up after %s retries) detail=%s',
                              self.path, reason, self._retries, detail)

    def push(self, *_):
        web = getattr(self.preview, 'web', None)
        # A lazy preview is idle before its first document exists. A render that is still queued
        # (hidden preview) means the page shows something else: asking it would map the wrong DOM.
        scheduler = self.preview.__dict__.get('_render_scheduler')
        if (web is None or not getattr(self.preview, '_page_initialized', True)
                or (scheduler is not None and scheduler.pending)):
            self._applied({'stage': 'not-ready'})
            return
        from ui.widgets.markdown_preview import _read_asset
        from core.md_plugins.task_list import status_label
        from core.md_plugins.task_status import STATUS_ALL
        # 评审关着时页面只需要「撤掉评审界面」（setState 在 enabled 为假时不读后面的字段）：
        # 解析整份文档的开销只在评审模式开着时才有
        active = bool(self.enabled and self.path)
        state = dict(token=self.token, enabled=active,
                     comments=self.comments if active else [],
                     blocks=review_source_map(self.source, getattr(self.preview, '_edit_sources', []))
                     if active else {},
                     status_labels={value: status_label(value) for value in STATUS_ALL} if active else {})
        token = getattr(self.preview, '_dom_render_token', None)
        stale = '))return {stage:"stale-page"};'
        current = (('if(!document.querySelector(' + json.dumps(
            f'meta[name="worknode-render-token"][content="{token}"]') + stale)
            if token is not None else '')
        # 不等宿主的「页面就绪」标记（它要等 loadFinished：外部图片迟迟不回、加载完成通知
        # 丢失时得等 15 秒看门狗），直接问页面——模板末尾的脚本跑完（wbAppendTarget 已定义）
        # 且渲染令牌对得上，这份文档就已经可以评审。页面还没到这一步时由 _applied 按间隔重试。
        # 脚本把自己的执行结果回传给宿主（页面没就绪 / 不是文档页面 / 文档已换页 / 脚本异常 /
        # 可评审块数）：只管发出去不看结果的话，评审模式没在页面上生效时用户只会看到「点了没反应」。
        script = ('(function(){if(!document.getElementById("content-container"))'
                  'return document.readyState==="complete"?{stage:"no-container"}:{stage:"not-ready"};'
                  'if(typeof wbAppendTarget!=="function")return {stage:"not-ready"};'
                  + current
                  + 'if(!window.wbReview){' + _read_asset('document_review.js') + '\n}\n'
                  + 'try{return window.wbReview.setState(' + json.dumps(state, ensure_ascii=True) + ');}'
                  + 'catch(e){return {stage:"error",error:String(e&&e.message||e)};}})();')
        self._seq += 1
        web.page().runJavaScript(script, lambda value, seq=self._seq: self._applied(value, seq))

    def feedback(self, request_id, error=''):
        web = getattr(self.preview, 'web', None)
        if web is not None:
            web.page().runJavaScript('window.wbReview && window.wbReview.feedback(' +
                json.dumps(request_id) + ',' + json.dumps(error, ensure_ascii=True) + ');')
