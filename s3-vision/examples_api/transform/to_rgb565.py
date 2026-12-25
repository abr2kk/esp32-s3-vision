# 灰度图上画彩框 · to_rgb565
# 先转换为彩色格式，再用红色标记中心区域。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.to_rgb565()
    img.draw_rectangle(40, 30, 80, 60, color=(255, 0, 0), thickness=2)
    img.show()
