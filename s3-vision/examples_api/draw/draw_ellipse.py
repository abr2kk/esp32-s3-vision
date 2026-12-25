# 画旋转椭圆 · draw_ellipse
# 半轴长为 50 和 22，顺时针旋转 30 度。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.draw_ellipse(80, 60, 50, 22, 30, color=(255, 220, 0), thickness=2)
    img.show()
