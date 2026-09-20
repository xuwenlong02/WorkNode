"""上下文镜（Context Mirror）—— 让用户看到「AI 知道什么/缺什么/改了会波及什么」。

纯逻辑包，零 Qt / WebEngine / chromadb 依赖，可被 REST / CLI / UI 复用。

- ``build_inventory`` —— 上下文清单（项目已有知识 + 本次范围内文件 + 缺失提醒）
- ``analyze_blast_radius`` —— 影响面（改 A 波及 B/C/D + 需回归测试 + 风险分）
- ``build_symbol_graph`` —— 符号级调用/继承图（函数→函数调用、类→子类/接口，`callers_of`/`implementors_of`）
- ``build_dir_tree`` —— 项目目录结构（系统提示词注入，只列目录/文件名，不解析）
- ``build_code_context`` —— 项目**代码结构**摘要（AST/CST + 符号边，**研究中、暂不注入**，见模块 docstring）
- ``render_manifest`` —— 渲染成 Markdown
"""

from .graph import (
    AstNode,
    BlastRadiusReport,
    analyze_blast_radius,
    build_ast_tree,
    build_import_graph,
    list_source_files,
    open_ast_file,
    preparse_ast_cache,
)
from .inventory import ContextManifest, FileInScope, MissingSuggestion, build_inventory
from .render import render_manifest
from .curated import CuratedContext
from .snapshot import AIContextSnapshot, build_context_snapshot
from .symbol_graph import SymbolGraph, build_symbol_graph
from .dir_tree import build_dir_tree
from .code_context import build_code_context

__all__ = [
    "AIContextSnapshot",
    "AstNode",
    "BlastRadiusReport",
    "ContextManifest",
    "CuratedContext",
    "FileInScope",
    "MissingSuggestion",
    "SymbolGraph",
    "analyze_blast_radius",
    "build_ast_tree",
    "build_code_context",
    "build_context_snapshot",
    "build_dir_tree",
    "build_import_graph",
    "build_inventory",
    "build_symbol_graph",
    "list_source_files",
    "open_ast_file",
    "preparse_ast_cache",
    "render_manifest",
]
