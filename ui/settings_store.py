"""Use a private settings directory in installed builds; preserve development registry settings."""
import os
import re

from PyQt6.QtCore import QSettings
from config.runtime_paths import state_dir


def app_settings(name, *, factory=QSettings):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',name):
        raise ValueError('Invalid application settings name')
    if os.environ.get('WORKNODE_DATA_DIR','').strip():
        path=state_dir()/'ui'/(name+'.ini')
        path.parent.mkdir(parents=True,exist_ok=True)
        return factory(str(path),QSettings.Format.IniFormat)
    return factory('WorkNode',name)
