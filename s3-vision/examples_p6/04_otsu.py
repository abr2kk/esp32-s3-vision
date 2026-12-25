# 用 Otsu 阈值提取亮区，左上显示阈值。
import sensor
sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)
while True:
    img = sensor.snapshot()
    t = img.get_histogram().get_threshold().value()
    if t < 255:
        img.binary([(t + 1, 255)])
    else:
        img.binary([(255, 255)])
    img.draw_rectangle(0, 0, 45, 12, 0, fill=True)
    img.draw_string(2, 2, "T=%d" % t)
    img.show()
