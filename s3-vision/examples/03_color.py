# 红色追踪 · 使用 RGB 范围，顺序为 R低 R高 G低 G高 B低 B高
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(time=400)

red = (110, 255, 0, 100, 0, 100)
while True:
    img = sensor.snapshot()
    blobs = img.find_blobs([red], pixels_threshold=25)
    for b in blobs[:4]:
        img.draw_rectangle(b.rect())
        img.draw_cross(b.cx(), b.cy())
    if blobs:
        print("center =", blobs[0].cx(), blobs[0].cy())
    img.show()
