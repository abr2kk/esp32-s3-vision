# 数据长度 · size
# 拍一帧，结果在串口终端显示。未压缩的灰度图每像素一个字节，QQVGA 共 19200 字节。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
print("size", img.size())
img.show()
