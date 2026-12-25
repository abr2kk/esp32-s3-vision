# 旋转与透视 · rotation_corr
# 顺时针转 15 度并缩小，越界位置填黑。试试修改 x_rotation 观察透视效果。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.rotation_corr(z_rotation=15, zoom=0.8)
    img.show()
