"""Offline slider, image format, live update and clipboard snippet regressions."""
import os
import sys
import tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from unittest.mock import patch
import numpy as np
from PySide6.QtGui import QFont, QImage
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from studio import Studio, STYLE, QApplication
from threshold import lab_table, channels


def check():
    app = QApplication.instance() or QApplication([])
    app.setFont(QFont('Microsoft YaHei UI', 10))
    app.setStyleSheet(STYLE)
    studio = Studio(False)
    try:
        studio.show()
        studio.threshold_btn.click()
        d = studio.threshold_dialog
        app.processEvents()
        assert d.left.image.isNull() and not d.freeze.isEnabled()
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "test.png")
            image = QImage(17, 11, QImage.Format_RGB32)
            image.fill(Qt.red)
            assert image.save(path)
            with patch("threshold.QFileDialog.getOpenFileName", return_value=(path, "")):
                d.open_file.click()
            assert d.freeze.isChecked() and d.fmt == "FILE"
            assert d.planes[0].max() == 76
            d.freeze.click()
            assert d.left.image.isNull() and not d.planes
        def push(fmt, w, h, data):
            studio.monitor.attach(((fmt, w, h, len(data), []), data))
            d.refresh()
        def result():
            return channels(d.right.image, False)[0].tolist()
        push("G", 5, 1, bytes([0, 119, 120, 200, 255]))
        assert result() == [[0, 0, 255, 255, 255]]
        assert not d.modes.button(1).isEnabled()
        gray = d.ranges[0]
        gray.sliders[1].setValue(200)
        assert result() == [[0, 0, 255, 255, 0]]
        d.invert.click()
        assert result() == [[255, 255, 0, 0, 255]]
        with patch.object(QApplication, "clipboard") as clip:
            d.copy(2)
            clip.return_value.setText.assert_called_with("img.binary([(120, 200)], invert=True)")
        gray.boxes[0].setValue(210)
        assert gray.sliders[1].value() == 210
        d.reset()
        d.freeze.click()
        push("R", 3, 1, bytes.fromhex("f80007e0001f"))
        assert d.fmt == 'G'
        d.freeze.click()
        d.modes.button(1).click()
        app.processEvents()
        assert d.fmt == 'R' and d.color
        d.ranges[1].set_values(25, 70)
        d.ranges[2].set_values(35, 110)
        d.ranges[3].set_values(10, 105)
        assert result() == [[255, 0, 0]]
        QTest.mouseClick(d.left, Qt.LeftButton, pos=d.left.area().center())
        assert d.freeze.isChecked() and result() == [[0, 255, 0]]
        assert d.ranges[2].boxes[1].value() < 0
        d.freeze.click()
        words = np.arange(65536, dtype='>u2')
        push("R", 256, 256, words.tobytes())
        assert np.array_equal(np.stack(d.planes).reshape(3, -1), lab_table())
        rgb = studio.monitor.raw.convertToFormat(QImage.Format_RGB32)
        assert np.array_equal(np.stack(channels(rgb, True)).reshape(3,-1), lab_table())
        if '--view' in sys.argv:
            app.processEvents()
            d.grab().save("build/threshold-lab.png")
            d.mode(0)
            app.processEvents()
            d.grab().save("build/threshold-gray.png")
            studio.grab().save("build/threshold-main.png")
        push("G", 3, 1, bytes([5, 128, 255]))
        assert not d.color and result() == [[0,255,255]]
        d.close()
        assert not d.timer.isActive()
        studio.open_threshold()
        assert studio.threshold_dialog is d and d.timer.isActive()
        print("PASS sliders, sampling, freeze, invert, snippets, RGB565, gray, reopen")
    finally:
        studio.close()
        studio.worker.wait(5000)


if __name__ == '__main__':
    check()
