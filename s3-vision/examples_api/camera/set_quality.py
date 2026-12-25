# 调节 JPEG 质量 · set_quality
# 质量越高，通常每帧字节越多。此例使用 55。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_quality(55)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
