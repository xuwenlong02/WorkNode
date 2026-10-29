"""Discover executable shells without launching them or starting WSL distros."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import hashlib
import json
import ntpath
import os
from pathlib import Path
import re
import shutil
import subprocess

from core.execution.environment import build_environment

_WINDOWS = os.name == "nt"
_FAMILIES = {"powershell", "cmd", "bash", "wsl", "generic"}


def _basename(program):
    return ntpath.basename(program).lower()


@dataclass(frozen=True)
class TerminalProfile:
    key: str
    display_name: str
    program: str
    args: tuple[str, ...] = ()
    family: str = "generic"
    env: dict[str, str | None] = field(default_factory=dict)
    source: str = ""
    aliases: tuple[str, ...] = ()

    def matches(self, terminal_type: str) -> bool:
        if not isinstance(terminal_type, str):
            return False
        value = terminal_type.strip().casefold()
        # The historical pwsh alias launched powershell.exe (Windows PS 5.1).
        if value in {"pwsh", "pwsh.exe"} and _basename(self.program) not in {"pwsh", "pwsh.exe"}:
            return False
        return value in {self.key.casefold(), *(a.casefold() for a in self.aliases)}


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{label} 必须是非空字符串")
    return value.strip()


def _strings(value, label):
    if not isinstance(value, (list, tuple)) or not all(isinstance(x, str) and "\0" not in x for x in value):
        raise ValueError(f"{label} 必须是字符串数组")
    return tuple(value)


def _environment(value):
    if not isinstance(value, dict) or not all(
        isinstance(k, str) and k and "=" not in k and "\0" not in k
        and (v is None or isinstance(v, str) and "\0" not in v)
        for k, v in value.items()
    ):
        raise ValueError("env 必须是字符串到字符串或 null 的映射")
    return dict(value)


def _expand(value, environment):
    lookup = {k.upper(): v for k, v in environment.items()}
    value = re.sub(r"%([^%]+)%|\$\{env:([^}]+)\}",
                   lambda m: lookup.get((m[1] or m[2]).upper(), m[0]), value)
    if value == "~" or value.startswith(("~/", "~\\")):
        home = lookup.get("USERPROFILE", lookup.get("HOME", ""))
        if home:
            value = home + value[1:]
    return value


def _base_environment(environment):
    value = build_environment() if environment is None else environment
    return {k.upper() if _WINDOWS else k: v for k, v in value.items()}


def _with_overrides(environment, overrides):
    result = dict(environment)
    for key, value in overrides.items():
        key = key.upper() if _WINDOWS else key
        if value is None:
            result.pop(key, None)
        else:
            result[key] = value
    return result


def _resolve_program(program, environment):
    value = _expand(_text(program, "program/path"), environment)
    if os.path.isabs(value):
        result = value if os.path.isfile(value) else None
    elif os.path.dirname(value):
        # Relative paths depend on WorkNode's launch directory; require an absolute path.
        result = None
    else:
        result = shutil.which(value, path=environment.get("PATH", ""))
    if result is None or not os.path.isfile(result):
        raise ValueError(f"找不到终端程序：{value}")
    return os.path.abspath(result)


def validate_profile(profile: TerminalProfile, *, environment=None) -> TerminalProfile:
    """Return a validated profile with an absolute executable path; never execute it."""
    if not isinstance(profile, TerminalProfile):
        raise ValueError("需要 TerminalProfile")
    env = _base_environment(environment)
    key = _text(profile.key, "key")
    if len(key) > 160:
        raise ValueError("key 不得超过 160 字符")
    name = _text(profile.display_name, "display_name")
    if not isinstance(profile.family, str) or profile.family not in _FAMILIES:
        raise ValueError("不支持的终端 family")
    if not isinstance(profile.source, str) or "\0" in profile.source:
        raise ValueError("source 必须是字符串")
    variables = _environment(profile.env)
    return replace(profile, key=key, display_name=name,
                   program=_resolve_program(profile.program, _with_overrides(env, variables)),
                   args=_strings(profile.args, "args"), env=variables,
                   aliases=_strings(profile.aliases, "aliases"))


def _family(program):
    name = _basename(program)
    if name in {"pwsh", "pwsh.exe", "powershell.exe"}:
        return "powershell"
    if name in {"cmd", "cmd.exe"}:
        return "cmd"
    if name in {"wsl", "wsl.exe"}:
        return "wsl"
    if name in {"bash", "bash.exe", "zsh", "fish", "sh"}:
        return "bash"
    return "generic"


def _identity(profile):
    program = os.path.normcase(os.path.realpath(profile.program))
    args = profile.args
    if profile.family == "wsl" and len(args) == 2 and args[0] in {"-d", "--distribution"}:
        args = ("-d", args[1].casefold())
    variables = {(k.upper() if _WINDOWS else k): v for k, v in profile.env.items()}
    return program, args, tuple(sorted(variables.items()))


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def profile_from_dict(data: dict, *, environment=None) -> TerminalProfile:
    """Read custom config using program/path, display_name/name, args, env and family."""
    if not isinstance(data, dict):
        raise ValueError("终端配置必须是对象")
    env = _base_environment(environment)
    variables = _environment(data.get("env", {}))
    program = _resolve_program(data.get("program", data.get("path")), _with_overrides(env, variables))
    family = data.get("family", _family(program))
    args = _strings(data.get("args", ()), "args")
    name = data.get("display_name", data.get("name", data.get("label", _basename(program))))
    key = data.get("key", "custom-" + _digest((program, args, sorted(variables.items()))))
    profile = TerminalProfile(key, name, program, args, family, variables,
                              data.get("source", "custom"), data.get("aliases", ()))
    return validate_profile(profile, environment=env)


def profile_to_dict(profile: TerminalProfile) -> dict:
    """JSON-safe configuration; preserve explicit argv and environment removals."""
    return dict(key=profile.key, display_name=profile.display_name, program=profile.program,
                args=list(profile.args), family=profile.family, env=dict(profile.env),
                source=profile.source, aliases=list(profile.aliases))


def _existing(profiles, environment):
    for profile in profiles:
        try:
            yield validate_profile(profile, environment=environment)
        except (ValueError, OSError):
            continue


def _powershell_profiles(environment):
    yield TerminalProfile("pwsh", "PowerShell 7", "pwsh.exe", family="powershell",
                          source="PATH", aliases=("pwsh.exe", "ps7", "powershell7"))
    roots = dict.fromkeys(environment.get(k, "") for k in ("PROGRAMFILES", "PROGRAMW6432", "PROGRAMFILES(X86)"))
    for root in filter(None, roots):
        directory = Path(root, "PowerShell")
        try:
            versions = sorted((p for p in directory.iterdir() if re.fullmatch(r"\d+(?:-preview)?", p.name)),
                              key=lambda p: ("-preview" not in p.name, int(p.name.split("-")[0])), reverse=True)
        except OSError:
            continue
        for version in versions:
            preview = " Preview" if "preview" in version.name else ""
            suffix = " (x86)" if "x86" in root.lower() else ""
            yield TerminalProfile("pwsh-" + _digest(str(version)), f"PowerShell {version.name}{suffix}",
                                  str(version / "pwsh.exe"), family="powershell", source="Program Files" + preview)
    home = environment.get("USERPROFILE", "")
    if home:
        for relative, label in ((".dotnet/tools/pwsh.exe", ".NET Tool"),
                                ("scoop/apps/pwsh/current/pwsh.exe", "Scoop")):
            yield TerminalProfile("pwsh-" + label.lower().replace(" ", "-"), f"PowerShell 7 ({label})",
                                  str(Path(home, relative)), family="powershell", source=label)
    local = environment.get("LOCALAPPDATA", "")
    if local:
        try:
            stores = sorted(Path(local, "Microsoft", "WindowsApps").glob("Microsoft.PowerShell*"))[:32]
        except OSError:
            stores = []
        for store in stores:
            yield TerminalProfile("pwsh-store-" + _digest(store.name), "PowerShell (Store)",
                                  str(store / "pwsh.exe"), family="powershell", source="Store")
    win = environment.get("WINDIR", environment.get("SYSTEMROOT", "C:\\Windows"))
    yield TerminalProfile("powerShell", "Windows PowerShell", str(Path(win, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")),
                          family="powershell", source="Windows", aliases=("ps", "powershell.exe", "windowspowershell"))


def _registry_git_roots():
    try:
        import winreg
    except ImportError:
        return []
    roots = []
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (0, getattr(winreg, "KEY_WOW64_32KEY", 0)):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\GitForWindows", 0, winreg.KEY_READ | view) as key:
                    value = winreg.QueryValueEx(key, "InstallPath")[0]
                if isinstance(value, str) and value:
                    roots.append(Path(value))
            except OSError:
                continue
    return list(dict.fromkeys(roots))


def _git_bash(environment):
    roots = []
    git = shutil.which("git.exe", path=environment.get("PATH", ""))
    if git:
        parent = Path(git).parent
        roots.append(parent.parent.parent if parent.name.lower() == "bin" and parent.parent.name.lower() == "usr" else parent.parent)
    bash = shutil.which("bash.exe", path=environment.get("PATH", ""))
    if bash:
        parent = Path(bash).parent
        candidates = (parent.parent.parent,) if parent.parent.name.lower() == "usr" else (parent.parent,)
        for root in candidates:
            if (root / "cmd" / "git.exe").is_file() or (root / "bin" / "git.exe").is_file():
                roots.append(root)
    for key in ("PROGRAMFILES", "PROGRAMW6432", "PROGRAMFILES(X86)", "PROGRAMDATA"):
        if environment.get(key):
            roots.append(Path(environment[key], "Git"))
    local, home = environment.get("LOCALAPPDATA"), environment.get("USERPROFILE")
    if local:
        roots.append(Path(local, "Programs", "Git"))
    if home:
        roots.extend(Path(home, "scoop", "apps", p, "current") for p in ("git", "git-with-openssh"))
    roots.extend(_registry_git_roots())
    # Select one wrapper per installation, never System32/bash.exe (the WSL launcher).
    for root in dict.fromkeys(roots):
        for relative in ("bin/bash.exe", "usr/bin/bash.exe"):
            program = root / relative
            if program.is_file():
                yield TerminalProfile("gitbash-" + _digest(str(root)), "Git Bash", str(program),
                                      ("--login", "-i"), "bash", source="Git for Windows")
                break


def find_git_bash(environment=None) -> str | None:
    """Find Git's own bash only; no shell, registry subprocess or WSL command."""
    env = _base_environment(environment)
    profile = next(_existing(_git_bash(env), env), None)
    return profile.program if profile else None


def _default_wsl_distribution():
    try:
        import winreg
        root = r"Software\Microsoft\Windows\CurrentVersion\Lxss"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root) as key:
            default, _ = winreg.QueryValueEx(key, "DefaultDistribution")
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root + "\\" + default) as key:
            name = winreg.QueryValueEx(key, "DistributionName")[0]
            return name if isinstance(name, str) and name else None
    except (ImportError, OSError, TypeError):
        return None


def _wsl_distributions(program, environment):
    try:
        result = subprocess.run([program, "--list", "--quiet"], capture_output=True,
                                timeout=1.5, env={**environment, "WSL_UTF8": "0"},
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            return []
        raw = result.stdout
        text = raw if isinstance(raw, str) else raw.decode("utf-16le" if b"\0" in raw else "utf-8-sig", errors="replace")
        # stdout only; never parse localized errors from stderr into launch arguments.
        names = [s.strip().lstrip("\ufeff") for s in text.splitlines() if s.strip()]
        return list(dict((s.casefold(), s) for s in names if "\0" not in s).values())[:64]
    except (OSError, subprocess.SubprocessError):
        return []


def _wsl_profiles(environment):
    try:
        program = _resolve_program("wsl.exe", environment)
    except ValueError:
        return
    distros = _wsl_distributions(program, environment)
    if not distros:
        return  # Windows ships the launcher even with no installed distribution.
    default = _default_wsl_distribution()
    if not default and len(distros) == 1:
        default = distros[0]
    if not default or default.casefold() not in {d.casefold() for d in distros}:
        yield TerminalProfile("wsl", "WSL（默认）", program, family="wsl", source="Windows", aliases=("wsl.exe",))
    for distro in distros:
        is_default = bool(default and distro.casefold() == default.casefold())
        yield TerminalProfile("wsl" if is_default else "wsl-" + _digest(distro.casefold()),
                              f"{distro} (WSL)", program, ("-d", distro), "wsl", source="WSL",
                              aliases=("wsl.exe",) if is_default else ())


def _windows_profiles(environment):
    powershells = list(_existing(_powershell_profiles(environment), environment))
    if powershells and not any(p.key == "pwsh" for p in powershells):
        for i, profile in enumerate(powershells):
            if _basename(profile.program) == "pwsh.exe":
                powershells[i] = replace(profile, key="pwsh", aliases=("pwsh.exe", "ps7", "powershell7"))
                break
    yield from powershells
    yield TerminalProfile("cmd", "Command Prompt", "cmd.exe", family="cmd", source="Windows", aliases=("cmd.exe", "commandprompt"))
    win = environment.get("WINDIR", environment.get("SYSTEMROOT", "C:\\Windows"))
    yield TerminalProfile("cmd", "Command Prompt", str(Path(win, "System32", "cmd.exe")), family="cmd",
                          source="Windows", aliases=("cmd.exe", "commandprompt"))
    for index, profile in enumerate(_git_bash(environment)):
        yield replace(profile, key="gitbash", aliases=("git_bash", "git-bash", "bash")) if index == 0 else profile
    yield from _wsl_profiles(environment)
    drive = environment.get("HOMEDRIVE", "C:")
    for key, label, path in (("msys2", "MSYS2 Bash", str(Path(drive + os.sep, "msys64", "usr", "bin", "bash.exe"))),
                              ("cygwin", "Cygwin Bash", str(Path(drive + os.sep, "cygwin64", "bin", "bash.exe")))):
        yield TerminalProfile(key, label, path, ("--login", "-i"), "bash", source="Well-known location")
    yield TerminalProfile("nushell", "Nushell", "nu.exe", source="PATH", aliases=("nu",))


def _merge(profiles):
    result = []
    for profile in profiles:
        # Explicit custom keys replace the same built-in entry.
        same_key = next((i for i, old in enumerate(result) if old.key.casefold() == profile.key.casefold()), None)
        if same_key is not None:
            old = result.pop(same_key)
            profile = replace(profile, aliases=tuple(dict.fromkeys((*profile.aliases, old.key, *old.aliases))))
        same = next((i for i, old in enumerate(result) if _identity(old) == _identity(profile)), None)
        if same is None:
            result.append(profile)
        else:
            old = result[same]
            if profile.source == "custom":
                result[same] = replace(profile, aliases=tuple(dict.fromkeys((*profile.aliases, old.key, *old.aliases))))
            else:
                result[same] = replace(old, aliases=tuple(dict.fromkeys((*old.aliases, profile.key, *profile.aliases))))
    return result


def discover_profiles(custom_profiles: list[dict] | None = None) -> list[TerminalProfile]:
    """Read available shells; only WSL enumeration runs, bounded to 1.5 seconds.

    Invalid custom entries are skipped. Use profile_from_dict before saving in a
    settings UI to report their errors, rather than silently storing invalid data.
    """
    environment = _base_environment(None)
    builtins = _windows_profiles(environment) if _WINDOWS else (
        TerminalProfile(name, name, name, family=_family(name), source="PATH")
        for name in ("bash", "zsh", "fish", "sh", "pwsh", "nu")
    )
    profiles = list(_existing(builtins, environment))
    for data in custom_profiles or ():
        try:
            profile = profile_from_dict(data, environment=environment)
            profiles.append(replace(profile, source="custom"))
        except (ValueError, OSError):
            continue
    return _merge(profiles)
