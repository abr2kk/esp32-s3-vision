# 像素格式 · format
# 拍一帧，结果在串口终端显示。将返回值与 sensor 的格式常量对照。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
print("format", img.format())
print("gray", img.format() == sensor.GRAYSCALE)
img.show()
