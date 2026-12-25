# 标记红绿蓝目标 · lab_blobs
# 按 LAB 范围识别三种颜色。左上角标出阈值编号对应的位掩码，红 1、绿 2、蓝 4。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
thresholds = [
    (25, 70, 35, 110, 10, 105),
    (65, 100, -120, -35, 20, 115),
    (8, 36, 10, 110, -128, -45),
]
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    blobs = img.find_blobs(thresholds, pixels_threshold=50, area_threshold=60)
    for b in blobs:
        img.draw_rectangle(b.rect(), color=(255, 255, 255))
        img.draw_string(b.x(), b.y(), str(b.code()))
    img.show()
