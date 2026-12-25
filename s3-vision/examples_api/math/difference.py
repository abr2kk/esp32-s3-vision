# 检测画面变化 · difference
# 固定相机，首帧作为背景。移动物体会在差分图上变亮。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
reference = None
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    if reference is None:
        reference = img.copy()
    img.difference(reference)
    img.show()
