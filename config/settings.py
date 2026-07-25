"""配置管理模块 - 持久化用户设置"""

import json
import os

from models.data_models import AppSettings, EnvVar

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "settings.json")


def load_settings() -> AppSettings:
    """加载设置，文件不存在则返回默认值"""
    if not os.path.exists(SETTINGS_FILE):
        return AppSettings()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # 解析环境变量
        env_vars_raw = data.get("env_vars", [])
        env_vars = []
        for ev in env_vars_raw:
            env_vars.append(EnvVar(
                name=ev.get("name", ""),
                value=ev.get("value", ""),
                var_type=ev.get("var_type", "string"),
            ))
        return AppSettings(
            workspace_dir=data.get("workspace_dir", ""),
            gitcode_token=data.get("gitcode_token", ""),
            email=data.get("email", ""),
            organizations=data.get("organizations", []),
            personal_org=data.get("personal_org", ""),
            skill_path=data.get("skill_path", ""),
            knowledge_path=data.get("knowledge_path", ""),
            lesson_path=data.get("lesson_path", ""),
            pr_review_prompt=data.get("pr_review_prompt", AppSettings().pr_review_prompt),
            env_vars=env_vars,
        )
    except (json.JSONDecodeError, KeyError):
        return AppSettings()


def save_settings(settings: AppSettings) -> None:
    """保存设置到文件"""
    # 序列化环境变量
    env_vars_data = []
    for ev in settings.env_vars:
        env_vars_data.append({
            "name": ev.name,
            "value": ev.value,
            "var_type": ev.var_type,
        })
    data = {
        "workspace_dir": settings.workspace_dir,
        "gitcode_token": settings.gitcode_token,
        "email": settings.email,
        "organizations": settings.organizations,
        "personal_org": settings.personal_org,
        "skill_path": settings.skill_path,
        "knowledge_path": settings.knowledge_path,
        "lesson_path": settings.lesson_path,
        "pr_review_prompt": settings.pr_review_prompt,
        "env_vars": env_vars_data,
    }
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
