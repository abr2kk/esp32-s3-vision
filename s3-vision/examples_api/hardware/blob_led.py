# 亮色块点灯。GPIO21 经 1 kΩ 电阻接 LED 长脚，短脚接 GND。先断开舵机。
# 在暗背景前移动白纸。无外接 LED 时也能在预览中看到框和 ON/OFF。
from machine import Pin
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)
sensor.set_hmirror(False)
sensor.set_vflip(False)  # 沿用 Studio 的上下翻转方向
sensor.skip_frames(15)

led = Pin(21, Pin.OUT, value=0)
try:
    while True:
        img = sensor.snapshot()
        # 亮度范围 0～255。太容易触发时调高下限或最少像素数。
        blobs = img.find_blobs([(200, 255)], pixels_threshold=150, area_threshold=150)
        led.value(bool(blobs))
        for b in blobs:
            img.draw_rectangle(b.rect(), color=128)
        img.draw_rectangle(0, 0, 32, 14, color=0, fill=True)
        img.draw_string(2, 2, "ON" if blobs else "OFF", color=255)
        img.compress(quality=80).show()
finally:
    led.off()
    led.init(Pin.IN)
