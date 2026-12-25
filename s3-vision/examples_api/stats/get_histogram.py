# 绘制亮度直方图 · get_histogram
# 将 16 个灰度区间的像素占比画在底部。左暗右亮。
import sensor

sensor.reset()
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QQVGA)
sensor.set_hmirror(False)  # 保持原来的左右方向
sensor.set_vflip(False)    # 相对固件默认画面上下翻转，True 恢复原方向
sensor.skip_frames(15)

while True:
    img = sensor.snapshot()
    hist = img.get_histogram(bins=16)
    bins = hist.bins()
    peak = max(bins)
    img.draw_rectangle(0, 81, 160, 39, color=0, fill=True)
    for i in range(16):
        height = int(37 * bins[i] / peak)
        if height:
            img.draw_rectangle(i * 10, 120 - height, 8, height, fill=True)
    img.show()
