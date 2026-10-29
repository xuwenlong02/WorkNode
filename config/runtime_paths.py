"""Separate shipped resources from writable user data; keep source checkouts compatible."""
import os
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]


def data_root() -> Path:
    configured = os.environ.get('WORKNODE_DATA_DIR', '').strip()
    return Path(configured).expanduser().resolve() if configured else APP_ROOT


def state_dir() -> Path:
    return data_root() / '.worknode'


def terminal_profiles_path() -> Path:
    if os.environ.get('WORKNODE_DATA_DIR','').strip():
        return data_root() / 'terminal_profiles.json'
    return APP_ROOT / 'config/terminal_profiles.json'
