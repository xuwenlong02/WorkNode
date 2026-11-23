"""Office/PDF document vocabulary shared by listings, editors, and link routing.

单一事实源：凡「文档编辑界面应能打开」的非 Markdown 文档后缀都在这里登记——
产物文档清单（``core.project.product_documents``）、编辑器路由
（``ui.file_editors.host`` / ``ui.editor.editor_panel``）与链接分流共用，
勿在各处再抄第二份后缀表。旧版 Office（.doc/.xls/.ppt）与启用宏的
.docm/.xlsm 暂不收：OnlyOffice 插件按需扩展时先扩这里的表。
"""
import os

from .markdown_files import MarkdownFile, scan_files

# 可在文档编辑界面打开（非 Markdown）的文档后缀：Office 三件套 + PDF
EDITABLE_DOCUMENT_SUFFIXES = ('.docx', '.xlsx', '.pptx', '.pdf')


def is_editable_document(path: str) -> bool:
    """路径是否属于可打开编辑/预览的 Office/PDF 文档（按扩展名，大小写不敏感）。"""
    return os.path.splitext(str(path))[1].lower() in EDITABLE_DOCUMENT_SUFFIXES


def is_office_document(path: str) -> bool:
    """路径是否属于 OnlyOffice 插件家族的 Office 文档（不含 PDF）。"""
    return os.path.splitext(str(path))[1].lower() in ('.docx', '.xlsx', '.pptx')


def is_pdf_document(path: str) -> bool:
    """路径是否为 PDF（内置只读查看器承接，无需任何插件）。"""
    return os.path.splitext(str(path))[1].lower() == '.pdf'


def scan_editable_documents(directory: str) -> list[MarkdownFile]:
    """List Office/PDF documents on the selected directory level (never descends)."""
    return scan_files(directory, suffixes=EDITABLE_DOCUMENT_SUFFIXES)
