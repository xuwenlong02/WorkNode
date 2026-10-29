"""One local-file menu for trees, lists, tabs, and directory pickers."""
import os

from PyQt6.QtWidgets import QMenu

PREVIEW_SUFFIXES = {'.md'}


def is_previewable(path):
    return os.path.splitext(str(path or ''))[1].lower() in PREVIEW_SUFFIXES


def build_path_menu(actions, path, *, parent, is_dir=None, save=None, reload=None,
                    preview=None, up=None, root=None, set_base=None):
    is_dir = os.path.isdir(path) if is_dir is None else is_dir
    menu = QMenu(parent)

    def add(text, callback=None, name='', enabled=True):
        action = menu.addAction(text)
        action.setObjectName(name)
        action.setEnabled(bool(callback) and enabled)
        if callback:
            action.triggered.connect(callback)
        return action

    add('💾 保存', save, 'save_file' if not is_dir else 'save_directory')
    add('🔄 刷新', reload, 'reload_file' if not is_dir else 'reload_directory')
    menu.addSeparator()
    if is_dir:
        add('🗂 设置基目录', (lambda: set_base(path)) if set_base else None)
        menu.addSeparator()
    add('⬆️ 回到上一级', up[1] if up else None, enabled=up[0]() if up else False)
    add('🏠 回到根目录', root[1] if root else None, enabled=root[0]() if root else False)
    menu.addSeparator()
    if is_dir:
        add('📄 新建文件', lambda: actions._create_new_file(path))
        add('📁 新建文件夹', lambda: actions._create_new_folder(path))
    else:
        if is_previewable(path):
            add('👁 打开预览', (lambda: preview(path)) if preview else None)
        add('🔧 用...打开', lambda: actions._open_with(path))
    add(' 在资源管理器打开', lambda: actions._open_in_explorer(path))
    menu.addSeparator()
    add('✂️ 剪切', lambda: actions._cut_item(path))
    add('📋 复制', lambda: actions._copy_item(path))
    if is_dir:
        add(' 粘贴', lambda: actions._paste_item(path))
    menu.addSeparator()
    add(' 复制路径', lambda: actions._copy_path(path))
    add(' 复制相对路径', lambda: actions._copy_relative_path(path))
    menu.addSeparator()
    add('✏️ 重命名', lambda: actions._rename_item(path))
    add('🗑️ 删除', lambda: actions._delete_item(path))
    return menu


def bind_path_menu(view, path_at, *, root_path=lambda: '', changed=None, renamed=None,
                   deleted=None, preview=None, reload=None, save=None, can_save=None):
    """Bind local paths only. Remote/device paths require their own provider."""
    from PyQt6.QtCore import Qt
    from .local_path_actions import LocalPathActions
    actions = LocalPathActions(view, root_path=root_path)
    for signal, callback in ((actions.changed, changed), (actions.renamed, renamed), (actions.deleted, deleted)):
        if callback:
            signal.connect(callback)

    def show(position):
        path = path_at(position)
        if not path:
            return
        menu = build_path_menu(actions, path, parent=view, reload=reload, preview=preview,
                               save=(lambda: save(path)) if save else None)
        if can_save is not None:
            for action in menu.actions():
                if action.objectName() == 'save_file':
                    action.setEnabled(bool(save) and can_save(path))
        try:
            menu.exec(view.viewport().mapToGlobal(position))
        finally:
            menu.deleteLater()
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    view.customContextMenuRequested.connect(show)
    return actions
