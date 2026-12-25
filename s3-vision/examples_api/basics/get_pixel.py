# 读取中心颜色 · get_pixel
# 先读中心像素的 RGB 三元组，再画取样标记和数值。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    r, g, b = img.get_pixel(80, 60)
    img.draw_cross(80, 60, color=(255, 255, 0))
    img.draw_rectangle(0, 0, 100, 12, color=0, fill=True)
    img.draw_string(2, 2, "%d %d %d" % (r, g, b))
    img.show()
