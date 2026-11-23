"""Document locations and listing shared by product pages and their AI prompts."""
import os
from dataclasses import dataclass

from core.documents.editable_documents import is_editable_document, scan_editable_documents
from core.documents.markdown_files import first_heading, scan_markdown_files
from .product_document_sources import is_excluded_document_path, normalise_directories, read_directory_selection


@dataclass(frozen=True)
class ProductDocument:
    path: str
    name: str
    modified_at: float
    generated: bool
    heading: str = ''


def product_documents_dir(project_dir: str, kind: str) -> str:
    return os.path.join(project_dir, "docs", kind) if project_dir else ""


def list_product_documents(project_dir: str, kind: str, *, directories=None) -> list[ProductDocument]:
    """Read only explicitly selected directory levels; never descend on their behalf."""
    if not project_dir:
        return []
    directories = (read_directory_selection(project_dir).directories if directories is None
                   else normalise_directories(project_dir, directories))
    if not directories:
        return []
    from core.specifications.store import SpecificationStore
    specifications = SpecificationStore(project_dir)
    generated_paths = set()
    kinds = ('verification','artifacts') if kind=='artifacts' else (kind,)
    for document_kind in kinds:
        generated_paths.update(os.path.normcase(str(path)) for _,path in specifications.document_entries(document_kind))
    generated_root = os.path.normcase(os.path.abspath(product_documents_dir(project_dir, kind))) + os.sep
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
                os.path.normcase(entry.path).startswith(generated_root)
                or os.path.normcase(entry.path) in generated_paths,
                '' if is_editable_document(entry.path) else first_heading(entry.path))
               for entry in files.values()]
    return sorted(entries, key=lambda entry: (entry.modified_at, entry.name, entry.path), reverse=True)
