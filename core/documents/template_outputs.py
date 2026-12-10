"""Template sources and where generated files go.

模板文件来自项目选定的模板目录（默认 ``.worknode/files/generate``，见
``read_directory_selection(scope='templates')``）；生成的文件一律放产出目录（默认
``<项目>/output``，项目可改）——用户原话（2026-12-08）「生成的文档默认放在项目根目录的
output 目录，除非用户设置了其他目录」。
"""
import os
from pathlib import Path

from core.project.product_document_sources import (
    TEMPLATE_FILES_SUBDIR, normalise_directories, read_directory_selection,
)
from core.project.product_settings import product_output_dir


def default_output_dir(project):
    """按模板生成的文件的保存位置：产出目录。"""
    return Path(product_output_dir(project))


def list_outputs(project, *, directories=None):
    """列出一个目录层里的全部文件（模板目录里的模板与其它文件）；``directories=None`` 用项目选定的模板目录。"""
    if not project:
        return []
    directories = (read_directory_selection(project, scope='templates').directories if directories is None
                   else normalise_directories(project, directories, scope='templates'))
    candidates = {}
    for directory in directories:
        folder = Path(directory)
        if not folder.exists():
            continue
        for path in folder.iterdir():
            if path.is_file() and not path.is_symlink():
                resolved = path.resolve()
                candidates[os.path.normcase(str(resolved))] = resolved
    return sorted(candidates.values(), key=lambda path: (path.stat().st_mtime, str(path)), reverse=True)[:1000]


__all__ = ['TEMPLATE_FILES_SUBDIR', 'default_output_dir', 'list_outputs']
