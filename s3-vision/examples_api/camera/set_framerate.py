# 设置帧率上限 · set_framerate
# 0 为不限速。终端显示采集时序，实际预览速度还受处理和 USB 带宽影响。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.JPEG)
sensor.set_framesize(sensor.QQVGA)
sensor.set_fast_mode(True)
sensor.set_framerate(50)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
print("timing FPS", sensor.get_framerate())
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    img.show()
