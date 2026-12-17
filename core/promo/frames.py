"""Paint the film on offscreen images. No widgets or external browser in the render worker."""
from math import cos, sin, pi
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QColor, QFont, QFontMetricsF, QImage, QLinearGradient,
                         QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient)

CENTER = Qt.AlignmentFlag.AlignCenter
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
INK = '#101c3b'
ACCENT = '#72f4dc'
WHITE = '#f6f8ff'


def _ease(t):
    return 1 - (1 - min(1, max(0, t))) ** 3


def _box(p, x, y, w, h, radius, fill, edge=None):
    p.setPen(QPen(QColor(edge), 1.4) if edge else Qt.PenStyle.NoPen)
    p.setBrush(QColor(fill))
    p.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


def _label(p, rect, value, size, color=WHITE, *, bold=False, center=False):
    if not value:
        return
    font = QFont('Microsoft YaHei UI')
    font.setBold(bold)
    flags = (CENTER if center else LEFT) | Qt.TextFlag.TextWrapAnywhere
    area = QRectF(*rect)
    for pixels in range(size, 7, -2):
        font.setPixelSize(pixels)
        bounds = QFontMetricsF(font).boundingRect(area, int(flags), value)
        if bounds.height() <= area.height() and bounds.width() <= area.width() + 1:
            break
    p.setFont(font)
    p.setPen(QColor(color))
    p.drawText(area, int(flags), value)


def _background(width, height, alternate):
    image = QImage(width, height, QImage.Format.Format_RGBA8888)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    base = QLinearGradient(0, 0, width, height)
    base.setColorAt(0, QColor('#10183b'))
    base.setColorAt(1, QColor('#050b20'))
    p.fillRect(image.rect(), base)
    for x, y, color in [(.78, .46, '#344ec6' if not alternate else '#086776'), (.16, .95, '#192969')]:
        light = QRadialGradient(width*x, height*y, 580)
        light.setColorAt(0, QColor(color))
        light.setColorAt(1, QColor('#00121840'))
        p.fillRect(image.rect(), light)
    p.setPen(QPen(QColor('#204fa3ec'), 2))
    for x in range(14, width, 32):
        for y in range(14, height, 32):
            p.drawPoint(x, y)
    p.end()
    return image


def _orbit(p, t):
    p.save()
    p.rotate(-25 + t * 12)
    for n in range(4):
        r = 245 + n * 38
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor('#315579de'), 1.5))
        p.drawEllipse(QPointF(0, 0), r, r * .63)
        angle = (t * .60 + n * .52) * pi
        _box(p, cos(angle)*r - 4, sin(angle)*r*.63 - 4, 8, 8, 4, ACCENT if n % 2 else '#7d95ff')
    p.restore()


def _tick(p, x, y, size, progress, color=WHITE):
    stroke = QPainterPath(QPointF(x-size*.45, y))
    stroke.lineTo(x-size*.12, y+size*.31)
    stroke.lineTo(x+size*.48, y-size*.32)
    p.setPen(QPen(QColor(color), size*.145, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                  Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(stroke.trimmed(0, progress) if hasattr(stroke, 'trimmed') else stroke)


def _panel(p, scene, brand, t):
    items = scene['items'] or [scene['title']]
    success = scene['visual'] == 'result'
    _box(p, -266, -164, 542, 360, 30, '#42060c25')
    _box(p, -276, -180, 552, 360, 26, '#f7faff', '#c5d9ff')
    for i, c in enumerate(('#4664ec', '#92a5f6', '#ced9fb')):
        _box(p, -245+i*17, -150, 10, 10, 5, c)
    _label(p, (-176, -166, 382, 42), scene['panel'] or brand, 22, INK, bold=True)
    _box(p, -246, -110, 492, 2, 1, '#dce4f7')
    for i, item in enumerate(items):
        y = -68 + (3-len(items))*37 + i*76
        phase = _ease((t-.16-i*.13)*5)
        p.save()
        p.translate(32*(1-phase), y)
        p.setOpacity(phase)
        done = success or t > .60 + .055*i
        _box(p, -248, -30, 496, 62, 14, '#d7f7ef' if done else '#e7edff')
        _box(p, -231, -17, 34, 34, 17, '#008d7a' if done else '#465cea')
        if done:
            _tick(p, -214, 0, 20, phase)
        else:
            _label(p, (-231, -17, 34, 34), str(i+1), 17, center=True, bold=True)
        _label(p, (-176, -25, 397, 51), item, 24, INK, bold=True)
        p.restore()
    if not success:
        p.save()
        p.translate(246-88*_ease((t-.23)*3), 174-96*_ease((t-.23)*3))
        if .53 < t < .76:
            rad = (t-.53)*216
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor('#915375ff'), 3))
            p.drawEllipse(QPointF(), rad, rad)
        p.setPen(QPen(QColor(WHITE), 3))
        p.setBrush(QColor(INK))
        p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(9, 43), QPointF(20, 26), QPointF(40, 21)]))
        p.restore()


def _stack(p, scene, brand, t):
    rows = scene['items'] or [scene['title']]
    for i, row in enumerate(rows):
        pos = i - (len(rows)-1)/2
        phase = _ease((t-.065*i)*3.5)
        p.save()
        p.translate(pos*(92-58*phase), pos*(156-47*phase) + 12*sin(t*4+i))
        p.rotate(pos*(14-10*phase))
        p.setOpacity(phase)
        _box(p, -215, -39, 446, 98, 22, '#42050925')
        _box(p, -223, -49, 446, 98, 22, WHITE if i%2 == 0 else '#c1f9ee')
        _box(p, -198, -26, 52, 52, 16, '#5062e9' if i%2 == 0 else '#007e72')
        for j, w in enumerate((24, 18, 10)):
            _box(p, -184, -10+j*9, w, 3, 1, WHITE)
        _label(p, (-122, -38, 320, 76), row, 26, INK, bold=True)
        p.restore()


def _hero(p, brand, t, logo):
    p.save()
    p.rotate(-9 + t*12)
    for layer in range(3):
        y = 43 - layer*38 + 18*(layer-1)*sin(t*pi)
        _box(p, -115, y-105, 230, 206, 56, ['#134bb9', '#7566fa', ACCENT][layer], '#96eeef')
    if logo.isNull():
        _tick(p, 0, -30, 115, _ease((t-.15)*3), INK)
    else:
        p.drawImage(QRectF(-75, -107, 150, 150), logo)
    p.restore()
    if brand:
        _box(p, -208, 109, 416, 80, 40, '#ee111b43', '#4a89b6')
        _label(p, (-184, 115, 368, 65), brand, 34, bold=True, center=True)


def _picture(p, image, t):
    size = image.size().scaled(570, 448, Qt.AspectRatioMode.KeepAspectRatio)
    w, h = size.width(), size.height()
    p.scale(.94+.06*_ease(t), .94+.06*_ease(t))
    _box(p, -w/2-9, -h/2+7, w+26, h+26, 20, '#50040820')
    _box(p, -w/2-9, -h/2-9, w+18, h+18, 15, WHITE)
    p.drawImage(QRectF(-w/2, -h/2, w, h), image)


class Shot:
    def __init__(self, directory: Path, plan, index, landscape):
        self.plan, self.index, self.landscape = plan, index, landscape
        self.scene = plan['scenes'][index]
        self.size = (1280, 720) if landscape else (720, 1280)
        self.bg = _background(*self.size, index % 2)
        self.logo = (QImage(str(Path(__file__).resolve().parents[2] / 'assets' / 'logo.png'))
                     if plan['brand'].casefold() == 'worknode' else QImage())
        self.picture = None
        if 'image' in self.scene:
            self.picture = QImage(str(directory / f"image-{self.scene['image']}.png"))
            if self.picture.isNull():
                raise ValueError('无法读取镜头图片')

    def frame(self, t):
        w, h = self.size
        scene, brand = self.scene, self.plan['brand']
        i, count = self.index, len(self.plan['scenes'])
        image = self.bg.copy()
        p = QPainter(image)
        try:
            p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
            if self.logo.isNull():
                for j in range(3):
                    _box(p, 52+j*10, 48-j*4, 6, 18+j*4, 3, ACCENT)
            else:
                p.drawImage(QRectF(48, 35, 38, 38), self.logo)
            _label(p, (98, 30, w-290, 48), brand, 25, bold=True)
            _label(p, (w-170, 30, 120, 48), f'{i+1:02}   /   {count:02}', 20, '#b2c2f4', center=True)
            p.save()
            x, y = (930, 349) if self.landscape else (360, 710)
            p.translate(x, y + 8*sin(t*4))
            _orbit(p, t)
            enter = _ease(t*5)
            p.scale(.81+.19*enter, .81+.19*enter)
            p.rotate((1-enter)*6)
            p.setOpacity(enter)
            if self.picture is not None:
                _picture(p, self.picture, t)
            elif scene['visual'] == 'stack':
                _stack(p, scene, brand, t)
            elif scene['visual'] == 'hero':
                _hero(p, brand, t, self.logo)
            else:
                _panel(p, scene, brand, t)
            p.restore()
            p.save()
            rise = _ease(t*6)
            p.translate(0, (1-rise)*40)
            p.setOpacity(rise)
            x, y, width, height = (62, 182, 525, 300) if self.landscape else (50, 128, 620, 275)
            _box(p, x, y + (65 if len(scene['title']) <= 7 else 25), 68+38*rise, 7, 3, ACCENT)
            _label(p, (x, y+25, width, height), scene['title'], 74, bold=True)
            p.restore()
            _label(p, (52, h-154 if self.landscape else h-240, w-104, 101 if self.landscape else 175),
                   scene['line'], 29 if self.landscape else 33, '#e6edff', center=True)
            _box(p, 52, h-36, w-104, 4, 2, '#344273')
            _box(p, 52, h-36, (w-104)*(i+t)/count, 4, 2, ACCENT)
            if t > .93 and i < count-1:
                p.fillRect(QRectF(0, 0, w, h), QColor(10, 16, 43, min(255, int(255*(t-.93)/.07))))
        finally:
            p.end()
        return image
