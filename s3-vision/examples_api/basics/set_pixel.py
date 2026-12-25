# 逐点画虚线 · set_pixel
# 坐标从零起算。将中间一行每隔 4 个像素的点写成白色。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    for x in range(0, img.width(), 4):
        img.set_pixel(x, 60, 255)
    img.show()
