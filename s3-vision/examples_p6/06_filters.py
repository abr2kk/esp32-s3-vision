# 先平滑，再提取亮区并消除小孤点。
import sensor
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)
while True:
    img = sensor.snapshot()
    img.gaussian(1).binary([(120, 255)]).open(1)
    img.show()
