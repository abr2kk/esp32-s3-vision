# 画矩形 · draw_rectangle
# 左上角为 (30,20)，宽 100、高 80。设置 fill=True 可填充。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.draw_rectangle(30, 20, 100, 80, color=(255, 220, 0), thickness=2)
    img.show()
