"""生成 WorkNode 桌面与 Android 应用图标，共用同一张 logo。

纯 Pillow、零 Qt，可重复运行。设计：圆角方块 + 靛蓝→紫罗兰对角渐变底，
白色「节点连线」路径（呼应 WorkNode 的节点/流水线隐喻），终点节点琥珀色点睛。

用法：
    .venv/Scripts/python.exe scripts/make_logo.py
"""

import os

from PIL import Image, ImageDraw

# 渲染倍率：先在大画布上画（超采样），再缩到目标尺寸得到抗锯齿边缘
S = 1024

BG_TOP = (67, 56, 202)      # 靛蓝 indigo-700
BG_BOTTOM = (139, 92, 246)  # 紫罗兰 violet-500
NODE_WHITE = (255, 255, 255, 255)
NODE_ACCENT = (251, 191, 36, 255)  # 琥珀 amber-400
EDGE_ALPHA = 235

# 节点路径：左下 → 中 → 右上（比例坐标），终点用强调色
NODES = [
    ((0.30, 0.72), 0.105, NODE_WHITE),
    ((0.50, 0.50), 0.082, NODE_WHITE),
    ((0.70, 0.28), 0.105, NODE_ACCENT),
]
CORNER_RADIUS = 0.22  # 相对边长的圆角半径


def _gradient_bg() -> Image.Image:
    """对角渐变底色（linear_gradient 旋转 45° 后中心裁方）"""
    g = Image.linear_gradient("L")  # 256x256，上黑下白
    g = g.rotate(45, expand=True, resample=Image.BICUBIC)
    off = (g.width - 256) // 2
    g = g.crop((off, off, off + 256, off + 256)).resize((S, S), Image.BICUBIC)
    c_top = Image.new("RGB", (S, S), BG_BOTTOM)
    c_bot = Image.new("RGB", (S, S), BG_TOP)
    return Image.composite(c_top, c_bot, g)


def _rounded_mask() -> Image.Image:
    """圆角方形 alpha 蒙版"""
    m = Image.new("L", (S, S), 0)
    r = int(S * CORNER_RADIUS)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, S - 1, S - 1), radius=r, fill=255)
    return m


def _draw_motif() -> Image.Image:
    """节点连线图案（RGBA overlay，与底色合成）"""
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pts = [(int(x * S), int(y * S)) for (x, y), _, _ in NODES]

    # 连线（joint="curve" 让拐点圆滑；端点被节点圆盖住，无需圆帽）
    d.line(pts, fill=(255, 255, 255, EDGE_ALPHA), width=int(S * 0.042), joint="curve")

    # 节点圆
    for (fx, fy), fr, color in NODES:
        r = fr * S
        cx, cy = fx * S, fy * S
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    return ov


def make_icon(size: int) -> Image.Image:
    """渲染一枚 size×size 图标（RGBA，圆角外透明）"""
    bg = _gradient_bg().convert("RGBA")
    bg.alpha_composite(_draw_motif())
    bg.putalpha(_rounded_mask())
    return bg.resize((size, size), Image.LANCZOS)


def write_android_icons(logo: Image.Image) -> None:
    """从桌面 logo 生成 Android 各密度的启动图标，保留透明圆角。"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    resources = os.path.join(root, 'mobile', 'android', 'app', 'src', 'main', 'res')
    for density, size in (('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)):
        directory = os.path.join(resources, 'mipmap-' + density)
        os.makedirs(directory, exist_ok=True)
        logo.resize((size, size), Image.Resampling.LANCZOS).save(os.path.join(directory, 'ic_launcher.png'))


def main() -> None:
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
    os.makedirs(out_dir, exist_ok=True)

    logo = make_icon(512)
    logo_path = os.path.join(out_dir, "logo.png")
    logo.save(logo_path)

    ico_path = os.path.join(out_dir, "icon.ico")
    make_icon(256).save(
        ico_path,
        sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    write_android_icons(logo)

    print("written:", os.path.relpath(logo_path, ".."), "+", os.path.relpath(ico_path, ".."), "+ Android launcher icons")


if __name__ == "__main__":
    main()
