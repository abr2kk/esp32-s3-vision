# 320 × 240，全视野，自动曝光
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(time=400)

while True:
    sensor.snapshot().show()
