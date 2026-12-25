# 矫正镜头畸变 · lens_corr
# 对准直线网格，按镜头调整 strength。设为 0 可对照原图。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.lens_corr(strength=1.8, zoom=1.0)
    img.show()
