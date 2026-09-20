"""一次性迁移：工作区下所有项目的 `.workbuddy/` → `.worknode/`。

背景：应用更名 WorkBuddy → WorkNode，各项目配置目录随之更名。本脚本读取
settings.json 的 workspace_dir，把其下每个项目目录里的旧 `.workbuddy` 整体
重命名为 `.worknode`（schedule.md / session_id / sessions / ai_out / usage 等
全部随之保留）。仓库自身的共享目录由 git mv 处理，脚本会自动跳过。

用法：
    .venv/Scripts/python.exe scripts/migrate_workbuddy_to_worknode.py
"""

import json
import os
import sys

SETTINGS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json"
)
SKIP_NAMES = {"System Volume Information", "$RECYCLE.BIN", "Windows"}


def migrate_one(project_dir: str) -> bool:
    """迁移单个目录；成功（或无需迁移）返回 True，被占用等失败返回 False"""
    old = os.path.join(project_dir, ".workbuddy")
    new = os.path.join(project_dir, ".worknode")
    if not os.path.isdir(old):
        return True  # 没有旧目录（新项目 / 已迁移）
    if os.path.exists(new):
        print(f"[跳过] 新目录已存在，不动旧目录：{project_dir}")
        return True
    try:
        os.rename(old, new)
        print(f"[迁移] {old} -> {new}")
        return True
    except OSError as e:
        print(f"[失败] {project_dir}: {e}")
        return False


def main() -> int:
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        workspace_dir = json.load(f).get("workspace_dir", "")
    if not workspace_dir or not os.path.isdir(workspace_dir):
        print(f"workspace_dir 无效: {workspace_dir!r}")
        return 1

    print(f"工作区根目录: {workspace_dir}")
    failed = 0
    for name in sorted(os.listdir(workspace_dir)):
        if name.startswith((".", "$")) or name in SKIP_NAMES:
            continue
        full = os.path.join(workspace_dir, name)
        if os.path.isdir(full) and not migrate_one(full):
            failed += 1

    print("完成" if not failed else f"完成，{failed} 个目录失败（被占用可稍后重跑本脚本）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
