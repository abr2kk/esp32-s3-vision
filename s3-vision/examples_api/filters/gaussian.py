# 高斯平滑 · gaussian
# 半径 1 是 3×3 核，改成 3 是 7×7 核，平滑更明显也更耗时。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.gaussian(1)
    img.show()
