"""The companion's own small JSON files. Reading never raises; only saving can."""
import json
import os
import tempfile
from pathlib import Path

from config.runtime_paths import state_dir


def directory() -> Path:
    return state_dir() / 'companion'


def read(path: Path, default):
    """The stored value, or `default` when the file is missing, damaged or of another shape."""
    try:
        with Path(path).open(encoding='utf-8') as source:
            value = json.load(source)
    except (OSError, ValueError):
        return default
    return value if isinstance(value, type(default)) else default


def write(path: Path, data) -> None:
    """Replace the file atomically; a failed save leaves the previous contents in place."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(handle, 'w', encoding='utf-8') as target:
            json.dump(data, target, ensure_ascii=False, indent=2)
            target.flush()
            os.fsync(target.fileno())
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
