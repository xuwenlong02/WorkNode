"""Shared file-menu layout; each filesystem supplies its supported operations."""
from ui.i18n import tr
from ui.widgets.qt import QMenu


def build_file_menu(*, parent, is_dir, callbacks, previewable=False):
    menu = QMenu(parent)
    menu.setToolTipsVisible(True)

    def add(key, title, name=None):
        callback = callbacks.get(key)
        action = menu.addAction(title)
        action.setObjectName(name or key)
        action.setEnabled(callback is not None)
        if callback is not None:
            action.triggered.connect(lambda _checked=False: callback())
        else:
            action.setToolTip(tr('当前文件来源或状态不支持此操作'))

    add('save', '💾 保存', 'save_directory' if is_dir else 'save_file')
    add('reload', '🔄 刷新', 'reload_directory' if is_dir else 'reload_file')
    menu.addSeparator()
    if is_dir:
        add('set_base', '🗂 设置基目录')
        menu.addSeparator()
    add('up', '⬆️ 回到上一级')
    add('root', '🏠 回到根目录')
    menu.addSeparator()
    if is_dir:
        add('new_file', '📄 新建文件')
        add('new_directory', '📁 新建文件夹')
    else:
        if previewable:
            add('preview', '👁 打开预览')
        add('open_with', '🔧 用...打开')
    add('explorer', ' 在资源管理器打开')
    menu.addSeparator()
    add('cut', '✂️ 剪切')
    add('copy', '📋 复制')
    if is_dir:
        add('paste', ' 粘贴')
    menu.addSeparator()
    add('copy_path', ' 复制路径')
    add('copy_relative_path', ' 复制相对路径')
    menu.addSeparator()
    add('rename', '✏️ 重命名')
    add('delete', '🗑️ 删除')
    return menu
