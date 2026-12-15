"""WorkNode desktop surface for phones: fill in the relay, share projects, approve what phones ask for."""
from ui.i18n import tr
from dataclasses import dataclass
from pathlib import Path
import time

from PyQt6.QtCore import QSize, Qt, QTimer
from ui.widgets.buttons import set_primary
from ui.widgets.described_item_delegate import DescribedItemDelegate, configure_described_list
from ui.widgets.scroll_wrap import wrap_scroll
from ui.widgets.qt import (QAbstractItemView, QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                           QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTabWidget,
                           QVBoxLayout, QWidget)

from config.settings import load_settings
from config.runtime_paths import APP_ROOT
from core.ai_module import run_client_key
from core.ai_module.run_tracker import get_run_tracker
from core.companion import settings as relay_settings
from core.companion.accounts import open_local_accounts
from core.companion.api import CompanionAPI
from core.companion.projects import candidates, progress
from core.companion.relay import RelayConnector
from core.companion import ai_settings
from utils.async_worker import run_cpu

DESCRIPTION = Qt.ItemDataRole.UserRole + 1   # the grey second line of every row, see described_item_delegate
EMPTY = {
    'inbox': ('没有待确认的任务', '手机提交的任务会出现在这里'),
    'applications': ('没有等待同意的申请', '手机在 App 里「申请账号」后会出现在这里'),
    'accounts': ('还没有同意过账号', '同意后的账号会列在这里'),
}


@dataclass(frozen=True)
class Row:
    title: str
    description: str
    data: object            # what the row is about; the action buttons read it back
    tooltip: str = ''


def _identity(data):
    """What makes a row the same row across refreshes: a request's id, or an account's name."""
    return data[0] if isinstance(data, tuple) else getattr(data, 'username', None)


def _when(stamp):
    return time.strftime('%m-%d %H:%M', time.localtime(stamp)) if stamp else ''


def _first_line(text):
    line = next((part.strip() for part in text.splitlines() if part.strip()), '')
    return ' '.join(line.split())


def _described(name):
    """A choice list the way the rest of WorkNode draws them: bold title, grey second line, uniform rows."""
    listing = QListWidget()
    listing.setObjectName(name)   # its row style is attached by object name
    configure_described_list(listing, description_role=DESCRIPTION)
    listing.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    return listing


def _row(listing, row):
    item = QListWidgetItem(row.title)
    item.setData(DESCRIPTION, row.description)
    item.setData(Qt.ItemDataRole.UserRole, row.data)
    item.setSizeHint(QSize(0, DescribedItemDelegate.row_height(listing.font())))
    if row.tooltip:
        item.setToolTip(row.tooltip)
    return item


def _stacked(caption, field):
    """A label on its own line above the field, the way the plugin dialogs lay out their forms."""
    column = QVBoxLayout()
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(6)
    column.addWidget(QLabel(caption))
    column.addWidget(field)
    return column


class CompanionDialog(QDialog):
    def __init__(self, host):
        super().__init__(host)
        self._host = host
        self._api = None            # the companion API, present only while connected
        self._accounts = open_local_accounts()  # shared by the local lists and each relay connection
        self._connector = None      # its link to the relay
        self._service_url = ''      # what phones fill in
        self._tracked = {}          # request id -> (inbox, run key) for approved tasks still running
        from ui.companion_documents import CompanionDocuments
        self._documents = CompanionDocuments(host, self)
        self._shown = {}            # last rows rendered into each list
        self._progress = None       # keeps the background job that counts plan steps alive
        self._self_project = APP_ROOT.resolve()
        self.setWindowTitle(tr('手机协作'))
        self.setMinimumSize(560, 380)
        available = self.screen().availableGeometry()
        self.resize(min(760, available.width() - 32), min(780, available.height() - 64))
        content = QWidget(self)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)
        outer = QVBoxLayout(self)
        outer.addWidget(wrap_scroll(content), 1)
        layout.setSpacing(14)
        # The break is written out: left to wrap by itself, the line ends in the middle of 「断开」.
        tip = QLabel(tr('手机通过中转服务器访问这台电脑。只共享勾选的项目；手机发来的任务和账号申请都在这里确认。\n'
                     '启动时恢复上次连接；手动点「断开」后不自动连接。关闭此窗口保持连接。'))
        tip.setObjectName('mutedText')
        tip.setWordWrap(True)
        layout.addWidget(tip)
        layout.addLayout(self._relay_row())
        self.phone_address = QLineEdit(readOnly=True)
        self.phone_address.setAccessibleName(tr('手机连接地址'))
        self.phone_address.setPlaceholderText(tr('填写服务器地址和端口后生成'))
        self.copy_address = QPushButton(tr('复制地址'))
        self.copy_address.setAutoDefault(False)
        self.copy_address.clicked.connect(self._copy_address)
        self.address.textChanged.connect(self._update_phone_address)
        self.port.valueChanged.connect(self._update_phone_address)
        self._update_phone_address()
        phone = QHBoxLayout()
        phone.addWidget(QLabel(tr('手机连接地址')))
        phone.addWidget(self.phone_address, 1)
        phone.addWidget(self.copy_address)
        layout.addLayout(phone)

        self.status = QLabel(tr('未连接'))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        # Choosing projects comes first, so that list keeps its share of the height even while the tabs fill up.
        layout.addLayout(self._projects_section(), 2)
        layout.addWidget(self._tabs(), 3)
        footer = QHBoxLayout()
        footer.addStretch(1)
        self.close_button = QPushButton(tr('关闭'))
        self.close_button.setAutoDefault(False)
        self.close_button.setToolTip(tr('关闭窗口，保持中转连接'))
        self.close_button.clicked.connect(self.close)
        footer.addWidget(self.close_button)
        outer.addLayout(footer)
        self._refresh()

        saved = relay_settings.load()
        if saved:
            # A plain connection exists only for a relay on this very machine; the form has to keep saying so.
            self.address.setText(saved.address if saved.secure else f'http://{saved.address}')
            self.port.setValue(saved.port)
            self.key.setText(saved.key)
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self._refresh)

    def _relay_row(self):
        """The three values copied from the relay's admin page, and the button that uses them."""
        self.address = QLineEdit()
        self.address.setPlaceholderText(tr('例如 1.2.3.4 或 relay.example.com'))
        self.address.setAccessibleName(tr('中转服务器地址'))
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(8443)
        self.port.setAccessibleName(tr('服务端口'))
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText(tr('创建服务后得到的 key'))
        self.key.setAccessibleName(tr('服务 key'))
        self.key.returnPressed.connect(self._toggle)
        self.toggle = QPushButton(tr('连接'))
        self.toggle.setAutoDefault(False)
        self.toggle.setMinimumHeight(max(field.sizeHint().height() for field in (self.address, self.port, self.key)))
        self.toggle.clicked.connect(self._toggle)
        set_primary(self.toggle)
        row = QHBoxLayout()
        row.setSpacing(14)
        for caption, field, stretch in (('服务器地址', self.address, 3), ('端口', self.port, 1), ('key', self.key, 3)):
            row.addLayout(_stacked(caption, field), stretch)
        row.addLayout(_stacked(' ', self.toggle))   # the empty caption keeps the button level with the fields
        return row

    def _update_phone_address(self, *_):
        try:
            url = relay_settings.service_url(self.address.text(), self.port.value())
        except ValueError:
            url = ''
        self.phone_address.setText(url)
        self.copy_address.setEnabled(bool(url))
        self.copy_address.setText(tr('复制地址'))

    def _copy_address(self):
        if url := self.phone_address.text():
            QApplication.clipboard().setText(url)
            self.copy_address.setText(tr('已复制'))

    def _projects_section(self):
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(8)
        heading = QHBoxLayout()
        caption = QLabel(tr('共享项目'))
        font = caption.font()
        font.setBold(True)
        caption.setFont(font)
        self.summary = QLabel()
        self.summary.setObjectName('mutedText')
        heading.addWidget(caption)
        heading.addStretch(1)
        heading.addWidget(self.summary)
        column.addLayout(heading)

        self.projects = _described('companionProjects')
        self.projects.setAccessibleName(tr('勾选要共享的项目'))
        paths = candidates(load_settings().workspace_dir, self_project=self._self_project)
        selected = relay_settings.load_shared_projects()
        for path in paths:
            if path == self._self_project:
                row = Row('WorkNode（本机）', '开发 WorkNode 自身；手机任务仍需电脑端确认', str(path))
            else:
                row = Row(path.name, '', str(path))
            item = _row(self.projects, row)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if path in selected else Qt.CheckState.Unchecked)
            self.projects.addItem(item)
        if not paths:
            item = _row(self.projects, Row('工作区里没有可共享的项目', '在「设置」里选好工作区后，这里会列出项目', None))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.projects.addItem(item)
        self.projects.setMinimumHeight(3 * DescribedItemDelegate.row_height(self.projects.font()) + 14)
        self.projects.model().dataChanged.connect(self._on_project_selection_changed)
        self.summary.setText(f'已勾选 {len(self._shared())} 个项目')
        # How far each plan has got is a second line, not the point of this window: read it off the UI thread.
        self._progress = run_cpu(progress, self._show_progress, args=(paths,))
        column.addWidget(self.projects, 1)
        return column

    def _show_progress(self, result):
        for index in range(self.projects.count()):
            item = self.projects.item(index)
            path = item.data(Qt.ItemDataRole.UserRole)
            if path is None:
                continue
            done, total = result.get(Path(path), (0, 0))
            item.setData(DESCRIPTION, f'{done}/{total} 个步骤完成' if total else '暂无计划步骤')

    def _on_project_selection_changed(self, _first, _last, roles):
        if Qt.ItemDataRole.CheckStateRole not in roles:
            return  # Updating the progress description is not a change to sharing.
        paths = self._shared()
        self.summary.setText(f'已勾选 {len(paths)} 个项目')
        visible = {Path(self.projects.item(index).data(Qt.ItemDataRole.UserRole))
                   for index in range(self.projects.count())
                   if self.projects.item(index).data(Qt.ItemDataRole.UserRole)}
        # Keep selections for temporarily unavailable projects; a missing workspace
        # must not silently erase the user's sharing choices.
        paths.extend(path for path in relay_settings.load_shared_projects()
                     if path not in visible and path not in paths)
        try:
            relay_settings.save_shared_projects(paths)
        except OSError:
            self.status.setText(tr('共享项目勾选未能保存。请检查数据目录是否可写，再重新勾选。'))
        else:
            self.status.setText(tr('未连接'))

    def _tabs(self):
        self.prompt = QPlainTextEdit(readOnly=True)
        self.prompt.setPlaceholderText(tr('选择一条任务查看原文'))
        self.prompt.setMinimumHeight(72)
        self.tabs = QTabWidget()
        self.inbox, (self.reject, self.approve) = self._tab(
            'inbox', '手机任务', '待确认的手机任务', [('拒绝', self._reject), ('确认并运行', self._approve)], self.prompt)
        self.applications, (self.deny, self.allow) = self._tab(
            'applications', '账号申请', '等待同意的账号申请',
            [('拒绝', lambda: self._decide(False)), ('同意', lambda: self._decide(True))])
        self.accounts, (self.remove,) = self._tab(
            'accounts', '已有账号', '已同意的账号', [('移除账号', self._remove_account)])
        set_primary(self.approve)
        set_primary(self.allow)
        return self.tabs

    def _tab(self, key, title, name, actions, detail=None):
        """One list, an optional read-only detail box and a right-aligned row of buttons.

        Every button acts on the selected row, so the buttons stay disabled until there is one.
        """
        listing = _described(f'companion{key.capitalize()}')
        listing.setAccessibleName(name)
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(4, 10, 4, 4)
        column.setSpacing(10)
        column.addWidget(listing, 2)   # the rows matter more than the detail box under them
        if detail is not None:
            column.addWidget(detail, 1)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        buttons = []
        for label, slot in actions:
            button = QPushButton(label)
            button.setMinimumHeight(32)
            button.setAutoDefault(False)
            button.setEnabled(False)
            button.clicked.connect(slot)
            row.addWidget(button)
            buttons.append(button)
        listing.currentItemChanged.connect(lambda *_: self._select(listing, buttons, detail))
        column.addLayout(row)
        self.tabs.addTab(page, title)
        return listing, buttons

    def _select(self, listing, buttons, detail):
        item = listing.currentItem()
        data = item.data(Qt.ItemDataRole.UserRole) if item else None
        for button in buttons:
            button.setEnabled(data is not None)
        if detail is not None:
            text = data[2] if data is not None else ''
            if data is not None and self._api is not None:
                request = self._api.requests.detail(data[0], data[3])
                if request and request['run_options']:
                    text += '\n\n【保存项目 AI 配置】\n' if request['kind'] == 'ai_config' else '\n\n【本次 AI 配置】\n'
                    text += ai_settings.describe(request['run_options'])
            detail.setPlainText(text)

    def _shared(self):
        return [Path(item.data(Qt.ItemDataRole.UserRole)) for index in range(self.projects.count())
                if (item := self.projects.item(index)).data(Qt.ItemDataRole.UserRole)
                and item.checkState() == Qt.CheckState.Checked]

    def _toggle(self):
        if self._api is not None:
            self.disable(manual=True)
            return
        self._connect()

    def restore_connection(self):
        if self._api is None and relay_settings.should_connect():
            self._connect()

    def _connect(self):
        try:
            settings = relay_settings.parse(self.address.text(), self.port.value(), self.key.text())
            self._api = CompanionAPI(self._shared(), accounts=self._accounts,
                                      trusted_paths=(self._self_project,), documents=self._documents,
                                      render_output=self._documents.output)
            self._documents.output_views.clear()
        except ValueError as exc:
            self._api = None
            self.status.setText(str(exc))
            return
        try:
            relay_settings.save(settings)   # only remembered for next time; failing to save is not fatal
        except OSError:
            pass
        self._service_url = settings.service_url
        self._connector = RelayConnector(settings, self._api)
        self._connector.start()
        self._lock(True)
        self.timer.start()
        self._refresh()

    def _lock(self, locked):
        for widget in (self.address, self.port, self.key, self.projects):
            widget.setEnabled(not locked)
        self.toggle.setText(tr('断开') if locked else tr('连接'))

    def disable(self, *, manual=False):
        """Shutdown stops this link; only a manual disconnect cancels next startup."""
        remembered = True
        if manual:
            try:
                relay_settings.set_auto_connect(False)
            except OSError:
                remembered = False
        self.timer.stop()
        connector, self._connector, self._api = self._connector, None, None
        if connector is not None:
            connector.stop()
        self._lock(False)
        self._refresh()
        self.status.setText(tr('已断开；已启动的 AI 任务继续在电脑运行。') if remembered else
                            tr('已断开，但未能保存断开状态。请检查数据目录是否可写。'))

    def _refresh(self):
        for key, (inbox, run_key) in list(self._tracked.items()):
            if state := get_run_tracker().result(run_key):
                inbox.transition(key, 'running', state)
                self._tracked.pop(key, None)
        api = self._api
        tasks = api.requests.pending() if api is not None else []
        account_store = api.accounts if api is not None else self._accounts
        applications, accounts = account_store.pending(), account_store.approved()
        for index, (title, rows) in enumerate((('手机任务', tasks), ('账号申请', applications), ('已有账号', accounts))):
            self.tabs.setTabText(index, f'{title} ({len(rows)})' if rows else title)
        link = self._connector.link if self._connector else None
        self.status.setText(self._status(link, len(tasks), len(applications)))
        self._render(self.inbox, [
            Row(_first_line(task[2]), f'提交人 {task[3]} · {self._project_name(task[1])}', task, task[2])
            for task in tasks], EMPTY['inbox'])
        self._render(self.applications, [
            Row(account.username, f'申请于 {_when(account.applied_at)}' + (f' · {account.note}' if account.note else ''),
                account, account.note)
            for account in applications], EMPTY['applications'])
        self._render(self.accounts, [
            Row(account.username, f'同意于 {_when(account.decided_at)}', account) for account in accounts],
            EMPTY['accounts'])

    def _status(self, link, tasks, applications):
        if link is None or link.status == 'stopped':
            return '未连接'
        text = link.detail if link.status != 'online' else f'已连接中转。手机 App 里填：{self._service_url}'
        return text + (f' · {tasks} 条待确认任务' if tasks else '') + (f' · {applications} 个账号申请' if applications else '')

    def _project_name(self, project_id):
        path = self._api.projects.path(project_id)
        return path.name if path else '项目已移除'

    def _render(self, listing, rows, empty):
        """Rebuild a list only when its rows changed; the selection follows the same row."""
        if self._shown.get(listing) == rows:
            return
        self._shown[listing] = rows
        current = listing.currentItem()
        keep = _identity(current.data(Qt.ItemDataRole.UserRole)) if current is not None else None
        listing.clear()
        if not rows:
            item = _row(listing, Row(*empty, None))
            item.setFlags(Qt.ItemFlag.NoItemFlags)   # says what is missing; cannot be picked
            listing.addItem(item)
        for row in rows:
            item = _row(listing, row)
            listing.addItem(item)
            if _identity(row.data) == keep:
                listing.setCurrentItem(item)
        if rows and listing is self.inbox and listing.currentItem() is None:
            listing.setCurrentRow(0)

    def _placeholders(self):
        """What each list says while it is empty: before connecting, after disconnecting, or when there is nothing to do."""
        for listing, empty in ((self.inbox, EMPTY['inbox']), (self.applications, EMPTY['applications']),
                               (self.accounts, EMPTY['accounts'])):
            self._render(listing, [], empty)

    def _reject(self):
        item = self.inbox.currentItem()
        if self._api is not None and item is not None:
            self._api.requests.transition(item.data(Qt.ItemDataRole.UserRole)[0], 'pending', 'rejected')
            self._refresh()

    def _approve(self):
        api, item = self._api, self.inbox.currentItem()
        if api is None or item is None:
            return
        key, project, prompt, _owner = item.data(Qt.ItemDataRole.UserRole)
        path = api.projects.path(project)
        request = api.requests.detail(key, _owner)
        if request and request['kind'] == 'preview_action':
            if path is None or not api.requests.transition(key, 'pending', 'running'):
                return
            try:
                self._documents.execute(path, request['action'])
                api.requests.conclude(key, '围栏执行请求已交给 Windows，进度和结果继续同步到任务内容。')
                api.requests.transition(key, 'running', 'finished')
            except Exception as exc:
                api.requests.output(key, str(exc))
                api.requests.transition(key, 'running', 'failed')
                QMessageBox.warning(self, tr('围栏执行'), str(exc))
            self._refresh()
            return
        if request and request['kind'] == 'ai_config':
            self._approve_config(api, key, path, request['run_options'])
            return
        current = self._host._project_dir(path.name) if path else None
        if path is not None and path == self._self_project:
            self._host.open_project_dir(str(path))
        elif not current or Path(current).resolve() != path:
            QMessageBox.warning(self, tr('手机任务'), tr('项目或工作区已变更，请让手机重新提交。'))
            return
        else:
            self._host.open_project(path.name, initialize_ai=False)
        ctx = self._host._active_workspace()
        panel = ctx.panel if ctx else None
        if not panel or panel._project is None or Path(panel._project.local_path).resolve() != path:
            QMessageBox.warning(self, tr('手机任务'), tr('没有成功打开该项目，请在开始工作页检查项目后重试。'))
            return
        if panel._any_run_alive():
            QMessageBox.information(self, tr('手机任务'), tr('这个项目还在执行，请等当前任务结束后再确认。'))
            return
        inbox = api.requests
        if not inbox.transition(key, 'pending', 'running'):
            return
        try:
            self._host.switch_page(0)
            self._host.ensure_ai_output_visible()

            def finished(code, error):
                entry = self._tracked.pop(key, None)
                state = get_run_tracker().result(entry[1]) if entry else None
                if error:
                    inbox.output(key, '\n' + error + '\n', 'error')
                inbox.transition(key, 'running', state or ('failed' if code or error else 'finished'))

            run_id = panel.start_companion_task(
                prompt, finished, on_output=lambda text, subtype='': inbox.output(key, text, subtype),
                on_result=lambda text: inbox.conclude(key, text), run_options=request['run_options'])
            if run_id and hasattr(ctx, 'run'):
                run = ctx.run(run_id)
                if run is not None and run.target is not None:
                    self._documents.output_views[key] = run.target
            if run_id and inbox.detail(key, _owner)['state'] == 'running':
                self._tracked[key] = (inbox, run_client_key(ctx.key, run_id))
            elif not run_id:
                inbox.output(key, '启动失败，请检查电脑端项目 AI 配置。\n')
                inbox.transition(key, 'running', 'failed')
        except Exception:
            inbox.output(key, '启动失败，请检查电脑端项目 AI 配置。\n')
            inbox.transition(key, 'running', 'failed')
            QMessageBox.warning(self, tr('手机任务'), tr('启动失败，请检查项目 AI 配置。'))
        self._refresh()

    def _approve_config(self, api, key, path, options):
        if path is None or not api.requests.transition(key, 'pending', 'running'):
            return
        try:
            ai_settings.save_defaults(path, options)
        except (OSError, ValueError) as exc:
            api.requests.output(key, f'AI 配置保存失败：{exc}\n')
            api.requests.transition(key, 'running', 'failed')
            QMessageBox.warning(self, tr('AI 配置'), f'配置没有保存成功：{exc}')
        else:
            api.requests.output(key, '项目 AI 配置已保存。\n')
            api.requests.conclude(key, '已更新项目 AI 配置：\n' + ai_settings.describe(options))
            api.requests.transition(key, 'running', 'finished')
        self._refresh()

    def _decide(self, approve):
        item = self.applications.currentItem()
        if item is None:
            return
        username = item.data(Qt.ItemDataRole.UserRole).username
        self._account(lambda: self._api.accounts.decide(username, approve),
                      f'已同意 {username}，对方现在可以用申请时的账号和密码登录。' if approve
                      else f'已拒绝 {username} 的申请，对方可以重新申请。')

    def _remove_account(self):
        item = self.accounts.currentItem()
        if item is None:
            return
        username = item.data(Qt.ItemDataRole.UserRole).username
        asked = QMessageBox.question(self, tr('移除账号'), f'移除后 {username} 的手机会退出登录，需要重新申请。确认移除？')
        if asked == QMessageBox.StandardButton.Yes:
            self._account(lambda: self._api.accounts.remove(username), f'已移除账号 {username}。')

    def _account(self, action, message):
        """Run one desktop-side account change; a file that cannot be written is reported, never raised."""
        if self._api is None:
            return
        try:
            action()
        except OSError as exc:
            QMessageBox.warning(self, tr('账号'), f'账号信息没有保存成功：{exc}')
            return
        self._refresh()
        self.status.setText(message)
