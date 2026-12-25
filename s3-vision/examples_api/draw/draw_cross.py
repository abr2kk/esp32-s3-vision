# 画十字 · draw_cross
# 用 size 设置中心到各端点的距离。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.draw_cross(80, 60, size=16, color=(255, 220, 0), thickness=2)
    img.show()
