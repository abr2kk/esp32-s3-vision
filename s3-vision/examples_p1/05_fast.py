# S3 Vision 扩展。中心视野较窄，需要充足光照。
# 高速采集与 USB 显示速度不同。每 10 帧发送 1 帧。
import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_grayscale(True)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(time=400)

count = 0
start = time.ticks_ms()
sensor._stream(False)
while True:
    img = sensor.snapshot()
    count += 1
    if count % 10 == 0:
        sensor._stream(True)
        img.show()
        sensor._stream(False)
    if count == 200:
        print("FPS", round(200000 / time.ticks_diff(time.ticks_ms(), start), 1))
        count = 0
        start = time.ticks_ms()
