# 寻找亮区 · 调整灰度下限以适应环境
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(time=400)

while True:
    img = sensor.snapshot()
    blobs = img.find_blobs([(155, 255)], pixels_threshold=40)
    if blobs:
        b = blobs[0]
        img.draw_rectangle(b.rect())
        img.draw_cross(b.cx(), b.cy())
        print("x, y, pixels =", b.cx(), b.cy(), b.pixels())
    img.show()
