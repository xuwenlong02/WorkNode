"""Markdown file discovery and reading, independent of the UI and AI providers."""
import os
from dataclasses import dataclass

from core.markdown.fences import FenceState


@dataclass(frozen=True)
class MarkdownFile:
    path: str
    relative_path: str
    modified_at: float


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


def scan_markdown_files(directory: str, *, recursive=False, exclude_dirs=()) -> list[MarkdownFile]:
    """List Markdown files, pruning excluded directory names before descent."""
    if not directory:
        return []
    root = os.path.abspath(directory)
    entries = []
    excluded = {name.casefold() for name in exclude_dirs}
    is_junction = getattr(os.path, 'isjunction', lambda path: False)
    for current, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if recursive and name.casefold() not in excluded
                          and not os.path.islink(os.path.join(current, name))
                          and not is_junction(os.path.join(current, name))]
        for name in names:
            if not name.lower().endswith('.md'):
                continue
            path = os.path.join(current, name)
            try:
                if os.path.isfile(path):
                    relative = os.path.relpath(path, root).replace(os.sep, '/')
                    entries.append(MarkdownFile(path, relative, os.stat(path).st_mtime))
            except OSError:
                continue  # A concurrently removed document must not hide the other files.
    return sorted(entries, key=lambda entry: (entry.relative_path.casefold(), entry.relative_path))
