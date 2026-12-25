# 绘制文字 · draw_string
# 板上使用英文字母、数字和常用标点。scale 是点阵放大倍数。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.draw_rectangle(4, 4, 100, 22, color=0, fill=True)
    img.draw_string(8, 8, "S3 VISION", color=(0, 255, 150), scale=2)
    img.show()
