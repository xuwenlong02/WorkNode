"""Pairing inputs and QR presentation; device I/O stays in the connection dialog."""
from io import BytesIO

from PyQt6.QtCore import Qt, QRegularExpression, QSignalBlocker
from PyQt6.QtGui import QImage, QPixmap, QRegularExpressionValidator
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QLabel, QLineEdit, QTabWidget

from core.devices.pairing import QrCredentials


class DevicePairingWidget(QTabWidget):
    def __init__(self, address, parent=None):
        super().__init__(parent)
        self.setAccessibleName('设备连接方式')
        direct = QWidget()
        form = QFormLayout(direct)
        form.addRow('连接地址', address)
        self.addTab(direct, '地址连接')

        qr_page = QWidget()
        qr_layout = QVBoxLayout(qr_page)
        self.qr_image = QLabel('点击“生成二维码”，然后使用手机无线调试中的扫码功能')
        self.qr_image.setWordWrap(True)
        self.qr_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_image.setMinimumHeight(210)
        self.qr_image.setAccessibleName('无线调试配对二维码')
        qr_layout.addWidget(self.qr_image)
        note = QLabel('手机与电脑需处于同一局域网。\n手机：开发者选项 → 无线调试 → 使用二维码配对设备。\n二维码仅本次有效；扫码后自动配对并连接。')
        note.setWordWrap(True)
        qr_layout.addWidget(note)
        self.addTab(qr_page, '扫码配对')

        code_page = QWidget()
        code_layout = QVBoxLayout(code_page)
        note = QLabel('在手机“无线调试”中选择“使用配对码配对设备”，填写弹窗中的地址与 6 位验证码。')
        note.setWordWrap(True)
        code_layout.addWidget(note)
        form = QFormLayout()
        self.pair_address = QLineEdit()
        self.pair_address.setPlaceholderText('配对弹窗中的 IP:端口')
        self.pair_address.setAccessibleName('配对地址')
        self.code = QLineEdit()
        self.code.setPlaceholderText('6 位数字验证码')
        self.code.setMaxLength(6)
        self.code.setValidator(QRegularExpressionValidator(QRegularExpression('[0-9]{0,6}'), self.code))
        self.code.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.code.setAccessibleName('配对验证码')
        form.addRow('配对地址', self.pair_address)
        form.addRow('验证码', self.code)
        code_layout.addLayout(form)
        code_layout.addStretch()
        self.addTab(code_page, '验证码配对')

    def set_platform(self, platform):
        android = platform == 'android'
        for index in (1, 2):
            self.setTabEnabled(index, android)
            self.setTabToolTip(index, 'Android 11 及以上无线调试' if android else '当前 HDC 使用地址连接和设备端授权')
        if not android:
            self.setCurrentIndex(0)

    def show_qr(self):
        # BSD-3-Clause library; no external QR service or image upload.
        import qrcode
        credentials = QrCredentials()
        image = qrcode.make(credentials.payload, box_size=5, border=4)
        data = BytesIO()
        image.save(data, format='PNG')
        self.qr_image.setPixmap(QPixmap.fromImage(QImage.fromData(data.getvalue())))
        return credentials

    def fit_current(self):
        # QTabWidget otherwise reserves the QR page's height for every method.
        page = self.currentWidget()
        height = page.layout().totalHeightForWidth(max(280, self.width() - 4))
        height = max(height, page.minimumSizeHint().height(), page.sizeHint().height())
        self.setFixedHeight(height + self.tabBar().sizeHint().height() + 4)

    def clear_credentials(self):
        with QSignalBlocker(self.code):
            self.code.clear()
        self.qr_image.clear()
        self.qr_image.setText('点击“生成二维码”，然后使用手机无线调试中的扫码功能')
