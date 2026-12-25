# 翻转最高位 · b_xor
# 按位异或，亮暗两个区间互换，各区间内保留原来的灰度顺序。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.b_xor(0x80)
    img.show()
