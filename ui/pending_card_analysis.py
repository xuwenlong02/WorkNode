"""Read-only rendering of the shared card processing record."""
from core.ai_module import pending_questions as store
from core.ai_module.pending_execution import status_label, output_path


def analysis_markdown(project_dir: str, qid: str) -> str:
    record = store.find_pending(project_dir, qid) or {}
    if not record:
        return '没有找到卡片处理记录。'
    from core.ai_module.session_reports import card_sync_status
    sync_note = card_sync_status(project_dir, qid)
    body = f'**{status_label(record)}**\n\n'
    if record.get('processing_session_id'):
        body += f"处理会话：`{record['processing_session_id']}`\n\n"
    body += '### 处理结论\n\n' + (record.get('processing_result') or '尚无处理结论。')
    if record.get('completion_source') == 'human':
        import json
        body = f'**{status_label(record)}**\n\n### 人工结论\n\n```json\n' + json.dumps(record.get('answer'), ensure_ascii=False, indent=2) + '\n```'
    if record.get('processing_error'):
        body += '\n\n' + record['processing_error']
    path = output_path(project_dir, qid)
    if path.exists():
        # Bound DOM size; retain full output locally and expose the original file.
        with path.open('rb') as stream:
            size = stream.seek(0, 2)
            stream.seek(max(0, size - 160000))
            output = stream.read().decode('utf-8', errors='replace')
        body += f'\n\n### AI 可见处理过程\n\n[完整处理记录]({path.resolve().as_uri()})\n\n'
        if size > 160000:
            body += '（面板显示最近部分，完整记录见上方链接。）\n\n'
        body += output
    return sync_note + '\n\n' + body

def analysis_html(project_dir: str, qid: str) -> str:
    from ui.widgets.markdown_preview import _ask_md_html
    return _ask_md_html(analysis_markdown(project_dir, qid))
