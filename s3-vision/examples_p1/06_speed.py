# 高速彩色预览。只读中心，光线不足请补光或降低上限。
import sensor
import time

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)  # 可换 QVGA 或 VGA
sensor.set_fast_mode(True)          # 改为 False 可恢复完整视野
sensor.set_framerate(0)             # 0 跑满，换成 30 可限制帧率
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_auto_exposure(True)
# sensor.set_auto_exposure(False, exposure_us=3000)
sensor.skip_frames(20)
print("timing FPS", sensor.get_framerate(), "exposure us", sensor.get_exposure_us())

start = time.ticks_ms()
n = 0
while True:
    sensor.snapshot().show()
    n += 1
    dt = time.ticks_diff(time.ticks_ms(), start)
    if dt >= 2000:
        print("loop FPS", round(n * 1000 / dt, 1))
        start = time.ticks_ms()
        n = 0
