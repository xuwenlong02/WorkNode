"""Markdown file discovery and reading, independent of the UI and AI providers."""
import os
from dataclasses import dataclass

from core.markdown.fences import FenceState


@dataclass(frozen=True)
class ScannedFile:
    path: str
    relative_path: str
    modified_at: float


# 历史名：扫描记录本是通用文件条目，非 Markdown 专属（Office/PDF 清单同用）
MarkdownFile = ScannedFile


def read_markdown_file(path: str) -> str:
    with open(path, "r", encoding="utf-8", newline="") as stream:
        return stream.read()


def first_heading(path: str, max_lines: int = 200) -> str:
    """Read a bounded heading preview, excluding fenced examples."""
    try:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as stream:
            fence = FenceState()
            for index, line in enumerate(stream):
                if index >= max_lines:
                    break
                boundary = fence.update(line)
                stripped = line.strip()
                if not boundary and not fence.in_fence and stripped.startswith("# "):
                    return stripped[2:].strip()
    except OSError:
        pass
    return ""


def scan_files(directory: str, *, suffixes, recursive=False, exclude_dirs=()) -> list[ScannedFile]:
    """List files whose extension matches ``suffixes``, pruning excluded names before descent."""
    if not directory:
        return []
    root = os.path.abspath(directory)
    entries = []
    wanted = {str(suffix).lower() for suffix in suffixes}
    excluded = {name.casefold() for name in exclude_dirs}
    is_junction = getattr(os.path, 'isjunction', lambda path: False)
    for current, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if recursive and name.casefold() not in excluded
                          and not os.path.islink(os.path.join(current, name))
                          and not is_junction(os.path.join(current, name))]
        for name in names:
            if os.path.splitext(name)[1].lower() not in wanted:
                continue
            path = os.path.join(current, name)
            try:
                if os.path.isfile(path):
                    relative = os.path.relpath(path, root).replace(os.sep, '/')
                    entries.append(ScannedFile(path, relative, os.stat(path).st_mtime))
            except OSError:
                continue  # A concurrently removed document must not hide the other files.
    return sorted(entries, key=lambda entry: (entry.relative_path.casefold(), entry.relative_path))


def scan_markdown_files(directory: str, *, recursive=False, exclude_dirs=()) -> list[MarkdownFile]:
    """List Markdown files, pruning excluded directory names before descent."""
    return scan_files(directory, suffixes=('.md',), recursive=recursive, exclude_dirs=exclude_dirs)
