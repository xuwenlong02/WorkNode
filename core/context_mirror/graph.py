"""项目导入图 + 影响面分析（纯逻辑，零 Qt，零 AI 调用）。

供 ``/context-mirror`` 命令做 ``build_import_graph`` / ``analyze_blast_radius``。

设计要点：
- 用 tree-sitter 定位每条 import 语句的**文本节点**，再用正则从节点文本里抽取模块说明符
  （不同语言的 import 节点类型各异，统一按「节点文本 + 正则」抽，避免逐语言写 AST 遍历）。
- 任一 grammar / tree-sitter 缺失都不致命：整文件正则兜底（``_grep_imports``），绝不影响命令。
- 模块说明符解析成**项目相对路径**（forward slash，Windows 统一 normcase 做键），外部依赖丢。

已知局限（可接受，MVP）：
- Python ``from . import config`` 这种「相对包导入子模块」只解析到包本身，未必命中目标文件。
- 动态/字符串引用、``# type: ignore`` 导入、别名不等于实际文件路径的情形不做深度追踪。
"""

from __future__ import annotations

import os
import re
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Iterator

from .grammar_cache import ensure_grammar  # 按需下载缺失 grammar（aliyun 镜像，不打包进 wheel）

# 参与图谱的源码/可解析扩展名（grep 兜底也会用这些过滤）。
# 覆盖常见语言族，**不只限** py/js/java —— 用户项目（HarmonyOS 多为 ArkTS + 原生 C++/C）
# 里 .cpp/.c/.h 等此前被 `_SOURCE_EXTS` 静默过滤，"其他代码都看不到"。如今全部纳入：
# 缺对应 grammar 的只降级为「无法解析」（文件仍展示），不再无声消失。
_SOURCE_EXTS = (
    # 脚本 / Web / 桌面
    ".py", ".pyi", ".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs",
    # 原生 / 系统（HarmonyOS native 常见）
    ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".m", ".mm",
    # JVM / 移动 / 跨平台(Flutter)
    ".java", ".kt", ".kts", ".swift", ".scala", ".dart", ".groovy", ".gradle",
    # 系统级 / 后端脚本
    ".go", ".rs", ".cs", ".php", ".rb", ".lua", ".r", ".ex", ".exs", ".erl", ".hs",
    # Shell / 构建脚本
    ".sh", ".bash", ".zsh", ".fish", ".ps1", ".bat", ".cmd",
    # HarmonyOS / OpenHarmony ArkTS
    ".ets", ".etsx", ".arkts",
    # 标记 / 配置（即便解析不出 AST 也应在结构树「文件」层可见）
    ".html", ".htm", ".css", ".scss", ".less", ".vue", ".svelte", ".astro",
    ".json", ".json5", ".jsonc", ".yaml", ".yml", ".toml", ".xml", ".ini", ".cfg",
    ".sql",
)
_TS_JS_EXTS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs",
               ".ets", ".etsx", ".arkts")
_CPP_EXTS = (".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx")
_C_EXTS = (".c", ".h")
_GO_EXTS = (".go",)
# 跳过目录（避免为了一个 skip 集拉进 chromadb；与 knowledge_base/scanner 对齐）。
# 不能只依赖一组 —— 用户报告过 `.tmp-hvigor`(HarmonyOS hvigor 临时构建目录)被当成源码，
# 这类构建/临时/包目录都必须跳过，否则「代码图谱」会列出一堆与本项目源码无关的文件。
_SKIP_DIRS = {
    ".chroma", "__pycache__", ".git", ".venv", "venv", "node_modules",
    ".idea", ".vscode", "dist", "build", ".worknode", ".claude",
    # HarmonyOS / OpenHarmony 构建与临时目录（hvigor 等），勿当源码
    ".tmp-hvigor", ".hvigor", ".cxx", "oh_modules", ".fleet",
}
# 项目文件软上限（超大仓库避免 on-demand 扫描卡顿）
_MAX_FILES = 20_000

# ———— tree-sitter 可选加载（缺任一语法就回退 grep） ————
try:  # pragma: no cover - 环境探测
    from tree_sitter import Language as _TSLanguage, Parser as _TSParser
    _HAS_TREE_SITTER = True
except Exception:  # noqa: BLE001
    _HAS_TREE_SITTER = False

# ———— 手动离线 grammar（grammar 打进 wheel，离线可用；优先、稳定） ————
def _try_import(modname: str):
    try:
        return __import__(modname, fromlist=["*"])
    except Exception:  # noqa: BLE001
        return None

_grammar_python = _try_import("tree_sitter_python")
_grammar_ts = _try_import("tree_sitter_typescript")
_grammar_js = _try_import("tree_sitter_javascript")
_grammar_java = _try_import("tree_sitter_java")
_grammar_c = _try_import("tree_sitter_c")
_grammar_cpp = _try_import("tree_sitter_cpp")
_grammar_go = _try_import("tree_sitter_go")

# ———— tree-sitter-language-pack（可选：检测语言 + 复用**已缓存** grammar） ————
# 关键：该包 v1.16.2 是 **运行时联网下载** grammar（GitHub，国内/离线必超时，已实测 get_parser 卡死）。
# 因此**只在 `downloaded_languages()` 命中时才复用其 parser**（本地、不触发下载），
# 其余一律回退手动离线 grammar；两者都拿不到 → None（文件仍展示，仅无 AST）。
try:  # pragma: no cover - 环境探测
    from tree_sitter_language_pack import (
        get_parser as _lp_get_parser,
        detect_language_from_extension as _lp_detect_ext,
        downloaded_languages as _lp_downloaded,
    )
    _HAS_LANG_PACK = True
except Exception:  # noqa: BLE001
    _HAS_LANG_PACK = False

_LP_CACHED: set[str] | None = None


def _lp_cached_langs() -> set[str]:
    """language-pack 已下载并缓存的 grammar 名（本地查询，不触发下载）。"""
    global _LP_CACHED
    if _LP_CACHED is None:
        try:
            _LP_CACHED = set(_lp_downloaded())
        except Exception:  # noqa: BLE001
            _LP_CACHED = set()
    return _LP_CACHED


def _manual_language(ext: str):
    """用已装的离线 wheel grammar 建 **Language**（稳定、不联网；只读可跨线程共享）。

    返回 Language 而非 Parser —— tree-sitter 的 ``Parser`` 不是线程安全，而 ``Language``
    只读共享安全；并发解析时每线程各包一个自己的 Parser（见 ``_thread_parser``）。
    """
    try:
        if ext == ".py" and _grammar_python is not None:
            return _TSLanguage(_grammar_python.language())
        if ext in (".ts", ".mts", ".cts") and _grammar_ts is not None:
            return _TSLanguage(_grammar_ts.language_typescript())
        if ext in (".tsx", ".ets", ".etsx", ".arkts") and _grammar_ts is not None:
            # ArkTS/HarmonyOS 是 TS 超集 + ArkUI 声明式 UI（JSX 纹理），用 TSX grammar 最接近
            return _TSLanguage(_grammar_ts.language_tsx())
        if ext in (".js", ".jsx", ".mjs", ".cjs") and _grammar_js is not None:
            return _TSLanguage(_grammar_js.language())
        if ext == ".java" and _grammar_java is not None:
            return _TSLanguage(_grammar_java.language())
        if ext in _CPP_EXTS and _grammar_cpp is not None:
            return _TSLanguage(_grammar_cpp.language())
        if ext in _C_EXTS and _grammar_c is not None:
            return _TSLanguage(_grammar_c.language())
        if ext in _GO_EXTS and _grammar_go is not None:
            return _TSLanguage(_grammar_go.language())
    except Exception:  # noqa: BLE001
        return None
    return None


# ———— 线程安全 Parser 获取（勿回退为「单线程共享一个 Parser」） ————
# tree-sitter 的 Parser 不是线程安全：并发解析同一语言的多个文件（preparse 的线程池）
# 必须每线程各自一个 Parser。这里分两层：
#   A) 离线 wheel 语言 → 全局缓存一个**只读 Language**，每线程各包一个 Parser（共享 Language 线程安全）。
#   B) fallback 语言（lang-pack 缓存 / 按需安装）→ 只有一个**共享 Parser**；这类文件在
#      ``preparse_ast_cache`` 里串行处理，故永不并发解析，共享安全。
# ``_PARSER_CACHE``（离线 Language 缓存）被 verify 用 ``pop`` 模拟「缺 grammar」，需兼容：
#   `_thread_parser` 每次比对全局 Language，发现被 pop 后丢弃本线程旧 Parser。

_PARSER_CACHE: dict[str, object] = {}       # ext -> 离线 Language（只读、共享）
_PARSER_CACHE_LOCK = threading.Lock()
_PARSER_TL = threading.local()              # per-thread: {"parsers": {ext: Parser}}
_FALLBACK_CACHE: dict[str, object] = {}     # ext -> 共享 Parser（fallback 层）
_FALLBACK_LOCK = threading.Lock()


def _manual_parser(ext: str):
    """兼容别名：_manual_language + 包一个 Parser（单线程旧路径用）。"""
    lang = _manual_language(ext)
    if lang is None:
        return None
    try:
        return _TSParser(lang)
    except Exception:  # noqa: BLE001
        return None


def _get_offline_language(ext: str):
    """离线 wheel Language（全局缓存 + 锁；含缺失的 None 缓存，避免反复触发按需下载）。"""
    if ext not in _PARSER_CACHE:
        with _PARSER_CACHE_LOCK:
            if ext not in _PARSER_CACHE:
                _PARSER_CACHE[ext] = _manual_language(ext)
    return _PARSER_CACHE[ext]


def _thread_parser(ext: str, lang):
    """每线程一个 Parser（包共享只读 Language）；若全局 Language 被 pop，丢弃本线程旧 Parser。"""
    tl = _PARSER_TL
    parsers = getattr(tl, "parsers", None)
    if parsers is None:
        parsers = {}
        tl.parsers = parsers
    if _PARSER_CACHE.get(ext) is not lang:
        parsers.pop(ext, None)
    if ext in parsers:
        return parsers[ext]
    try:
        parsers[ext] = _TSParser(lang)
    except Exception:  # noqa: BLE001
        parsers[ext] = None
    return parsers[ext]


def _get_fallback_parser(ext: str):
    """fallback（lang-pack 缓存 / 按需安装）共享 Parser；只在 ``_get_parser`` 无离线 Language 时用。"""
    with _FALLBACK_LOCK:
        if ext not in _FALLBACK_CACHE:
            _FALLBACK_CACHE[ext] = _get_fallback_parser_once(ext)
        return _FALLBACK_CACHE[ext]


def _get_fallback_parser_once(ext: str):
    if not _HAS_TREE_SITTER:
        return None
    if _HAS_LANG_PACK:
        try:
            lang = _lp_detect_ext(ext.lstrip("."))
            if lang and lang in _lp_cached_langs():
                return _lp_get_parser(lang)
            # 按需动态安装缺失 grammar —— 不打包进 wheel、不碰 GitHub；
            # 从 aliyun PyPI 镜像 pip 装一次到 .worknode 共享缓存（见 grammar_cache）。
            if lang:
                module = ensure_grammar(lang)
                if module:
                    try:
                        m = __import__(module, fromlist=["language"])
                        return _TSParser(_TSLanguage(m.language()))
                    except Exception:  # noqa: BLE001
                        return None
        except Exception:  # noqa: BLE001
            return None
    return None


def _get_parser(ext: str):
    """按扩展名返回 tree-sitter Parser；不支持/缺语法返回 None（走 grep 兜底，文件仍展示）。

    结果按「离线 Language（共享）+ 线程局部 Parser「缓存 —— 同语言多文件复用，
    且对缺失 grammar 只触发一次按需下载（不会每扫一个文件就崩一次）。并发解析安全。
    """
    if not _HAS_TREE_SITTER:
        return None
    lang = _get_offline_language(ext)
    if lang is not None:
        return _thread_parser(ext, lang)
    return _get_fallback_parser(ext)


def preparse_ast_cache(project_dir: str, extensions=_SOURCE_EXTS, file_filter=None, source_files=None) -> dict[str, object]:
    """并行解析项目源码 → ``{canon: Tree}``，供 ``build_symbol_graph`` / ``build_import_graph`` 复用。

    只做 tree-sitter **解析**（最贵的部分）：离线 wheel 语言用线程池并行（每线程独立 Parser、
    共享只读 Language，线程安全）；fallback 语言只有单个共享 Parser，串行解析（rare），
    不参与并行。返回 dict 作 ``file_ast_cache`` 传给各 build_* —— 大项目首建稍慢、之后构建免费。
    """
    files: list[str] = []
    for f in (source_files if source_files is not None else _iter_source_files(project_dir, extensions)):
        if file_filter is not None and not file_filter(f):
            continue
        if _rel_posix(f, project_dir):
            files.append(f)
    if not files:
        return {}
    offline: list[str] = []
    fallback: list[str] = []
    for f in files:
        ext = os.path.splitext(f)[1].lower()
        (offline if _manual_language(ext) is not None else fallback).append(f)

    cache: dict[str, object] = {}
    lock = threading.Lock()

    def _parse_one(abs_path: str) -> None:
        rel = _rel_posix(abs_path, project_dir)
        if not rel:
            return
        canon = _canon(rel)
        ext = os.path.splitext(abs_path)[1].lower()
        parser = _get_parser(ext)
        if parser is None:
            return
        try:
            with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            if not text.strip():
                return
            tree = parser.parse(text.encode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            return
        with lock:
            cache[canon] = tree

    if offline:
        nworkers = min(8, os.cpu_count() or 4)
        with ThreadPoolExecutor(max_workers=nworkers) as ex:
            list(ex.map(_parse_one, offline))
    for f in fallback:
        _parse_one(f)
    return cache


# language-pack 识别出的「非编程语言」名——纯文档/文本/表格，不收入「代码图谱」。
# 这些大多不是源码（README/schedule.md/笔记/CSV 等），收进来只会污染图谱。
_NON_SOURCE_LANG = {
    "markdown", "vmdoc", "vimdoc", "text", "plaintext", "csv", "tsv",
    "org", "rst", "latex", "bib",
}


def _detect_is_source(ext: str) -> bool:
    """按扩展名用 language-pack **映射**判定是否为编程源码（未列入 ``_SOURCE_EXTS`` 的兜底）。

    只查扩展名→语言映射表（纯本地、**不联网、不下载 grammar**）；detect 返回 None
    （不认识的扩展名）或属 ``_NON_SOURCE_LANG``（文档/纯文本类）→ 不算源码。
    这样新增一种语言时不必再硬编码进 ``_SOURCE_EXTS``（例如 .dart 之前被名单漏掉）。

    注意：它只决定「该不该把文件**收进图谱展示**」，能否解析 AST 由 ``_get_parser``
    另定——能识别语言但缺 grammar 时文件仍展示，仅降级为「无法解析」。
    """
    if not _HAS_LANG_PACK:
        return False
    try:
        lang = _lp_detect_ext(ext.lstrip("."))
    except Exception:  # noqa: BLE001
        return False
    if not lang:
        return False
    return lang.lower() not in _NON_SOURCE_LANG


# ———— 导入说明符抽取 ————
_TS_JS_PATTERNS = (
    r"from\s+['\"]([^'\"]+)['\"]",
    r"require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)",
    r"import\s*\(\s*['\"]([^'\"]+)['\"]\s*\)",
    r"import\s+['\"]([^'\"]+)['\"]",
    r"export\s+.*?from\s+['\"]([^'\"]+)['\"]",
)


def _specs_from_text(text: str, ext: str) -> list[str]:
    """从一段（import 语句）文本抽取模块说明符列表（裸字符串，未解析）。"""
    if not text:
        return []
    if ext == ".py":
        out: list[str] = []
        # 优先 from <mod> import ...，其次 import <mod> / import <mod>.sub
        for m in re.finditer(r"(?m)(?:from\s+([.\w]+)\s+import|import\s+([.\w]+))", text):
            mod = m.group(1) or m.group(2)
            if mod:
                out.append(mod)
        return out
    if ext in _TS_JS_EXTS:
        out = []
        for pat in _TS_JS_PATTERNS:
            out.extend(m.group(1) for m in re.finditer(pat, text))
        return out
    if ext == ".java":
        return [m.group(1) for m in re.finditer(r"import\s+(?:static\s+)?([\w.*]+)\s*;", text)]
    return []


def _collect_import_nodes(tree) -> list[str]:
    """遍历一棵已解析 Tree，返回 import/require 相关节点文本（供 grep 兜底前的 tree-sitter 分支）。"""
    nodes: list[str] = []
    stack: list = [tree.root_node]
    while stack:
        n = stack.pop()
        ntype = n.type or ""
        if "import" in ntype or "require" in ntype:
            try:
                nodes.append(n.text.decode("utf-8", "replace"))
            except Exception:  # noqa: BLE001
                pass
        try:
            stack.extend(n.children)
        except Exception:  # noqa: BLE001
            pass
    return nodes


def _import_nodes(text: str, ext: str, parser, tree=None) -> list[str] | None:
    """用 tree-sitter 找 import 相关节点文本；parser=None 返回 None（表示整文件正则兜底）。

    返回 None 而不是空列表，调用方据此决定是否回退到对「全文」跑正则。
    ``tree``：可选，已解析的 Tree（file_ast_cache 命中时传入，避免重复解析）。
    """
    if parser is None:
        return None
    try:
        if tree is None:
            tree = parser.parse(text.encode("utf-8", "replace"))
        return _collect_import_nodes(tree)
    except Exception:  # noqa: BLE001
        return None


# ———— 模块说明符 → 项目相对路径 ————
def _canon(path: str) -> str:
    """路径 → 唯一键：forward slash + Windows 不区分大小写（注意别用 os.path.normcase，它在 win 会把 / 变回 \\）。"""
    p = path.replace("\\", "/")
    return p.lower() if os.name == "nt" else p


def _rel_posix(path: str, project_dir: str) -> str | None:
    """绝对路径 → 项目相对 posix 路径；不在项目下返回 None。"""
    try:
        rel = os.path.relpath(path, project_dir)
    except ValueError:
        return None
    if rel.startswith(".."):
        return None
    return rel.replace("\\", "/")


def _to_source_path(abs_base: str, project_dir: str) -> str | None:
    """给一个「去扩展名的基准路径」或目录，找真实存在的源码文件，返回项目相对 posix 路径。"""
    # 基准已带源码扩展名
    if os.path.splitext(abs_base)[1].lower() in _SOURCE_EXTS and os.path.isfile(abs_base):
        return _rel_posix(abs_base, project_dir)
    for ext in _SOURCE_EXTS:
        cand = abs_base + ext
        if os.path.isfile(cand):
            return _rel_posix(cand, project_dir)
    for pkg in ("__init__.py", "index.ts", "index.tsx", "index.js", "index.java"):
        cand = os.path.join(abs_base, pkg)
        if os.path.isfile(cand):
            return _rel_posix(cand, project_dir)
    return None


def _resolve_spec(spec: str, importer_dir: str, project_dir: str) -> str | None:
    """模块说明符 → 项目相对 posix 源码路径；外部依赖/无法解析返回 None。

    说明符形态：``.config`` / ``..foo`` / ``core.helpers`` / ``core/helpers`` / ``./b`` / ``com.a.B``。
    """
    spec = (spec or "").strip().strip("'\"")
    if not spec:
        return None
    if spec.endswith(".*"):  # java 通配
        spec = spec[:-2]
    if spec.startswith("."):
        base = os.path.normpath(os.path.join(importer_dir, spec))
    elif spec.startswith("/"):
        base = os.path.normpath(spec.lstrip("/"))
    else:
        rel = spec.replace(".", "/")
        base = os.path.normpath(os.path.join(project_dir, rel))
    return _to_source_path(base, project_dir)


def _git_scope(project_dir: str) -> set[str] | None:
    """「本项目自己的文件」集合（``_canon`` 绝对路径）；无法判定时返回 None。

    用 ``git ls-files --cached --others --exclude-standard`` —— 已跟踪 + 未跟踪但**未被
    .gitignore 忽略**的文件，正是「项目自己的代码」，由 **git 自己**按 .gitignore 权威判定。
    这样 vendored / 构建产物目录（本项目 ``externals/`` 就占了 2372/2528 个「源码」文件、
    14s 分析里的 94%）天然被排除，不必我们硬编码目录名、也不必自己实现 .gitignore 语义
    （嵌套 .gitignore、``!`` 反选、``**`` 通配等自己做极易出错，漏排或误排都会污染图谱）。

    非 git 仓库 / 没有 git 可执行文件 / 超时 / 空仓库 → None：调用方退回纯扩展名扫描，
    行为与加此过滤前完全一致（临时目录里跑的验证脚本不受影响）。
    """
    try:
        proc = subprocess.run(
            ["git", "-C", project_dir, "ls-files", "--cached", "--others",
             "--exclude-standard", "-z"],
            capture_output=True, timeout=30, stdin=subprocess.DEVNULL,
            close_fds=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    # `git -C <dir> ls-files` 的输出是**相对该目录**的路径，正好和 project_dir 对齐
    rels = [r for r in proc.stdout.decode("utf-8", errors="replace").split("\0") if r]
    if not rels:
        return None
    return {_canon(os.path.join(project_dir, r)) for r in rels}


def _iter_source_files(project_dir: str, extensions=_SOURCE_EXTS, file_filter=None) -> Iterator[str]:
    """遍历项目源码文件（跳过 SKIP_DIRS + git 忽略的 vendored/产物），返回绝对路径。软上限 _MAX_FILES。

    收录规则：扩展名在 ``extensions``（白名单）里，**或**按语言检测判定为编程源码
    （``_detect_is_source``）。后者让 .dart 等未列入名单的代码文件也能进图谱展示，
    不再每次新增一种语言都要改写白名单。另经 ``_git_scope`` 过滤掉项目自己 .gitignore 掉的
    文件（vendored 目录等，见 ``_git_scope``）。
    """
    scope = _git_scope(project_dir)
    count = 0
    for dirpath, dirnames, filenames in os.walk(project_dir):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIRS]
        for fn in filenames:
            ext = os.path.splitext(fn)[1].lower()
            if ext not in extensions and not _detect_is_source(ext):
                continue
            abs_path = os.path.join(dirpath, fn)
            if scope is not None and _canon(abs_path) not in scope:
                continue
            if file_filter is not None and not file_filter(abs_path):
                continue
            yield abs_path
            count += 1
            if count >= _MAX_FILES:
                return


def _grep_imports(text: str, ext: str) -> list[str]:
    """tree-sitter 缺失时的兜底：直接对全文跑说明符正则。"""
    return _specs_from_text(text, ext)


def build_import_graph(project_dir: str, extensions=_SOURCE_EXTS,
                       file_ast_cache: dict[str, object] | None = None, file_filter=None, source_files=None) -> dict[str, set[str]]:
    """构建导入图：``{项目相对路径(键): {被导入的项目相对路径(键)}}``。

    只建「源码文件 → 它 import 的源码文件」的前向边；外部依赖 / 无法解析的说明符被丢弃。
    ``file_ast_cache``：可选 ``{canon: Tree}``（``preparse_ast_cache`` 的产物），命中则复用
    已解析的 Tree，避免逐个文件重复解析（大项目显著提速）。
    """
    graph: dict[str, set[str]] = {}
    for file in (source_files if source_files is not None else _iter_source_files(project_dir, extensions)):
        if file_filter is not None and not file_filter(file):
            continue
        try:
            with open(file, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        if not text.strip():
            continue
        ext = os.path.splitext(file)[1].lower()
        rel = _rel_posix(file, project_dir)
        canon = _canon(rel) if rel else os.path.normcase(file)
        parser = _get_parser(ext)
        tree = None
        if file_ast_cache is not None:
            tree = file_ast_cache.get(canon)
        if parser is None:
            specs = _grep_imports(text, ext)  # tree-sitter 缺失/不支持 → 整文件正则兜底
        else:
            nodes = _import_nodes(text, ext, parser, tree=tree) or []
            specs = []
            for node in nodes:
                specs.extend(_specs_from_text(node, ext))
        resolved: set[str] = set()
        importer_dir = os.path.dirname(file)
        for spec in specs:
            target = _resolve_spec(spec, importer_dir, project_dir)
            if target:
                resolved.add(_canon(target))
        graph[canon] = resolved
    return graph


# ———— tree-sitter 结构树（语法树 AST，树状、可展开） ————
_AST_MAX_NODES = 400
_AST_MAX_DEPTH = 24


def list_source_files(project_dir: str, file_filter=None) -> list[str]:
    """列出项目源码文件的相对 posix 路径（供「上下文镜」代码图谱页的文件下拉）。"""
    out: list[str] = []
    for file in (_iter_source_files(project_dir, file_filter=file_filter) if file_filter is not None else _iter_source_files(project_dir)):
        rel = _rel_posix(file, project_dir)
        if rel:
            out.append(rel)
    return sorted(out)


def build_ast_tree(file_path: str, *, max_nodes: int = _AST_MAX_NODES,
                   max_depth: int = _AST_MAX_DEPTH) -> dict | None:
    """用 tree-sitter 解析单个源码文件，返回**结构树**（语法树 AST）：树状、可逐层展开。

    节点字段：``{"type", "label", "text", "children": [...]}``：
    - ``type`` — 节点语法类型（如 ``class_definition`` / ``function_definition`` / ``import_statement``）。
    - ``label`` — 展示名（type + 名称片段，如 ``function_definition: foo``）。
    - ``text`` — 该节点覆盖的源码片段（截断 80 字符，供「展开内容」悬停/查看）。
    - ``children`` — 命名的子结构节点列表（匿名关键字/标点被剔除，只保留有意义的命名节点）。

    任一 grammar / tree-sitter 缺失、非源码文件、或解析失败 → 返回 None（调用方显示「不支持/无法解析」）。
    纯分析、零 AI 调用；`max_nodes`/`max_depth` 防止大文件/深嵌套失控。
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in _SOURCE_EXTS:
        return None
    parser = _get_parser(ext)
    if parser is None:
        return None
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        tree = parser.parse(text.encode("utf-8", "replace"))
    except (OSError, Exception):  # noqa: BLE001
        return None

    def _label(n) -> str:
        """结构化节点的展示名：type + 名称子节点（identifier/name 等）。"""
        base = (n.type or "?").replace("_", " ")
        for c_name in ("name", "identifier", "variable_name", "property_identifier", "declarator",
                       "type", "type_identifier", "field_identifier"):
            for ch in getattr(n, "children", []) or []:
                if ch.type == c_name:
                    try:
                        txt = ch.text.decode("utf-8", "replace").strip()
                    except Exception:  # noqa: BLE001
                        txt = ""
                    if txt:
                        return f"{base}: {txt}"
        return base

    counter = {"n": 0}

    def _walk(node, depth: int) -> dict | None:
        counter["n"] += 1
        if counter["n"] > max_nodes or depth > max_depth:
            return None
        # 跳过匿名 token / 标点等「非命名」节点（保留命名结构节点与 identifier）
        if not getattr(node, "is_named", True):
            return None
        children: list[dict] = []
        for ch in getattr(node, "children", None) or []:
            if getattr(ch, "type", None) is None:
                continue
            sub = _walk(ch, depth + 1)
            if sub is not None:
                children.append(sub)
        try:
            raw = node.text.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            raw = ""
        summary = raw.strip().replace("\n", " ")
        return {
            "type": node.type or "?",
            "label": _label(node),
            "text": summary[:80],
            "children": children,
        }

    try:
        tree_dict = _walk(tree.root_node, 0)
    except Exception:  # noqa: BLE001
        return None
    return tree_dict


# ———— 懒 AST（文件 → 树，逐层展开；含位置/源码，tree-sitter 默认就有） ————
def _ast_label(node) -> str:
    """结构化节点展示名：type + 名称子节点（identifier/name 等）。"""
    base = (node.type or "?").replace("_", " ")
    for c_name in ("name", "identifier", "variable_name", "property_identifier",
                   "declarator", "type", "type_identifier", "field_identifier"):
        for ch in getattr(node, "children", []) or []:
            if ch.type == c_name:
                try:
                    txt = ch.text.decode("utf-8", "replace").strip()
                except Exception:  # noqa: BLE001
                    txt = ""
                if txt:
                    return f"{base}: {txt}"
    return base


class AstNode:
    """tree-sitter AST 节点，**懒展开**：``children()`` 首次调用才物化下一层。

    暴露 tree-sitter 默认就有、但此前没透出的「定位到具体代码」信息：
    - ``type`` / ``label`` —— 语法类型 + 展示名（如 ``function_definition: foo``）。
    - ``line`` / ``col`` —— 1-based 起始行列；``end_line`` / ``end_col``。
    - ``text`` —— 该节点覆盖的源码片段（含换行已压成单行，首行即该语法结构对应代码）。

    持有 tree-sitter ``Tree`` 引用以保内存有效；``children()`` 惰性物化命名子节点，
    绝不一次性预摊整棵子树（「展开一层才解析下一层」）。
    """
    __slots__ = ("_node", "_tree", "type", "label", "line", "col",
                 "end_line", "end_col", "text", "_children", "_loaded")

    def __init__(self, node, tree):
        self._node = node
        self._tree = tree  # 保有 Tree，否则 node 的 text/children 访问会失效
        self.type = node.type or ""
        self.label = _ast_label(node)
        sp = getattr(node, "start_point", None) or (0, 0)
        ep = getattr(node, "end_point", None) or (0, 0)
        self.line = int(sp[0]) + 1
        self.col = int(sp[1]) + 1
        self.end_line = int(ep[0]) + 1
        self.end_col = int(ep[1]) + 1
        try:
            raw = node.text.decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            raw = ""
        self.text = raw.strip().replace("\n", " ")
        self._children: list[AstNode] = []
        self._loaded = False

    def children(self) -> list["AstNode"]:
        """惰性物化命名子节点（跳过匿名 token / 标点）。"""
        if not self._loaded:
            kids: list[AstNode] = []
            try:
                for ch in getattr(self._node, "children", None) or []:
                    if not getattr(ch, "is_named", True):
                        continue
                    kids.append(AstNode(ch, self._tree))
            except Exception:  # noqa: BLE001
                kids = []
            self._children = kids
            self._loaded = True
        return self._children

    def summarize(self, limit: int = 200) -> str:
        """单行摘要（供 UI 第二列/悬停显示：位置 + 源码片段）。"""
        code = (self.text or "").strip()
        if len(code) > limit:
            code = code[:limit] + "…"
        return f"L{self.line}:{self.col} · {code}"


def open_ast_file(file_path: str) -> AstNode | None:
    """解析单个源码文件，返回**懒 AST 根节点**（``AstNode``）。

    只做一次 tree-sitter 解析（O(文件大小)），节点子级由 ``node.children()`` 惰性物化——
    「展开一层才解析一层」，绝不预摊整棵子树；每节点含位置/源码，供「代码图谱」定位。
    非源码文件 / 缺 grammar / 解析失败 → 返回 None。
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in _SOURCE_EXTS:
        return None
    parser = _get_parser(ext)
    if parser is None:
        return None
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        tree = parser.parse(text.encode("utf-8", "replace"))
    except (OSError, Exception):  # noqa: BLE001
        return None
    return AstNode(tree.root_node, tree)


# ———— 影响面 ————
@dataclass
class BlastRadiusReport:
    """影响面报告。"""

    targets: list[str]
    affected: list[dict] = field(default_factory=list)  # [{"path": rel, "why": str}]
    tests_to_run: list[str] = field(default_factory=list)
    risk_score: float = 0.0
    gate_exceeded: bool = False


def _is_test(rel_path: str) -> bool:
    """判断是否测试文件（basename 含 test/spec 约定）。"""
    base = os.path.basename(rel_path)
    low = base.lower()
    return (
        low.startswith("test_")
        or low.startswith("test-")
        or low.startswith("tests_")
        or ".spec." in low
        or ".test." in low
        or "/tests/" in "/" + rel_path.replace("\\", "/")
        or "/test/" in "/" + rel_path.replace("\\", "/")
    )


def _score(targets: list[str], affected: list[str], tests: list[str]) -> float:
    """启发式风险分(0–10)。受影响/测试越多越高；>6 视为高风险门禁。"""
    n_affected = len(affected)
    n_tests = len(tests)
    score = n_affected * 1.1 + n_tests * 1.8
    if n_affected == 0 and n_tests == 0:
        score = 0.0
    score = min(10.0, round(score, 1))
    return score


def analyze_blast_radius(project_dir: str, targets: list[str], graph: dict[str, set[str]] | None = None) -> BlastRadiusReport:
    """计算 targets（项目相对或绝对路径）的影响面。

    反向依赖：谁 import / 引用了这类目标文件；命中测试约定的单独列为 tests_to_run。
    """
    if not targets:
        return BlastRadiusReport(targets=[], affected=[], tests_to_run=[], risk_score=0.0)
    graph = graph if graph is not None else build_import_graph(project_dir)

    # 归一化目标 → 项目相对 posix 键；同时匹配「去扩展名」变体（被 import 时通常不带扩展名）
    target_keys: set[str] = set()
    for t in targets:
        canon = _canon(t)
        if os.path.isabs(t):
            rel = _rel_posix(os.path.abspath(t), project_dir)
            if rel:
                canon = _canon(rel)
        target_keys.add(canon)
        # 去扩展名变体：core/ai_module/config -> core/ai_module/config
        for ext in _SOURCE_EXTS:
            if canon.endswith(ext):
                target_keys.add(canon[: -len(ext)].rstrip("/"))
                break

    affected_files: list[str] = []
    for importer, imports in graph.items():
        if imports & target_keys:
            affected_files.append(importer)

    tests = [a for a in affected_files if _is_test(a)]
    non_tests = [a for a in affected_files if not _is_test(a)]

    normalized_targets: list[str] = []
    for t in targets:
        rel = _rel_posix(os.path.abspath(t), project_dir) if os.path.isabs(t) else t.replace("\\", "/")
        normalized_targets.append(rel if rel else t)

    report = BlastRadiusReport(
        targets=normalized_targets,
        affected=[{"path": p, "why": "被 import/引用"} for p in sorted(non_tests)],
        tests_to_run=sorted(tests),
    )
    report.risk_score = _score(normalized_targets, affected_files, tests)
    report.gate_exceeded = report.risk_score > 6.0
    return report
