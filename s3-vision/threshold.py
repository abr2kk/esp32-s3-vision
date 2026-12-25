"""Live, non-destructive threshold tuning for the P6 image API."""
from functools import lru_cache

import numpy as np
from PySide6.QtCore import Qt, Signal, QTimer, QRect
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QDialog, QFileDialog, QMessageBox,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSlider, QSpinBox,
    QVBoxLayout, QWidget)
from native.lab_table import lab


@lru_cache(maxsize=1)
def lab_table():
    # Same generator as native/vision_stats.h. Index by the RGB565 word.
    return np.array([lab(p) for p in range(65536)], dtype=np.int8).T.copy()


def channels(image, color):
    w, h = image.width(), image.height()
    if not color and image.format() == QImage.Format_Grayscale8:
        values = np.ndarray((h, w), np.uint8, image.constBits(), strides=(image.bytesPerLine(), 1))
        return (values.copy(),)
    if color:
        rgb = image.convertToFormat(QImage.Format_RGB16, Qt.ThresholdDither)
        pixels = np.ndarray((h, w), np.uint16, rgb.constBits(), strides=(rgb.bytesPerLine(), 2))
        return tuple(table[pixels] for table in lab_table())
    rgb = image.convertToFormat(QImage.Format_RGB888)
    data = np.ndarray((h, w, 3), np.uint8, rgb.constBits(), strides=(rgb.bytesPerLine(), 3, 1))
    r, g, b = data.astype(np.uint16).transpose(2, 0, 1)
    return (((77*r + 150*g + 29*b) >> 8).astype(np.uint8),)


def binary(planes, limits, invert):
    mask = (planes[0] >= limits[0]) & (planes[0] <= limits[1])
    for j, plane in enumerate(planes[1:], 1):
        mask &= (plane >= limits[2*j]) & (plane <= limits[2*j+1])
    if invert:
        np.logical_not(mask, out=mask)
    return mask.astype(np.uint8) * 255


class Preview(QWidget):
    picked = Signal(int, int)

    def __init__(self, sample=False):
        super().__init__()
        self.image = QImage()
        self.setMinimumSize(220, 135)
        if sample:
            self.setCursor(Qt.CrossCursor)

    def area(self):
        size = self.image.size().scaled(self.size(), Qt.KeepAspectRatio)
        return QRect((self.width()-size.width())//2, (self.height()-size.height())//2,
                     size.width(), size.height())

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#090f18"))
        if self.image.isNull():
            p.setPen(QColor("#9fb2c9"))
            p.drawText(self.rect(), Qt.AlignCenter, "运行采集脚本后显示画面")
        else:
            p.drawImage(self.area(), self.image)
        p.end()

    def mousePressEvent(self, event):
        if self.image.isNull() or event.button() != Qt.LeftButton:
            return
        pos, rect = event.position().toPoint(), self.area()
        if rect.contains(pos):
            self.picked.emit((pos.x()-rect.x()) * self.image.width() // rect.width(),
                             (pos.y()-rect.y()) * self.image.height() // rect.height())


class RangeRow(QWidget):
    changed = Signal()

    def __init__(self, name, low, high, default):
        super().__init__()
        self.default = default
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel(name)
        label.setFixedWidth(83)
        layout.addWidget(label)
        self.boxes, self.sliders = [], []
        for i, caption in enumerate(("下限", "上限")):
            box, slider = QSpinBox(), QSlider(Qt.Horizontal)
            self.boxes.append(box)
            self.sliders.append(slider)
            for widget in (box, slider):
                widget.setRange(low, high)
                widget.setValue(default[i])
                widget.setAccessibleName(name + caption)
            box.setButtonSymbols(QSpinBox.NoButtons)
            box.setAlignment(Qt.AlignCenter)
            box.setFixedWidth(64)
            box.setKeyboardTracking(False)
            slider.valueChanged.connect(box.setValue)
            box.valueChanged.connect(lambda v, index=i: self.adjust(index, v))
            layout.addWidget(QLabel(caption))
            layout.addWidget(slider, 1)
            layout.addWidget(box)
            if i == 0:
                layout.addSpacing(14)

    def adjust(self, i, value):
        self.sliders[i].setValue(value)
        if self.boxes[0].value() > self.boxes[1].value():
            self.boxes[1-i].setValue(value)
        self.changed.emit()

    def set_values(self, a, b):
        self.boxes[0].setValue(a)
        self.boxes[1].setValue(b)


class ThresholdDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("阈值选择  ·  S3 Vision Studio")
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.resize(920, 650)
        self.setStyleSheet("""
            QPushButton:checked {background:#224b48;border-color:#58d3b5;color:#93f6d9}
            QSpinBox {background:#1c293b;border:1px solid #36485d;border-radius:5px;padding:5px}
            QSlider::groove:horizontal {background:#35465b;border-radius:2px;height:4px}
            QSlider::sub-page:horizontal {background:#52ceb0;border-radius:2px}
            QSlider::handle:horizontal {background:#92f2d7;width:14px;margin:-5px 0;border-radius:7px}
            QCheckBox {spacing:6px}
        """)
        self.planes = ()
        self.fmt = None
        self.color = False
        self.timer = QTimer(self, interval=33)
        self.timer.timeout.connect(self.refresh)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        header = QHBoxLayout()
        layout.addLayout(header)
        self.modes = QButtonGroup(self)
        for index, name in enumerate(("灰度", "LAB 彩色")):
            button = QPushButton(name)
            button.setCheckable(True)
            self.modes.addButton(button, index)
            header.addWidget(button)
        self.modes.button(0).setChecked(True)
        self.modes.idClicked.connect(self.mode)
        header.addStretch()
        self.source = QLabel("等待画面")
        header.addWidget(self.source)
        self.open_file = QPushButton("打开图片")
        self.open_file.clicked.connect(self.open_image)
        header.addWidget(self.open_file)
        self.freeze = QPushButton("定格画面")
        self.freeze.setCheckable(True)
        self.freeze.setEnabled(False)
        self.freeze.toggled.connect(self.pause)
        header.addWidget(self.freeze)
        grid = QGridLayout()
        layout.addLayout(grid, 1)
        self.left, self.right = Preview(True), Preview()
        self.left.picked.connect(self.pick)
        grid.addWidget(QLabel("原图   ·   点击目标取样并定格"), 0, 0)
        self.rate = QLabel("二值图   ·   白色为选中区域")
        self.rate.setObjectName("mint")
        grid.addWidget(self.rate, 0, 1)
        grid.addWidget(self.left, 1, 0)
        grid.addWidget(self.right, 1, 1)
        grid.setRowStretch(1, 1)
        for col in (0, 1):
            grid.setColumnStretch(col, 1)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.note = QLabel()
        controls.addWidget(self.note)
        controls.addStretch()
        self.invert = QCheckBox("反选")
        self.invert.toggled.connect(self.render)
        controls.addWidget(self.invert)
        reset = QPushButton("重置阈值")
        reset.clicked.connect(self.reset)
        controls.addWidget(reset)
        self.ranges = [RangeRow("灰度", 0, 255, (120, 255)),
                       RangeRow("L  亮度", 0, 100, (50, 100)),
                       RangeRow("A  绿 / 红", -128, 127, (-128, 127)),
                       RangeRow("B  蓝 / 黄", -128, 127, (-128, 127))]
        for row in self.ranges:
            layout.addWidget(row)
            row.changed.connect(self.render)
        self.code = QLineEdit()
        self.code.setReadOnly(True)
        layout.addWidget(self.code)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        self.feedback = QLabel()
        self.feedback.setObjectName("mint")
        actions.addWidget(self.feedback)
        actions.addStretch()
        for i, title in enumerate(("复制阈值", "复制 find_blobs", "复制 binary")):
            button = QPushButton(title)
            if i == 2:
                button.setObjectName("run")
            button.clicked.connect(lambda checked=False, which=i: self.copy(which))
            actions.addWidget(button)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.mode(0)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def pause(self, frozen):
        self.freeze.setText("恢复实时" if frozen else "定格画面")
        if not frozen:
            if self.fmt == "FILE" and self.parent().monitor.raw.isNull():
                self.planes = ()
                self.fmt = None
                self.source.setText("等待画面")
                self.freeze.setEnabled(False)
                self.rate.setText("二值图   ·   白色为选中区域")
                for pane in (self.left, self.right):
                    pane.image = QImage()
                    pane.update()
                self.modes.button(1).setEnabled(True)
                self.convert()
            self.refresh()

    def open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "打开原图", "", "图片 (*.png *.jpg *.jpeg *.bmp *.pgm *.ppm)")
        if path:
            image = QImage(path)
            if image.isNull():
                QMessageBox.warning(self, "无法打开图片", "请选择可读取的图像文件。")
                return
            self.freeze.setChecked(True)
            self.display(image, "FILE")

    def refresh(self):
        monitor = self.parent().monitor
        if self.freeze.isChecked() or monitor.raw.isNull():
            return
        if self.left.image.cacheKey() == monitor.raw.cacheKey() and self.fmt == monitor.fmt:
            return
        self.display(monitor.raw, monitor.fmt)

    def display(self, image, fmt):
        self.left.image = QImage(image)
        self.left.update()
        self.fmt = fmt
        self.freeze.setEnabled(True)
        gray = self.fmt == "G" or self.left.image.format() == QImage.Format_Grayscale8
        self.modes.button(1).setEnabled(not gray)
        name = {"J": "JPEG", "G": "GRAY", "R": "RGB565", "FILE": "本地图片"}[self.fmt]
        self.source.setText(f"{self.left.image.width()} × {self.left.image.height()}   {name}")
        if gray and self.color:
            self.mode(0)
        else:
            self.convert()

    def mode(self, index):
        self.color = bool(index)
        self.modes.button(index).setChecked(True)
        for i, row in enumerate(self.ranges):
            row.setVisible((i > 0) == self.color)
        self.convert()

    def convert(self):
        if not self.left.image.isNull():
            self.planes = channels(self.left.image, self.color)
        target = "RGB565" if self.color else "GRAYSCALE"
        if self.fmt == "FILE":
            hint = f"本地试调，建议用 {target} 原图复核"
        elif self.fmt == "J":
            hint = f"JPEG 仅供估算，建议用 {target} 原图复核"
        elif self.fmt == "R" and not self.color:
            hint = "灰度模式需先调用 img.to_grayscale()"
        else:
            hint = f"适用 {target} 图像，包含上下限"
        self.note.setText(hint)
        self.render()

    def active(self):
        return self.ranges[1:] if self.color else self.ranges[:1]

    def reset(self):
        for row in self.active():
            row.set_values(*row.default)
        self.invert.setChecked(False)
        self.render()

    def pick(self, x, y):
        self.freeze.setChecked(True)
        radii = (10, 15, 15) if self.color else (20,)
        for row, plane, radius in zip(self.active(), self.planes, radii):
            value = int(plane[y, x])
            row.set_values(value-radius, value+radius)
        self.feedback.setText("取样  " + " / ".join(str(int(p[y, x])) for p in self.planes))

    def render(self):
        limits = tuple(box.value() for row in self.active() for box in row.boxes)
        inv = self.invert.isChecked()
        args = f"[{limits}]" + (", invert=True" if inv else "")
        self.snippets = (str(limits), f"blobs = img.find_blobs({args})", f"img.binary({args})")
        if self.code.text() != self.snippets[2]:
            self.feedback.clear()
            self.code.setText(self.snippets[2])
        if not self.planes:
            return
        mask = binary(self.planes, limits, inv)
        h, w = mask.shape
        self.right.image = QImage(mask.data, w, h, w, QImage.Format_Grayscale8).copy()
        self.right.update()
        self.rate.setText(f"二值图   ·   白色占比  {np.count_nonzero(mask)/mask.size:.1%}")

    def copy(self, index):
        QApplication.clipboard().setText(self.snippets[index])
        self.feedback.setText(("已复制阈值元组", "已复制色块检测代码", "已复制二值化代码")[index])
