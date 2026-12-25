# 水平镜像 · set_hmirror
# 将 set_hmirror 改为 True 可左右翻转，终端显示当前镜像状态。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
print("hmirror", sensor.get_hmirror())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
