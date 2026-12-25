# 帧间差分 · 每隔 5 像素比较亮度变化
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(time=400)
prev = bytes(sensor.snapshot().data)

while True:
    img = sensor.snapshot()
    n = sx = sy = 0
    for y in range(0, 120, 5):
        for x in range(0, 160, 5):
            i = y * 160 + x
            if abs(img.data[i] - prev[i]) > 28:
                sx += x
                sy += y
                n += 1
    if n > 12:
        img.draw_cross(sx // n, sy // n, size=10)
        print("motion =", n)
    prev = bytes(img.data)
    img.show()
