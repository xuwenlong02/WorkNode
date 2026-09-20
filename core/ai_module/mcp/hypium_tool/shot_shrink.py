"""截图落盘后压缩（shot shrink）：把设备原图压小再交给模型 Read。

动机：模型会把 ``.worknode/hypium_shots/`` 下的截图用 Read 读进会话，设备原图
（1260×2720，170~360KB）进会话后体积巨大，长测试会话（多张截图 + resume 历史）
会触发网关 ``400 Prompt exceeds max length``。落盘后立即就地把长边压到
``SHOT_MAX_EDGE``、重编码 q``SHOT_JPEG_QUALITY``（约 3.4× 缩减），取证语义不变。

纯 best-effort：无 Pillow / 坏图 / 写回失败一律保留原文件，绝不影响截图取证本身。
"""

from __future__ import annotations

import os

from .config import SHOT_JPEG_QUALITY, SHOT_MAX_EDGE

try:
    from PIL import Image  # type: ignore

    _PIL_OK = True
except Exception:  # noqa: BLE001 - chromadb/sentence_transformers 均带 Pillow，但仍兜底
    _PIL_OK = False


def shrink_screenshot(path: str, max_edge: int = SHOT_MAX_EDGE,
                      quality: int = SHOT_JPEG_QUALITY) -> str:
    """就地把截图压到长边 ≤ max_edge（LANCZOS + JPEG 重编码），返回路径。

    只有重编码确实更小时才替换原文件（个别小图重编码可能变大，保留原图）。
    """
    if not _PIL_OK or not path or not os.path.isfile(path):
        return path
    tmp = path + ".wbshrink.jpg"
    try:
        with Image.open(path) as im:
            im.thumbnail((max_edge, max_edge), Image.LANCZOS)
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            im.save(tmp, "JPEG", quality=quality, optimize=True)
        if os.path.getsize(tmp) < os.path.getsize(path):
            os.replace(tmp, path)
        else:
            os.remove(tmp)
    except Exception:  # noqa: BLE001 - 压缩失败保留原图
        try:
            os.remove(tmp)
        except OSError:
            pass
    return path
