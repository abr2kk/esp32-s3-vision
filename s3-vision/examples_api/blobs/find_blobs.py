# 寻找亮色块 · find_blobs
# 框出亮度至少为 180 的连通区域。降低 pixels_threshold 可以检测更小的目标。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    blobs = img.find_blobs([(180, 255)], pixels_threshold=60, area_threshold=80)
    for b in blobs:
        img.draw_rectangle(b.rect(), color=128)
        img.draw_cross(b.cx(), b.cy(), color=0)
    img.show()
