# 保存一帧到板上 · save
# 只保存一次到 demo_gray.pgm。已有同名文件则跳过，避免覆盖。
import sensor
import os

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
name = "demo_gray.pgm"
if name in os.listdir():
    print("Already exists", name)
else:
    img.save(name)
    print("Saved", name, os.stat(name)[6], "bytes")
img.show()
