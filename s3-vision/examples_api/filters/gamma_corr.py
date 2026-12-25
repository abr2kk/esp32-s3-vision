# 提亮暗部 · gamma_corr
# gamma 大于 1 提亮，小于 1 压暗，等于 1 时保持原亮度。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.gamma_corr(gamma=1.5)
    img.show()
