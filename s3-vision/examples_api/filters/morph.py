# 自定义卷积核 · morph
# 中心乘 5 再减去上下左右四个像素，增强边缘。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.morph(1, [0, -1, 0, -1, 5, -1, 0, -1, 0])
    img.show()
