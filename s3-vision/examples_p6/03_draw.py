# 在板上绘制。停止后可修改颜色、位置和图形。
import sensor
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)
while True:
    img = sensor.snapshot()
    img.draw_rectangle(8, 8, 144, 104, (255, 190, 0), thickness=2)
    img.draw_circle(80, 60, 22, (0, 255, 100))
    img.draw_cross(80, 60, (255, 0, 0), size=7)
    img.draw_arrow(20, 95, 60, 75)
    img.draw_string(14, 14, "S3 P6", scale=2)
    img.show()
