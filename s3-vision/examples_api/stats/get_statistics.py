# 中心测光 · get_statistics
# 终端依次显示均值、中位数、众数、标准差、极值和四分位数。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
roi = (40, 30, 80, 60)
s = img.get_statistics(roi=roi)
print("mean median mode stdev", s.mean(), s.median(), s.mode(), s.stdev())
print("min max LQ UQ", s.min(), s.max(), s.lq(), s.uq())
img.draw_rectangle(roi)
img.show()
