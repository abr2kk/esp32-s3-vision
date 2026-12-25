# 对比度调节 · set_contrast
# 增加一级对比度，比较明暗区域的过渡。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_contrast(1)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
