# 读取中心窗口 · set_windowing
# 在 160×120 灰度画面中截取中心 80×60。终端显示 ROI 与输出尺寸。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.set_windowing((40, 30, 80, 60))
print("format size", sensor.get_pixformat(), sensor.get_framesize())
print("window", sensor.get_windowing(), sensor.width(), sensor.height())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
