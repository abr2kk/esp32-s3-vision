# 闭运算 · close
# 先膨胀再腐蚀，填补白色区域里的小黑孔。可根据光照调整二值化下限 120。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.binary([(120, 255)])
    img.close(1)
    img.show()
