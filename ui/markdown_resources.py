"""Shared offline Mermaid bootstrap for Windows and the phone's desktop preview."""
import json
from functools import lru_cache
from pathlib import Path

@lru_cache(maxsize=4)
def _read_asset(name):
    return Path(__file__).with_name('markdown_assets').joinpath(name).read_text(encoding='utf-8')


def mermaid_javascript():
    src = _read_asset("mermaid.min.js")
    if src:
        try:
            icons = json.loads(_read_asset('diagram_icons.json'))
        except (OSError,ValueError):
            icons = None  # Ordinary diagrams still render without the optional device icons.
        registration = ("\nif (window.mermaid && mermaid.registerIconPacks) mermaid.registerIconPacks(["
            "{name:'lucide',icons:"+json.dumps(icons)+"}]);\n") if icons else ''
        # The bundle exports through globalThis.__esbuild_esm_mermaid_nm (Mermaid 12;
        # 11 was __esbuild_esm_mermaid) and ends by assigning globalThis["mermaid"].
        # A function wrapper would make its var declaration local and break
        # that export, leaving every diagram waiting for an undefined library.
        # look:'classic' = 11 的扁平观感（12 默认带投影）；wrappingWidth:260 = 12 把标签
        # 换行宽度默认收到 120px，中文标签会竖着切、图又高又窄；nodeSpacing/rankSpacing
        # 是 dagre 的参数，12 默认的 ELK 布局不读它们（留给显式 layout: dagre 的图）。
        js = (
            src
            + registration
            + "\nif (window.mermaid) mermaid.initialize("
            "{ startOnLoad: false, securityLevel: 'strict', theme: 'base', look: 'classic',"
            " fontFamily: 'Microsoft YaHei, Segoe UI, sans-serif', fontSize: 14,"
            " themeVariables: {primaryColor:'#eef2ff',primaryTextColor:'#233047',primaryBorderColor:'#818cf8',"
            " lineColor:'#64748b',secondaryColor:'#f0fdf4',tertiaryColor:'#f8fafc',edgeLabelBackground:'#ffffff'},"
            " flowchart: {curve:'basis',nodeSpacing:24,rankSpacing:40,diagramPadding:16,wrappingWidth:260} });\n"
            "if (typeof wbRenderMermaid === 'function') wbRenderMermaid();"
        )
    else:
        js = (
            "if (typeof wbMermaidUnavailable === 'function')"
            " wbMermaidUnavailable();"
        )
    return js
