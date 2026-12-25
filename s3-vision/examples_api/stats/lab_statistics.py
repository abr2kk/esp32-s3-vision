# 测量 LAB 阈值 · lab_statistics
# 把目标放在框内。按 L、A、B 排列的统计值可用于调整颜色阈值。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

img = sensor.snapshot()
roi = (60, 45, 40, 30)
hist = img.get_histogram(roi=roi)
s = hist.get_statistics()
print("bins", len(hist.l_bins()), len(hist.a_bins()), len(hist.b_bins()))
print("mean median mode stdev min max LQ UQ")
print("L", s.l_mean(), s.l_median(), s.l_mode(), s.l_stdev(), s.l_min(), s.l_max(), s.l_lq(), s.l_uq())
print("A", s.a_mean(), s.a_median(), s.a_mode(), s.a_stdev(), s.a_min(), s.a_max(), s.a_lq(), s.a_uq())
print("B", s.b_mean(), s.b_median(), s.b_mode(), s.b_stdev(), s.b_min(), s.b_max(), s.b_lq(), s.b_uq())
p = hist.get_percentile(0.5)
print("LAB P50", p.l_value(), p.a_value(), p.b_value())
img.draw_rectangle(roi, color=(255, 255, 0))
img.show()
