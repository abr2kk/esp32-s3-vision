# 按倍率缩小 · scale
# 两轴缩放到 50%，输出 80 × 60。负的横向倍率可以同时左右翻转。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.scale(x_scale=0.5, y_scale=0.5)
    img.show()
