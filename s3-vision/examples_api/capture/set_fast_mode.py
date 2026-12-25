# 切换高速视野 · set_fast_mode
# 改为 False 恢复完整视野。高速模式应在设置格式和分辨率后开启。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
print("fast_mode", sensor.get_fast_mode())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
