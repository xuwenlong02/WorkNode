"""配置管理模块 - 持久化用户设置"""

import json
import os
from pathlib import Path

from models.data_models import AppSettings
from config.runtime_paths import APP_ROOT, data_root

SETTINGS_FILE = str(data_root() / 'settings.json')


def load_settings() -> AppSettings:
    """加载设置，文件不存在则返回默认值"""
    if not os.path.exists(SETTINGS_FILE):
        return AppSettings()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return AppSettings(
            workspace_dir=data.get("workspace_dir", ""),
            gitcode_token=data.get("gitcode_token", ""),
            email=data.get("email", ""),
            organizations=data.get("organizations", []),
            personal_org=data.get("personal_org", ""),
            skill_path=data.get("skill_path", ""),
            knowledge_path=data.get("knowledge_path", ""),
            lesson_path=data.get("lesson_path", ""),
            plugin_path=data.get("plugin_path", ""),
            mcp_path=data.get("mcp_path", ""),
            pr_review_prompt=data.get("pr_review_prompt", AppSettings().pr_review_prompt),
            env_vars=data.get("env_vars", []),
            theme=data.get("theme", "light"),
        )
    except (json.JSONDecodeError, KeyError):
        return AppSettings()


def save_settings(settings: AppSettings) -> None:
    """保存设置到文件"""
    data = {
        "workspace_dir": settings.workspace_dir,
        "gitcode_token": settings.gitcode_token,
        "email": settings.email,
        "organizations": settings.organizations,
        "personal_org": settings.personal_org,
        "skill_path": settings.skill_path,
        "knowledge_path": settings.knowledge_path,
        "lesson_path": settings.lesson_path,
        "plugin_path": settings.plugin_path,
        "mcp_path": settings.mcp_path,
        "pr_review_prompt": settings.pr_review_prompt,
        "env_vars": settings.env_vars,
        "theme": settings.theme,
    }
    os.makedirs(os.path.dirname(os.path.abspath(SETTINGS_FILE)), exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _package_path(value, default):
    path = Path(os.path.expandvars(value)).expanduser() if value else Path('externals') / default
    return (path if path.is_absolute() else APP_ROOT / path).resolve()


def plugins_directory():
    return _package_path(load_settings().plugin_path, 'plugins')


def mcp_directory():
    return _package_path(load_settings().mcp_path, 'mcp')


# The host supplies its global configuration; the AI module remains standalone.
from core.ai_module.extensions import set_package_directory_resolver
set_package_directory_resolver(mcp_directory)
