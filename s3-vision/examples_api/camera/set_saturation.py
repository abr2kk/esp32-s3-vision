# 饱和度调节 · set_saturation
# 提高饱和度，观察彩色物体的变化。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_saturation(2)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
