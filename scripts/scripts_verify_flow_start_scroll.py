"""Flow startup preserves the clicked viewport when materializing its status block."""
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.components.schedule_editor import ScheduleEditor
from ui.widgets.markdown_preview import MarkdownPreview


def main():
    raw = '```flowchart {name: "demo"}\n[] check: inspect code\n```\n\n```flowref {name: "demo"}\n```\n'
    text = [raw]
    edit = SimpleNamespace(toPlainText=lambda: text[0],
                           setPlainText=lambda value: text.__setitem__(0, value),
                           blockSignals=Mock())
    preview = SimpleNamespace(set_markdown=Mock(),
        web=SimpleNamespace(page=lambda: SimpleNamespace(scrollPosition=lambda: SimpleNamespace(y=lambda: 620))),
        decode_scroll_restore=MarkdownPreview.decode_scroll_restore)
    editor = SimpleNamespace(detail_edit=edit, detail_preview=preview,
                             definition_document=lambda: raw, save=Mock())
    def execute(name, task):
        assert ScheduleEditor.materialize_flow_state(editor, name, task)
    preview.flow_run_requested = SimpleNamespace(emit=execute)
    MarkdownPreview._on_flow_run_view(preview, 'demo', '', '{"idx":"3","top":80,"y":620}')
    assert 'flow_status' in text[0]
    assert preview.set_markdown.call_args.kwargs['restore_scroll'] == dict(idx='3', top=80, y=620)
    assert preview._flow_start_scroll is None
    # Repeated startup reuses the state block without a page reload.
    execute('demo', '')
    assert preview.set_markdown.call_count == 1
    # Non-web callers preserve the current numeric scroll position as a fallback.
    text[0] = raw
    execute('demo', '')
    assert preview.set_markdown.call_args.kwargs['restore_scroll'] == 620
    print('PASS: startup anchor restored, repeat startup does not reload, non-web fallback preserved')


if __name__ == '__main__':
    main()
