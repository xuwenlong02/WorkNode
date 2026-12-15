"""One local-file menu for trees, lists, tabs, and directory pickers."""
import os

from ui.widgets.file_menu import build_file_menu

PREVIEW_SUFFIXES = {'.md'}


def is_previewable(path):
    return os.path.splitext(str(path or ''))[1].lower() in PREVIEW_SUFFIXES


def build_path_menu(actions, path, *, parent, is_dir=None, save=None, reload=None,
                    preview=None, up=None, root=None, set_base=None, delete=None):
    is_dir = os.path.isdir(path) if is_dir is None else is_dir
    return build_file_menu(parent=parent, is_dir=is_dir, previewable=is_previewable(path), callbacks={
        'save': save, 'reload': reload,
        'set_base': (lambda: set_base(path)) if set_base else None,
        'up': up[1] if up and up[0]() else None,
        'root': root[1] if root and root[0]() else None,
        'new_file': lambda: actions._create_new_file(path),
        'new_directory': lambda: actions._create_new_folder(path),
        'preview': (lambda: preview(path)) if preview else None,
        'open_with': lambda: actions._open_with(path),
        'explorer': lambda: actions._open_in_explorer(path),
        'cut': lambda: actions._cut_item(path), 'copy': lambda: actions._copy_item(path),
        'paste': lambda: actions._paste_item(path),
        'copy_path': lambda: actions._copy_path(path),
        'copy_relative_path': lambda: actions._copy_relative_path(path),
        'rename': lambda: actions._rename_item(path),
        'delete': (lambda: delete(path)) if delete else lambda: actions._delete_item(path),
    })


def bind_path_menu(view, path_at, *, root_path=lambda: '', changed=None, renamed=None,
                   deleted=None, preview=None, reload=None, save=None, can_save=None,
                   up=None, root=None, set_base=None, delete=None, actions=None, reload_path=None):
    """Bind local paths only. Remote/device paths require their own provider."""
    from PyQt6.QtCore import Qt
    from .local_path_actions import LocalPathActions
    actions = actions if actions is not None else LocalPathActions(view, root_path=root_path)
    for signal, callback in ((actions.changed, changed), (actions.renamed, renamed), (actions.deleted, deleted)):
        if callback:
            signal.connect(callback)

    def show(position):
        path = path_at(position)
        if not path:
            return
        menu = build_path_menu(actions, path, parent=view,
                               reload=(lambda: reload_path(path)) if reload_path else reload, preview=preview,
                               save=(lambda: save(path)) if save else None, up=up, root=root,
                               set_base=set_base, delete=delete)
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
