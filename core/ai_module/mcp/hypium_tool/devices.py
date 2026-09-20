"""Read connected HDC targets without connecting to or operating a device."""
import os
import subprocess


def list_devices() -> dict:
    try:
        result = subprocess.run(
            ["hdc", "list", "targets"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 hdc，请检查 HarmonyOS SDK 的 hdc 是否在 PATH 中") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("获取设备列表超时，请检查 hdc 和设备连接") from exc
    if result.returncode:
        raise RuntimeError(f"获取设备列表失败：{(result.stderr or result.stdout).strip()}")
    devices = []
    for line in result.stdout.splitlines():
        sn = line.strip()
        if not sn or sn == "[Empty]":
            continue
        # HDC's ordinary target list contains one serial/address per line.
        # Diagnostic output must never be passed to a device operation as an SN.
        if any(c.isspace() for c in sn) or sn.startswith("["):
            raise RuntimeError(f"无法识别 hdc 设备列表：{sn}")
        if sn not in devices:
            devices.append(sn)
    return {"devices": devices}
