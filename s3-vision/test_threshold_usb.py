"""Compare host thresholds against MicroPython binary() on the very same raw frames."""
import os
import time
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
import numpy as np
from link import ports, Link
from widgets import Monitor
from threshold import channels, binary

def compare(link, monitor, script, cases):
    source = Path(script).read_text(encoding="utf8").split("while True:")[0]
    source += "\nimg = sensor.snapshot()\nimg.show()\n"
    for limits, inv in cases:
        source += f"img.binary([{limits}], invert={inv}, copy=True).show()\n"
    if len(cases[0][0]) == 6:
        source += "img.to_grayscale().show()\n"
    link.program(source)
    deadline = time.monotonic() + 12
    frames = []
    for pkt in link.receive():
        if time.monotonic() > deadline:
            link.stop()
            raise TimeoutError(script)
        if pkt[0] == 'frame':
            monitor.attach(pkt[1:])
            frames.append(monitor.raw)
    color = len(cases[0][0]) == 6
    assert len(frames) == len(cases) + 1 + int(color)
    planes = channels(frames[0], color)
    for i, (limits, inv) in enumerate(cases):
        expected = binary(planes, limits, inv)
        actual, = channels(frames[i+1], False)
        errors = np.count_nonzero(actual != expected)
        print(script, limits, 'invert', inv, 'white', np.count_nonzero(expected), 'errors', errors)
        assert not errors
    if color:
        assert np.array_equal(channels(frames[0], False)[0], channels(frames[-1], False)[0])

if __name__ == '__main__':
    app = QApplication([])
    port, = ports()
    link = Link(port)
    try:
        print(link.connect())
        assert link.native
        link.reset()
        monitor = Monitor()
        compare(link, monitor, "examples_p1/02_gray.py",
                [((120, 255), False), ((0, 80), True), ((128, 128), False)])
        for script in ("examples_api/camera/lab_preview.py", "examples_p1/03_bars.py"):
            compare(link, monitor, script, [
                ((50,100,-128,127,-128,127), False),
                ((25,70,35,110,10,105), False),
                ((8,36,10,110,-128,-45), True),
                ((0,100,-10,10,-10,10), False)])
        link.s.write(b"\x02")
        print('PASS USB')
    finally:
        link.close()
