"""项目代码结构摘要 —— 把全项目解析成 AI 可用的结构知识（**研究中，暂不注入**）。

⚠️ **当前状态（勿误接）**：本模块**尚未接入系统提示词**。曾把它的输出作为系统提示词固定段
注入过，实测两个问题后已摘除：① `build_code_context` 要对整个项目跑 tree-sitter（本项目
14s+），同步调用会让窗口冻结；② 把 AST/CST + 符号调用边喂给模型仍在验证阶段，结论未定。
**系统提示词现在只注入「项目目录结构」**（`dir_tree.build_dir_tree`，只列目录/文件名、不解析）。
研究完再决定是否接回 `ui/start_work._build_system_prompt`（接回时务必走后台线程 + 缓存）。

纯逻辑、零 Qt / WebEngine / AI 调用。产出紧凑 Markdown，可作**系统提示词固定段**（替代/增强
CLAUDE.md），让 AI 大体知道「项目有哪些模块 / 关键类 / 关键函数 / 谁调用谁」，而不必先扫描代码。

数据来源（复用同包产物，避免重复建图）：
- ``build_symbol_graph`` —— 符号节点 + 调用/继承边（函数→函数、类→子类/接口）。
- ``build_import_graph`` —— 文件→文件导入边（模块间依赖 / 顶层模块文件数）。

``build_code_context`` 是**纯函数**：可传预建图（对话框 / 多次调用方传入缓存），
未传时自行构建；输出按 ``clip_to_tokens`` 截尾到 ``max_tokens``，且排序确定性（可缓存、可单测）。
"""
from __future__ import annotations

import os
from collections import Counter

from .symbol_graph import SymbolGraph, build_symbol_graph
from .graph import build_import_graph, preparse_ast_cache
from core.ai_module.constants import clip_to_tokens


# 顶层模块名排序：主目录靠前，其余按名。
_PRIORITY_TOP = {"core", "ui", "models", "config", "utils", "docs"}


def _lang_of_rel(rel: str) -> str:
    """按扩展名返回可读语言名（仅展示，勿当精确）。"""
    ext = os.path.splitext(rel)[1].lower()
    return {
        ".py": "py", ".ts": "ts", ".tsx": "tsx", ".mts": "ts", ".cts": "ts",
        ".js": "js", ".jsx": "jsx", ".mjs": "js", ".cjs": "js",
        ".java": "java", ".go": "go", ".c": "c", ".h": "c",
        ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp",
        ".rs": "rs", ".kt": "kt", ".swift": "swift", ".cs": "cs",
        ".php": "php", ".rb": "rb", ".ets": "ets", ".etsx": "etsx", ".arkts": "arkts",
    }.get(ext, ext.lstrip(".") or "?")


def _top_module(rel: str) -> str:
    """顶层模块名（第一个路径段；根级文件归 '(root)'）。"""
    seg = rel.split("/")
    return seg[0] if len(seg) > 1 else "(root)"


def _module_import_lines(import_graph: dict[str, set[str]]) -> list[str]:
    """跨模块前向导入 → ``module → module`` 行（聚合去重，按出现次序）。"""
    seen: list[tuple[str, str]] = []
    seen_set: set[tuple[str, str]] = set()
    for src, targets in import_graph.items():
        src_top = _top_module(src) if "/" in src else src
        for tgt in targets:
            tgt_top = _top_module(tgt) if "/" in tgt else tgt
            key = (src_top, tgt_top)
            if src_top != tgt_top and key not in seen_set:
                seen_set.add(key)
                seen.append(key)
    # 按 A 主序再 B 序，稳定
    seen.sort(key=lambda kv: (_top_tag(kv[0]), kv[0], kv[1]))
    return [f"{a} → {b}" for a, b in seen[:20]]


def _top_tag(name: str) -> int:
    return 0 if name in _PRIORITY_TOP else 1


def build_code_context(
    project_dir: str,
    *,
    max_tokens: int = 6_000,
    import_graph: dict[str, set[str]] | None = None,
    symbol_graph: SymbolGraph | None = None,
) -> str:
    """生成「项目代码结构」Markdown 摘要（系统提示词注入用）。

    ``max_tokens`` 超限时用 ``clip_to_tokens`` 截尾（保留开头 + 截断标记）。
    任何解析失败 / 空项目 → 返回空串（不炸系统提示词）。
    """
    if not project_dir or not os.path.isdir(project_dir):
        return ""
    try:
        if symbol_graph is None or import_graph is None:
            # 多线程加速解析：CPU 绑定的 tree-sitter 解析跨文件并行，分析不再慢成单线程
            cache = preparse_ast_cache(project_dir)
            if import_graph is None:
                import_graph = build_import_graph(project_dir, file_ast_cache=cache)
            if symbol_graph is None:
                symbol_graph = build_symbol_graph(project_dir, file_ast_cache=cache)
    except Exception:  # noqa: BLE001  缺 grammar / 坏文件 → 降级，不伤提示词
        return ""

    lines: list[str] = []
    # —— 概览：文件数 + 语言分布 + 顶层模块文件数 ——
    rels = sorted({s.rel for s in symbol_graph.symbols.values() if s.rel})
    if not rels:
        return ""  # 无任何可描述的源码结构（空项目 / 全部无法解析）→ 不注入噪声段
    lang_count: Counter[str] = Counter(_lang_of_rel(r) for r in rels)
    mod_files: Counter[str] = Counter(_top_module(r) for r in rels)
    lang_str = ", ".join(f"{l}×{n}" for l, n in sorted(lang_count.items()))
    lines.append(f"· 源码文件 {len(rels)}" + (f" · 语言 {lang_str}" if lang_str else ""))
    mod_ordered = sorted(mod_files.items(), key=lambda kv: (_top_tag(kv[0]), kv[0]))
    if mod_ordered:
        lines.append("· 顶层模块（文件数）: "
                     + ", ".join(f"{m}({n})" for m, n in mod_ordered[:12]))

    # —— 模块间依赖 ——
    mod_edges = _module_import_lines(import_graph)
    if mod_edges:
        lines.append("· 模块间依赖:")
        lines.extend(f"    {e}" for e in mod_edges)

    # —— 关键类（含实现/子类数） ——
    class_syms = [s for s in symbol_graph.symbols.values()
                  if s.kind in ("class", "interface", "enum", "struct", "record")]
    class_syms.sort(key=lambda s: (s.rel, s.line, s.name))
    if class_syms:
        lines.append("· 关键类（类 · 子类/实现数）:")
        for s in class_syms[:25]:
            n_impl = len(symbol_graph.implementors_of(s.name))
            line = f"    {s.qualified} ({s.kind}) {s.rel}:{s.line}"
            if n_impl:
                line += f" ⤵{n_impl}"
            lines.append(line)

    # —— 关键函数/方法（签名 · 被调用 N 次；按被调用数降序） ——
    func_syms = [s for s in symbol_graph.symbols.values()
                 if s.kind in ("function", "method", "constructor", "lambda", "type")]
    func_syms.sort(key=lambda s: (-len(symbol_graph.callers_of(s.key)), s.rel, s.line, s.name))
    if func_syms:
        lines.append("· 关键函数/方法（签名 · 被调用 N 次）:")
        for s in func_syms[:30]:
            n_c = len(symbol_graph.callers_of(s.key))
            sig = f"{s.name}({', '.join(s.params)})" if s.params else f"{s.name}()"
            line = f"    {s.qualified} {sig} {s.rel}:{s.line} · 被 {n_c} 处调用"
            lines.append(line)

    # —— 调用链示例（取被调用最多函数的 2 跳内链） ——
    chain_lines = _call_chains(symbol_graph, func_syms)
    if chain_lines:
        lines.append("· 调用链示例:")
        lines.extend(f"    {c}" for c in chain_lines)

    # —— 未解析桶提示（诚实：避免 AI 误以为孤函数无调用） ——
    if symbol_graph.unresolved_calls:
        lines.append(f"· 另有 {len(symbol_graph.unresolved_calls)} 组未解析调用名（跨文件/动态接收者，未连边）")

    made = "\n".join(lines)
    if not made.strip():
        return ""
    return clip_to_tokens(made, max_tokens)


def _call_chains(symbol_graph: SymbolGraph, func_syms: list) -> list[str]:
    """按被调用数从高到低生成 ``A → B → C`` 链（深度 ≤ 3，最多 8 条）。"""
    out: list[str] = []
    for s in func_syms[:8]:
        if len(out) >= 8:
            break
        callees = symbol_graph.callees_of(s.key)
        if not callees:
            continue
        # B：第一个已解析的 callee
        b_edge = next((e for e in callees if e.resolved), None)
        if b_edge is None:
            continue
        b_sym = symbol_graph.symbols.get(b_edge.callee_key)
        label_a = s.name
        label_b = b_edge.callee_name
        line = f"{label_a} → {label_b}"
        # C：B 的第一个已解析 callee
        if b_sym is not None:
            b2 = symbol_graph.callees_of(b_sym.key)
            c_edge = next((e for e in b2 if e.resolved), None)
            if c_edge is not None:
                line += f" → {c_edge.callee_name}"
        out.append(line)
    return out
