"""运行环境变量管理。

在应用启动时加载 settings.json 中配置的 env_vars，
合并到 os.environ（仅在当前进程内生效，不影响系统环境变量）。

用法:
    from utils.env_manager import apply_env_vars
    apply_env_vars(settings)
"""

import os


def apply_env_vars(env_vars: list[dict]) -> None:
    """将配置的环境变量合并到当前进程 os.environ。

    对于 PATH 类型的变量（PATH、Path、path），
    采用追加模式而非覆盖，保留系统原有 PATH 值。
    """
    if not env_vars:
        return

    for var in env_vars:
        key = var.get("key", "").strip()
        value = var.get("value", "").strip()
        if not key or not value:
            continue

        if key.upper() in ("PATH", "Path", "path"):
            # PATH 类变量：追加到前面，确保优先搜索
            existing = os.environ.get(key, "")
            if value not in existing:
                os.environ[key] = value + os.pathsep + existing
        else:
            os.environ[key] = value


def build_env_for_subprocess(env_vars: list[dict]) -> dict | None:
    """为子进程构建环境变量字典（继承当前环境 + 配置的覆盖）。

    返回 None 表示无需修改（没有配置环境变量时）。
    """
    if not env_vars:
        return None

    env = os.environ.copy()
    for var in env_vars:
        key = var.get("key", "").strip()
        value = var.get("value", "").strip()
        if not key or not value:
            continue

        if key.upper() in ("PATH", "Path", "path"):
            existing = env.get(key, "")
            if value not in existing:
                env[key] = value + os.pathsep + existing
        else:
            env[key] = value

    return env