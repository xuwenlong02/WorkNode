"""Stable source identifiers shared by renderers and AI dispatch."""
import json
from html import escape


def owner_key(kind, *parts):
    return json.dumps([kind, *[str(p) for p in parts]], ensure_ascii=False, separators=(',', ':'))


def analysis_button(kind, *parts):
    key = escape(owner_key(kind, *parts), quote=True)
    return (f'<button type="button" class="flow-run-btn" title="查看AI分析" '
            f'data-analysis-owner="{key}" '
            'onclick="event.preventDefault();event.stopPropagation();if(bridge)bridge.onViewAnalysis(this.dataset.analysisOwner)">'
            '🔍</button>')
