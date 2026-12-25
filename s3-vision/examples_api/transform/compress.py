# 压缩灰度预览 · compress
# 板上处理完成后再转 JPEG。quality 从 1 到 100，数值越高保留细节通常越多。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.compress(quality=80)
    img.show()
