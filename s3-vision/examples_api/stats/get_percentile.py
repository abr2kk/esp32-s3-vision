# 提取最亮区域 · get_percentile
# 取第 90 百分位作为下限。相同亮度的像素可能让选区超过 10%。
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
    level = hist.get_percentile(0.90).value()
    img.binary([(level, 255)])
    img.show()
