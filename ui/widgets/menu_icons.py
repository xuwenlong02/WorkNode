"""One palette-aware line-icon style for native application menus."""
import base64
import json
import re
import unicodedata

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPalette, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from ui.widgets.qt import QApplication


# All artwork uses the same 16-unit grid, round caps and 1.4-unit stroke.
_SHAPES = {
    'add': '<circle cx="8" cy="8" r="5.8"/><path d="M8 5v6M5 8h6"/>',
    'insert': '<path d="M6 3h8M6 8h8M6 13h8M1 5l3 3-3 3"/>',
    'delete': '<path d="M2.5 4.5h11M6 4.5V2.5h4v2M4 4.5l.7 9h6.6l.7-9M6.5 7v4M9.5 7v4"/>',
    'edit': '<path d="M3 10.5 10.8 2.7a1 1 0 0 1 1.4 0l1.1 1.1a1 1 0 0 1 0 1.4L5.5 13 2 14zM9.5 4l2.5 2.5"/>',
    'settings': '<path d="M3.5 2v3m0 4v5M8 2v6m0 4v2M12.5 2v1m0 4v7M1.5 5h4v4h-4zM6 8h4v4H6zM10.5 3h4v4h-4z"/>',
    'copy': '<rect x="5.5" y="5.5" width="8" height="8" rx="1"/><path d="M10.5 5.5v-3h-8v8h3"/>',
    'paste': '<path d="M5 3H3v11h10V3h-2M5 2h6v3H5zM5.5 8h5M5.5 11h5"/>',
    'cut': '<circle cx="4" cy="11.5" r="2"/><circle cx="12" cy="11.5" r="2"/><path d="m5 10 7-8M11 10 4 2"/>',
    'folder': '<path d="M2 4h5l1.5 2H14v7H2zM2 6V3h5l1.5 1H14v2"/>',
    'file': '<path d="M3.5 2h6l3 3v9h-9zM9.5 2v4h3M6 9h4M6 11.5h4"/>',
    'save': '<path d="M8 2v7M5.5 6.5 8 9l2.5-2.5M2.5 10v3.5h11V10"/>',
    'refresh': '<path d="M13 6a5.5 5.5 0 1 0 .2 4M13 2v4H9"/>',
    'undo': '<path d="M6 3 2 7l4 4M2 7h7a4 4 0 0 1 4 4v2"/>',
    'redo': '<path d="m10 3 4 4-4 4M14 7H7a4 4 0 0 0-4 4v2"/>',
    'up': '<path d="m3 7 5-5 5 5M8 2v12"/>',
    'down': '<path d="m3 9 5 5 5-5M8 2v12"/>',
    'home': '<path d="m1.5 7 6.5-5.5L14.5 7M3.5 5.5V14h3V9.5h3V14h3V5.5"/>',
    'preview': '<path d="M1 8s2.5-5 7-5 7 5 7 5-2.5 5-7 5-7-5-7-5z"/><circle cx="8" cy="8" r="2"/>',
    'help': '<circle cx="8" cy="8" r="6"/><path d="M6 6a2 2 0 1 1 3 1.7c-1 .5-1 1-1 1.8M8 12h.01"/>',
    'info': '<circle cx="8" cy="8" r="6"/><path d="M8 7v5M8 4.5h.01"/>',
    'usage': '<path d="M2 2v12h12M5 11V8M8.5 11V5M12 11V3"/>',
    'tasks': '<rect x="2" y="2.5" width="4" height="4" rx=".5"/><path d="m2.5 4.5 1 1 2-2M9 4.5h5M2 10h4M9 10h5M2 13.5h12"/>',
    'plugin': '<path d="M2 3h4a2 2 0 1 1 4 0h4v4a2 2 0 1 0 0 4v3h-4a2 2 0 1 0-4 0H2v-4a2 2 0 1 0 0-4z"/>',
    'workflow': '<rect x="6" y="1.5" width="4" height="4" rx=".5"/><rect x="1.5" y="10.5" width="4" height="4" rx=".5"/><rect x="10.5" y="10.5" width="4" height="4" rx=".5"/><path d="M8 5.5V8M3.5 10.5V8h9v2.5"/>',
    'book': '<path d="M8 4c-2-2-4-2-6-1v10c2-1 4-1 6 1 2-2 4-2 6-1V3c-2-1-4-1-6 1zM8 4v10"/>',
    'terminal': '<rect x="1.5" y="2.5" width="13" height="11" rx="1"/><path d="m4 6 2.5 2L4 10M8.5 10h3"/>',
    'loop': '<path d="M3 6a5.5 5.5 0 0 1 10-1M13 2v3H10M13 10a5.5 5.5 0 0 1-10 1M3 14v-3h3"/>',
    'inout': '<path d="M5 2v12m-3-3 3 3 3-3M11 14V2m-3 3 3-3 3 3"/>',
    'link': '<path d="m6.5 5 2-2a3 3 0 0 1 4.5 4l-2 2M9.5 11l-2 2a3 3 0 0 1-4.5-4l2-2M5.5 10.5l5-5"/>',
    'external': '<path d="M9 2h5v5M14 2 7 9M6 3H2v11h11v-4"/>',
    'search': '<circle cx="6.5" cy="6.5" r="4.5"/><path d="m10 10 4 4"/>',
    'select': '<path d="M2 5V2h3M11 2h3v3M14 11v3h-3M5 14H2v-3"/><rect x="5" y="5" width="6" height="6" rx=".5"/>',
    'expand': '<path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4"/>',
    'restore': '<rect x="2" y="5" width="9" height="9" rx="1"/><path d="M5 5V2h9v9h-3"/>',
    'vertical_expand': '<path d="M2 2h12M2 14h12M8 3v10M5 6l3-3 3 3M5 10l3 3 3-3"/>',
    'vertical_restore': '<path d="M2 5h12M2 11h12M8 1v4M5 2l3 3 3-3M8 15v-4M5 14l3-3 3 3"/>',
    'close': '<path d="m3 3 10 10M13 3 3 13"/>',
    'play': '<path d="m5 2 8 6-8 6z"/>',
    'pause': '<path d="M5 3v10M11 3v10"/>',
    'check': '<path d="m2 8 4 4L14 4"/>',
    'blocked': '<circle cx="8" cy="8" r="6"/><path d="m4 4 8 8"/>',
    'pending': '<circle cx="8" cy="8" r="5.5"/><path d="M8 4v4l3 2"/>',
    'item': '<circle cx="8" cy="8" r="2"/>',
    'phone': '<rect x="4" y="1.5" width="8" height="13" rx="1.7"/><path d="M7 11.5h2"/>',
    'devices': '<rect x="1.5" y="2.5" width="11" height="8" rx="1"/><path d="M4 13.5h4M6.5 10.5v3"/><rect x="9.5" y="6.5" width="5" height="7.5" rx="1" fill="none"/>',
    'repository': '<path d="M3 12V3a1 1 0 0 1 1-1h9v12H4.5a1.5 1.5 0 0 1 0-3H13M6 4.5h4"/>',
    'window': '<rect x="1.5" y="2.5" width="13" height="11" rx="1.25"/><path d="M1.5 6h13"/>',
    'layout': '<rect x="1.5" y="2.5" width="13" height="11" rx="1.25"/><path d="M6 2.5v11M6 9h8.5"/>',
    'sidebar': '<rect x="1.5" y="2.5" width="13" height="11" rx="1.25"/><path d="M6 2.5v11m5-8-2.5 2.5 2.5 2.5"/>',
    'sun': '<circle cx="8" cy="8" r="3"/><path d="M8 1.5v1M8 13.5v1M1.5 8h1M13.5 8h1M3.4 3.4l.7.7m7.8 7.8.7.7m0-9.2-.7.7m-7.8 7.8-.7.7"/>',
    'moon': '<path d="M14 9.2A6 6 0 0 1 6.8 2 6.2 6.2 0 1 0 14 9.2z"/>',
    'exit': '<path d="M7.5 2.5H3v11h4.5M7 8h7m-3-3 3 3-3 3"/>',
    'export': '<path d="M8 10V2m-3 3 3-3 3 3M2.5 10v3.5h11V10"/>',
    'star': '<path d="m8 1.7 1.9 4 4.4.6-3.2 3.2.7 4.5L8 11.9l-3.8 2.1.7-4.5-3.2-3.2 4.4-.6z"/>',
    'image': '<rect x="1.5" y="2.5" width="13" height="11" rx="1.3"/><circle cx="5" cy="6" r="1"/><path d="m2 12 4-3 2 1.5 3-3 3 3"/>',
    'network': '<circle cx="8" cy="8" r="6"/><ellipse cx="8" cy="8" rx="2.5" ry="6"/><path d="M2.5 8h11"/>',
    'code': '<path d="M5 4.5 1.5 8 5 11.5m6-7L14.5 8 11 11.5M9 2.5l-2 11"/>',
    'compare': '<path d="M6 2H2v11h4m4-11h4v11h-4M8 1.5v13M3.5 6h1m-1 3h1m7-3h1m-1 3h1"/>',
    'tool': '<path d="M9 6 3 12a1.4 1.4 0 0 0 2 2l6-6a4 4 0 0 0 3.5-5l-3 2-1.6-1.6 2-3A4 4 0 0 0 9 6z"/>',
    'inbox': '<path d="M4 3h8l2.5 5v5H1.5V8L4 3zM2 8h3.5l1 2h3l1-2H14"/>',
    'checked': '<rect x="2.5" y="2.5" width="11" height="11" rx="1.5"/><path d="m5 8 2 2 4-4"/>',
    'unchecked': '<rect x="2.5" y="2.5" width="11" height="11" rx="1.5"/>',
    'radio_on': '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="2" fill="currentColor"/>',
    'radio_off': '<circle cx="8" cy="8" r="5.5"/>',
    'chevron_right': '<path d="m6 3 5 5-5 5"/>',
    'chevron_left': '<path d="m10 3-5 5 5 5"/>',
    'filter': '<path d="M2 3h12L9.5 8v4l-3 1.5V8z"/>',
    'chevron_down': '<path d="m3.5 6 4.5 4.5L12.5 6"/>',
}

_KINDS = {
    'copy': 'copy', 'delete': 'delete', 'settings': 'settings', 'edit': 'edit',
    'add_task': 'add', 'insert_task': 'insert', 'delete_task': 'delete', 'edit_task': 'edit',
    'create_subproject': 'folder', 'subprojects': 'folder', 'add_dir': 'folder',
    'add_plugin': 'plugin', 'plugin_help': 'help', 'view_task': 'preview',
    'predefined_tasks': 'workflow', 'skill_list': 'book', 'usage': 'usage',
    'powershell': 'terminal', 'wsl': 'terminal', 'gitbash': 'terminal',
    'lesson': 'book', 'tasklist': 'tasks', 'flowchart': 'workflow', 'flowref': 'workflow',
    'flow_status': 'tasks', 'loop': 'loop', 'output': 'file', 'output_show': 'preview',
    'inout': 'inout', 'action': 'check', 'web': 'network', 'archify': 'workflow',
    'loopref': 'loop', 'copy_content': 'copy', 'paste_before': 'paste', 'paste_after': 'paste',
    'prompt': 'edit', 'content': 'edit', 'save_directory': 'save', 'save_file': 'save',
    'reload_directory': 'refresh', 'reload_file': 'refresh', 'set_base': 'folder',
    'new_file': 'file', 'new_directory': 'folder', 'open_with': 'external',
    'explorer': 'folder', 'copy_path': 'link', 'copy_relative_path': 'link', 'root': 'home',
}

# Match specific actions before broad words; unknown extension actions receive
# the same neutral icon rather than silently leaving gaps in the icon column.
_LABEL_KINDS = (
    ('手机协作', 'phone'), ('设备管理', 'devices'), ('设备鼠标', 'devices'), ('设备映射', 'devices'),
    ('开始工作', 'home'), ('工作产出', 'file'), ('仓库管理', 'repository'), ('库管理', 'repository'),
    ('skill管理', 'book'),
    ('开发助手', 'tool'), ('待确认卡片', 'inbox'), ('左侧导航', 'sidebar'), ('收起导航', 'sidebar'),
    ('展开导航', 'sidebar'), ('空闲 3 分钟', 'pending'), ('还原已保存布局', 'restore'),
    ('重置为默认布局', 'undo'), ('保存当前布局', 'save'), ('切换主题', 'sun'),
    ('亮色', 'sun'), ('暗色', 'moon'), ('主题', 'sun'), ('布局', 'layout'),
    ('ai 输出', 'code'), ('主视图', 'window'), ('log', 'file'), ('窗口', 'window'),
    ('打开项目', 'folder'), ('新建项目', 'add'), ('扫描项目', 'search'),
    ('退出全屏', 'vertical_restore'), ('关于 worknode', 'info'), ('退出', 'exit'),
    ('使用说明', 'help'), ('使用帮助', 'help'),
    ('添加插件', 'plugin'), ('插件设置', 'settings'), ('插件内容', 'edit'),
    ('编辑器插件', 'plugin'), ('资源管理器', 'folder'), ('图表', 'usage'),
    ('最近目录', 'pending'), ('收藏', 'star'), ('截图', 'image'),
    ('文件大纲', 'tasks'), ('与磁盘比较', 'compare'), ('替换', 'redo'),
    ('重新检测', 'refresh'), ('自定义终端', 'settings'), ('终端', 'terminal'),
    ('ai完成', 'check'), ('ai 完成', 'check'), ('未解决', 'pending'),
    ('导入', 'save'), ('导出', 'export'), ('上传', 'export'), ('下载', 'save'),
    ('载入', 'folder'), ('存为', 'save'), ('浏览器打开', 'external'), ('打开草稿', 'edit'),
    ('关闭左侧标签', 'chevron_left'), ('关闭右侧标签', 'chevron_right'), ('关闭所有', 'close'),
    ('复制 pr 地址', 'link'), ('设置提示词', 'edit'), ('可视化编辑流程', 'workflow'),
    ('创建循环', 'loop'), ('清空内容', 'delete'),
    ('纵向全屏', 'vertical_expand'),
    ('打开预览', 'preview'), ('用...打开', 'external'), ('用…打开', 'external'),
    ('打开', 'external'),
    ('复制相对路径', 'link'), ('复制路径', 'link'), ('关联', 'link'),
    ('剪切', 'cut'), ('cut', 'cut'), ('复制', 'copy'), ('copy', 'copy'),
    ('粘贴', 'paste'), ('paste', 'paste'), ('撤销', 'undo'), ('undo', 'undo'),
    ('重做', 'redo'), ('redo', 'redo'), ('全选', 'select'), ('select all', 'select'),
    ('删除', 'delete'), ('移除', 'delete'), ('delete', 'delete'),
    ('设置', 'settings'), ('配置', 'settings'), ('管理', 'settings'), ('settings', 'settings'),
    ('重命名', 'edit'), ('修改', 'edit'), ('编辑', 'edit'), ('rename', 'edit'),
    ('保存', 'save'), ('save', 'save'), ('刷新', 'refresh'), ('重载', 'refresh'), ('reload', 'refresh'),
    ('回到上一级', 'up'), ('上移', 'up'), ('下移', 'down'), ('根目录', 'home'), ('首页', 'home'),
    ('新建文件夹', 'folder'), ('目录', 'folder'), ('资源管理器', 'folder'), ('子项目', 'folder'),
    ('新建文件', 'file'), ('添加', 'add'), ('新增', 'add'), ('插入', 'insert'),
    ('预览', 'preview'), ('查看', 'preview'), ('帮助', 'help'), ('说明', 'help'), ('help', 'help'),
    ('搜索', 'search'), ('查找', 'search'), ('find', 'search'),
    ('浏览器', 'external'),
    ('技能', 'book'), ('skill', 'book'), ('循环', 'loop'), ('工作流', 'workflow'), ('插件', 'plugin'),
    ('token', 'usage'), ('消费', 'usage'), ('运行', 'play'), ('执行', 'play'),
    ('已完成', 'check'), ('正在进行', 'play'), ('进行中', 'play'), ('未开始', 'pending'),
    ('阻塞', 'blocked'), ('关闭', 'close'), ('退出', 'close'), ('自动换行', 'insert'),
    ('powershell', 'terminal'), ('git bash', 'terminal'), ('wsl', 'terminal'),
    ('go to', 'workflow'), ('peek', 'preview'), ('references', 'search'),
    ('refactor', 'edit'), ('format', 'edit'), ('command palette', 'terminal'),
    ('转到', 'workflow'), ('跳转', 'workflow'), ('重构', 'edit'), ('格式化', 'edit'),
    ('命令面板', 'terminal'),
)


def _svg(kind, color):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" '
            f'fill="none" color="{color}" stroke="{color}" stroke-width="1.4" '
            'stroke-linecap="round" stroke-linejoin="round">'
            + _SHAPES.get(kind, _SHAPES['item']) + '</svg>')


def draw_menu_glyph(painter, rect, kind, color):
    QSvgRenderer(QByteArray(_svg(kind, color.name()).encode('ascii'))).render(painter, QRectF(rect))


class _MenuIconEngine(QIconEngine):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind

    def clone(self):
        return _MenuIconEngine(self.kind)

    def paint(self, painter, rect, mode, state):
        palette = QApplication.palette()
        if mode == QIcon.Mode.Disabled:
            role = QPalette.ColorRole.PlaceholderText
            color_key = 'disabled'
        elif mode in (QIcon.Mode.Selected, QIcon.Mode.Active):
            role = QPalette.ColorRole.HighlightedText
            color_key = 'selected'
        else:
            role = QPalette.ColorRole.Text
            color_key = 'normal'
        app = QApplication.instance()
        colors = app.__dict__.get('_worknode_menu_icon_colors', {}) if app else {}
        color = colors.get(color_key) or palette.color(role).name()
        draw_menu_glyph(painter, rect, self.kind, QColor(color))

    def pixmap(self, size, mode, state):
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, pixmap.rect(), mode, state)
        painter.end()
        return pixmap


def menu_icon(kind):
    return QIcon(_MenuIconEngine(kind))


def monaco_menu_icons_script():
    """Use the same paths in Monaco's existing icon slot; keep its actions intact."""
    icons = {kind: 'url("data:image/svg+xml;base64,'
             + base64.b64encode(_svg(kind, 'black').encode('ascii')).decode('ascii') + '")'
             for kind in _SHAPES}
    payload = json.dumps(dict(icons=icons, labels=_LABEL_KINDS), ensure_ascii=True)
    return """(function(config) {
        if (document.getElementById('worknode-menu-icons')) return;
        const style = document.createElement('style');
        style.id = 'worknode-menu-icons';
        style.textContent = `
            .monaco-menu .menu-item-check[data-worknode-menu-icon] {
                visibility: visible !important; display: block !important;
                width: 16px; height: 16px; flex: 0 0 16px;
                background-color: currentColor;
                -webkit-mask: var(--worknode-menu-icon) center / 16px 16px no-repeat;
                mask: var(--worknode-menu-icon) center / 16px 16px no-repeat;
            }
            .monaco-menu .menu-item-check[data-worknode-menu-icon]::before { content: none !important; }
        `;
        document.head.appendChild(style);
        function update() {
            document.querySelectorAll('.monaco-menu .action-menu-item').forEach(item => {
                const label = item.querySelector('.action-label');
                const slot = item.querySelector('.menu-item-check');
                if (!label || !slot || item.getAttribute('role') === 'presentation') return;
                const text = (label.getAttribute('aria-label') || label.textContent || '').toLowerCase();
                const matched = config.labels.find(pair => text.includes(pair[0]));
                let kind = matched ? matched[1] : 'item';
                const checked = item.getAttribute('aria-checked');
                if (checked === 'true' || checked === 'false') kind = checked === 'true' ? 'checked' : 'unchecked';
                if (slot.getAttribute('data-worknode-menu-icon') === kind) return;
                slot.setAttribute('data-worknode-menu-icon', kind);
                slot.style.setProperty('--worknode-menu-icon', config.icons[kind]);
            });
        }
        new MutationObserver(records => {
            if (records.some(record => {
                const target = record.target;
                if (target.closest && target.closest('.monaco-menu')) return true;
                return Array.from(record.addedNodes || []).some(node => node.nodeType === 1 &&
                    ((node.matches && node.matches('.monaco-menu')) ||
                     (node.querySelector && node.querySelector('.monaco-menu'))));
            })) update();
        }).observe(document.body, {childList: true, subtree: true,
            attributes: true, attributeFilter: ['aria-checked', 'aria-label']});
        update();
    })(""" + payload + ");"


def _plain_label(text):
    # Replace leading decorative emoji only, retaining shortcuts/mnemonics.
    start = 0
    while start < len(text) and (unicodedata.category(text[start]) in ('So', 'Sk', 'Mn', 'Cf')
                                 or (start and text[start] == ' ')):
        start += 1
    return text[start:].lstrip() if start else text.lstrip()


def _action_kind(action, menu, text):
    if action is None:
        return _kind_for_text(text)
    explicit = action.property('menuIconKind')
    if isinstance(explicit, str) and explicit in _SHAPES:
        return explicit, True
    if action.objectName() in _KINDS:
        return _KINDS[action.objectName()], True
    data = action.data()
    if isinstance(data, str) and data in _KINDS:
        return _KINDS[data], True
    if data is not None:
        # Paths and project names with decorative-looking characters are still user data.
        return ('folder' if '子项目' in menu.title() else 'item'), False
    return _kind_for_text(text)


def _kind_for_text(text):
    label = re.sub(r'\(&.\)', '', _plain_label(text)).replace('&', '').strip().lower()
    if label in _KINDS:
        return _KINDS[label], True
    for word, kind in _LABEL_KINDS:
        if word in label:
            return kind, True
    return 'item', False


def menu_entry(action, menu, text):
    kind, known = _action_kind(action, menu, text)
    if action is not None and action.property('menuLiteralLabel'):
        return kind, text
    if known:
        text = _plain_label(text)
        # Some states have ASCII marks rather than emoji.
        if text.startswith(('✓ ', '✔ ', '! ')):
            text = text[2:]
    return kind, text
