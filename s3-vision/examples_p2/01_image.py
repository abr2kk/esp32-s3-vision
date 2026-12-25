# Studio 打开本文件。板端完成裁剪、缩放、灰度转换和标记。
import sensor
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)
while True:
    img = sensor.snapshot()
    img.to_grayscale(roi=(16, 12, 128, 96), x_scale=0.5, y_scale=0.5)
    x, y = img.width() // 2, img.height() // 2
    for d in range(-3, 4):
        img.set_pixel(x + d, y, 255)
        img.set_pixel(x, y + d, 255)
    img.show()
