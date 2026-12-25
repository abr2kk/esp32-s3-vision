# 垂直翻转 · set_vflip
# 关闭默认的垂直翻转，观察上下方向的变化。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
print("vflip", sensor.get_vflip())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
