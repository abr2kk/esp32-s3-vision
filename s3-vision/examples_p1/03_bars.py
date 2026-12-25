# RGB565 测试彩条
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_colorbar(True)
sensor.skip_frames(time=400)

while True:
    img = sensor.snapshot()
    img.show()
