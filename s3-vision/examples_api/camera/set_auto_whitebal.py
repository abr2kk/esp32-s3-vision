# 锁定白平衡 · set_auto_whitebal
# 预热后固定白平衡，做颜色识别时可减少色彩漂移。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(20)
sensor.set_auto_whitebal(False)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
