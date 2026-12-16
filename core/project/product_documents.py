"""Document locations and listing shared by product pages and their AI prompts.

产出目录（默认 ``<项目>/output``，项目可改，见 :mod:`core.project.product_settings`）是工作产出
所有生成文档的家：需求 / 设计 / 产物文档各在它下面的同名子目录里，按模板生成的文件直接放在
它下面。文档页的清单始终带上产出目录，用户不必再手动「添加生成目录」。

2026-12-08 之前文档生成在 ``<项目>/docs/<kind>/``（旧位置）。旧位置里已有文档的项目照旧能在
清单里看到它们（只作参考），新生成的内容一律写进产出目录。
"""
import os
import re
from pathlib import Path
from dataclasses import dataclass

from core.documents.editable_documents import is_editable_document, scan_editable_documents
from core.documents.markdown_files import first_heading, scan_files, scan_markdown_files
from core.project.product_settings import product_output_dir
from .product_document_sources import is_excluded_document_path, normalise_directories, read_directory_selection

#: 有自己子目录的三类文档；其它 kind（如模板生成的文件）直接放在产出目录下
KIND_SUBDIRS = ('requirements', 'design', 'artifacts')
MARKDOWN_SUFFIXES = ('.md', '.markdown')


@dataclass(frozen=True)
class ProductDocument:
    path: str
    name: str
    modified_at: float
    generated: bool
    heading: str = ''


__all__ = ['create_markdown_document', 'KIND_SUBDIRS', 'ProductDocument', 'legacy_documents_dir', 'listing_directories',
           'markdown_outputs', 'product_documents_dir', 'product_output_dir', 'list_product_documents']


def create_markdown_document(directory, title, markdown):
    """Write a new product without overwriting an existing document of the same name."""
    base = re.sub(r'[^\w一-鿿-]+', '-', title or '').strip('-')[:120] or '未命名'
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{base}.md'
    suffix = 1
    while True:
        try:
            with path.open('x', encoding='utf-8', newline='') as stream:
                stream.write(markdown)
            return str(path)
        except FileExistsError:
            suffix += 1
            path = folder / f'{base}-{suffix}.md'


def product_documents_dir(project_dir: str, kind: str = "") -> str:
    """本页文档目录：产出目录下的 ``<kind>`` 子目录；``kind`` 不在三类里（或为空）就是产出目录本身。"""
    root = product_output_dir(project_dir)
    return os.path.join(root, kind) if kind in KIND_SUBDIRS else root


def legacy_documents_dir(project_dir: str, kind: str) -> str:
    """旧位置 ``<项目>/docs/<kind>``：只用来把已有文档列进清单、提示词里当参考，不再往里写。"""
    return os.path.join(project_dir, 'docs', kind) if project_dir else ""


def _has_files(directory: str) -> bool:
    try:
        with os.scandir(directory) as entries:
            return any(entry.is_file() for entry in entries)
    except OSError:
        return False


def listing_directories(project_dir: str, kind: str, *, directories=None) -> tuple[str, ...]:
    """文档页清单要加载的目录：用户选的 + 产出目录（根 + 本类子目录）+ 有文档的旧位置。"""
    if directories is None:
        selected = read_directory_selection(project_dir).directories   # 配置损坏照旧抛 ValueError，由界面提示
    else:
        selected = normalise_directories(project_dir, directories)
    root = product_output_dir(project_dir)
    own = product_documents_dir(project_dir, kind)
    legacy = legacy_documents_dir(project_dir, kind) if kind in KIND_SUBDIRS else ''
    extra = [root] + [path for path in (own, legacy) if path != root and (path != legacy or _has_files(path))]
    return tuple(normalise_directories(project_dir, [*selected, *extra])) if project_dir else ()


def list_product_documents(project_dir: str, kind: str, *, directories=None) -> list[ProductDocument]:
    """Read the selected directory levels plus the output folder; never descend on their behalf."""
    if not project_dir:
        return []
    directories = listing_directories(project_dir, kind, directories=directories)
    # 产出目录里的都算「生成文档」；旧位置 docs/<kind>/ 里的是以前生成的，照旧标记
    generated_roots = tuple(os.path.normcase(os.path.abspath(root)) + os.sep
                            for root in (product_output_dir(project_dir), legacy_documents_dir(project_dir, kind)))
    # 规格工作流登记过的需求 / 设计 / 验收文档也算「生成文档」（与原实现一致）
    from core.specifications.store import SpecificationStore
    generated_paths = set()
    for document_kind in (('verification', 'artifacts') if kind == 'artifacts' else (kind,)):
        generated_paths.update(os.path.normcase(str(path))
                               for _, path in SpecificationStore(project_dir).document_entries(document_kind))
    files = {}
    for directory in directories:
        # 产物文档清单 = Markdown + Office/PDF（工作产出页共用同一编辑体验）
        for entry in [*scan_markdown_files(directory), *scan_editable_documents(directory)]:
            if is_excluded_document_path(entry.path):
                continue
            files.setdefault(os.path.normcase(os.path.realpath(entry.path)), entry)
    def display_path(path):
        try:
            relative = os.path.relpath(path, project_dir)
            return path if relative == '..' or relative.startswith('..' + os.sep) else relative.replace(os.sep, '/')
        except ValueError:
            return path  # A selected directory can be on another drive.
    entries = [ProductDocument(entry.path, display_path(entry.path), entry.modified_at,
                os.path.normcase(entry.path).startswith(generated_roots)
                or os.path.normcase(entry.path) in generated_paths,
                '' if is_editable_document(entry.path) else first_heading(entry.path))
               for entry in files.values()]
    return sorted(entries, key=lambda entry: (entry.modified_at, entry.name, entry.path), reverse=True)


def markdown_outputs(project_dir: str) -> list[str]:
    """产出目录下的全部 Markdown 文档（递归；图片等附属目录 ``*.assets`` 不算），按路径排序。"""
    root = product_output_dir(project_dir)
    if not project_dir or not os.path.isdir(root):
        return []
    return [entry.path for entry in scan_files(root, suffixes=MARKDOWN_SUFFIXES, recursive=True,
                                               exclude_dirs=('.worknode', '.claude'))
            if not any(part.casefold().endswith('.assets') for part in os.path.relpath(entry.path, root).split(os.sep))]
