"""User terminal profiles, separate from unrelated application settings."""
import json
import os
import tempfile
from config.runtime_paths import terminal_profiles_path


PROFILES_FILE = terminal_profiles_path()


def load_terminal_profiles():
    try:
        data = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def save_terminal_profiles(profiles):
    """Replace atomically so a failed save retains the previous configuration."""
    PROFILES_FILE.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".terminal-", dir=PROFILES_FILE.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(profiles, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, PROFILES_FILE)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
