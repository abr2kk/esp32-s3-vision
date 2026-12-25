# 画箭头 · draw_arrow
# 箭头指向第二个端点 (80,60)。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.draw_arrow(18, 18, 80, 60, color=(255, 220, 0), thickness=2)
    img.show()
