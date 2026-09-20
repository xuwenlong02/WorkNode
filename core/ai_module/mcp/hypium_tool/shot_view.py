"""受控看图（shot view）：按路径把图片裁剪/降采样成小图字节，供 MCP 回传。

「图片不进上下文」的另一半：Read 被权限层 deny 规则拒绝后，``hypium_view_shot``
是看图唯一入口——任何本地图片都先经这里压到 max_edge 内再进会话（几十 KB 级），
支持 region 像素级裁剪（小字区域可放大细看）。纯逻辑，零 Qt / hypium 依赖。
"""

from __future__ import annotations

import os
from io import BytesIO
from typing import Optional, Tuple

from ...image_read_guard import IMAGE_EXTS, is_image_path

try:
    from PIL import Image  # type: ignore

    _PIL_OK = True
except Exception:  # noqa: BLE001 - chromadb/sentence_transformers 均带 Pillow，但仍兜底
    _PIL_OK = False

# 看图长边上限（px）：再大就失去「受控」意义；模型可传更小的 max_edge
DEFAULT_VIEW_MAX_EDGE = 768
# 上限硬顶：模型请求更大的 max_edge 时夹到这里
VIEW_MAX_EDGE_LIMIT = 1024
# 下限：再小基本看不清字
VIEW_MIN_EDGE = 256
VIEW_JPEG_QUALITY = 75
# 单张回传图的字节硬顶：编码后超过就降 max_edge/quality 重编，直到达标或到下限。
# 实测 UI 截图 768 长边 q75 ≈ 35~70KB；噪声大的图到不了 200KB，预算兜底的是
# 「同一条消息聚合多次看图结果」不顶到传输缓冲/上下文（base64 再 ×4/3）。
VIEW_MAX_JPEG_BYTES = 200 * 1024
# 单文件上限：防误传巨型图拖垮 worker 线程
MAX_VIEW_FILE_BYTES = 20 * 1024 * 1024


def clamp_view_edge(max_edge) -> int:
    """把模型请求的 max_edge 夹到合法区间（非法输入回默认值）。"""
    try:
        v = int(max_edge)
    except (TypeError, ValueError):
        return DEFAULT_VIEW_MAX_EDGE
    return max(VIEW_MIN_EDGE, min(v, VIEW_MAX_EDGE_LIMIT))


def parse_region(spec: str) -> Tuple[int, int, int, int]:
    """解析 ``"x,y,w,h"``（像素，允许空白）；非法抛 ValueError。"""
    parts = [p.strip() for p in str(spec).split(",")]
    if len(parts) != 4:
        raise ValueError(f'region 格式应为 "x,y,w,h"（像素），收到: {spec!r}')
    try:
        x, y, w, h = (int(p) for p in parts)
    except ValueError:
        raise ValueError(f"region 四个数必须是整数，收到: {spec!r}") from None
    if w <= 0 or h <= 0:
        raise ValueError(f"region 宽高必须为正，收到: {spec!r}")
    return x, y, w, h


def render_view(path: str, region: Optional[Tuple[int, int, int, int]] = None,
                max_edge: int = DEFAULT_VIEW_MAX_EDGE) -> Tuple[bytes, list]:
    """读图 →（可选裁剪，越界自动夹取）→ 降采样 → JPEG 字节。

    返回 ``(jpeg_bytes, [w, h])``；文件不存在 / 非图片 / 坏图 / 无 Pillow
    抛 ValueError（由 server 层转成错误文本回传模型）。
    """
    if not _PIL_OK:
        raise ValueError("宿主未安装 Pillow，无法受控看图")
    if not path or not os.path.isfile(str(path)):
        raise ValueError(f"图片不存在: {path}")
    if not is_image_path(path):
        raise ValueError("只支持图片文件（" + "/".join(IMAGE_EXTS) + "）")
    if os.path.getsize(path) > MAX_VIEW_FILE_BYTES:
        raise ValueError(f"图片过大（>{MAX_VIEW_FILE_BYTES // 1024 // 1024}MB）: {path}")
    try:
        with Image.open(path) as im:
            im.load()
            if region is not None:
                x, y, w, h = region
                x = min(max(0, int(x)), max(0, im.width - 1))
                y = min(max(0, int(y)), max(0, im.height - 1))
                w = min(int(w), im.width - x)
                h = min(int(h), im.height - y)
                if w <= 0 or h <= 0:
                    raise ValueError(f"region 越界（图片 {im.width}x{im.height}）: {region}")
                im = im.crop((x, y, x + w, y + h))
            if im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            # 降采样 + 编码，超字节预算就再缩（max_edge ×0.8 / quality −10，封顶
            # VIEW_MIN_EDGE/40），保证单张回传图有硬顶——多次看图聚合进同一条
            # 消息也不会顶到传输缓冲。
            edge, quality = int(max_edge), VIEW_JPEG_QUALITY
            while True:
                im.thumbnail((edge, edge), Image.LANCZOS)
                buf = BytesIO()
                im.save(buf, "JPEG", quality=quality, optimize=True)
                data = buf.getvalue()
                if (len(data) <= VIEW_MAX_JPEG_BYTES
                        or (edge <= VIEW_MIN_EDGE and quality <= 40)):
                    return data, [im.width, im.height]
                edge = max(VIEW_MIN_EDGE, int(edge * 0.8))
                quality = max(40, quality - 10)
    except ValueError:
        raise
    except Exception as e:  # noqa: BLE001 - 坏图/解码失败统一转 ValueError
        raise ValueError(f"图片读取失败（{type(e).__name__}: {e}）: {path}") from None
