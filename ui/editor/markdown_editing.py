"""Connect rendered Markdown editing to the code page's file working copies."""
from ui.i18n import tr
from dataclasses import replace
from ui.widgets.qt import QApplication

from core.documents.working_copy import WorkingCopy, SaveConflict
from core.markdown.block_edit import replace_editable_block


def bind_markdown_editing(panel, path, preview):
    preview.enable_inline_edit()
    def commit(index, value, scroll):
        return commit_preview_edit(panel,path,preview,index,value,scroll)
    preview.edit_block_committed.connect(commit)
    preview._edit_commit_handler = commit


def commit_preview_edit(panel, path, preview, index, value, scroll):
    # A delayed commit from a closed/replaced tab must never write to its file.
    if panel._preview_tabs.get(path) is not preview:
        return False
    entry = preview.editable_source(int(index) if index.isdigit() else -1)
    if entry is None:
        return _failed(panel,preview,index,'未找到编辑块，请刷新预览后重试')
    document = panel.documents.get(path)
    editor = panel._open_files.get(path)
    try:
        if document is None:
            # Preview-only tabs need no second persistent buffer. Like product
            # documents, re-read before applying the registered block edit.
            document = WorkingCopy.open(path)
        elif editor is not None:
            content = editor.get_content()
            if content is None:
                return _failed(panel,preview,index,'源码编辑器尚未就绪，请稍后重试')
            document.edit(content)
        updated = replace_editable_block(document.text,entry,value)
        pending = replace(document)
        pending.edit(updated)
        pending.save()  # Atomic, preserving BOM/EOL and checking disk revision.
    except SaveConflict:
        document.conflicted = True
        panel._update_document_tab(path)
        return _failed(panel,preview,index,'磁盘文件已被外部修改；当前编辑已保留，请刷新或比较后重试')
    except (OSError,UnicodeError,ValueError) as error:
        return _failed(panel,preview,index,str(error))
    # Do not modify the shared working copy or Monaco until persistence succeeds.
    document.edit(pending.text)
    document.accept_saved(pending.text,pending.disk_revision)
    if editor is not None:
        editor.reload_file(path,document.text)
        panel._update_document_tab(path)
        panel.document_changed.emit(document.uri,document.version)
        panel._analysis_timer.start()
    preview.setToolTip('')
    panel._refresh_preview_if_open(path,document.text,restore_scroll=preview.decode_scroll_restore(scroll))
    panel._sync_file_label()
    panel.file_saved.emit(path,document.text.replace('\n',document.eol))
    return True


def _failed(panel, preview, index, reason):
    preview.inline_edit_commit_failed(index)
    preview.setToolTip('预览修改未保存：'+reason)
    if panel.tab_widget.currentWidget() is preview:
        panel.file_label.setText(tr('预览修改未保存（悬停查看原因）'))
        panel.file_label.setToolTip(reason)
    # Keep focus in the draft: opening a modal here can trigger another blur save.
    QApplication.beep()
    return False
