"""Native plots of actual sampled points and bounded trace intervals."""
import math

from PyQt6.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget, QToolTip


class ProfilerTimeline(QWidget):
    event_selected = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(240)
        self.setMouseTracking(True)
        self.points, self.events, self.unit = [], [], ''
        self._hits = []
        self.start, self.end = 0, 1
        self.window = None

    def set_data(self, *, points=(), unit='', events=()):
        self.points = [p for p in points if len(p) == 2 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in p)]
        self.events = [e for e in events if isinstance(e.get('start_ns'), (int, float)) and e.get('duration_ns', 0) > 0]
        self.unit = unit
        starts = [p[0] for p in self.points] + [e['start_ns'] for e in self.events]
        ends = [p[0] for p in self.points] + [e['start_ns'] + e['duration_ns'] for e in self.events]
        self.start, self.end = (min(starts), max(ends)) if starts else (0, 1)
        self.window = None
        tracks = {str(e.get('track', 'events')) for e in self.events}
        self.setMinimumHeight(max(240, len(tracks) * 23 + 75) if self.events else 240)
        self.update()

    def reset_view(self):
        self.window = None
        self.update()

    def _range(self):
        start, end = self.window or (self.start, self.end)
        return start, max(start + 1, end)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), self.palette().base())
        text = self.palette().text().color()
        p.setPen(text)
        self._hits = []
        if not self.points and not self.events:
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, '记录中没有此类数据')
            return
        left, top, width, height = 125, 28, max(1, self.width() - 175), max(60, self.height() - 65)
        start, end = self._range()
        x = lambda timestamp: left + (timestamp - start) * width / (end - start)
        for tick in range(6):
            xpos = left + width * tick / 5
            p.setPen(self.palette().mid().color())
            p.drawLine(QPointF(xpos, top), QPointF(xpos, top + height))
            p.setPen(text)
            seconds = (start + (end - start) * tick / 5 - self.start) / 1e9
            p.drawText(QRectF(xpos - 35, top + height + 5, 70, 20), Qt.AlignmentFlag.AlignCenter, f'{seconds:.3f}s')
        if self.points:
            visible = [point for point in self.points if start <= point[0] <= end]
            low = min((point[1] for point in visible), default=0)
            high = max((point[1] for point in visible), default=1)
            span = high - low or max(abs(high), 1)
            p.drawText(5, 18, f'{high:.4g} {self.unit}')
            p.drawText(5, top + height, f'{low:.4g}')
            path = QPainterPath()
            for index, point in enumerate(visible):
                pos = QPointF(x(point[0]), top + height - (point[1] - low) / span * height)
                if index:
                    path.lineTo(pos)
                else:
                    path.moveTo(pos)
                self._hits.append((QRectF(pos.x() - 5, pos.y() - 5, 10, 10), point))
            p.setPen(QPen(QColor('#5783df'), 2))
            p.drawPath(path)
            for rect, _ in self._hits:
                p.drawEllipse(rect.center(), 2.5, 2.5)
        else:
            tracks = list(dict.fromkeys(str(e.get('track', 'events')) for e in self.events))
            row_height = max(18, height / max(1, len(tracks)))
            for index, track in enumerate(tracks):
                ypos = top + index * row_height
                p.setPen(text)
                p.drawText(QRectF(3, ypos, left - 7, row_height), Qt.AlignmentFlag.AlignVCenter,
                           p.fontMetrics().elidedText(track, Qt.TextElideMode.ElideRight, left - 7))
                for e in self.events:
                    if str(e.get('track', 'events')) != track or e['start_ns'] > end or e['start_ns'] + e['duration_ns'] < start:
                        continue
                    begin, finish = max(left, x(e['start_ns'])), min(left + width, x(e['start_ns'] + e['duration_ns']))
                    rect = QRectF(begin, ypos + 3, max(2, finish - begin), max(8, row_height - 6))
                    p.fillRect(rect, QColor.fromHsv(index * 43 % 360, 120, 210))
                    self._hits.append((rect, e))

    def mouseMoveEvent(self, event):
        for rect, data in reversed(self._hits):
            if rect.adjusted(-3, -3, 3, 3).contains(event.position()):
                text = (f"{data.get('name')}\n{data.get('track')}\nstart={data['start_ns']} ns\nduration={data['duration_ns']} ns"
                        if isinstance(data, dict) else f't={data[0]} ns\n{data[1]:.6g} {self.unit}')
                QToolTip.showText(event.globalPosition().toPoint(), text, self)
                return
        QToolTip.hideText()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            for rect, data in reversed(self._hits):
                if rect.contains(event.position()) and isinstance(data, dict):
                    self.event_selected.emit(data)
                    return
        super().mousePressEvent(event)

    def wheelEvent(self, event):
        if not (self.points or self.events):
            return
        start, end = self._range()
        position = max(0, min(1, (event.position().x() - 125) / max(1, self.width() - 175)))
        factor = .7 if event.angleDelta().y() > 0 else 1 / .7
        span = max(1, min(max(1, self.end - self.start), (end - start) * factor))
        center = start + position * (end - start)
        begin = max(self.start, min(self.end - span, center - position * span))
        self.window = (begin, begin + span)
        self.update()
        event.accept()
