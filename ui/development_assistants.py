"""Extensible native developer tools; independent of AI task/workflow execution."""
from dataclasses import dataclass
import re
from typing import Callable
from PyQt6.QtCore import pyqtSignal

from ui.components.feature_pages import FeaturePages


@dataclass(frozen=True)
class AssistantSpec:
    id: str
    title: str
    description: str
    factory: Callable


_specs = {}


def register_assistant(spec):
    if not isinstance(spec, AssistantSpec) or not re.fullmatch('[a-z][a-z0-9_-]{0,63}', spec.id):
        raise ValueError('开发助手需要稳定的工具 id')
    if spec.id in _specs:
        raise ValueError('重复的开发助手：' + spec.id)
    if not spec.title or not callable(spec.factory):
        raise ValueError('开发助手需要标题与可调用 factory')
    _specs[spec.id] = spec


def assistant_specs():
    return tuple(_specs.values())


def _profiler(parent):
    from ui.components.profiler_panel import ProfilerPanel
    return ProfilerPanel(parent)


register_assistant(AssistantSpec('profiler', 'Profiler / 性能分析', '应用采集、时间线、堆与泄漏排查、竞态报告及 AI 分析', _profiler))


class DevelopmentAssistantsPanel(FeaturePages):
    """Factories are lazy; switching projects never retargets a running operation."""
    location_requested = pyqtSignal(str, str, int, int)
    def __init__(self, parent=None, specs=None):
        super().__init__('开发助手', '选择功能卡片进入开发工具。更多工具可按需扩展。', parent)
        self._specifications = {}
        self._widgets = self.pages
        for spec in assistant_specs() if specs is None else specs:
            self.register_assistant(spec)
        # No page is created and no tool/device discovery occurs during startup.

    def register_assistant(self, spec):
        if not isinstance(spec, AssistantSpec) or spec.id in self._specifications:
            raise ValueError('无效或重复的开发助手')
        self._specifications[spec.id] = spec
        self.register_feature(spec.id, spec.title, spec.description, spec.factory)

    def open_assistant(self, assistant_id):
        return self.open_feature(assistant_id)

    def open_feature(self, feature_id):
        new = feature_id not in self.pages
        page = super().open_feature(feature_id)
        signal = getattr(page, 'location_requested', None)
        if new and signal is not None:
            signal.connect(lambda path, line, column: self.location_requested.emit(page.workspace, path, line, column))
        return page
