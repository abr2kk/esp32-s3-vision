# 按 Ctrl+T 选择「LAB 彩色」，点击目标取样，再用滑块微调。
# 复制 binary 代码，粘贴到 img.show() 前并保持缩进，重新运行即可在板上二值化。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)
sensor.set_vflip(False)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
