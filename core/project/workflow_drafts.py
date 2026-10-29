"""Per-workflow source drafts, merged atomically into the configuration document."""
from .workflow_source import validate_source
from .predefined_tasks import definitions


class WorkflowSourceDrafts:
    def __init__(self):
        self.values = {}

    def clear(self):
        self.values.clear()

    def value(self, raw):
        return self.values.get(raw, raw)

    def stage(self, raw, value):
        newline = '\r\n' if '\r\n' in raw else '\n'
        value = value.replace('\r\n', '\n').replace('\n', newline)
        if value == raw:
            self.values.pop(raw, None)
        else:
            self.values[raw] = value

    def document(self, source):
        if not self.values:
            return source
        originals = set(definitions(source).values())
        patches = []
        for raw, value in self.values.items():
            if raw not in originals:
                raise ValueError('流程定义已变化，源码草稿仍保留，请核对后再保存')
            parsed = definitions(value)
            if len(parsed) != 1 or next(iter(parsed.values())).strip() != value.strip():
                raise ValueError('每个工作流的源码只能包含一个完整的 flowchart 或 loop 围栏')
            validate_source(value)
            patches.append((source.index(raw), raw, value))
        for position, raw, value in sorted(patches, reverse=True):
            source = source[:position] + value + source[position + len(raw):]
        definitions(source)  # Renamed workflows must also be unique as a group.
        return source
