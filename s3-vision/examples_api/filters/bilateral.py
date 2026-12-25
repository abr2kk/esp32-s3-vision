# 双边保边滤波 · bilateral
# 亮度差越大，邻居的影响越小。减小 color_sigma 可以保留更多边缘。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.bilateral(1, color_sigma=0.1, space_sigma=1)
    img.show()
