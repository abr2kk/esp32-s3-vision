# Otsu 自动阈值 · get_threshold
# 在画面左上角显示自动选出的阈值，将高于该值的区域置白。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    hist = img.get_histogram()
    t = hist.get_threshold().value()
    if t < 255:
        img.binary([(t + 1, 255)])
    else:
        img.sub(255)
    img.draw_rectangle(0, 0, 46, 12, color=0, fill=True)
    img.draw_string(2, 2, "T=%d" % t)
    img.show()
