# 灰度图像处理 · 160 × 120
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)  # 改为 False 恢复完整视野
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_framerate(50)    # 采集上限，0 为不限速
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    # 在这里添加图像算法

    img.compress(quality=80).show()
