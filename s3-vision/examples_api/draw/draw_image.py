# 叠加画中画 · draw_image
# 把缩小后的整帧叠到右上角。alpha 为 255 时完全不透明。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    thumb = img.copy(x_scale=0.4, y_scale=0.4)
    img.draw_image(thumb, 94, 2, alpha=225)
    img.draw_rectangle(93, 1, 66, 50)
    img.show()
