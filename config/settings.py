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
        return AppSettings(lesson_path=str(APP_ROOT / 'externals' / 'lessons'))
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
            lesson_path=data.get("lesson_path", "") or str(APP_ROOT / 'externals' / 'lessons'),
            plugin_path=data.get("plugin_path", ""),
            mcp_path=data.get("mcp_path", ""),
            pr_review_prompt=data.get("pr_review_prompt", AppSettings().pr_review_prompt),
            env_vars=data.get("env_vars", []),
            theme=data.get("theme", "light"),
            language=data.get("language", "system"),
        )
    except (json.JSONDecodeError, KeyError):
        return AppSettings(lesson_path=str(APP_ROOT / 'externals' / 'lessons'))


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
        "language": settings.language,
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


def lessons_directory():
    return _package_path(load_settings().lesson_path, 'lessons')


# 宿主把自己的全局配置交给 AI 模块（AI 模块保持独立，不反向导入宿主的设置）。
# 独立投屏包只带投屏相关的模块、没有 AI 模块（tools/packaging/payload.py 的发布清单），
# 而它同样要读这里的设置：没有 AI 模块就没有可注入的对象，跳过。
# 2026-12-05 真机：这里无条件 import，装好的 WorkNodeMirror 一启动就 ModuleNotFoundError。
try:
    from core.ai_module.extensions import set_package_directory_resolver
except ModuleNotFoundError as exc:
    # 缺的是 AI 模块本身（或它里面的这个文件）才跳过：AI 模块在、它自己却缺别的依赖时照常暴露
    if exc.name != 'core.ai_module' and not str(exc.name or '').startswith('core.ai_module.'):
        raise
else:
    set_package_directory_resolver(mcp_directory)
