# 160×120 灰度预览。仅在最后一步压缩图传，板上计算使用原始灰度。
import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)   # 中心视野，切换格式或尺寸后再启用
sensor.set_framerate(50)     # 采集上限，0 为不限速
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)
print("sensor timing FPS", sensor.get_framerate())

start = time.ticks_ms()
count = 0
while True:
    img = sensor.snapshot()
    # 在这里处理原始灰度图
    img.compress(quality=80).show()
    count += 1
    now = time.ticks_ms()
    elapsed = time.ticks_diff(now, start)
    if elapsed >= 2000:
        print("loop FPS", round(count * 1000 / elapsed, 1))
        count = 0
        start = now
