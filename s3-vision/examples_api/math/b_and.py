# 保留高位 · b_and
# 按位与，保留最高两位，将画面简化成四级灰度。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.b_and(0xC0)
    img.show()
