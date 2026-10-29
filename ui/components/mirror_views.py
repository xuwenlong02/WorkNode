"""Pair live video with a wider virtual control screen."""
from PyQt6.QtCore import QSize
from PyQt6.QtWidgets import QWidget, QSizePolicy


class MirrorViews(QWidget):
    gap = 16

    def __init__(self, canvas, phone, parent=None):
        super().__init__(parent)
        self.canvas, self.phone = canvas, phone
        self.paired = False
        for view in (canvas, phone):
            view.setMinimumWidth(180)
            view.setParent(self)
        self.set_phone_visible(False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def minimumSizeHint(self):
        if not self.paired:
            return self.canvas.minimumSize()
        inset = 2*self.phone.viewport_insets[0]
        content = max(self.canvas.minimumWidth()-inset,(self.phone.minimumWidth()-inset)/self.phone.width_factor)
        return QSize(round(content*(1+self.phone.width_factor)+2*inset+self.gap),
                     max(self.canvas.minimumHeight(), self.phone.minimumHeight()))

    def sizeHint(self):
        if not self.paired:
            return self.canvas.sizeHint().expandedTo(self.minimumSizeHint())
        inset = 2*self.phone.viewport_insets[0]
        content = max(self.canvas.sizeHint().width()-inset,(self.phone.sizeHint().width()-inset)/self.phone.width_factor)
        return QSize(round(content*(1+self.phone.width_factor)+2*inset+self.gap),
                     max(self.canvas.sizeHint().height(), self.phone.sizeHint().height()))

    def set_phone_visible(self, visible):
        self.paired = visible
        self.phone.setVisible(visible)
        self.canvas.set_viewport_insets(self.phone.viewport_insets if visible else (0,0))
        self.setMinimumSize(self.minimumSizeHint())
        self.updateGeometry()
        self._arrange()

    def _arrange(self):
        if not self.paired:
            self.canvas.setGeometry(self.rect())
            return
        inset = 2*self.phone.viewport_insets[0]
        content = max(1, int((self.width()-self.gap-2*inset)/(1+self.phone.width_factor)))
        live_width = content+inset
        phone_width = round(content*self.phone.width_factor)+inset
        self.canvas.setGeometry(0, 0, live_width, self.height())
        self.phone.setGeometry(self.width()-phone_width, 0, phone_width, self.height())

    def resizeEvent(self, event):
        self._arrange()
        super().resizeEvent(event)
