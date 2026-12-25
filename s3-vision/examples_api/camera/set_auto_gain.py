# 锁定自动增益 · set_auto_gain
# 预热后关闭自动增益，观察光线改变时的效果。改为 True 恢复自动增益。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(20)
sensor.set_auto_gain(False)
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
