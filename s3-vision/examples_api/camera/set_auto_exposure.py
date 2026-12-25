# 手动曝光 · set_auto_exposure
# 手动设置约 5 毫秒曝光，终端显示实际微秒数。传 True 可恢复自动曝光。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_auto_exposure(False, exposure_us=5000)
print("exposure us", sensor.get_exposure_us())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
