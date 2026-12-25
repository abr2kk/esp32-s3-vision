# 高速彩色预览 · 320 × 240 · 中心视野
import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QVGA)
if hasattr(sensor, "set_fast_mode"):
    sensor.set_fast_mode(True)  # 改为 False 可恢复完整视野
    sensor.set_framerate(0)     # 不限速
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_quality(82)
sensor.skip_frames(time=400)

start = time.ticks_ms()
frames = 0
while True:
    img = sensor.snapshot()
    img.show()
    frames += 1
    now = time.ticks_ms()
    elapsed = time.ticks_diff(now, start)
    if elapsed >= 2000:
        print("FPS", round(frames * 1000 / elapsed, 1))
        start, frames = now, 0
