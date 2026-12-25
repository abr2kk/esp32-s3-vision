# 复制局部图像 · copy
# 把中心区域复制到左上角。反色只作用于副本。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    patch = img.copy(roi=(56, 42, 48, 36))
    patch.invert()
    img.draw_image(patch, 0, 0)
    img.draw_rectangle(56, 42, 48, 36)
    img.show()
