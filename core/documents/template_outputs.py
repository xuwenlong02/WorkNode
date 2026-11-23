"""Template output defaults and non-recursive listing of explicitly selected folders."""
import os
from pathlib import Path

from core.project.product_document_sources import (
    TEMPLATE_OUTPUT_SUBDIR, normalise_directories, read_directory_selection,
)


def default_output_dir(project):
    return Path(project) / TEMPLATE_OUTPUT_SUBDIR


def list_outputs(project, *, directories=None):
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
