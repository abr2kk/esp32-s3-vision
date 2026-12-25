# P6 加速版。图像处理使用原始灰度，最后一步才转 JPEG 发送。
import sensor
import time

FAST = False       # True 为高速中心视野，范围更窄
JPEG = True        # False 可在电脑上读取原始灰度像素
RADIUS = 3         # 7×7

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(FAST)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

start = time.ticks_ms()
frames = 0
while True:
    img = sensor.snapshot()
    img.gaussian(RADIUS)
    # 需要精确像素值的算法放在压缩之前。
    if JPEG:
        img.compress(quality=80)
    img.show()
    frames += 1
    now = time.ticks_ms()
    dt = time.ticks_diff(now, start)
    if dt >= 2000:
        print("preview FPS", round(1000 * frames / dt, 1))
        frames = 0
        start = now
