"""Shared shell/build environment, refreshed from Windows registry when available."""
import os
import re

def _read_registry_env(root, subkey: str) -> dict[str, tuple[str, int]]:
    """读取注册表中的环境变量，返回 {名称大写: (原始值, 类型)}。

    保留 REG_EXPAND_SZ 的原始未展开值和类型，供后续统一展开。
    读取失败（权限等）返回空 dict。
    """
    import winreg

    result: dict[str, tuple[str, int]] = {}
    try:
        with winreg.OpenKey(root, subkey) as key:
            index = 0
            while True:
                try:
                    name, value, vtype = winreg.EnumValue(key, index)
                except OSError:
                    break
                index += 1
                if name:
                    result[name.upper()] = (value, vtype)
    except OSError:
        pass
    return result


def _expand_env_refs(value: str, lookup: dict[str, str]) -> str:
    """展开字符串中的 %VAR% 引用（环境变量名不区分大小写）。

    lookup 中不存在的引用保留原样，与 Windows 行为一致。
    """
    if "%" not in value:
        return value
    return re.sub(
        r"%([^%]+)%",
        lambda m: lookup.get(m.group(1).upper(), m.group(0)),
        value,
    )


def _build_full_environment() -> dict[str, str]:
    """构建嵌入式终端的完整环境变量。

    pywinpty 启动的 shell 只继承 WorkNode 进程环境；若 WorkNode 的启动
    环境过时（如 DEVECO_SDK_HOME 仍是未展开的 %TOOL_HOME%\\sdk 旧值），
    终端里的构建工具（hvigor/flutter）就会与系统终端行为不一致。

    这里从注册表合并 Machine + User 环境变量并展开 REG_EXPAND_SZ：
    - 普通变量：User 覆盖 Machine（Windows 系统语义），再覆盖进程值
    - PATH：Machine + User 拼接（与系统新开终端一致）
    """
    import winreg

    machine = _read_registry_env(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
    )
    user = _read_registry_env(winreg.HKEY_CURRENT_USER, "Environment")

    # 展开引用的查找表：进程环境 + 注册表原始值（后写入的优先）
    lookup = {k.upper(): v for k, v in os.environ.items()}
    for source in (machine, user):
        for name, (value, _vtype) in source.items():
            if name != "PATH":
                lookup[name] = value

    env = dict(os.environ)
    for source in (machine, user):
        for name, (value, vtype) in source.items():
            if name == "PATH":
                continue
            env[name] = _expand_env_refs(value, lookup) if vtype == winreg.REG_EXPAND_SZ else value

    # PATH 单独处理：Machine 在前、User 在后拼接（系统新开终端的顺序）
    machine_path = machine.get("PATH", ("", 0))
    user_path = user.get("PATH", ("", 0))

    def _expand_path(entry: tuple[str, int]) -> str:
        value, vtype = entry
        if vtype == winreg.REG_EXPAND_SZ:
            return _expand_env_refs(value, lookup)
        return value

    path_parts = [p for p in (_expand_path(machine_path), _expand_path(user_path)) if p]
    if path_parts:
        env["PATH"] = ";".join(path_parts)
    return env


def build_environment():
    return _build_full_environment() if os.name == "nt" else dict(os.environ)
