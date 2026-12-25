# 从直方图统计 · hist_statistics
# 同一个直方图可以多次使用，终端显示均值和中间 50% 的范围。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
hist = img.get_histogram()
s = hist.get_statistics()
print("mean", s.mean(), "middle 50%", s.lq(), s.uq())
img.show()
