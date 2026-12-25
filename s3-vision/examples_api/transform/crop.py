# 裁剪中心区域 · crop
# ROI 依次为左上角 x、y、宽、高。预览会变为 80 × 60。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.crop(roi=(40, 30, 80, 60))
    img.show()
